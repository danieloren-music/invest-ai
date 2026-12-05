import type { Accuracy } from "@/lib/types";

export default function AccuracyTracker({ accuracy }: { accuracy: Accuracy | null }) {
  const snapshots = accuracy?.snapshots ?? [];
  return (
    <section className="card">
      <div className="border-b border-slate-100 px-5 py-4"><h2 className="font-semibold text-ink">Forecast audit</h2><p className="mt-1 text-xs text-slate-500">Directional outcomes checked against subsequent price action</p></div>
      <div className="grid grid-cols-2 gap-3 p-5">
        <Rate label="1-day directional hit rate" value={accuracy?.hit_rate_1d} count={accuracy?.evaluated_1d ?? 0} />
        <Rate label="5-day directional hit rate" value={accuracy?.hit_rate_5d} count={accuracy?.evaluated_5d ?? 0} />
      </div>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[560px] text-left text-xs">
          <thead className="bg-slate-50 text-[10px] uppercase text-slate-500"><tr>{["Ticker", "Signal", "Confidence", "At forecast", "1d return", "5d return"].map((item) => <th key={item} className="px-4 py-3">{item}</th>)}</tr></thead>
          <tbody className="divide-y divide-slate-100">{snapshots.slice(0, 8).map((row) => <tr key={row.id}><td className="px-4 py-3 font-semibold text-ink">{row.ticker}</td><td className="px-4 py-3 text-slate-600">{row.action}</td><td className="px-4 py-3 text-slate-600">{row.confidence_score}%</td><td className="px-4 py-3 text-slate-600">${row.price_at_forecast.toFixed(2)}</td><td className={`px-4 py-3 ${row.return_1d === null ? "text-slate-400" : row.return_1d >= 0 ? "text-emerald-600" : "text-rose-600"}`}>{row.return_1d === null ? "Pending" : `${row.return_1d >= 0 ? "+" : ""}${row.return_1d.toFixed(2)}%`}</td><td className={`px-4 py-3 ${row.return_5d === null ? "text-slate-400" : row.return_5d >= 0 ? "text-emerald-600" : "text-rose-600"}`}>{row.return_5d === null ? "Pending" : `${row.return_5d >= 0 ? "+" : ""}${row.return_5d.toFixed(2)}%`}</td></tr>)}</tbody>
        </table>
        {snapshots.length === 0 && <p className="p-8 text-center text-sm text-slate-500">Forecast history will appear after a scan.</p>}
      </div>
    </section>
  );
}

function Rate({ label, value, count }: { label: string; value?: number | null; count: number }) {
  return <div className="rounded-xl bg-slate-50 p-4"><p className="text-xs text-slate-500">{label}</p><p className="mt-2 text-2xl font-semibold text-ink">{value === null || value === undefined ? "—" : `${value}%`}</p><p className="mt-1 text-[10px] text-slate-400">{count} evaluated forecasts</p></div>;
}
