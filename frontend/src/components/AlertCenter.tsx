"use client";

import { useEffect, useMemo, useState, type ReactNode } from "react";
import type {
  AlertAction,
  AlertEvent,
  AlertSettings,
  AlertType
} from "@/lib/types";

interface Props {
  open: boolean;
  alerts: AlertEvent[];
  settings: AlertSettings | null;
  pushAvailable: boolean;
  pushBusy: boolean;
  onClose: () => void;
  onSelectTicker: (ticker: string) => void;
  onAction: (id: string, action: AlertAction) => Promise<void>;
  onSaveSettings: (settings: AlertSettings) => Promise<void>;
  onEnablePush: () => Promise<void>;
}

const typeNames: Record<AlertType, string> = {
  BUY_OPPORTUNITY: "Buy opportunity",
  SELL_OR_TRIM: "Sell / trim",
  WATCH_OUT: "Watch-out"
};

export default function AlertCenter({
  open,
  alerts,
  settings,
  pushAvailable,
  pushBusy,
  onClose,
  onSelectTicker,
  onAction,
  onSaveSettings,
  onEnablePush
}: Props) {
  const [typeFilter, setTypeFilter] = useState("all");
  const [tickerFilter, setTickerFilter] = useState("");
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const filtered = useMemo(() => alerts.filter((alert) => {
    const typeMatches = typeFilter === "all" ||
      (typeFilter === "buy-sell" && alert.type !== "WATCH_OUT") ||
      alert.type === typeFilter;
    const tickerMatches = !tickerFilter ||
      alert.affected_tickers.some((ticker) => ticker.includes(tickerFilter.toUpperCase())) ||
      alert.ticker?.includes(tickerFilter.toUpperCase());
    return typeMatches && tickerMatches && (!unreadOnly || !alert.read_at);
  }), [alerts, tickerFilter, typeFilter, unreadOnly]);

  if (!open) return null;
  return (
    <div className="fixed inset-0 z-40 bg-slate-950/30" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <aside className="ml-auto flex h-full w-full max-w-xl flex-col bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
          <div><p className="text-xs font-semibold uppercase tracking-wide text-rose-600">Alert center</p><h2 className="mt-1 text-lg font-semibold text-ink">Signals & watch-outs</h2></div>
          <div className="flex items-center gap-2"><button className="button-secondary" onClick={() => setSettingsOpen((value) => !value)}>Settings</button><button aria-label="Close alert center" className="px-2 text-xl text-slate-400" onClick={onClose}>×</button></div>
        </div>
        {settingsOpen && settings && <AlertSettingsPanel settings={settings} pushAvailable={pushAvailable} pushBusy={pushBusy} onSave={onSaveSettings} onEnablePush={onEnablePush} />}
        <div className="flex flex-wrap items-center gap-2 border-b border-slate-100 px-5 py-3">
          <select aria-label="Filter alert type" className="form-select" value={typeFilter} onChange={(event) => setTypeFilter(event.target.value)}>
            <option value="all">All alerts</option><option value="buy-sell">Buy / sell</option><option value="WATCH_OUT">Watch-out</option>
          </select>
          <input aria-label="Filter ticker" className="form-select w-28" placeholder="Ticker" value={tickerFilter} onChange={(event) => setTickerFilter(event.target.value)} />
          <label className="ml-auto flex items-center gap-2 text-xs text-slate-600"><input type="checkbox" checked={unreadOnly} onChange={(event) => setUnreadOnly(event.target.checked)} />Unread</label>
        </div>
        <div className="flex-1 overflow-y-auto">
          {filtered.map((alert) => (
            <article key={alert.id} className={`border-b border-slate-100 px-5 py-4 ${alert.read_at ? "bg-white" : "bg-rose-50/35"}`}>
              <div className="flex items-start gap-3">
                <span className={`mt-1 h-2.5 w-2.5 shrink-0 rounded-full ${alert.type === "BUY_OPPORTUNITY" ? "bg-emerald-500" : alert.type === "SELL_OR_TRIM" ? "bg-rose-500" : "bg-amber-500"}`} />
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2"><span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-600">{typeNames[alert.type]}</span><span className={`text-[10px] font-bold ${alert.severity === "HIGH" ? "text-rose-600" : "text-slate-500"}`}>{alert.severity}</span><span className="text-[10px] text-slate-400">Impact {alert.impact_score >= 0 ? "+" : ""}{alert.impact_score.toFixed(1)}</span></div>
                  <button className="mt-2 text-left text-sm font-semibold text-ink hover:text-rose-600" onClick={() => { const ticker = alert.ticker ?? alert.affected_tickers[0]; if (ticker) onSelectTicker(ticker); onClose(); }}>{alert.title}</button>
                  <p className="mt-1 text-xs leading-5 text-slate-600">{alert.message}</p>
                  <p className="mt-1 text-xs leading-5 text-slate-500">{alert.why_it_matters}</p>
                  <div className="mt-2 flex flex-wrap items-center gap-2 text-[10px] text-slate-400"><span>{alert.source}</span><span>·</span><time>{new Date(alert.created_at).toLocaleString("en-US", { dateStyle: "medium", timeStyle: "short" })}</time><span>·</span><span>{alert.affected_tickers.join(", ") || "Market-wide"}</span></div>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {!alert.read_at && <ActionButton onClick={() => void onAction(alert.id, "read")}>Mark read</ActionButton>}
                    <ActionButton onClick={() => void onAction(alert.id, "snooze")}>Snooze 1h</ActionButton>
                    {alert.ticker && <ActionButton onClick={() => void onAction(alert.id, "mute_ticker")}>Mute {alert.ticker}</ActionButton>}
                    <ActionButton onClick={() => void onAction(alert.id, "mute_rule")}>Mute rule</ActionButton>
                    {alert.snoozed_until && <span className="self-center text-[10px] text-amber-600">Snoozed until {new Date(alert.snoozed_until).toLocaleTimeString()}</span>}
                  </div>
                </div>
              </div>
            </article>
          ))}
          {filtered.length === 0 && <p className="px-6 py-12 text-center text-sm text-slate-500">No alerts match these filters.</p>}
        </div>
        <div className="border-t border-slate-100 px-5 py-3 text-[10px] leading-4 text-slate-400">Personal decision-support only. Signals may be delayed or incomplete; verify independently.</div>
      </aside>
    </div>
  );
}

