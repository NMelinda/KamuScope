import { useState } from "react";
import { useNavigate } from "react-router-dom";
import "./index.css";

function TreeNode({ node, level = 0, isLast = true }) {
  const navigate = useNavigate();
  const riskColor = {
    low: "text-emerald-300 bg-emerald-950/40 border-emerald-800",
    medium: "text-amber-300 bg-amber-950/40 border-amber-800",
    high: "text-red-300 bg-red-950/40 border-red-800",
    critical: "text-red-500 bg-red-950/60 border-red-700"
  };

  const typeLabel = {
    institution: "Kurum",
    root_domain: "Kök Domain",
    subdomain: "Alt Domain",
    section: "Bölüm",
    service_page: "Hizmet Sayfası"
  };

    const icon = {
    institution_root: "🏛️",
    public_web: "🌐",
    email_infra: "✉️",
    test_environment: "🧪",
    backend_service: "⚙️",
    page: "📄"
  };

  return (
    <div className="relative">
      <div className="flex">
        <div
          className="relative flex justify-center"
          style={{ width: `${level * 32}px` }}
        >
          {level > 0 && (
            <div className="absolute left-4 top-0 h-full border-l border-slate-700"></div>
          )}
        </div>

        <div className="flex-1">
          <div className="flex items-center gap-3">
            {level > 0 && (
              <span className="text-slate-600">
                {isLast ? "└──" : "├──"}
              </span>
            )}

            <div
              onClick={() => {
                if (node.type === "page" || node.name?.startsWith("/")) return;
                navigate("/report/" + node.name);
              }}
              className="flex-1 bg-slate-800 rounded-xl p-4 border border-slate-700 hover:border-cyan-500 transition cursor-pointer"
            >
              <div className="flex items-center justify-between gap-4">
                <div>
                  <p className="font-semibold">
                    <span className="mr-2">{icon[node.type] || "•"}</span>
                    {node.name}
                  </p>
                                    <p className="text-xs text-slate-400 mt-1">
                    {node.category_label || node.type}
                    {node.page_count > 0 && ` · ${node.page_count} sayfa`}
                  </p>
                  {node.risk_note && (
                    <p className="text-xs text-red-400 mt-2">
                      ⚠️ {node.risk_note}
                    </p>
                  )}
                </div>

                {node.score && (
                  <span
                    className={`text-sm border px-3 py-1 rounded-full ${
                      riskColor[node.risk] || "text-cyan-300 border-cyan-800"
                    }`}
                  >
                    {node.score}/100 · {node.risk}
                  </span>
                )}
              </div>
            </div>
          </div>

          {node.children?.length > 0 && (
            <div className="mt-3 space-y-3">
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

function App() {
  const [report, setReport] = useState(null);

  const [loading, setLoading] = useState(false);

  async function runDemoScan() {
    setLoading(true);
    setReport(null);
    try {
      const response = await fetch("http://127.0.0.1:8000/scan/discover", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          institution_name: "Büyükçekmece Belediyesi",
          root_url: "https://www.bcekmece.bel.tr"
        })
      });
      const data = await response.json();
      setReport(data);
    } catch (e) {
      alert("Tarama sırasında hata: " + e.message);
    } finally {
      setLoading(false);
    }
  }

    return (
    <main className="min-h-screen bg-slate-950 text-white p-8">
      <section className="max-w-6xl mx-auto">
        <div className="mb-10">
          <p className="text-cyan-400 text-sm tracking-widest uppercase">
            Kamu dijital uyum platformu
          </p>
          <h1 className="text-5xl font-bold mt-3">KamuScope</h1>
          <p className="text-slate-300 mt-4 max-w-2xl">
            Kamu kurumlarının web sitelerini hiyerarşik olarak analiz eden,
            erişilebilirlik, KVKK, güvenlik, performans ve SEO raporları üreten
            açık kaynaklı denetim platformu.
          </p>
        </div>

        <button
          onClick={runDemoScan}
          disabled={loading}
          className="bg-cyan-400 text-slate-950 px-6 py-3 rounded-xl font-semibold hover:bg-cyan-300 transition disabled:opacity-50"
        >
          {loading ? "Taranıyor, lütfen bekleyin..." : "Taramayı başlat"}
        </button>

        {report && (
          <section className="mt-10 grid gap-6">
            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
              <h2 className="text-2xl font-bold">Genel Bakış</h2>
                            <div className="grid md:grid-cols-4 gap-4 mt-6">
                <div className="bg-slate-800 rounded-xl p-4">
                  <p className="text-slate-400">Toplam Host</p>
                  <p className="font-semibold text-2xl">
                    {report.hierarchy?.subdomain_count ?? 0}
                  </p>
                </div>
                <div className="bg-emerald-950/40 border border-emerald-800 rounded-xl p-4">
                  <p className="text-slate-400">Vatandaş Web Hizmeti</p>
                  <p className="font-semibold text-2xl text-emerald-300">
                    {report.hierarchy?.summary?.public_web ?? 0}
                  </p>
                </div>
                <div className="bg-slate-800 rounded-xl p-4">
                  <p className="text-slate-400">E-posta/Altyapı</p>
                  <p className="font-semibold text-2xl">
                    {report.hierarchy?.summary?.email_infra ?? 0}
                  </p>
                </div>
                <div className="bg-red-950/40 border border-red-800 rounded-xl p-4">
                  <p className="text-slate-400">Test Ortamı (Risk)</p>
                  <p className="font-semibold text-2xl text-red-300">
                    {report.hierarchy?.summary?.test_environment ?? 0}
                  </p>
                </div>
              </div>
            </div>

            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
              <h2 className="text-2xl font-bold">Domain Hiyerarşisi</h2>
              <div className="mt-6">
                <TreeNode node={report.hierarchy} />
              </div>
            </div>
          </section>
        )}
      </section>
    </main>
  );
}

export default App;