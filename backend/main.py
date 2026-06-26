from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from crawler.domain_mapper import discover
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

@app.get("/")
def health_check():
    return {
        "status": "ok",
        "project": "KamuScope",
        "message": "KamuScope API çalışıyor."
    }

@app.post("/scan/discover")
def scan_discover(request: ScanRequest):
    tree = discover(request.root_url)
    return {
        "institution": request.institution_name,
        "root_url": request.root_url,
        "scan_type": "live_discovery",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "hierarchy": tree
    }

@app.post("/scan/demo")
def demo_scan(request: ScanRequest):
        return {
        "institution": request.institution_name,
        "root_url": request.root_url,
        "scan_type": "demo",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "hierarchy": {
            "name": "Büyükçekmece Belediyesi",
            "type": "institution",
            "children": [
                {
                    "name": "bcekmece.bel.tr",
                    "type": "root_domain",
                    "score": 68,
                    "risk": "medium",
                    "children": [
                        {
                            "name": "www.bcekmece.bel.tr",
                            "type": "subdomain",
                            "score": 72,
                            "risk": "medium",
                            "children": [
                                {
                                    "name": "/kurumsal",
                                    "type": "section",
                                    "score": 76,
                                    "risk": "medium"
                                },
                                {
                                    "name": "/hizmetler",
                                    "type": "section",
                                    "score": 69,
                                    "risk": "medium"
                                },
                                {
                                    "name": "/guncel",
                                    "type": "section",
                                    "score": 81,
                                    "risk": "low"
                                }
                            ]
                        },
                        {
                            "name": "ebelediye.bcekmece.bel.tr",
                            "type": "subdomain",
                            "score": 61,
                            "risk": "high",
                            "children": [
                                {
                                    "name": "/Borc/Index",
                                    "type": "service_page",
                                    "score": 58,
                                    "risk": "high"
                                },
                                {
                                    "name": "/Rayic/Index",
                                    "type": "service_page",
                                    "score": 64,
                                    "risk": "medium"
                                },
                                {
                                    "name": "/Sicil/Index",
                                    "type": "service_page",
                                    "score": 55,
                                    "risk": "high"
                                }
                            ]
                        },
                        {
                            "name": "kultursanat.bcekmece.bel.tr",
                            "type": "subdomain",
                            "score": 78,
                            "risk": "medium",
                            "children": [
                                {
                                    "name": "/etkinlikler",
                                    "type": "section",
                                    "score": 80,
                                    "risk": "low"
                                },
                                {
                                    "name": "/mekanlar",
                                    "type": "section",
                                    "score": 77,
                                    "risk": "medium"
                                },
                                {
                                    "name": "/bilet",
                                    "type": "service_page",
                                    "score": 70,
                                    "risk": "medium"
                                }
                            ]
                        }
                    ]
                }
            ]
        },
        "executive_summary": {
            "overall_score": 68,
            "critical_issues": 3,
            "high_issues": 8,
            "accessibility_logo_readiness": "Kısmen hazır"
        }
    }