function AlertSettingsPanel({
  settings,
  pushAvailable,
  pushBusy,
  onSave,
  onEnablePush
}: {
  settings: AlertSettings;
  pushAvailable: boolean;
  pushBusy: boolean;
  onSave: (settings: AlertSettings) => Promise<void>;
  onEnablePush: () => Promise<void>;
}) {
  const [draft, setDraft] = useState(settings);
  const [mutedTickers, setMutedTickers] = useState(settings.muted_tickers.join(", "));
  const [mutedRules, setMutedRules] = useState(settings.muted_rules.join(", "));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    setDraft(settings);
    setMutedTickers(settings.muted_tickers.join(", "));
    setMutedRules(settings.muted_rules.join(", "));
  }, [settings]);

  async function save() {
    setSaving(true);
    setError("");
    try {
      await onSave({
        ...draft,
        muted_tickers: mutedTickers.split(",").map((item) => item.trim().toUpperCase()).filter(Boolean),
        muted_rules: mutedRules.split(",").map((item) => item.trim()).filter(Boolean)
      });
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not save alert settings.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="max-h-[55vh] overflow-y-auto border-b border-slate-100 bg-slate-50 px-5 py-4">
      <div className="flex flex-wrap items-center justify-between gap-2"><div><h3 className="text-sm font-semibold text-ink">Alert sensitivity</h3><p className="mt-1 text-[10px] text-slate-500">{pushAvailable ? "Browser push is configured." : "Push needs VAPID keys; in-app alerts still work."}</p></div><button className="button-secondary" onClick={() => void onEnablePush()} disabled={pushBusy}>{pushBusy ? "Enabling…" : "Enable push"}</button></div>
      <div className="mt-4 grid grid-cols-2 gap-3">
        <NumberControl label="Minimum confidence" value={draft.min_confidence} min={0} max={100} onChange={(value) => setDraft({ ...draft, min_confidence: value })} />
        <NumberControl label="Minimum news impact" value={draft.min_impact} min={0} max={10} step={0.5} onChange={(value) => setDraft({ ...draft, min_impact: value })} />
        <NumberControl label="Volume ratio trigger" value={draft.volume_ratio_threshold} min={1} max={20} step={0.1} onChange={(value) => setDraft({ ...draft, volume_ratio_threshold: value })} />
        <NumberControl label="Earnings lookahead (days)" value={draft.earnings_lookahead_days} min={0} max={90} onChange={(value) => setDraft({ ...draft, earnings_lookahead_days: value })} />
      </div>
      <div className="mt-4 grid gap-2 sm:grid-cols-3">
        {(["BUY_OPPORTUNITY", "SELL_OR_TRIM", "WATCH_OUT"] as const).map((type) => <label key={type} className="flex items-center gap-2 text-xs text-slate-600"><input type="checkbox" checked={draft.push_enabled_by_type[type]} onChange={(event) => setDraft({ ...draft, push_enabled_by_type: { ...draft.push_enabled_by_type, [type]: event.target.checked } })} />Push {typeNames[type]}</label>)}
      </div>
      <label className="form-label mt-4">Muted tickers<input className="form-input" value={mutedTickers} onChange={(event) => setMutedTickers(event.target.value)} placeholder="NVDA, MSFT" /></label>
      <label className="form-label mt-3">Muted rule keys<input className="form-input" value={mutedRules} onChange={(event) => setMutedRules(event.target.value)} placeholder="volume:NVDA, rsi:MSFT:overbought" /></label>
      {error && <p className="mt-2 text-xs text-rose-600">{error}</p>}
      <button className="button-primary mt-3" onClick={() => void save()} disabled={saving}>{saving ? "Saving…" : "Save settings"}</button>
    </section>
  );
}

function NumberControl({ label, value, min, max, step = 1, onChange }: { label: string; value: number; min: number; max: number; step?: number; onChange: (value: number) => void }) {
  return <label className="form-label">{label}<input className="form-input" type="number" value={value} min={min} max={max} step={step} onChange={(event) => onChange(Number(event.target.value))} /></label>;
}

function ActionButton({ children, onClick }: { children: ReactNode; onClick: () => void }) {
  return <button className="rounded-md border border-slate-200 px-2 py-1 text-[10px] font-medium text-slate-600 hover:border-rose-200 hover:text-rose-600" onClick={onClick}>{children}</button>;
}
