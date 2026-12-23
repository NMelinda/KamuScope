# KamuScope

Kamu kurumlarının dijital varlıklarını tek bir kök alan adından yola çıkarak keşfeden ve her siteyi **performans, erişilebilirlik, güvenlik ve KVKK uyumu** açısından denetleyen web platformu.

KamuScope, herhangi bir kamu kurumunda kullanılabilecek bağımsız bir denetim platformu olarak tasarlandı. İlk sürümü Büyükçekmece Belediyesi stajım sırasında geliştirildi (Haziran–Temmuz 2026). Belediyenin resmî ürünü değildir.

## Ne yapar?

1. **Alan adı keşfi:** Kök alan adını (ör. `bbmb.gov.tr`) alır, sitedeki bağlantıları takip eder ve 5 pasif kaynaktan (crt.sh sertifika logları, HackerTarget, AlienVault OTX, Wayback Machine, RapidDNS) alt alan adlarını paralel olarak toplar.
2. **Sınıflandırma:** Bulunan her host'u kategoriye ayırır: Vatandaş Web Hizmeti, Arka Uç/Servis, E-posta/DNS Altyapısı, Test Ortamı. İnternete açık test ortamlarını risk olarak işaretler.
3. **Denetim:** Seçilen her site için üç denetim çalışır ve genel bir uyum skoru hesaplanır:
   - **Lighthouse:** Performans, erişilebilirlik, SEO ve en iyi uygulamalar skorları. Başarısız maddeler Türkçeleştirilir.
   - **Güvenlik:** HTTPS ile HSTS, CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, Permissions-Policy başlıkları ve KVKK/gizlilik metni kontrolü. Her eksik için açıklama ve çözüm önerisi verilir.
   - **Erişilebilirlik (TR):** WCAG 2.2 ve kamu erişilebilirlik kontrol listesine göre görsel alt metni, sayfa dili, form etiketleri gibi maddeler.
4. **Raporlama:** Tıklanabilir hiyerarşik ağaç ve her host için ayrı bir rapor sayfası (`/report/:host`).

## Mimari

```
frontend (React 19 + Vite + Tailwind)  ──HTTP──>  backend (FastAPI)
  ├─ /              keşif ve ağaç                ├─ crawler/domain_mapper.py  keşif + sınıflandırma
  └─ /report/:host  host raporu                  └─ crawler/auditor.py        Lighthouse, güvenlik, erişilebilirlik
```

| Endpoint | Açıklama |
|---|---|
| `GET /` | Sağlık kontrolü |
| `POST /scan/discover` | `{institution_name, root_url}` ile alan adı keşfi, hiyerarşik ağaç döner |
| `POST /audit` | `{url}` için tam denetim ve genel skor |
| `POST /audit/security` | Yalnızca güvenlik denetimi |

## Kurulum

Gereksinimler: Python 3.11.5+, Node.js 20.19+ (veya 22.12+), Google Chrome ve Lighthouse CLI (`npm install -g lighthouse`).

```bash
# Backend
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Frontend (ayrı terminal)
cd frontend
npm install
npm run dev                      # http://localhost:5173
```

API dokümantasyonu: `http://localhost:8000/docs`

Testler:

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest -q
```

## Güvenlik

- **SSRF koruması** (`crawler/url_guard.py`): Tüm endpoint'ler gelen URL'yi doğrular. Yalnızca http/https kabul edilir; localhost, özel ağlar (10.x, 172.16–31.x, 192.168.x), bulut metadata adresi (169.254.169.254) ve diğer ayrılmış adresler `400` hatasıyla reddedilir. Tarama sırasındaki her yönlendirme de aynı kontrolden geçer.
- **Doğru alan adı eşleştirme:** Bir host'un kuruma ait sayılması için kök alan adının kendisi ya da gerçek bir alt alan adı olması gerekir (`ornekbbmb.gov.tr`, `bbmb.gov.tr` kapsamına girmez).

## Teknolojiler

Python · FastAPI · httpx · BeautifulSoup · ThreadPoolExecutor · React 19 · React Router · Vite · Tailwind CSS · Lighthouse

## Bilinen sınırlamalar ve yol haritası

- Denetimler eşzamanlı (senkron) çalışır; büyük kurumlarda tarama süresi uzar. Arka plan iş kuyruğu (ör. Celery/RQ) eklenebilir.
- SSRF koruması alan adını istekten önce çözümler; DNS rebinding gibi ileri saldırılara karşı tam koruma için ağ düzeyinde çıkış (egress) kuralları da eklenmeli. Lighthouse'un kendi tarayıcısı yönlendirmeleri ayrıca denetlemez.
- API adresi frontend'de sabit (`localhost:8000`); ortam değişkenine (`VITE_API_URL`) taşınmalı.
- Sonuçlar veritabanında saklanmıyor; tarama geçmişi ve kurum karşılaştırması için kalıcı depolama eklenebilir.

> **Etik not:** KamuScope yalnızca herkese açık bilgileri pasif olarak toplar ve sadece yetkili olunan kurum alan adlarında kullanılmalıdır.
