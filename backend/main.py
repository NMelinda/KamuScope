from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from crawler.domain_mapper import discover
from crawler.auditor import run_lighthouse, audit_security, audit_accessibility_tr
from crawler.url_guard import UnsafeURLError, validate_public_url
from pydantic import BaseModel
from datetime import datetime, timezone

app = FastAPI(
    title="KamuScope API",
    description="Kamu kurumları için hiyerarşik dijital uyum denetim platformu",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ScanRequest(BaseModel):
    institution_name: str
    root_url: str

class AuditRequest(BaseModel):
    url: str


def _checked_url(url: str) -> str:
    """İç ağ / ayrılmış adresleri reddeder (SSRF koruması)."""
    try:
        return validate_public_url(url)
    except UnsafeURLError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/")
def health_check():
    return {"status": "ok", "project": "KamuScope", "message": "KamuScope API çalışıyor."}

@app.post("/scan/discover")
def scan_discover(request: ScanRequest):
    tree = discover(_checked_url(request.root_url))
    return {
        "institution": request.institution_name,
        "root_url": request.root_url,
        "scan_type": "live_discovery",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "hierarchy": tree
    }

@app.post("/audit")
def audit_full(request: AuditRequest):
    url = _checked_url(request.url)
    lighthouse = run_lighthouse(url)
    security = audit_security(url)
    accessibility_tr = audit_accessibility_tr(url)

    scores = []

    if lighthouse.get("ok") is True:
        for key in ("performance", "accessibility", "seo", "best_practices"):
            val = lighthouse.get(key)
            if isinstance(val, (int, float)):
                scores.append(val)

    if security.get("reachable") is True and isinstance(security.get("score"), (int, float)):
        scores.append(security["score"])

    if accessibility_tr.get("score") is not None and isinstance(accessibility_tr.get("score"), (int, float)):
        scores.append(accessibility_tr["score"])

    overall = round(sum(scores) / len(scores)) if scores else None

    return {
        "url": url,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "overall_score": overall,
        "lighthouse": lighthouse,
        "security": security,
        "accessibility_tr": accessibility_tr,
    }

@app.post("/audit/security")
def audit_security_only(request: AuditRequest):
    return audit_security(_checked_url(request.url))