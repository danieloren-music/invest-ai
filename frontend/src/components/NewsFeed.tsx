"use client";

import { useMemo, useState } from "react";
import type { NewsArticle } from "@/lib/types";

export default function NewsFeed({ articles }: { articles: NewsArticle[] }) {
  const [filter, setFilter] = useState("all");
  const visible = useMemo(() => articles.filter((item) =>
    filter === "all" || item.category === filter
  ).slice(0, 7), [articles, filter]);
  return (
    <section className="card">
      <div className="flex items-center justify-between gap-3 border-b border-slate-100 px-5 py-4">
        <div><h2 className="font-semibold text-ink">Market intelligence</h2><p className="mt-1 text-xs text-slate-500">News signals linked to your watchlist</p></div>
        <select className="rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-xs text-slate-600 outline-none" value={filter} onChange={(event) => setFilter(event.target.value)}>
          <option value="all">All topics</option><option value="company">Company</option><option value="sector">Sector</option><option value="macro">Macro</option><option value="geopolitics">Geopolitics</option><option value="earnings">Earnings</option>
        </select>
      </div>
      <div className="divide-y divide-slate-100">
        {visible.map((article) => <article key={article.id} className="animate-fade-in px-5 py-4">
          <div className="flex items-start justify-between gap-3"><div className="min-w-0"><div className="mb-2 flex flex-wrap items-center gap-2"><span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold uppercase text-slate-500">{article.category}</span><span className={`tabular-nums text-[10px] font-bold ${article.impact_score >= 0 ? "text-emerald-600" : "text-rose-600"}`}>Impact {article.impact_score >= 0 ? "+" : ""}{article.impact_score.toFixed(1)}</span>{article.affected_tickers.slice(0, 3).map((ticker) => <span key={ticker} className="text-[10px] font-semibold text-rose-600">{ticker}</span>)}</div><ArticleLink article={article} /><p className="mt-1 text-[10px] text-slate-400">{article.source} · {new Date(article.published_at).toLocaleString("en-US", { dateStyle: "medium", timeStyle: "short" })}</p></div><time className="shrink-0 text-[10px] text-slate-400">{article.time_horizon.replace("_", " ")}</time></div>
          <p className="mt-2 line-clamp-2 text-xs leading-5 text-slate-500">{article.causal_thesis}</p>
        </article>)}
        {visible.length === 0 && <p className="px-5 py-8 text-center text-sm text-slate-500">No analyzed stories yet. Run a scan to fetch current news.</p>}
      </div>
      <div className="border-t border-slate-100 px-5 py-3 text-[10px] text-slate-400">News is informational; verify sources before acting.</div>
    </section>
  );
}

function ArticleLink({ article }: { article: NewsArticle }) {
  try {
    const url = new URL(article.url);
    if (url.protocol === "https:" && !url.username && !url.password) {
      return <a href={url.href} target="_blank" rel="noopener noreferrer" className="line-clamp-2 text-sm font-medium leading-5 text-ink hover:text-rose-600">{article.title}</a>;
    }
  } catch {
    return <p className="line-clamp-2 text-sm font-medium leading-5 text-ink">{article.title}</p>;
  }
  return <p className="line-clamp-2 text-sm font-medium leading-5 text-ink">{article.title}</p>;
}
