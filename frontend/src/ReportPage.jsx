import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";

// ─── Yardımcı: Skor rengi ───────────────────────────────────────────
function scoreColor(val) {
  if (val === null || val === undefined) return "text-gray-400";
  if (val >= 90) return "text-emerald-400";
  if (val >= 50) return "text-amber-400";
  return "text-red-400";
}

function scoreBg(val) {
  if (val === null || val === undefined) return "bg-gray-700";
  if (val >= 90) return "bg-emerald-900/40 border-emerald-700";
  if (val >= 50) return "bg-amber-900/40 border-amber-700";
  return "bg-red-900/40 border-red-700";
}

function ScoreCircle({ value, label }) {
  const color = scoreColor(value);
  return (
    <div className="flex flex-col items-center gap-1">
      <div className={`text-4xl font-bold ${color}`}>
        {value !== null && value !== undefined ? value : "—"}
      </div>
      <div className="text-xs text-gray-400 text-center">{label}</div>
    </div>
  );
}

function ImpactBadge({ label }) {
  const map = {
    "Yüksek Etki": "bg-red-900/60 text-red-300 border border-red-700",
    "Orta Etki":   "bg-amber-900/60 text-amber-300 border border-amber-700",
    "Düşük Etki":  "bg-gray-700 text-gray-300 border border-gray-600",
  };
  return (
    <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${map[label] || map["Düşük Etki"]}`}>
      {label}
    </span>
  );
}

function FailedAuditCard({ audit }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="border border-gray-700 rounded-lg bg-gray-800/60 overflow-hidden">
      <button
        className="w-full flex items-start justify-between gap-3 px-4 py-3 text-left hover:bg-gray-700/40 transition-colors"
        onClick={() => setOpen((v) => !v)}
      >
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <ImpactBadge label={audit.impact_label} />
            <span className="text-sm font-medium text-gray-100 truncate">{audit.title}</span>
          </div>
          {audit.displayValue && (
            <p className="text-xs text-amber-300 mt-1">{audit.displayValue}</p>
          )}
        </div>
        <span className="text-gray-500 text-xs mt-0.5 shrink-0">{open ? "▲" : "▼"}</span>
      </button>
      {open && (
        <div className="px-4 pb-3 pt-1 border-t border-gray-700 space-y-1">
          {audit.description ? (
            <p className="text-xs text-gray-400 leading-relaxed">
              {audit.description.replace(/\[.*?\]\(.*?\)/g, (m) => m.match(/\[(.*?)\]/)?.[1] || m)}
            </p>
          ) : (
            <p className="text-xs text-gray-500 italic">Açıklama mevcut değil.</p>
          )}
          {audit.score !== null && (
            <p className="text-xs text-gray-500">Mevcut skor: %{audit.score}</p>
          )}
        </div>
      )}
    </div>
  );
}

// ─── Lighthouse Sekmesi ─────────────────────────────────────────────
function LighthouseTab({ lh }) {
  const [activeCategory, setActiveCategory] = useState("performance");
  const [showWeightInfo, setShowWeightInfo] = useState(false);

  if (!lh) return <p className="text-gray-400 text-sm">Lighthouse verisi yükleniyor...</p>;

  if (!lh.ok) {
    return (
      <div className="rounded-xl border border-red-800 bg-red-950/30 p-5 space-y-2">
        <div className="flex items-center gap-2 text-red-400 font-semibold text-sm">
          <span>⚠</span><span>Lighthouse Raporu Üretilemedi</span>
        </div>
        <p className="text-gray-300 text-sm">{lh.error}</p>
        {lh.detail && (
          <details className="mt-2">
            <summary className="text-xs text-gray-500 cursor-pointer hover:text-gray-300">Teknik detay</summary>
            <pre className="text-xs text-gray-500 mt-2 whitespace-pre-wrap break-all bg-gray-900 rounded p-3">{lh.detail}</pre>
          </details>
        )}
      </div>
    );
  }

  const categoryKeys = [
    { key: "performance",    label: lh.category_names?.performance    || "Performans",        score: lh.performance    },
    { key: "accessibility",  label: lh.category_names?.accessibility  || "Erişilebilirlik",    score: lh.accessibility  },
    { key: "seo",            label: lh.category_names?.seo            || "SEO",                score: lh.seo            },
    { key: "best_practices", label: lh.category_names?.best_practices || "En İyi Uygulamalar", score: lh.best_practices },
  ];

  const failedList = lh.failed_audits?.[activeCategory] || [];
  const currentCat = categoryKeys.find((c) => c.key === activeCategory);
  const weightExplanation = lh.weight_explanations?.[activeCategory];

  return (
    <div className="space-y-6">
      <div className={`rounded-xl border p-5 ${scoreBg(Math.min(...categoryKeys.map(c => c.score ?? 100)))}`}>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {categoryKeys.map((c) => <ScoreCircle key={c.key} value={c.score} label={c.label} />)}
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {categoryKeys.map((c) => (
          <button
            key={c.key}
            onClick={() => { setActiveCategory(c.key); setShowWeightInfo(false); }}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all border ${
              activeCategory === c.key
                ? "bg-indigo-600 border-indigo-500 text-white"
                : "bg-gray-800 border-gray-700 text-gray-400 hover:text-gray-200 hover:border-gray-500"
            }`}
          >
            {c.label}
            <span className={`ml-1.5 ${scoreColor(c.score)}`}>{c.score ?? "—"}</span>
          </button>
        ))}
      </div>

      {weightExplanation && (
        <div className="rounded-lg bg-gray-800/50 border border-gray-700">
          <button
            className="w-full flex items-center justify-between px-4 py-2.5 text-left text-xs text-indigo-300 hover:text-indigo-200 transition-colors"
            onClick={() => setShowWeightInfo((v) => !v)}
          >
            <span>📊 Bu skor nasıl hesaplanıyor?</span>
            <span>{showWeightInfo ? "▲" : "▼"}</span>
          </button>
          {showWeightInfo && (
            <div className="px-4 pb-3 text-xs text-gray-400 leading-relaxed border-t border-gray-700">
              {weightExplanation}
            </div>
          )}
        </div>
      )}

      <div>
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-gray-200">{currentCat?.label} — Başarısız Denetimler</h3>
          <span className="text-xs text-gray-500">{failedList.length} madde</span>
        </div>
        {failedList.length === 0 ? (
          <div className="rounded-lg bg-emerald-900/20 border border-emerald-800 px-4 py-3 text-sm text-emerald-400">
            ✓ Bu kategoride başarısız denetim bulunamadı.
          </div>
        ) : (
          <div className="space-y-2">
            {failedList.map((audit) => <FailedAuditCard key={audit.id} audit={audit} />)}
          </div>
        )}
      </div>
    </div>
  );
}

