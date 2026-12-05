import type { Recommendation } from "@/lib/types";

const tone: Record<string, string> = {
  STRONG_BUY: "bg-emerald-50 text-emerald-700",
  ACCUMULATE: "bg-emerald-50 text-emerald-700",
  HOLD: "bg-slate-100 text-slate-700",
  TRIM: "bg-amber-50 text-amber-700",
  SELL: "bg-rose-50 text-rose-700"
};

export default function RecommendationCard({ item }: { item?: Recommendation }) {
  if (!item) {
    return <section className="card p-5"><h2 className="font-semibold text-ink">AI signal</h2><p className="mt-4 text-sm text-slate-500">Run a scan to generate the first signal.</p></section>;
  }
  return (
    <section className="card p-5">
      <div className="flex items-start justify-between gap-3">
        <div><p className="text-xs font-medium uppercase tracking-wide text-slate-500">AI signal · {item.ticker}</p><h2 className="mt-2 text-xl font-semibold text-ink">{item.bias.toLowerCase()} outlook</h2></div>
        <span className={`rounded-full px-3 py-1.5 text-xs font-bold ${tone[item.action]}`}>{item.action.replace("_", " ")}</span>
      </div>
      <div className="mt-5">
        <div className="mb-2 flex justify-between text-xs"><span className="text-slate-500">Signal confidence</span><span className="font-semibold text-ink">{item.confidence_score}%</span></div>
        <div className="h-1.5 overflow-hidden rounded-full bg-slate-100"><div className="h-full rounded-full bg-rose-500" style={{ width: `${item.confidence_score}%` }} /></div>
      </div>
      <p className="mt-4 text-sm leading-6 text-slate-600">{item.reasoning}</p>
      <div className="mt-5 grid grid-cols-3 gap-2 rounded-xl bg-slate-50 p-3">
        <Level label="Target zone" value={`$${item.target_low.toFixed(2)}–$${item.target_high.toFixed(2)}`} />
        <Level label="Watch price" value={`$${item.watch_price.toFixed(2)}`} />
        <Level label="Key risks" value={`${item.key_risks.length} tracked`} />
      </div>
      <p className="mt-4 text-[10px] leading-4 text-slate-400">{item.disclaimer}</p>
    </section>
  );
}

function Level({ label, value }: { label: string; value: string }) {
  return <div className="min-w-0"><p className="text-[10px] text-slate-500">{label}</p><p className="mt-1 truncate text-xs font-semibold text-ink">{value}</p></div>;
}
