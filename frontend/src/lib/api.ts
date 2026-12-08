import type {
  Accuracy,
  AlertAction,
  AlertEvent,
  AlertSettings,
  Candle,
  HoldingInput,
  NewsArticle,
  Portfolio,
  PushConfig,
  Quote,
  Recommendation,
  TickerSearchResult,
  Timeframe,
  WatchlistItem
} from "@/lib/types";

const configuredApiUrl = process.env.NEXT_PUBLIC_API_URL?.trim();
const API_URL = (
  configuredApiUrl ||
  (process.env.NODE_ENV === "development" ? "http://127.0.0.1:8000" : "")
).replace(/\/+$/, "");

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  if (
    API_URL &&
    process.env.NODE_ENV === "production" &&
    !API_URL.startsWith("https://")
  ) {
    throw new Error("NEXT_PUBLIC_API_URL must use HTTPS in production.");
  }
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
    cache: "no-store"
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? `Request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  portfolio: () => request<Portfolio>("/api/portfolio"),
  history: (ticker: string, timeframe: Timeframe) =>
    request<Candle[]>(`/api/history/${encodeURIComponent(ticker)}?timeframe=${timeframe}`),
  news: (ticker?: string) =>
    request<NewsArticle[]>(`/api/news${ticker ? `?ticker=${encodeURIComponent(ticker)}` : ""}`),
  searchTickers: (query: string) => {
    const params = new URLSearchParams({ q: query });
    return request<TickerSearchResult[]>(`/api/tickers/search?${params}`);
  },
  recommendations: () => request<Recommendation[]>("/api/recommendations"),
  accuracy: () => request<Accuracy>("/api/accuracy"),
  scan: () => request<{
    new_articles: number;
    analyzed_articles: number;
    alerts_created: number;
  }>("/api/scan/run", {
    method: "POST"
  }),
  alerts: (options: { ticker?: string; type?: string; unread?: boolean } = {}) => {
    const query = new URLSearchParams();
    if (options.ticker) query.set("ticker", options.ticker);
    if (options.type) query.set("alert_type", options.type);
    if (options.unread) query.set("unread_only", "true");
    const params = query.toString();
    const suffix = params ? `?${params}` : "";
    return request<AlertEvent[]>(`/api/alerts${suffix}`);
  },
  updateAlert: (id: string, action: AlertAction, snoozeMinutes = 60) =>
    request<AlertEvent>(`/api/alerts/${encodeURIComponent(id)}`, {
      method: "PATCH",
      body: JSON.stringify({ action, snooze_minutes: snoozeMinutes })
    }),
  alertSettings: () => request<AlertSettings>("/api/alerts/settings"),
  saveAlertSettings: (settings: AlertSettings) =>
    request<AlertSettings>("/api/alerts/settings", {
      method: "PUT",
      body: JSON.stringify(settings)
    }),
  watchlist: () => request<WatchlistItem[]>("/api/watchlist"),
  addWatchlist: (item: WatchlistItem) =>
    request("/api/watchlist", { method: "POST", body: JSON.stringify(item) }),
  removeWatchlist: (ticker: string) =>
    request(`/api/watchlist/${encodeURIComponent(ticker)}`, { method: "DELETE" }),
  pushConfig: () => request<PushConfig>("/api/push/config"),
  quote: (ticker: string) =>
    request<Quote>(`/api/quote/${encodeURIComponent(ticker)}`),
  subscribePush: (subscription: PushSubscriptionJSON) =>
    request("/api/push/subscribe", {
      method: "POST",
      body: JSON.stringify(subscription)
    }),
  unsubscribePush: (identifier: string) =>
    request(`/api/push/subscribe/${encodeURIComponent(identifier)}`, {
      method: "DELETE"
    }),
  addHolding: (holding: HoldingInput) =>
    request("/api/portfolio", { method: "POST", body: JSON.stringify(holding) }),
  updateHolding: (ticker: string, holding: HoldingInput) =>
    request(`/api/portfolio/${encodeURIComponent(ticker)}`, {
      method: "PUT",
      body: JSON.stringify(holding)
    }),
  deleteHolding: (ticker: string) =>
    request(`/api/portfolio/${encodeURIComponent(ticker)}`, { method: "DELETE" })
};
