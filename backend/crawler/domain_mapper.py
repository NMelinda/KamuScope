# backend/crawler/domain_mapper.py
# KamuScope v0.2 — 5 pasif kaynak, ThreadPoolExecutor, exponential-retry
import httpx
import time
import random
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

from crawler.url_guard import is_same_or_subdomain, safe_client


def normalize_root(url: str) -> str:
    netloc = urlparse(url).netloc.lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]
    return netloc


# ---------- KAYNAK 1: crt.sh (sertifika şeffaflık logu) ----------
def discover_from_crt(root_domain: str, timeout: int = 25, retries: int = 3) -> set:
    subs = set()
    url = f"https://crt.sh/?q=%25.{root_domain}&output=json"
    headers = {"User-Agent": "KamuScope/0.2 (+kamu-denetim-botu)"}
    for attempt in range(retries):
        try:
            with httpx.Client(timeout=timeout, headers=headers, follow_redirects=True) as client:
                resp = client.get(url)
                if resp.status_code == 200:
                    for entry in resp.json():
                        for name in entry.get("name_value", "").split("\n"):
                            name = name.strip().lower()
                            if name.startswith("*."):
                                name = name[2:]
                            if is_same_or_subdomain(name, root_domain) and " " not in name:
                                subs.add(name)
                    break
                elif resp.status_code == 429:
                    wait = 2 ** attempt + random.uniform(0, 1)
                    print(f"[crt.sh] Rate-limit, {wait:.1f}s bekleniyor (deneme {attempt+1})...")
                    time.sleep(wait)
        except Exception as e:
            print(f"[crt.sh HATA deneme {attempt+1}] {e}")
            time.sleep(2 ** attempt)
    print(f"[crt.sh] {len(subs)} subdomain")
    return subs


# ---------- KAYNAK 2: HackerTarget ----------
def discover_from_hackertarget(root_domain: str, timeout: int = 20, retries: int = 3) -> set:
    subs = set()
    url = f"https://api.hackertarget.com/hostsearch/?q={root_domain}"
    headers = {"User-Agent": "KamuScope/0.2 (+kamu-denetim-botu)"}
    for attempt in range(retries):
        try:
            with httpx.Client(timeout=timeout, headers=headers, follow_redirects=True) as client:
                resp = client.get(url)
                if resp.status_code == 200 and "," in resp.text:
                    for line in resp.text.splitlines():
                        host = line.split(",")[0].strip().lower()
                        if is_same_or_subdomain(host, root_domain) and " " not in host:
                            subs.add(host)
                    break
                elif resp.status_code == 429:
                    wait = 2 ** attempt + random.uniform(0, 1)
                    print(f"[hackertarget] Rate-limit, {wait:.1f}s bekleniyor...")
                    time.sleep(wait)
        except Exception as e:
            print(f"[hackertarget HATA deneme {attempt+1}] {e}")
            time.sleep(2 ** attempt)
    print(f"[hackertarget] {len(subs)} subdomain")
    return subs


# ---------- KAYNAK 3: AlienVault OTX (pasif DNS, ücretsiz, auth gerektirmez) ----------
def discover_from_otx(root_domain: str, timeout: int = 20) -> set:
    """
    AlienVault OTX pasif DNS API — API key gerekmez,
    anonim çağrılabilir, rate-limit yok (makul kullanım).
    """
    subs = set()
    url = f"https://otx.alienvault.com/api/v1/indicators/domain/{root_domain}/passive_dns"
    headers = {"User-Agent": "KamuScope/0.2 (+kamu-denetim-botu)"}
    try:
        with httpx.Client(timeout=timeout, headers=headers, follow_redirects=True) as client:
            resp = client.get(url)
            if resp.status_code == 200:
                data = resp.json()
                for record in data.get("passive_dns", []):
                    hostname = record.get("hostname", "").strip().lower()
                    if is_same_or_subdomain(hostname, root_domain) and " " not in hostname:
                        subs.add(hostname)
    except Exception as e:
        print(f"[OTX HATA] {e}")
    print(f"[OTX] {len(subs)} subdomain")
    return subs


# ---------- KAYNAK 4: Wayback Machine CDX API ----------
def discover_from_wayback(root_domain: str, timeout: int = 25) -> set:
    """
    Wayback Machine CDX API — tamamen ücretsiz, auth yok,
    *.kurum.tld/* wildcard ile tüm arşivlenmiş subdomainleri çeker.
    """
    subs = set()
    url = (
        f"http://web.archive.org/cdx/search/cdx"
        f"?url=*.{root_domain}/*&output=json&fl=original&collapse=urlkey&limit=5000"
    )
    headers = {"User-Agent": "KamuScope/0.2 (+kamu-denetim-botu)"}
    try:
        with httpx.Client(timeout=timeout, headers=headers, follow_redirects=True) as client:
            resp = client.get(url)
            if resp.status_code == 200:
                for row in resp.json():
                    if row and row[0] != "original":
                        parsed = urlparse(row[0])
                        host = parsed.netloc.lower().split(":")[0]
                        if is_same_or_subdomain(host, root_domain) and " " not in host:
                            subs.add(host)
    except Exception as e:
        print(f"[Wayback HATA] {e}")
    print(f"[Wayback CDX] {len(subs)} subdomain")
    return subs


