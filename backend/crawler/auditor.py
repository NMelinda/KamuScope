import subprocess
import json
import ssl
import socket
from urllib.parse import urlparse
import httpx

# ---------- LIGHTHOUSE (Performans / Erişilebilirlik / SEO / Best Practices) ----------
def run_lighthouse(url: str) -> dict:
    """Lighthouse CLI'yi çağırır, 4 kategori skorunu 0-100 döner."""
    try:
        result = subprocess.run(
            [
                "lighthouse", url,
                "--quiet",
                "--chrome-flags=--headless --no-sandbox",
                "--output=json",
                "--output-path=stdout",
                "--only-categories=performance,accessibility,seo,best-practices",
            ],
            capture_output=True, text=True, timeout=120,
        )
        data = json.loads(result.stdout)
        cats = data.get("categories", {})
        def score(key):
            c = cats.get(key)
            return round(c["score"] * 100) if c and c.get("score") is not None else None
        return {
            "ok": True,
            "performance": score("performance"),
            "accessibility": score("accessibility"),
            "seo": score("seo"),
            "best_practices": score("best-practices"),
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "Lighthouse zaman aşımı (120s)"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ---------- GÜVENLİK & KVKK ----------
SECURITY_HEADERS = [
    "strict-transport-security",
    "content-security-policy",
    "x-frame-options",
    "x-content-type-options",
    "referrer-policy",
    "permissions-policy",
]

KVKK_KEYWORDS = ["kvkk", "gizlilik", "aydınlatma", "çerez", "cerez", "kişisel veri", "privacy"]


def audit_security(url: str) -> dict:
    if not url.startswith("http"):
        url = "https://" + url
    parsed = urlparse(url)
    host = parsed.hostname
    report = {"url": url, "https": url.startswith("https"), "checks": {}, "issues": []}

    try:
        with httpx.Client(follow_redirects=True, timeout=15, verify=False) as client:
            resp = client.get(url)
        headers = {k.lower(): v for k, v in resp.headers.items()}
        for h in SECURITY_HEADERS:
            present = h in headers
            report["checks"][h] = present
            if not present:
                report["issues"].append(f"Eksik güvenlik başlığı: {h}")

        set_cookie = headers.get("set-cookie", "").lower()
        if set_cookie:
            if "secure" not in set_cookie:
                report["issues"].append("Çerezde 'Secure' bayrağı eksik")
            if "httponly" not in set_cookie:
                report["issues"].append("Çerezde 'HttpOnly' bayrağı eksik")

        body = resp.text.lower()
        kvkk_found = any(k in body for k in KVKK_KEYWORDS)
        report["checks"]["kvkk_gizlilik_metni"] = kvkk_found
        if not kvkk_found:
            report["issues"].append("KVKK/gizlilik veya çerez politikası metni bulunamadı")
    except Exception as e:
        report["issues"].append(f"Bağlantı hatası: {e}")

    if report["https"] and host:
        try:
            ctx = ssl.create_default_context()
            with ctx.wrap_socket(socket.socket(), server_hostname=host) as s:
                s.settimeout(10)
                s.connect((host, 443))
                report["checks"]["tls_sertifika_gecerli"] = True
        except Exception:
            report["checks"]["tls_sertifika_gecerli"] = False
            report["issues"].append("TLS sertifikası doğrulanamadı")

    total = len(report["checks"]) or 1
    passed = sum(1 for v in report["checks"].values() if v)
    report["score"] = round(passed / total * 100)
    return report