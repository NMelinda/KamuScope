import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import "./index.css";

const SESSION_KEY = "kamuScope_lastReport";

const PRESET_INSTITUTIONS = [
  {
    name: "Büyükçekmece Belediyesi",
    url: "https://www.bcekmece.bel.tr",
  },
  {
    name: "Cumhurbaşkanlığı Dijital Dönüşüm Ofisi",
    url: "https://cbddo.gov.tr",
  },
  {
    name: "TÜBİTAK BİLGEM",
    url: "https://bilgem.tubitak.gov.tr",
  },
  {
    name: "Özel Kurum",
    url: "",
  },
];

function TreeNode({ node, level = 0, isLast = true }) {
  const navigate = useNavigate();

  const icon = {
    institution_root: "🏛️",
    public_web: "🌐",
    email_infra: "✉️",
    test_environment: "🧪",
    backend_service: "⚙️",
    page: "📄",
  };

  const typeColor = {
    institution_root: "border-violet-700/70 hover:border-violet-400",
    public_web: "border-cyan-700/70 hover:border-cyan-400",
    email_infra: "border-slate-600 hover:border-slate-400",
    test_environment: "border-red-700/70 hover:border-red-400",
    backend_service: "border-amber-700/70 hover:border-amber-400",
    page: "border-slate-700",
  };

  const clickable = node.type !== "page" && !node.name?.startsWith("/");

  return (
    <div className="relative">
      <div className="flex">
        <div
          className="relative flex justify-center"
          style={{ width: `${level * 28}px`, minWidth: `${level * 28}px` }}
        >
          {level > 0 && (
            <div className="absolute left-3 top-0 h-full border-l border-slate-700" />
          )}
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-start gap-2">
            {level > 0 && (
              <span className="text-slate-500 mt-4 text-xs shrink-0">
                {isLast ? "└─" : "├─"}
              </span>
            )}

            <div
              onClick={() => {
                if (!clickable) return;
                navigate("/report/" + node.name);
              }}
              className={`flex-1 min-w-0 rounded-xl border bg-slate-800/80 p-4 transition-all duration-200 ${
                typeColor[node.type] || "border-slate-700"
              } ${
                clickable
                  ? "cursor-pointer hover:bg-slate-700/80 hover:shadow-lg hover:shadow-cyan-950/40"
                  : "cursor-default"
              }`}
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="truncate font-semibold">
                    <span className="mr-2">{icon[node.type] || "•"}</span>
                    {node.name}
                  </p>

                  <p className="mt-1 text-xs text-slate-400">
                    {node.category_label || node.type}
                    {node.page_count > 0 && ` · ${node.page_count} sayfa`}
                  </p>

                  {node.risk_note && (
                    <p className="mt-2 text-xs text-red-400">
                      ⚠️ {node.risk_note}
                    </p>
                  )}
                </div>

                {clickable && (
                  <span className="mt-1 shrink-0 text-xs text-cyan-400">
                    Denetle →
                  </span>
                )}
              </div>
            </div>
          </div>

          {node.children?.length > 0 && (
            <div className="mt-2 space-y-2 pl-2">
              {node.children.map((child, index) => (
                <TreeNode
                  key={`${child.name}-${level}-${index}`}
                  node={child}
                  level={level + 1}
                  isLast={index === node.children.length - 1}
                />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function StatCard({ label, value, color = "text-white", className = "" }) {
  return (
    <div className={`rounded-xl bg-slate-800 p-4 ${className}`}>
      <p className="text-sm text-slate-400">{label}</p>
      <p className={`mt-1 text-2xl font-bold ${color}`}>{value}</p>
    </div>
  );
}

export default function App() {
  const [report, setReport] = useState(() => {
    try {
      const saved = sessionStorage.getItem(SESSION_KEY);
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });

  const [loading, setLoading] = useState(false);
  const [selectedPreset, setSelectedPreset] = useState(0);
  const [customName, setCustomName] = useState("");
  const [customUrl, setCustomUrl] = useState("");

  useEffect(() => {
    if (report) {
      sessionStorage.setItem(SESSION_KEY, JSON.stringify(report));
    }
  }, [report]);

  const selectedInstitution = PRESET_INSTITUTIONS[selectedPreset];

  const institutionName =
    selectedInstitution.name === "Özel Kurum"
      ? customName || "Özel Kurum"
      : selectedInstitution.name;

  const rootUrl =
    selectedInstitution.name === "Özel Kurum"
      ? customUrl
      : selectedInstitution.url;

  async function runScan() {
    if (!rootUrl) {
      alert("Lütfen taranacak kurum URL'sini girin.");
      return;
    }

    setLoading(true);
    setReport(null);
    sessionStorage.removeItem(SESSION_KEY);

    try {
      const response = await fetch("http://127.0.0.1:8000/scan/discover", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          institution_name: institutionName,
          root_url: rootUrl,
        }),
      });

      if (!response.ok) {
        throw new Error(`API hatası: ${response.status}`);
      }

      const data = await response.json();
      setReport(data);
    } catch (error) {
      alert("Tarama sırasında hata oluştu: " + error.message);
    } finally {
      setLoading(false);
    }
  }

  function clearReport() {
    sessionStorage.removeItem(SESSION_KEY);
    setReport(null);
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 p-6 text-white md:p-10">
      <section className="mx-auto max-w-6xl">
        <header className="mb-10">
          <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-cyan-800 bg-cyan-950/30 px-4 py-2 text-xs text-cyan-300">
            <span>2025/10 Genelge</span>
            <span className="text-slate-500">•</span>
            <span>WCAG 2.2</span>
            <span className="text-slate-500">•</span>
            <span>KAMİS</span>
            <span className="text-slate-500">•</span>
            <span>KVKK</span>
            <span className="text-slate-500">•</span>
            <span>OWASP</span>
          </div>

          <h1 className="text-5xl font-extrabold tracking-tight md:text-6xl">
            KamuScope
          </h1>

          <p className="mt-4 max-w-3xl text-sm leading-7 text-slate-300 md:text-base">
            Kamu kurumlarının web varlıklarını hiyerarşik olarak keşfeden;
            erişilebilirlik, güvenlik, KVKK, performans ve Türkiye kamu dijital
            standartlarına göre ön denetim yapan açık kaynaklı dijital uyum
            platformu.
          </p>
        </header>

        <section className="mb-8 rounded-2xl border border-slate-800 bg-slate-900/70 p-6 shadow-2xl shadow-slate-950/30">
          <div className="mb-5 flex flex-col justify-between gap-3 md:flex-row md:items-center">
            <div>
              <h2 className="text-xl font-bold">Kurum Seç ve Tara</h2>
              <p className="mt-1 text-sm text-slate-400">
                Ön tanımlı kurum seçebilir veya herhangi bir kamu kurumunun URL'sini girebilirsin.
              </p>
            </div>

            {report && (
              <button
                onClick={clearReport}
                className="rounded-xl border border-slate-700 px-4 py-2 text-sm text-slate-300 transition hover:bg-slate-800"
              >
                Raporu Temizle
              </button>
            )}
          </div>

          <div className="mb-4 flex flex-wrap gap-2">
            {PRESET_INSTITUTIONS.map((institution, index) => (
              <button
                key={institution.name}
                onClick={() => setSelectedPreset(index)}
                className={`rounded-xl border px-4 py-2 text-sm font-medium transition ${
                  selectedPreset === index
                    ? "border-cyan-400 bg-cyan-400 text-slate-950"
                    : "border-slate-700 bg-slate-800 text-slate-300 hover:border-cyan-600"
                }`}
              >
                {institution.name}
              </button>
            ))}
          </div>

          {selectedInstitution.name === "Özel Kurum" && (
            <div className="mb-4 grid gap-3 md:grid-cols-2">
              <input
                value={customName}
                onChange={(e) => setCustomName(e.target.value)}
                placeholder="Kurum adı"
                className="rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 text-sm outline-none transition placeholder:text-slate-500 focus:border-cyan-500"
              />
              <input
                value={customUrl}
                onChange={(e) => setCustomUrl(e.target.value)}
                placeholder="https://www.kurum.gov.tr"
                className="rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 text-sm outline-none transition placeholder:text-slate-500 focus:border-cyan-500"
              />
            </div>
          )}

          <button
            onClick={runScan}
            disabled={loading}
            className="rounded-xl bg-cyan-400 px-6 py-3 text-sm font-bold text-slate-950 transition hover:bg-cyan-300 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? "Taranıyor, lütfen bekleyin..." : "Taramayı Başlat"}
          </button>
        </section>

        {report && (
          <section className="grid gap-6">
            <div className="grid gap-4 md:grid-cols-4">
              <StatCard
                label="Toplam Host"
                value={report.hierarchy?.subdomain_count ?? 0}
              />
              <StatCard
                label="Vatandaş Web Hizmeti"
                value={report.hierarchy?.summary?.public_web ?? 0}
                color="text-emerald-300"
                className="border border-emerald-800 bg-emerald-950/30"
              />
              <StatCard
                label="E-posta / Altyapı"
                value={report.hierarchy?.summary?.email_infra ?? 0}
              />
              <StatCard
                label="Test Ortamı Riski"
                value={report.hierarchy?.summary?.test_environment ?? 0}
                color="text-red-300"
                className="border border-red-800 bg-red-950/30"
              />
            </div>

            {report.hierarchy?.summary?.risks?.length > 0 && (
              <div className="rounded-2xl border border-red-800 bg-red-950/30 p-5">
                <h3 className="font-bold text-red-300">Güvenlik Uyarıları</h3>
                <ul className="mt-3 space-y-2">
                  {report.hierarchy.summary.risks.map((risk, index) => (
                    <li key={index} className="text-sm text-red-200">
                      <span className="mr-2 rounded bg-red-950 px-2 py-1 font-mono text-xs">
                        {risk.host}
                      </span>
                      {risk.note}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
              <div className="mb-6 flex flex-col justify-between gap-3 md:flex-row md:items-center">
                <div>
                  <h2 className="text-2xl font-bold">Domain Hiyerarşisi</h2>
                  <p className="mt-1 text-sm text-slate-400">
                    {report.institution} için keşfedilen kurum web varlıkları
                  </p>
                </div>

                <span className="rounded-full border border-slate-700 bg-slate-800 px-3 py-1 text-xs text-slate-400">
                  {new Date(report.created_at).toLocaleString("tr-TR")}
                </span>
              </div>

              <TreeNode node={report.hierarchy} />
            </div>
          </section>
        )}
      </section>
    </main>
  );
}