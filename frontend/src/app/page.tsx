"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import AccuracyTracker from "@/components/AccuracyTracker";
import AlertCenter from "@/components/AlertCenter";
import NewsFeed from "@/components/NewsFeed";
import PortfolioPanel from "@/components/PortfolioPanel";
import RecommendationCard from "@/components/RecommendationCard";
import StockChart from "@/components/StockChart";
import { ThemeToggle } from "@/components/ThemeProvider";
import WatchlistPanel from "@/components/WatchlistPanel";
import { api } from "@/lib/api";
import type {
  Accuracy,
  AlertAction,
  AlertEvent,
  AlertSettings,
  NewsArticle,
  Portfolio,
  PushConfig,
  Recommendation,
  HoldingInput,
  WatchlistItem
} from "@/lib/types";

type Tab = "overview" | "accuracy";
type ConnectionState = "syncing" | "connected" | "offline";

export default function Dashboard() {
  const [portfolio, setPortfolio] = useState<Portfolio | null>(null);
  const [news, setNews] = useState<NewsArticle[]>([]);
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [accuracy, setAccuracy] = useState<Accuracy | null>(null);
  const [alerts, setAlerts] = useState<AlertEvent[]>([]);
  const [alertSettings, setAlertSettings] = useState<AlertSettings | null>(null);
  const [watchlist, setWatchlist] = useState<WatchlistItem[]>([]);
  const [pushConfig, setPushConfig] = useState<PushConfig | null>(null);
  const [selected, setSelected] = useState("");
  const [tab, setTab] = useState<Tab>("overview");
  const [scanning, setScanning] = useState(false);
  const [pushBusy, setPushBusy] = useState(false);
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");
  const [alertCenterOpen, setAlertCenterOpen] = useState(false);
  const [connection, setConnection] = useState<ConnectionState>("syncing");
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [lastScan, setLastScan] = useState<Date | null>(null);
  const seenAlertIds = useRef<Set<string> | null>(null);

  const refresh = useCallback(async () => {
    setConnection("syncing");
    let portfolioData: Portfolio | undefined;
    let watchlistData: WatchlistItem[] | undefined;
    const updateSelection = () => {
      const available = [
        ...(portfolioData?.holdings.map((item) => item.ticker) ?? []),
        ...(watchlistData?.map((item) => item.ticker) ?? [])
      ];
      setSelected((current) =>
        available.includes(current) ? current : available[0] ?? ""
      );
    };
    const tasks = [
      api.portfolio().then((data) => {
        portfolioData = data;
        setPortfolio(data);
        updateSelection();
      }),
      api.news().then(setNews),
      api.recommendations().then(setRecommendations),
      api.accuracy().then(setAccuracy),
      api.alerts().then((alertData) => {
        const previous = seenAlertIds.current;
        if (previous) {
          const fresh = alertData.filter((alert) => !previous.has(alert.id));
          if (fresh.length > 0) {
            setToast(fresh[0].title);
            if ("Notification" in window && Notification.permission === "granted") {
              try {
                for (const alert of fresh.slice(0, 3)) {
                  new Notification(alert.title, {
                    body: alert.message,
                    tag: alert.id
                  });
                }
              } catch {
                setToast(fresh[0].title);
              }
            }
          }
        }
        seenAlertIds.current = new Set(alertData.map((alert) => alert.id));
        setAlerts(alertData);
      }),
      api.watchlist().then((data) => {
        watchlistData = data;
        setWatchlist(data);
        updateSelection();
      }),
      api.alertSettings().then(setAlertSettings),
      api.pushConfig().then(setPushConfig)
    ];
    const results = await Promise.allSettled(tasks);
    const failed = results.find((result) => result.status === "rejected");
    if (failed?.status === "rejected") {
      setConnection("offline");
      throw failed.reason;
    }
    setLastUpdated(new Date());
    setError("");
    setConnection("connected");
  }, []);

  useEffect(() => {
    refresh().catch((reason: Error) => setError(reason.message));
    const timer = window.setInterval(() => {
      if (document.visibilityState === "visible") {
        refresh().catch((reason: Error) => setError(reason.message));
      }
    }, 30_000);
    return () => window.clearInterval(timer);
  }, [refresh]);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const ticker = params.get("ticker");
    const alertId = params.get("alert");
    if (ticker) setSelected(ticker.toUpperCase());
    if (alertId) {
      setAlertCenterOpen(true);
      api.updateAlert(alertId, "read").catch((reason: unknown) => {
        setError(reason instanceof Error ? reason.message : "Could not mark alert as read.");
      });
    }
  }, []);

  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(() => setToast(""), 5000);
    return () => window.clearTimeout(timer);
  }, [toast]);

  const selectedHolding = useMemo(
    () => portfolio?.holdings.find((item) => item.ticker === selected),
    [portfolio, selected]
  );
  const selectedRecommendation = recommendations.find((item) => item.ticker === selected);
  const highImpactCount = alerts.filter((alert) => Math.abs(alert.impact_score) >= 5).length;
  const unreadCount = alerts.filter((alert) => !alert.read_at).length;
  const demoPositionCount = portfolio?.holdings.filter((holding) => holding.is_demo).length ?? 0;

  async function saveHolding(holding: HoldingInput, currentTicker?: string) {
    if (currentTicker) await api.updateHolding(currentTicker, holding);
    else await api.addHolding(holding);
    await refresh();
  }

  async function removeHolding(ticker: string) {
    await api.deleteHolding(ticker);
    await refresh();
  }

  async function runScan() {
    setScanning(true);
    setError("");
    try {
      const result = await api.scan();
      setLastScan(new Date());
      await refresh();
      setToast(`Sync complete · ${result.alerts_created} new alerts`);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "The sync could not be completed.");
    } finally {
      setScanning(false);
    }
  }

  async function updateAlert(id: string, action: AlertAction) {
    try {
      await api.updateAlert(id, action);
      await refresh();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not update alert.");
    }
  }

  async function saveSettings(settings: AlertSettings) {
    const saved = await api.saveAlertSettings(settings);
    setAlertSettings(saved);
  }

  async function enablePush() {
    setPushBusy(true);
    setError("");
    try {
      if (!("Notification" in window) || !("serviceWorker" in navigator)) {
        throw new Error("This browser does not support web notifications.");
      }
      const permission = await Notification.requestPermission();
      if (permission !== "granted") {
        throw new Error("Notification permission was not granted.");
      }
      if (!pushConfig?.enabled || !pushConfig.public_key) {
        setToast("Browser notifications enabled while the dashboard is open. Configure VAPID keys for background push.");
        return;
      }
      const registration = await navigator.serviceWorker.register("/sw.js");
      let subscription = await registration.pushManager.getSubscription();
      if (!subscription) {
        subscription = await registration.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey: decodeVapidKey(pushConfig.public_key)
        });
      }
      await api.subscribePush(subscription.toJSON());
      setToast("Background push notifications are enabled.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not enable notifications.");
    } finally {
      setPushBusy(false);
    }
  }

  async function addWatchlist(item: WatchlistItem) {
    await api.addWatchlist(item);
    await refresh();
  }

  async function removeWatchlist(ticker: string) {
    await api.removeWatchlist(ticker);
    await refresh();
  }

  return (
    <main className="min-h-screen">
      {scanning && <div className="fixed left-0 right-0 top-0 z-[60] h-0.5 overflow-hidden bg-rose-100"><div className="sync-flow h-full w-1/3 bg-rose-500" /></div>}
      <header className="sticky top-0 z-20 border-b border-slate-200/80 bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-[1440px] items-center justify-between gap-3 px-4 py-3 sm:px-7">
          <div className="flex items-center gap-3">
            <div className="grid h-9 w-9 place-items-center rounded-xl bg-rose-600 text-lg font-bold text-white">P</div>
            <div><h1 className="text-sm font-bold tracking-tight text-ink">Portfolio Pulse</h1></div>
          </div>
          <div className="flex items-center gap-2">
            <div className="hidden items-center gap-2 text-xs text-slate-500 md:flex">
              <span className={`live-pulse h-2 w-2 rounded-full ${connection === "connected" ? "bg-emerald-500" : connection === "offline" ? "bg-rose-500" : "bg-amber-400"}`} />
              <span>{connection === "connected" ? "Live updates on" : connection === "offline" ? "Reconnecting" : "Syncing"}</span>
            </div>
            <ThemeToggle />
            <button className="button-secondary relative" onClick={() => setAlertCenterOpen(true)} aria-label={`Open alerts, ${unreadCount} unread`}>
              Alerts{unreadCount > 0 && <span className="ml-1.5 rounded-full bg-rose-600 px-1.5 py-0.5 text-[10px] text-white">{unreadCount}</span>}
            </button>
            <button className="button-primary" onClick={runScan} disabled={scanning}>{scanning ? "Syncing…" : "Sync now"}</button>
          </div>
        </div>
      </header>

      <div className="mx-auto max-w-[1440px] px-4 py-6 sm:px-7">
        {error && <div role="alert" className="mb-5 flex items-center justify-between rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700"><span>{error}</span><button aria-label="Dismiss error" onClick={() => setError("")}>×</button></div>}
        {toast && <div role="status" className="animate-fade-in fixed bottom-5 right-5 z-50 max-w-sm rounded-xl border border-rose-200 bg-white px-4 py-3 text-sm font-medium text-ink shadow-lg">{toast}<button className="ml-4 text-slate-400" aria-label="Dismiss notification" onClick={() => setToast("")}>×</button></div>}

        <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
          <div><h2 className="text-2xl font-semibold tracking-tight text-ink sm:text-3xl">Overview</h2></div>
          <div className="text-right text-xs text-slate-400"><p>{lastScan ? `Scanned ${lastScan.toLocaleTimeString()}` : ""}</p><p>{lastUpdated ? `Updated ${lastUpdated.toLocaleTimeString()}` : ""}</p></div>
        </div>

        <div className="mb-6 grid grid-cols-2 gap-3 lg:grid-cols-4">
          <Summary label="Portfolio value" value={portfolio ? money(portfolio.total_value) : "—"} note={!portfolio ? "Loading" : demoPositionCount ? "Includes demo prices" : `${portfolio.holdings.length} positions`} />
          <Summary label="Unrealized P&L" value={portfolio ? money(portfolio.unrealized_pl) : "—"} tone={portfolio?.unrealized_pl} />
          <Summary label="Today's P&L" value={portfolio ? money(portfolio.todays_pl) : "—"} tone={portfolio?.todays_pl} />
          <Summary label="Unread alerts" value={String(unreadCount)} note={`${highImpactCount} high impact`} accent />
        </div>

        <div className="mb-4 flex gap-2 border-b border-slate-200">
          {(["overview", "accuracy"] as const).map((item) => <button key={item} onClick={() => setTab(item)} className={`border-b-2 px-3 py-2 text-sm font-medium capitalize ${tab === item ? "border-rose-500 text-rose-600" : "border-transparent text-slate-500 hover:text-ink"}`}>{item === "accuracy" ? "Accuracy & audit" : item}</button>)}
        </div>
        {tab === "overview" ? (
          <div className="animate-fade-in">
            <div className="mb-5"><PortfolioPanel holdings={portfolio?.holdings ?? []} selected={selected} loading={!portfolio && connection === "syncing"} onSelect={setSelected} onSave={saveHolding} onDelete={removeHolding} /></div>
            <div className="mb-5"><WatchlistPanel items={watchlist} onAdd={addWatchlist} onRemove={removeWatchlist} onSelect={setSelected} /></div>
            <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1.7fr)_minmax(320px,.9fr)]">
              <div className="space-y-5"><StockChart key={selected} ticker={selected || "NVDA"} /><NewsFeed articles={news} /></div>
              <div className="space-y-5">
                <div className="card p-5"><h2 className="text-2xl font-semibold text-ink">{selectedHolding?.ticker ?? selected ?? "—"} <span className="text-base font-normal text-slate-500">{selectedHolding?.company_name ?? ""}</span></h2><div className="mt-4 grid grid-cols-2 gap-4"><MiniStat label="Price" value={selectedHolding ? `$${selectedHolding.current_price.toFixed(2)}` : "—"} /><MiniStat label="Today" value={selectedHolding ? `${selectedHolding.daily_change_pct >= 0 ? "+" : ""}${selectedHolding.daily_change_pct.toFixed(2)}%` : "—"} tone={selectedHolding?.daily_change_pct} /></div></div>
                <RecommendationCard item={selectedRecommendation} />
                <div className="card p-5"><h3 className="font-semibold text-ink">Benchmarks</h3><p className="mt-1 text-xs text-slate-500">S&P 500 · Nasdaq · Semiconductors</p><div className="mt-4 flex flex-wrap gap-2">{["^GSPC", "^IXIC", "SOXX"].map((ticker) => <button key={ticker} onClick={() => setSelected(ticker)} className="rounded-full border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 hover:border-rose-200 hover:text-rose-600">{ticker}</button>)}</div></div>
              </div>
            </div>
          </div>
        ) : <div className="animate-fade-in"><AccuracyTracker accuracy={accuracy} /></div>}

        <footer className="mt-8 border-t border-slate-200 py-5 text-center text-[10px] leading-5 text-slate-400">For personal research and decision support only, not financial advice. Market data may be delayed or incomplete; verify independently.</footer>
      </div>

      <AlertCenter
        open={alertCenterOpen}
        alerts={alerts}
        settings={alertSettings}
        pushAvailable={Boolean(pushConfig?.enabled)}
        pushBusy={pushBusy}
        onClose={() => setAlertCenterOpen(false)}
        onSelectTicker={setSelected}
        onAction={updateAlert}
        onSaveSettings={saveSettings}
        onEnablePush={enablePush}
      />
    </main>
  );
}

