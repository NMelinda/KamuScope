import httpx
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from collections import defaultdict


def normalize_root(url: str) -> str:
    """https://www.bcekmece.bel.tr -> bcekmece.bel.tr"""
    netloc = urlparse(url).netloc.lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]
    return netloc


def discover_from_crt(root_domain: str, timeout: int = 20) -> set:
    """
    crt.sh sertifika şeffaflık kayıtlarından subdomainleri bulur.
    Linke veya JavaScript'e bağımlı değildir; kurumun tüm
    HTTPS subdomainlerini yakalar. Her kuruma uyumludur.
    """
    subs = set()
    url = f"https://crt.sh/?q=%25.{root_domain}&output=json"
    headers = {"User-Agent": "KamuScope/0.1 (+accessibility-audit-bot)"}
    try:
        with httpx.Client(timeout=timeout, headers=headers, follow_redirects=True) as client:
            resp = client.get(url)
            if resp.status_code == 200:
                for entry in resp.json():
                    for name in entry.get("name_value", "").split("\n"):
                        name = name.strip().lower()
                        if name.startswith("*."):
                            name = name[2:]
                        if name.endswith(root_domain) and " " not in name:
                            subs.add(name)
    except Exception as e:
        print(f"[crt.sh HATASI] {e}")
    print(f"[crt.sh] {len(subs)} subdomain bulundu")
    return subs

def discover_from_hackertarget(root_domain: str, timeout: int = 15) -> set:
    """
    HackerTarget API'sinden subdomain bulur. crt.sh'a göre
    çok daha hızlı ve kararlıdır; yedek kaynak olarak kullanılır.
    """
    subs = set()
    url = f"https://api.hackertarget.com/hostsearch/?q={root_domain}"
    headers = {"User-Agent": "KamuScope/0.1 (+accessibility-audit-bot)"}
    try:
        with httpx.Client(timeout=timeout, headers=headers, follow_redirects=True) as client:
            resp = client.get(url)
            if resp.status_code == 200 and "," in resp.text:
                for line in resp.text.splitlines():
                    host = line.split(",")[0].strip().lower()
                    if host.endswith(root_domain) and " " not in host:
                        subs.add(host)
    except Exception as e:
        print(f"[hackertarget hata] {e}")
    print(f"[hackertarget] {len(subs)} subdomain bulundu")
    return subs

def discover(root_url: str, max_pages: int = 40, timeout: int = 10) -> dict:
    """
    Bir kurumun ana URL'sinden başlayıp:
    - aynı kuruma ait subdomainleri (*.kurum.tld)
    - her subdomain altındaki sayfa yollarını
    keşfeder. Hiçbir domain elle yazılmaz; hepsi siteden gelir.
    """
    if not root_url.startswith("http"):
        root_url = "https://" + root_url

    root_domain = normalize_root(root_url)

    visited = set()
    queue = [root_url]
    found = defaultdict(set)

    headers = {"User-Agent": "KamuScope/0.1 (+accessibility-audit-bot)"}

    with httpx.Client(follow_redirects=True, timeout=timeout, headers=headers) as client:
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

            if not host.endswith(root_domain):
                continue

            path = parsed.path or "/"
            found[host].add(path)

            soup = BeautifulSoup(resp.text, "lxml")
            for a in soup.find_all("a", href=True):
                link = urljoin(str(resp.url), a["href"])
                link_host = urlparse(link).netloc.lower()
                if link_host.endswith(root_domain) and link not in visited:
                    if any(link.lower().endswith(ext) for ext in
                           (".pdf", ".jpg", ".png", ".zip", ".docx", ".xlsx")):
                        continue
                    queue.append(link.split("#")[0])

        # Birden fazla kaynaktan subdomain topla (biri çökse diğeri çalışır)
    extra_subs = set()
    extra_subs |= discover_from_crt(root_domain)
    extra_subs |= discover_from_hackertarget(root_domain)
    for sub in extra_subs:
        if sub not in found:
            found[sub] = set()

    return build_tree(root_domain, found)

def classify_host(host: str, root_domain: str) -> dict:
    """
    Bir host'u kategorisine ayırır:
    web sitesi mi, mail altyapısı mı, test ortamı mı, arka uç mu?
    """
    h = host.lower()

    if h.startswith(("mail", "smtp", "imap", "pop", "ns1", "ns2", "ns3",
                     "autodiscover", "mailgateway")):
        return {"category": "email_infra", "label": "E-posta/DNS Altyapısı",
                "is_web": False, "risk_note": None}

    if "test" in h or "staging" in h or "dev." in h:
        return {"category": "test_environment", "label": "Test Ortamı",
                "is_web": True,
                "risk_note": "Test ortamı internete açık olabilir — güvenlik riski."}

    if h.startswith(("api", "webapi", "cas", "pos", "gecis", "fc",
                     "hesapmerkezi", "portal")):
        return {"category": "backend_service", "label": "Arka Uç/Servis",
                "is_web": False, "risk_note": None}

    return {"category": "public_web", "label": "Vatandaş Web Hizmeti",
            "is_web": True, "risk_note": None}


def build_tree(root_domain: str, found: dict) -> dict:
    """Bulunan host/path verisini hiyerarşik ağaca ve özet sayımlara çevirir."""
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