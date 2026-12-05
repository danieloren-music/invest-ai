"use client";

import { useEffect, useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import type { Quote, WatchlistItem } from "@/lib/types";

export default function WatchlistPanel({
  items,
  onAdd,
  onRemove,
  onSelect
}: {
  items: WatchlistItem[];
  onAdd: (item: WatchlistItem) => Promise<void>;
  onRemove: (ticker: string) => Promise<void>;
  onSelect: (ticker: string) => void;
}) {
  const [ticker, setTicker] = useState("");
  const [notes, setNotes] = useState("");
  const [prices, setPrices] = useState<Record<string, Quote>>({});
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    Promise.all(items.map((item) => api.quote(item.ticker).catch(() => null))).then((quotes) => {
      if (!active) return;
      const byTicker: Record<string, Quote> = {};
      quotes.forEach((quote) => { if (quote) byTicker[quote.ticker] = quote; });
      setPrices(byTicker);
    });
    return () => { active = false; };
  }, [items]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError("");
    try {
      await onAdd({ ticker: ticker.trim().toUpperCase(), notes: notes.trim() || undefined });
      setTicker("");
      setNotes("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not add ticker.");
    } finally {
      setSaving(false);
    }
  }

  async function remove(tickerToRemove: string) {
    try {
      await onRemove(tickerToRemove);
      setError("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : `Could not remove ${tickerToRemove}.`);
    }
  }

  return (
    <section className="card">
      <div className="border-b border-slate-100 px-5 py-4"><h2 className="font-semibold text-ink">Stocks to watch</h2><p className="mt-1 text-xs text-slate-500">Monitor candidates before adding a position.</p></div>
      <div className="divide-y divide-slate-100">
        {items.map((item) => {
          const quote = prices[item.ticker];
          return <div key={item.ticker} className="flex items-center gap-3 px-5 py-3">
            <button onClick={() => onSelect(item.ticker)} className="min-w-0 flex-1 text-left"><span className="text-sm font-semibold text-ink hover:text-rose-600">{item.ticker}</span><span className="ml-2 truncate text-xs text-slate-500">{item.notes}</span></button>
            <span className="text-right text-xs"><span className="block font-semibold text-ink">{quote ? `$${quote.price.toFixed(2)}` : "—"}{quote?.is_demo && <span className="ml-1 text-[9px] text-amber-600">DEMO</span>}</span><span className={quote && quote.daily_change_pct >= 0 ? "text-emerald-600" : "text-rose-600"}>{quote ? `${quote.daily_change_pct >= 0 ? "+" : ""}${quote.daily_change_pct.toFixed(2)}%` : ""}</span></span>
            <button aria-label={`Remove ${item.ticker} from watchlist`} className="px-1 text-lg text-slate-400 hover:text-rose-600" onClick={() => void remove(item.ticker)}>×</button>
          </div>;
        })}
        {items.length === 0 && <p className="px-5 py-5 text-xs text-slate-500">Add a ticker to monitor it alongside your holdings.</p>}
      </div>
      <form className="grid gap-2 border-t border-slate-100 p-4 sm:grid-cols-[100px_1fr_auto]" onSubmit={submit}>
        <input aria-label="Ticker to watch" className="form-input mt-0 uppercase" value={ticker} onChange={(event) => setTicker(event.target.value)} placeholder="Ticker" maxLength={12} required />
        <input aria-label="Watchlist note" className="form-input mt-0" value={notes} onChange={(event) => setNotes(event.target.value)} placeholder="Thesis / reminder (optional)" maxLength={500} />
        <button className="button-primary" disabled={saving}>{saving ? "Adding…" : "Add ticker"}</button>
        {error && <p className="text-xs text-rose-600 sm:col-span-3">{error}</p>}
      </form>
    </section>
  );
}
