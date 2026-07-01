import { useState, useEffect } from "react";
import { useParams, Link } from "react-router-dom";

function ScoreCard({ label, value }) {
  const color =
    value == null ? "text-slate-400 border-slate-700"
    : value >= 90 ? "text-emerald-300 border-emerald-700 bg-emerald-950/30"
    : value >= 50 ? "text-amber-300 border-amber-700 bg-amber-950/30"
    : "text-red-300 border-red-700 bg-red-950/30";
  return (
    <div className={`rounded-xl p-4 border ${color}`}>
      <p className="text-slate-400 text-sm">{label}</p>
      <p className="text-3xl font-bold mt-1">{value ?? "-"}</p>
    </div>
  );
}

export default function ReportPage() {
  const { host } = useParams();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    async function run() {
      setLoading(true);
      setError(null);
      try {
        const res = await fetch("http://127.0.0.1:8000/audit", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url: "https://" + host }),
        });
        setData(await res.json());
      } catch (e) {
        setError(e.message);
      } finally {
        setLoading(false);
      }
    }
    run();
  }, [host]);

  const lh = data?.lighthouse || {};
  const sec = data?.security || {};

  return (
    <main className="min-h-screen bg-slate-950 text-white p-8">
      <section className="max-w-4xl mx-auto">
        <Link to="/" className="text-cyan-400 hover:underline text-sm">← Hiyerarsiye don</Link>
        <h1 className="text-4xl font-bold mt-4">{host}</h1>
        <p className="text-slate-400 mt-1">Dijital Uyum Denetim Raporu</p>

        {loading && (
          <p className="mt-8 text-slate-300">Denetim calisiyor, Lighthouse analizi 1-2 dakika surebilir...</p>
        )}
        {error && <p className="mt-8 text-red-400">Hata: {error}</p>}

        {data && !loading && (
          <div className="mt-8 space-y-8">
            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
              <div className="flex items-center justify-between">
                <h2 className="text-2xl font-bold">Genel Uyum Skoru</h2>
                <span className="text-4xl font-bold text-cyan-300">{data.overall_score ?? "-"}/100</span>
              </div>
            </div>

            <div>
              <h3 className="text-xl font-bold mb-4">Lighthouse Metrikleri</h3>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <ScoreCard label="Performans" value={lh.performance} />
                <ScoreCard label="Erisilebilirlik" value={lh.accessibility} />
                <ScoreCard label="SEO" value={lh.seo} />
                <ScoreCard label="Best Practices" value={lh.best_practices} />
              </div>
              {lh.ok === false && (
                <p className="text-amber-400 text-sm mt-3">Lighthouse calismadi: {lh.error}</p>
              )}
            </div>

            <div>
              <h3 className="text-xl font-bold mb-4">Guvenlik & KVKK ({sec.score ?? "-"}/100)</h3>
              <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-2">
                {Object.entries(sec.checks || {}).map(([k, v]) => (
                  <div key={k} className="flex items-center justify-between border-b border-slate-800 pb-2">
                    <span className="text-slate-300">{k}</span>
                    <span className={v ? "text-emerald-400" : "text-red-400"}>{v ? "Var" : "Yok"}</span>
                  </div>
                ))}
              </div>
              {sec.issues?.length > 0 && (
                <div className="mt-4">
                  <p className="font-semibold text-red-300 mb-2">Tespit edilen sorunlar:</p>
                    <ul className="list-disc list-inside text-red-400 space-y-1">
                    {sec.issues.map((issue, index) => (
                      <li key={index}>{issue}</li>))}
                  </ul>
                </div>
              )}
            </div>
          </div>
        )}
      </section>
    </main>
  );
}