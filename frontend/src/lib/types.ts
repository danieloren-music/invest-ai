export type Signal = "STRONG_BUY" | "ACCUMULATE" | "HOLD" | "TRIM" | "SELL";
export type Bias = "BULLISH" | "BEARISH" | "NEUTRAL";
export type Timeframe = "1D" | "5D" | "1M" | "6M" | "1Y";
export type AlertType = "BUY_OPPORTUNITY" | "SELL_OR_TRIM" | "WATCH_OUT";

export interface Holding {
  ticker: string;
  company_name: string;
  is_demo: boolean;
  quantity: number;
  cost_basis: number;
  notes?: string | null;
  current_price: number;
  daily_change_pct: number;
  total_value: number;
  unrealized_pl: number;
  unrealized_pl_pct: number;
  allocation_pct: number;
  signal: Signal;
}

export interface Portfolio {
  holdings: Holding[];
  total_value: number;
  unrealized_pl: number;
  todays_pl: number;
}

export interface Quote {
  ticker: string;
  company_name: string;
  is_demo: boolean;
  price: number;
  previous_close: number;
  daily_change_pct: number;
  market_cap: number | null;
  pe_ratio: number | null;
  earnings_date: string | null;
  analyst_target: number | null;
  currency: string;
  updated_at: string;
}

export interface TickerSearchResult {
  ticker: string;
  name: string;
  exchange: string | null;
  quote_type: string | null;
}

export interface Candle {
  time: number;
  is_demo: boolean;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  sma20: number | null;
  sma50: number | null;
  rsi14: number | null;
}

export interface NewsArticle {
  id: string;
  title: string;
  url: string;
  source: string;
  published_at: string;
  affected_tickers: string[];
  category: "company" | "sector" | "macro" | "geopolitics" | "earnings";
  sentiment_score: number;
  impact_score: number;
  time_horizon: "intraday" | "short_term" | "medium_term";
  causal_thesis: string;
  key_risks: string[];
}

export interface Recommendation {
  ticker: string;
  action: Signal;
  confidence_score: number;
  bias: Bias;
  target_low: number;
  target_high: number;
  watch_price: number;
  reasoning: string;
  key_risks: string[];
  disclaimer: string;
  updated_at: string;
}

export interface ForecastSnapshot {
  id: string;
  ticker: string;
  action: string;
  bias: Bias;
  confidence_score: number;
  price_at_forecast: number;
  created_at: string;
  return_1d: number | null;
  return_5d: number | null;
  evaluated_1d: boolean;
  evaluated_5d: boolean;
}

export interface Accuracy {
  hit_rate_1d: number | null;
  hit_rate_5d: number | null;
  evaluated_1d: number;
  evaluated_5d: number;
  snapshots: ForecastSnapshot[];
}

export interface HoldingInput {
  ticker: string;
  quantity: number;
  cost_basis: number;
  notes?: string;
}

export interface AlertEvent {
  id: string;
  type: AlertType;
  severity: "LOW" | "MEDIUM" | "HIGH";
  ticker: string | null;
  affected_tickers: string[];
  title: string;
  message: string;
  why_it_matters: string;
  impact_score: number;
  confidence_score: number;
  source: string;
  created_at: string;
  read_at: string | null;
  snoozed_until: string | null;
  dedupe_key: string;
}

export interface AlertSettings {
  min_confidence: number;
  min_impact: number;
  volume_ratio_threshold: number;
  earnings_lookahead_days: number;
  muted_tickers: string[];
  muted_rules: string[];
  push_enabled_by_type: Record<AlertType, boolean>;
}

export type AlertAction = "read" | "snooze" | "unsnooze" | "mute_ticker" | "mute_rule";

export interface WatchlistItem {
  ticker: string;
  notes?: string | null;
}

export interface PushConfig {
  enabled: boolean;
  public_key: string | null;
}