// ─── Güvenlik & KVKK Sekmesi ────────────────────────────────────────
function HeaderRow({ h, present, detail }) {
  const [open, setOpen] = useState(false);
  return (
    <div className={`border rounded-lg overflow-hidden ${present ? "border-emerald-800 bg-emerald-900/10" : "border-red-800 bg-red-900/10"}`}>
      <button
        className="w-full flex items-center justify-between gap-3 px-4 py-2.5 text-left hover:bg-gray-700/20 transition-colors"
        onClick={() => setOpen((v) => !v)}
      >
        <div className="flex items-center gap-2 flex-1 min-w-0">
          <span className={present ? "text-emerald-400" : "text-red-400"}>{present ? "✓" : "✗"}</span>
          <span className="text-xs font-mono text-gray-200 truncate">{h}</span>
          {present && detail?.value && (
            <span className="text-xs text-gray-500 truncate hidden sm:block">
              {detail.value.length > 60 ? detail.value.slice(0, 60) + "…" : detail.value}
            </span>
          )}
        </div>
        {!present && <span className="text-xs text-gray-500 shrink-0">{open ? "▲" : "▼ detay"}</span>}
      </button>
      {!present && open && detail && (
        <div className="px-4 pb-3 pt-1 border-t border-red-800/40 space-y-2">
          <p className="text-xs text-gray-400">{detail.aciklama}</p>
          <div className="rounded bg-gray-900 px-3 py-2">
            <p className="text-xs text-amber-300 font-medium mb-1">Çözüm Önerisi</p>
            <p className="text-xs text-gray-300">{detail.cozum}</p>
          </div>
          {detail.owasp && <p className="text-xs text-gray-500">{detail.owasp}</p>}
        </div>
      )}
    </div>
  );
}

