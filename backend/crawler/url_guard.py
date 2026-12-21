# backend/crawler/url_guard.py
# Alan adı eşleştirme ve SSRF koruması için ortak yardımcılar.
import ipaddress
import socket
from urllib.parse import urlparse

import httpx

ALLOWED_SCHEMES = {"http", "https"}


class UnsafeURLError(ValueError):
    """URL taranmaya uygun değil (geçersiz şema, iç ağ adresi vb.)."""


def is_same_or_subdomain(host: str, root_domain: str) -> bool:
    """host, root_domain'in kendisi veya gerçek bir alt alan adı mı?

    'endswith(root)' yerine nokta sınırına bakar:
      bbmb.gov.tr      -> True
      www.bbmb.gov.tr  -> True
      ornekbbmb.gov.tr -> False
    """
    if not host or not root_domain:
        return False
    host = host.lower().strip().rstrip(".")
    root = root_domain.lower().strip().rstrip(".")
    return host == root or host.endswith("." + root)


def _is_public_ip(ip: str) -> bool:
    addr = ipaddress.ip_address(ip)
    # IPv4-mapped IPv6 (ör. ::ffff:127.0.0.1) içindeki gerçek adrese bak
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped:
        addr = addr.ipv4_mapped
    return addr.is_global and not addr.is_multicast


def validate_public_url(url: str) -> str:
    """URL'yi normalize eder; yalnızca internete açık http(s) adreslerine izin verir.

    Engellenenler: http/https dışı şemalar, kullanıcı adı/şifre içeren URL'ler,
    localhost, özel ağlar (10.x, 172.16-31.x, 192.168.x), link-local
    (169.254.x — bulut metadata servisleri dahil) ve diğer ayrılmış adresler.
    """
    if not isinstance(url, str) or not url.strip():
        raise UnsafeURLError("URL boş olamaz.")
    url = url.strip()
    if "://" not in url:
        url = "https://" + url

    parsed = urlparse(url)
    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        raise UnsafeURLError("Yalnızca http ve https adresleri taranabilir.")
    if parsed.username or parsed.password:
        raise UnsafeURLError("URL içinde kullanıcı adı veya şifre olamaz.")
    host = parsed.hostname
    if not host:
        raise UnsafeURLError("URL'de geçerli bir alan adı yok.")

    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
    except (socket.gaierror, ValueError):
        raise UnsafeURLError(f"Alan adı çözümlenemedi: {host}")

    for info in infos:
        ip = info[4][0]
        if not _is_public_ip(ip):
            raise UnsafeURLError(f"İç ağ veya ayrılmış adres taranamaz: {host} -> {ip}")

    return url


def _guard_request(request: httpx.Request) -> None:
    # Yönlendirmeler (redirect) dahil her istekten önce çalışır
    validate_public_url(str(request.url))


def safe_client(**kwargs) -> httpx.Client:
    """Her isteği (yönlendirmeler dahil) SSRF kontrolünden geçiren httpx istemcisi."""
    hooks = kwargs.pop("event_hooks", {}) or {}
    hooks.setdefault("request", []).append(_guard_request)
    return httpx.Client(event_hooks=hooks, **kwargs)
