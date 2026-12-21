import socket

import httpx
import pytest

from crawler.url_guard import (
    UnsafeURLError, is_same_or_subdomain, safe_client, validate_public_url,
)


@pytest.mark.parametrize("host,expected", [
    ("bbmb.gov.tr", True),
    ("www.bbmb.gov.tr", True),
    ("e-belediye.bbmb.gov.tr", True),
    ("BBMB.GOV.TR.", True),
    ("ornekbbmb.gov.tr", False),
    ("bbmb.gov.tr.evil.com", False),
    ("gov.tr", False),
    ("", False),
])
def test_is_same_or_subdomain(host, expected):
    assert is_same_or_subdomain(host, "bbmb.gov.tr") is expected


def _fake_dns(ip):
    def resolver(host, port, *a, **kw):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port))]
    return resolver


@pytest.mark.parametrize("ip", [
    "127.0.0.1", "10.0.0.5", "172.16.3.4", "192.168.1.1",
    "169.254.169.254", "0.0.0.0", "100.64.0.1",
])
def test_blocks_internal_ips(monkeypatch, ip):
    monkeypatch.setattr(socket, "getaddrinfo", _fake_dns(ip))
    with pytest.raises(UnsafeURLError):
        validate_public_url("https://ornek.gov.tr")


def test_blocks_ipv4_mapped_ipv6(monkeypatch):
    def resolver(host, port, *a, **kw):
        return [(socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("::ffff:127.0.0.1", port, 0, 0))]
    monkeypatch.setattr(socket, "getaddrinfo", resolver)
    with pytest.raises(UnsafeURLError):
        validate_public_url("https://ornek.gov.tr")


@pytest.mark.parametrize("url", [
    "file:///etc/passwd", "ftp://ornek.gov.tr", "gopher://x", "",
    "https://kullanici:sifre@ornek.gov.tr",
])
def test_blocks_bad_schemes_and_credentials(monkeypatch, url):
    monkeypatch.setattr(socket, "getaddrinfo", _fake_dns("93.184.216.34"))
    with pytest.raises(UnsafeURLError):
        validate_public_url(url)


def test_allows_public_and_adds_scheme(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", _fake_dns("93.184.216.34"))
    assert validate_public_url("bbmb.gov.tr") == "https://bbmb.gov.tr"


def test_safe_client_blocks_redirect_to_internal(monkeypatch):
    # Genel bir site, iç ağ adresine yönlendirirse istek engellenmeli
    def resolver(host, port, *a, **kw):
        ip = "10.0.0.1" if host == "intranet.local" else "93.184.216.34"
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port))]
    monkeypatch.setattr(socket, "getaddrinfo", resolver)

    def handler(request):
        if request.url.host == "public.gov.tr":
            return httpx.Response(302, headers={"location": "http://intranet.local/admin"})
        return httpx.Response(200, text="gizli")

    with safe_client(transport=httpx.MockTransport(handler), follow_redirects=True) as c:
        with pytest.raises(UnsafeURLError):
            c.get("https://public.gov.tr/")