function SecurityTab({ sec }) {
  if (!sec) return <p className="text-gray-400 text-sm">Güvenlik verisi yükleniyor...</p>;

  if (!sec.reachable && sec.issues?.length > 0) {
    return (
      <div className="rounded-xl border border-red-800 bg-red-950/30 p-5 text-sm text-red-300">
        {sec.issues[0]}
      </div>
    );
  }

  const headerKeys = [
    "strict-transport-security","content-security-policy","x-frame-options",
    "x-content-type-options","referrer-policy","permissions-policy",
  ];

  return (
    <div className="space-y-6">
      <div className={`rounded-xl border p-5 ${scoreBg(sec.score)}`}>
        <div className="flex items-center gap-4">
          <div className={`text-5xl font-bold ${scoreColor(sec.score)}`}>{sec.score ?? "—"}</div>
          <div>
            <p className="text-sm font-medium text-gray-200">Güvenlik & KVKK Skoru</p>
            <p className="text-xs text-gray-400 mt-0.5">
              HTTPS: {sec.https ? "✓ Aktif" : "✗ Pasif"} ·{" "}
              TLS: {sec.checks?.tls_sertifika_gecerli === true ? "✓ Geçerli" : sec.checks?.tls_sertifika_gecerli === false ? "✗ Geçersiz" : "—"} ·{" "}
              KVKK Metni: {sec.checks?.kvkk_gizlilik_metni ? "✓ Bulundu" : "✗ Eksik"}
            </p>
          </div>
        </div>
      </div>

      <div>
        <h3 className="text-sm font-semibold text-gray-200 mb-3">HTTP Güvenlik Başlıkları</h3>
        <div className="space-y-2">
          {headerKeys.map((h) => (
            <HeaderRow
              key={h}
              h={h}
              present={sec.checks?.[h]}
              detail={sec.header_details?.[h]}
            />
          ))}
        </div>
      </div>

      <div>
        <h3 className="text-sm font-semibold text-gray-200 mb-3">Çerez & KVKK Kontrolleri</h3>
        <div className="space-y-2">
          {[
            { key: "cookie_secure",        label: "Çerez Secure bayrağı",  aciklama: "Çerezlerin yalnızca HTTPS üzerinden iletilmesini sağlar." },
            { key: "cookie_httponly",       label: "Çerez HttpOnly bayrağı", aciklama: "JavaScript'in çereze erişmesini engeller." },
            { key: "kvkk_gizlilik_metni",   label: "KVKK/Gizlilik metni",   aciklama: "6698 sayılı KVKK kapsamında aydınlatma metni sayfada yer almalıdır." },
          ].map(({ key, label, aciklama }) => {
            const val = sec.checks?.[key];
            if (val === undefined) return null;
            return (
              <div key={key} className={`flex items-start gap-3 px-4 py-3 rounded-lg border ${val ? "border-emerald-800 bg-emerald-900/10" : "border-red-800 bg-red-900/10"}`}>
                <span className={`mt-0.5 font-bold ${val ? "text-emerald-400" : "text-red-400"}`}>{val ? "✓" : "✗"}</span>
                <div>
                  <p className="text-xs font-medium text-gray-200">{label}</p>
                  {!val && <p className="text-xs text-gray-400 mt-0.5">{aciklama}</p>}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

// ─── TR Standartları Sekmesi ────────────────────────────────────────
function TRStandardsTab({ trA }) {
  if (!trA) return <p className="text-gray-400 text-sm">TR Standartları verisi yükleniyor...</p>;

  const checks = trA.checks || {};
  const passed = Object.values(checks).filter((c) => c.passed).length;
  const total  = Object.values(checks).length;

  return (
    <div className="space-y-5">
      <div className={`rounded-xl border p-5 ${scoreBg(trA.score)}`}>
        <div className="flex items-center gap-4">
          <div className={`text-5xl font-bold ${scoreColor(trA.score)}`}>{trA.score ?? "—"}</div>
          <div>
            <p className="text-sm font-medium text-gray-200">TR Standartları Skoru</p>
            <p className="text-xs text-gray-400 mt-0.5">{passed}/{total} kriter geçti</p>
            <p className="text-xs text-gray-500 mt-0.5">2025/10 Genelge · WCAG 2.2 A · KAMİS · EN 301 549</p>
          </div>
        </div>
      </div>
      <p className="text-xs text-gray-500 leading-relaxed">
        Bu bölüm, kamu kurumlarının 2025/10 Genelge sonrası erişilebilirlik uyum sürecini hızlı ön değerlendirmeye almak için tasarlanmıştır. Sonuçlar hukuki kesinlik değil, teknik ön denetim göstergesidir.
      </p>
      <div className="space-y-2">
        {Object.entries(checks).map(([key, check]) => (
          <div key={key} className={`flex items-start gap-3 px-4 py-3 rounded-lg border ${check.passed ? "border-emerald-800 bg-emerald-900/10" : "border-red-800 bg-red-900/10"}`}>
            <span className={`mt-0.5 font-bold shrink-0 ${check.passed ? "text-emerald-400" : "text-red-400"}`}>{check.passed ? "✓" : "✗"}</span>
            <div className="min-w-0">
              <p className="text-xs font-medium text-gray-200">{check.label}</p>
              <p className="text-xs text-gray-500">{check.standard}</p>
              {check.detail && <p className="text-xs text-amber-400 mt-0.5">{check.detail}</p>}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── "Ne Yapılmalı?" Sekmesi ────────────────────────────────────────
function ActionTab({ lh, sec, trA }) {
  const actions = [];

  if (lh?.ok && lh.failed_audits) {
    const allFailed = [
      ...(lh.failed_audits.performance || []),
      ...(lh.failed_audits.accessibility || []),
      ...(lh.failed_audits.seo || []),
      ...(lh.failed_audits.best_practices || []),
    ].filter((a) => a.impact_label === "Yüksek Etki");
    allFailed.slice(0, 5).forEach((a) => {
      actions.push({ priority: "Kritik", text: a.title, detail: a.displayValue || "" });
    });
  }

  if (sec?.issues) {
    sec.issues.slice(0, 4).forEach((issue) => {
      actions.push({ priority: "Yüksek", text: issue, detail: "" });
    });
  }

  if (trA?.checks) {
    Object.values(trA.checks).filter((c) => !c.passed).slice(0, 4).forEach((c) => {
      actions.push({ priority: "Orta", text: c.label, detail: c.detail || "" });
    });
  }

  const priorityStyle = {
    Kritik: "bg-red-900/40 text-red-300 border-red-700",
    Yüksek: "bg-amber-900/40 text-amber-300 border-amber-700",
    Orta:   "bg-blue-900/40 text-blue-300 border-blue-700",
  };

  const roadmap = [
    { zaman: "0–24 Saat", adimlar: ["Eksik HTTP güvenlik başlıklarını sunucu/CDN konfigürasyonuna ekleyin.", "KVKK/Gizlilik aydınlatma metnini ana sayfada erişilebilir hale getirin.", "TLS sertifikası sorunlarını giderin."] },
    { zaman: "24–48 Saat", adimlar: ["Alt metni eksik görselleri içerik yönetim sisteminde güncelleyin.", "Form alanlarına etiket tanımlayın.", "İçeriğe atla (skip navigation) bağlantısı ekleyin."] },
    { zaman: "48–72 Saat", adimlar: ["Lighthouse performans maddelerini (LCP, TBT) sunucu tarafında optimize edin.", "Gereksiz JavaScript/CSS bloklarını geciktirin veya kaldırın.", "Erişilebilirlik beyanı sayfası yayınlayın."] },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h3 className="text-sm font-semibold text-gray-200 mb-3">Öncelikli İyileştirme Önerileri</h3>
        {actions.length === 0 ? (
          <p className="text-sm text-emerald-400">Tüm denetimler başarılı.</p>
        ) : (
          <div className="space-y-2">
            {actions.map((a, i) => (
              <div key={i} className={`flex items-start gap-3 px-4 py-3 rounded-lg border ${priorityStyle[a.priority] || priorityStyle["Orta"]}`}>
                <span className="text-xs font-bold mt-0.5 shrink-0">[{a.priority}]</span>
                <div>
                  <p className="text-xs font-medium">{a.text}</p>
                  {a.detail && <p className="text-xs opacity-75 mt-0.5">{a.detail}</p>}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
      <div>
        <h3 className="text-sm font-semibold text-gray-200 mb-3">İlk 72 Saatlik Yol Haritası</h3>
        <div className="space-y-3">
          {roadmap.map((r) => (
            <div key={r.zaman} className="border border-gray-700 rounded-lg bg-gray-800/50 p-4">
              <p className="text-xs font-semibold text-indigo-300 mb-2">{r.zaman}</p>
              <ul className="space-y-1">
                {r.adimlar.map((adim, i) => (
                  <li key={i} className="text-xs text-gray-300 flex items-start gap-2">
                    <span className="text-gray-500 shrink-0">→</span>{adim}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// ─── API isteği ─────────────────────────────────────────────────────
async function postAudit(path, url, signal) {
  let response;
  try {
    response = await fetch(`http://localhost:8000${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
      signal,
    });
  } catch (err) {
    if (err.name === "AbortError") throw err;
    throw new Error("Denetim sunucusundan yanıt alınamadı. Backend'in çalıştığından emin olup tekrar deneyin.", { cause: err });
  }

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(
      typeof body?.detail === "string"
        ? body.detail
        : `Denetim tamamlanamadı (hata kodu: ${response.status}).`
    );
  }
  return response.json();
}

// ─── ANA BİLEŞEN ────────────────────────────────────────────────────
export default function ReportPage() {
  const { host } = useParams();
  const navigate = useNavigate();

  const [activeTab, setActiveTab]     = useState("lighthouse");
  const [lh, setLh]                   = useState(null);
  const [sec, setSec]                 = useState(null);
  const [trA, setTrA]                 = useState(null);
  const [loading, setLoading]         = useState(true);
  const [overallScore, setOverallScore] = useState(null);
  const [error, setError]             = useState(null);
  const [attempt, setAttempt]         = useState(0);   // "Tekrar dene" ile artar

  useEffect(() => {
    if (!host) return;
    setLoading(true);
    setError(null);
    setLh(null); setSec(null); setTrA(null); setOverallScore(null);

    const cacheKey = `audit_v2_${host}`;   // ← v2 prefix: eski cache'i otomatik atlar
    const cached = sessionStorage.getItem(cacheKey);

    if (cached) {
      try {
        const parsed = JSON.parse(cached);
        if (!parsed.lh || !parsed.sec || !parsed.trA) throw new Error("Eksik önbellek");
        setLh(parsed.lh); setSec(parsed.sec); setTrA(parsed.trA);
        computeOverall(parsed.lh, parsed.sec, parsed.trA);
        setLoading(false);
        return;
      } catch { /* bozuk cache → sil */ sessionStorage.removeItem(cacheKey); }
    }

    // ─── DÜZELTİLDİ: POST + body { url } ────────────────────────────
    const url = host.startsWith("http") ? host : `https://${host}`;

    const controller = new AbortController();

    Promise.all([
      postAudit("/audit", url, controller.signal),
      postAudit("/audit/security", url, controller.signal),
    ])
      .then(([auditData, secData]) => {
        if (controller.signal.aborted) return;
        const lighthouseData = auditData.lighthouse;
        const trData         = auditData.accessibility_tr;
        setLh(lighthouseData);
        setSec(secData);
        setTrA(trData);
        computeOverall(lighthouseData, secData, trData);
        sessionStorage.setItem(cacheKey, JSON.stringify({ lh: lighthouseData, sec: secData, trA: trData }));
      })
      .catch((err) => {
        if (controller.signal.aborted) return;
        console.error("Denetim hatası:", err);
        setError(err.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    // Sayfadan çıkılırsa veya yeniden denenirse eski isteğin sonucu yok sayılır
    return () => controller.abort();
  }, [host, attempt]);

  function computeOverall(lhData, secData, trData) {
    const scores = [];
    if (lhData?.ok) {
      ["performance","accessibility","seo","best_practices"].forEach((k) => {
        if (lhData[k] !== null && lhData[k] !== undefined) scores.push(lhData[k]);
      });
    }
    if (secData?.score !== null && secData?.score !== undefined) scores.push(secData.score);
    if (trData?.score  !== null && trData?.score  !== undefined) scores.push(trData.score);
    if (scores.length > 0) setOverallScore(Math.round(scores.reduce((a, b) => a + b, 0) / scores.length));
  }

  const tabs = [
    { id: "lighthouse", label: "Lighthouse"      },
    { id: "security",   label: "Güvenlik & KVKK" },
    { id: "tr",         label: "TR Standartları" },
    { id: "actions",    label: "Ne Yapılmalı?"   },
  ];

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-950 text-gray-100 flex items-center justify-center">
        <div className="text-center space-y-4 max-w-md px-4">
          <div className="animate-spin w-10 h-10 border-4 border-indigo-500 border-t-transparent rounded-full mx-auto" />
          <p className="text-gray-300 font-medium">Denetim çalışıyor</p>
          <p className="text-sm text-gray-500">
            Lighthouse performans, erişilebilirlik, SEO ve güvenlik analizleri bu host için gerçek zamanlı çalışıyor.
            Bu işlem web sitesinin boyutuna göre 1–2 dakika sürebilir. Lütfen sayfada kalın.
          </p>
          <div className="space-y-2 mt-4">
            {["Lighthouse analizi", "Güvenlik başlıkları", "TR Standartları"].map((s) => (
              <div key={s} className="h-8 bg-gray-800 rounded-lg animate-pulse" />
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gray-950 text-gray-100 flex items-center justify-center px-4">
        <div role="alert" className="w-full max-w-md rounded-xl border border-red-800 bg-red-950/30 p-6 space-y-4">
          <div>
            <h1 className="text-lg font-semibold text-white">Denetim tamamlanamadı</h1>
            <p className="text-sm text-gray-400 break-all">{host}</p>
          </div>
          <p className="text-sm text-gray-200 break-words">{error}</p>
          <div className="flex flex-wrap gap-3">
            <button
              onClick={() => setAttempt((n) => n + 1)}
              className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium transition-colors"
            >
              Tekrar dene
            </button>
            <button
              onClick={() => navigate(-1)}
              className="px-4 py-2 rounded-lg border border-gray-700 hover:border-gray-500 text-gray-200 text-sm font-medium transition-colors"
            >
              Geri dön
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100">
      <div className="border-b border-gray-800 bg-gray-900/80 backdrop-blur sticky top-0 z-10">
        <div className="max-w-5xl mx-auto px-4 py-3 flex items-center gap-3">
          <button onClick={() => navigate(-1)} className="text-gray-400 hover:text-white transition-colors text-sm">
            ← Geri
          </button>
          <div className="flex-1 min-w-0">
            <h1 className="text-sm font-semibold text-white truncate">{host}</h1>
            <p className="text-xs text-gray-500">KamuScope Denetim Raporu</p>
          </div>
          {overallScore !== null && (
            <div className="text-right shrink-0">
              <div className={`text-2xl font-bold ${scoreColor(overallScore)}`}>{overallScore}</div>
              <div className="text-xs text-gray-500">Genel Uyum</div>
            </div>
          )}
        </div>
        <div className="max-w-5xl mx-auto px-4">
          <div className="flex gap-0 border-b border-gray-800 -mb-px">
            {tabs.map((t) => (
              <button
                key={t.id}
                onClick={() => setActiveTab(t.id)}
                className={`px-4 py-2.5 text-xs font-medium transition-colors border-b-2 ${
                  activeTab === t.id
                    ? "border-indigo-500 text-indigo-400"
                    : "border-transparent text-gray-400 hover:text-gray-200"
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="max-w-5xl mx-auto px-4 py-6">
        {activeTab === "lighthouse" && <LighthouseTab lh={lh} />}
        {activeTab === "security"   && <SecurityTab  sec={sec} />}
        {activeTab === "tr"         && <TRStandardsTab trA={trA} />}
        {activeTab === "actions"    && <ActionTab lh={lh} sec={sec} trA={trA} />}
      </div>

      <div className="border-t border-gray-800 mt-8 py-4">
        <p className="text-center text-xs text-gray-600">
          KamuScope · Dijital Uyum Denetim Platformu · Veriler teknik ön değerlendirme niteliğindedir.
        </p>
      </div>
    </div>
  );
}