function Summary({ label, value, note, tone, accent }: { label: string; value: string; note?: string; tone?: number; accent?: boolean }) {
  return <div className="card animate-fade-in px-4 py-4"><p className="text-[11px] font-medium text-slate-500">{label}</p><p className={`mt-2 tabular-nums text-xl font-semibold tracking-tight ${accent ? "text-rose-600" : tone === undefined ? "text-ink" : tone >= 0 ? "text-emerald-600" : "text-rose-600"}`}>{value}</p>{note && <p className="mt-1 text-[10px] text-slate-400">{note}</p>}</div>;
}

function MiniStat({ label, value, tone }: { label: string; value: string; tone?: number }) {
  return <div><p className="text-[11px] text-slate-500">{label}</p><p className={`mt-1 tabular-nums text-sm font-semibold ${tone === undefined ? "text-ink" : tone >= 0 ? "text-emerald-600" : "text-rose-600"}`}>{value}</p></div>;
}

function money(value = 0): string {
  return `${value < 0 ? "−" : ""}$${Math.abs(value).toLocaleString(undefined, { maximumFractionDigits: 0 })}`;
}

function decodeVapidKey(encoded: string): ArrayBuffer {
  const base64 = encoded.replace(/-/g, "+").replace(/_/g, "/");
  const padded = base64.padEnd(base64.length + ((4 - (base64.length % 4)) % 4), "=");
  const binary = window.atob(padded);
  const buffer = new ArrayBuffer(binary.length);
  const bytes = new Uint8Array(buffer);
  for (let index = 0; index < binary.length; index += 1) {
    bytes[index] = binary.charCodeAt(index);
  }
  return buffer;
}
