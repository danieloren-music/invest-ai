"use client";

import { useEffect, useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import type { Holding, HoldingInput, TickerSearchResult } from "@/lib/types";

interface Props {
  holdings: Holding[];
  selected: string;
  loading: boolean;
  onSelect: (ticker: string) => void;
  onSave: (holding: HoldingInput, currentTicker?: string) => Promise<void>;
  onDelete: (ticker: string) => Promise<void>;
}

export default function PortfolioPanel({ holdings, selected, loading, onSelect, onSave, onDelete }: Props) {
  const [editing, setEditing] = useState<Holding | null | false>(false);
  const [ticker, setTicker] = useState("");
  const [tickerResults, setTickerResults] = useState<TickerSearchResult[]>([]);
  const [tickerSearchBusy, setTickerSearchBusy] = useState(false);
  const [tickerSearchError, setTickerSearchError] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    setTickerResults([]);
    setTickerSearchError("");
    setTickerSearchBusy(false);
    if (editing !== null || ticker.trim().length < 2) return;
    setTickerSearchBusy(true);

    let active = true;
    const timeout = window.setTimeout(() => {
      api.searchTickers(ticker.trim())
        .then((results) => {
          if (active) setTickerResults(results);
        })
        .catch((reason: unknown) => {
          if (active) {
            setTickerResults([]);
            setTickerSearchError(
              reason instanceof Error ? reason.message : "Ticker search failed."
            );
          }
        })
        .finally(() => {
          if (active) setTickerSearchBusy(false);
        });
    }, 250);

    return () => {
      active = false;
      window.clearTimeout(timeout);
    };
  }, [ticker, editing]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setSaving(true);
    setError("");
    try {
      await onSave({
        ticker: String(form.get("ticker")).trim().toUpperCase(),
        quantity: Number(form.get("quantity")),
        cost_basis: Number(form.get("cost_basis")),
        notes: String(form.get("notes") ?? "")
      }, editing ? editing.ticker : undefined);
      setEditing(false);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not save position.");
    } finally {
      setSaving(false);
    }
  }

  async function remove(ticker: string) {
    try {
      await onDelete(ticker);
      setError("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : `Could not remove ${ticker}.`);
    }
  }

  return (
    <section className="card">
      <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
        <div><h2 className="font-semibold text-ink">Portfolio</h2><p className="mt-1 text-xs text-slate-500">{holdings.length} positions</p></div>
        <button className="button-primary" onClick={() => { setTicker(""); setEditing(null); }} disabled={loading}>Add position</button>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[640px] text-left text-xs">
          <thead className="bg-slate-50 text-[10px] uppercase tracking-wide text-slate-500">
            <tr>{["Asset", "Shares", "Price", "Value", "P&L", "Signal", ""].map((heading) => <th key={heading} className="px-3 py-3 first:pl-5">{heading}</th>)}</tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {holdings.map((holding) => {
              const isSelected = selected === holding.ticker;
              return <tr key={holding.ticker} onClick={() => onSelect(holding.ticker)} className={`cursor-pointer transition hover:bg-rose-50/40 ${isSelected ? "bg-rose-50/50" : ""}`}>
                <td className="py-3 pl-5 pr-3"><div className="flex items-center gap-2.5"><span className={`h-8 w-1 rounded-full ${isSelected ? "bg-rose-500" : "bg-transparent"}`} /><div><p className="font-semibold text-ink">{holding.ticker}{holding.is_demo && <span className="ml-1.5 rounded bg-amber-100 px-1 py-0.5 text-[9px] text-amber-700">DEMO</span>}</p><p className="mt-0.5 max-w-36 truncate text-[10px] text-slate-500">{holding.company_name}</p></div></div></td>
                <td className="px-3 py-3 text-slate-600">{holding.quantity.toLocaleString()}</td>
                <td className="tabular-nums px-3 py-3 font-medium text-ink">${holding.current_price.toFixed(2)}</td>
                <td className="tabular-nums px-3 py-3 font-medium text-ink">${holding.total_value.toLocaleString(undefined, { maximumFractionDigits: 0 })}</td>
                <td className={`tabular-nums px-3 py-3 font-medium ${holding.unrealized_pl >= 0 ? "text-emerald-600" : "text-rose-600"}`}>{holding.unrealized_pl >= 0 ? "+" : ""}${holding.unrealized_pl.toFixed(0)} <span className="text-[10px]">({holding.unrealized_pl_pct.toFixed(1)}%)</span></td>
                <td className="px-3 py-3"><span className="rounded-full bg-slate-100 px-2 py-1 font-semibold text-slate-600">{holding.signal.replace("_", " ")}</span></td>
                <td className="px-3 py-3 pr-4"><div className="flex gap-2"><button aria-label={`Edit ${holding.ticker}`} className="text-slate-400 hover:text-rose-600" onClick={(event) => { event.stopPropagation(); setTicker(holding.ticker); setEditing(holding); }}>Edit</button><button aria-label={`Delete ${holding.ticker}`} className="text-slate-400 hover:text-rose-600" onClick={(event) => { event.stopPropagation(); if (window.confirm(`Remove ${holding.ticker} from your portfolio?`)) void remove(holding.ticker); }}>×</button></div></td>
              </tr>;
            })}
            {holdings.length === 0 && <tr><td colSpan={7} className="p-8 text-center text-slate-500">{loading ? "Loading portfolio…" : "No positions yet."}</td></tr>}
          </tbody>
        </table>
      </div>
      {editing !== false && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/35 p-4" onMouseDown={(event) => event.target === event.currentTarget && setEditing(false)}>
          <form onSubmit={submit} className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
            <div className="mb-5 flex items-center justify-between"><div><h3 className="text-lg font-semibold text-ink">{editing ? "Edit position" : "Add position"}</h3></div><button type="button" className="text-xl text-slate-400" onClick={() => setEditing(false)}>×</button></div>
            <label className="form-label">Ticker<input className="form-input uppercase" name="ticker" list="ticker-search-results" value={ticker} onChange={(event) => setTicker(event.target.value)} required maxLength={editing ? 12 : 50} readOnly={Boolean(editing)} autoComplete="off" placeholder="Search symbol or company" /><datalist id="ticker-search-results">{tickerResults.map((result) => <option key={`${result.ticker}:${result.exchange ?? ""}`} value={result.ticker} label={[result.name, result.exchange].filter(Boolean).join(" · ")} />)}</datalist></label>
            {editing === null && ticker.trim().length >= 2 && <p role="status" className="mt-1 text-xs text-slate-500">{tickerSearchBusy ? "Searching…" : tickerSearchError || (tickerResults.length ? "Choose a ticker from the suggestions." : "No matches found.")}</p>}
            <div className="mt-4 grid grid-cols-2 gap-3"><label className="form-label">Shares<input className="form-input" name="quantity" type="number" step="any" min="0.000001" required defaultValue={editing ? editing.quantity : ""} /></label><label className="form-label">Avg. buy price<input className="form-input" name="cost_basis" type="number" step="any" min="0.000001" required defaultValue={editing ? editing.cost_basis : ""} /></label></div>
            <label className="form-label mt-4">Notes <span className="font-normal text-slate-400">(optional)</span><input className="form-input" name="notes" maxLength={500} defaultValue={editing ? editing.notes ?? "" : ""} placeholder="Investment thesis or reminder" /></label>
            {error && <p className="mt-3 text-sm text-rose-600">{error}</p>}
            <div className="mt-6 flex justify-end gap-2"><button type="button" className="button-secondary" onClick={() => setEditing(false)}>Cancel</button><button className="button-primary" disabled={saving}>{saving ? "Saving..." : "Save position"}</button></div>
          </form>
        </div>
      )}
    </section>
  );
}