# ---------- KAYNAK 5: RapidDNS (ücretsiz, auth yok) ----------
def discover_from_rapiddns(root_domain: str, timeout: int = 20) -> set:
    """
    rapiddns.io subdomain arama — ücretsiz, auth gerektirmez.
    HTML scraping ile parse edilir.
    """
    subs = set()
    url = f"https://rapiddns.io/subdomain/{root_domain}?full=1"
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; KamuScope/0.2; +kamu-denetim-botu)"
    }
    try:
        with httpx.Client(timeout=timeout, headers=headers, follow_redirects=True) as client:
            resp = client.get(url)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "lxml")
                for td in soup.find_all("td"):
                    text = td.get_text(strip=True).lower()
                    if is_same_or_subdomain(text, root_domain) and "." in text and " " not in text:
                        subs.add(text)
    except Exception as e:
        print(f"[RapidDNS HATA] {e}")
    print(f"[RapidDNS] {len(subs)} subdomain")
    return subs


# ---------- PARALEL KEŞİF YÖNETİCİSİ ----------
def discover_all_passive(root_domain: str) -> set:
    """
    5 kaynağı ThreadPoolExecutor ile eşzamanlı çalıştırır.
    En az 1 kaynak yanıt verirse sonuç döner.
    Kurum adına hard-code hiçbir şey yok.
    """
    sources = [
        ("crt.sh", discover_from_crt),
        ("hackertarget", discover_from_hackertarget),
        ("otx", discover_from_otx),
        ("wayback", discover_from_wayback),
        ("rapiddns", discover_from_rapiddns),
    ]
    all_subs = set()
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(fn, root_domain): name for name, fn in sources}
        for future in as_completed(futures):
            source_name = futures[future]
            try:
                result = future.result()
                all_subs |= result
            except Exception as e:
                print(f"[{source_name}] executor HATA: {e}")
    print(f"[Toplam Pasif Keşif] {len(all_subs)} benzersiz subdomain")
    return all_subs


# ---------- AKTIF CRAWLER (link takibi) ----------
def discover(root_url: str, max_pages: int = 40, timeout: int = 12) -> dict:
    if not root_url.startswith("http"):
        root_url = "https://" + root_url

    root_domain = normalize_root(root_url)
    visited = set()
    queue = [root_url]
    found = defaultdict(set)
    headers = {"User-Agent": "KamuScope/0.2 (+kamu-denetim-botu)"}

    with safe_client(follow_redirects=True, timeout=timeout, headers=headers) as client:
        while queue and len(visited) < max_pages:
            current = queue.pop(0)
            if current in visited:
                continue
            visited.add(current)
            try:
                resp = client.get(current)
            except Exception:
                continue
            if "text/html" not in resp.headers.get("content-type", ""):
                continue
            parsed = urlparse(str(resp.url))
            host = parsed.netloc.lower()
            if not is_same_or_subdomain(host, root_domain):
                continue
            path = parsed.path or "/"
            found[host].add(path)
            soup = BeautifulSoup(resp.text, "lxml")
            for a in soup.find_all("a", href=True):
                link = urljoin(str(resp.url), a["href"])
                link_host = urlparse(link).netloc.lower()
                if is_same_or_subdomain(link_host, root_domain) and link not in visited:
                    if any(link.lower().endswith(ext) for ext in
                           (".pdf", ".jpg", ".png", ".zip", ".docx", ".xlsx")):
                        continue
                    queue.append(link.split("#")[0])

    # Pasif kaynakları paralel çek, aktif crawl'a ekle
    extra_subs = discover_all_passive(root_domain)
    for sub in extra_subs:
        if sub not in found:
            found[sub] = set()

    return build_tree(root_domain, found)


# ---------- SINIFLANDIRMA & AĞAÇ ----------
def classify_host(host: str, root_domain: str) -> dict:
    h = host.lower()
    if h.startswith(("mail", "smtp", "imap", "pop", "ns1", "ns2", "ns3",
                      "autodiscover", "mailgateway")):
        return {"category": "email_infra", "label": "E-posta/DNS Altyapısı",
                "is_web": False, "risk_note": None}
    if "test" in h or "staging" in h or "dev." in h:
        return {"category": "test_environment", "label": "Test Ortamı",
                "is_web": True,
                "risk_note": "Test ortamı internete açık — güvenlik riski."}
    if h.startswith(("api", "webapi", "cas", "pos", "gecis", "fc",
                      "hesapmerkezi", "portal")):
        return {"category": "backend_service", "label": "Arka Uç/Servis",
                "is_web": False, "risk_note": None}
    return {"category": "public_web", "label": "Vatandaş Web Hizmeti",
            "is_web": True, "risk_note": None}


def build_tree(root_domain: str, found: dict) -> dict:
    children = []
    counts = {"public_web": 0, "email_infra": 0,
               "test_environment": 0, "backend_service": 0}
    risks = []
    for host in sorted(found.keys()):
        info = classify_host(host, root_domain)
        counts[info["category"]] += 1
        if info["risk_note"]:
            risks.append({"host": host, "note": info["risk_note"]})
        paths = sorted(p for p in found[host] if p not in ("/", ""))
        page_nodes = [
            {"name": p, "type": "page", "status": "discovered"}
            for p in paths[:15]
        ]
        children.append({
            "name": host,
            "type": info["category"],
            "category_label": info["label"],
            "is_web": info["is_web"],
            "risk_note": info["risk_note"],
            "page_count": len(found[host]),
            "children": page_nodes
        })
    return {
        "name": root_domain,
        "type": "institution_root",
        "subdomain_count": len(children),
        "summary": {
            "public_web": counts["public_web"],
            "email_infra": counts["email_infra"],
            "test_environment": counts["test_environment"],
            "backend_service": counts["backend_service"],
            "risks": risks
        },
        "children": children
    }