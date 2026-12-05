create extension if not exists pgcrypto;

create table if not exists public.portfolio_holdings (
  owner_id uuid not null references auth.users(id) on delete cascade,
  ticker text not null,
  quantity numeric(18, 6) not null check (quantity > 0),
  cost_basis numeric(18, 6) not null check (cost_basis > 0),
  notes text,
  primary key (owner_id, ticker)
);

create table if not exists public.news_articles (
  owner_id uuid not null references auth.users(id) on delete cascade,
  id text not null,
  title text not null,
  url text not null,
  source text not null,
  published_at timestamptz not null,
  summary text,
  ticker_hint text,
  affected_tickers text[] not null default '{}',
  category text not null default 'sector',
  sentiment_score numeric not null default 0,
  impact_score numeric not null default 0,
  time_horizon text not null default 'short_term',
  causal_thesis text not null default '',
  key_risks text[] not null default '{}',
  primary key (owner_id, id),
  unique (owner_id, url)
);

create table if not exists public.recommendations (
  owner_id uuid not null references auth.users(id) on delete cascade,
  ticker text not null,
  action text not null,
  confidence_score integer not null check (confidence_score between 0 and 100),
  bias text not null,
  target_low numeric not null,
  target_high numeric not null,
  watch_price numeric not null,
  reasoning text not null,
  key_risks text[] not null default '{}',
  disclaimer text not null,
  updated_at timestamptz not null default now(),
  primary key (owner_id, ticker)
);

create table if not exists public.forecast_snapshots (
  owner_id uuid not null references auth.users(id) on delete cascade,
  id uuid not null default gen_random_uuid(),
  ticker text not null,
  action text not null,
  bias text not null,
  confidence_score integer not null check (confidence_score between 0 and 100),
  price_at_forecast numeric not null,
  created_at timestamptz not null default now(),
  return_1d numeric,
  return_5d numeric,
  evaluated_1d boolean not null default false,
  evaluated_5d boolean not null default false,
  primary key (owner_id, id)
);

create table if not exists public.alert_events (
  owner_id uuid not null references auth.users(id) on delete cascade,
  id uuid not null,
  type text not null,
  severity text not null,
  ticker text,
  affected_tickers text[] not null default '{}',
  title text not null,
  message text not null,
  why_it_matters text not null,
  impact_score numeric not null,
  confidence_score integer not null check (confidence_score between 0 and 100),
  source text not null,
  created_at timestamptz not null default now(),
  read_at timestamptz,
  snoozed_until timestamptz,
  dedupe_key text not null,
  primary key (owner_id, id)
);

create table if not exists public.alert_settings (
  owner_id uuid not null references auth.users(id) on delete cascade,
  id text not null default 'default',
  settings jsonb not null,
  primary key (owner_id, id)
);

create table if not exists public.watchlist (
  owner_id uuid not null references auth.users(id) on delete cascade,
  ticker text not null,
  notes text,
  primary key (owner_id, ticker)
);

create table if not exists public.push_subscriptions (
  owner_id uuid not null references auth.users(id) on delete cascade,
  id text not null,
  endpoint text not null,
  keys jsonb not null,
  created_at timestamptz not null default now(),
  primary key (owner_id, id),
  unique (owner_id, endpoint)
);

create index if not exists news_articles_published_at_idx
  on public.news_articles (owner_id, published_at desc);
create index if not exists news_articles_ticker_idx
  on public.news_articles using gin (affected_tickers);
create index if not exists forecast_snapshots_ticker_created_idx
  on public.forecast_snapshots (owner_id, ticker, created_at desc);
create index if not exists alert_events_created_at_idx
  on public.alert_events (owner_id, created_at desc);
create index if not exists alert_events_dedupe_idx
  on public.alert_events (owner_id, dedupe_key, created_at desc);

alter table public.portfolio_holdings enable row level security;
alter table public.news_articles enable row level security;
alter table public.recommendations enable row level security;
alter table public.forecast_snapshots enable row level security;
alter table public.alert_events enable row level security;
alter table public.alert_settings enable row level security;
alter table public.watchlist enable row level security;
alter table public.push_subscriptions enable row level security;

do $$
declare table_name text;
begin
  foreach table_name in array array[
    'portfolio_holdings', 'news_articles', 'recommendations', 'forecast_snapshots',
    'alert_events', 'alert_settings', 'watchlist', 'push_subscriptions'
  ] loop
    execute format('drop policy if exists owner_all on public.%I', table_name);
    execute format(
      'create policy owner_all on public.%I for all using (owner_id = auth.uid()) with check (owner_id = auth.uid())',
      table_name
    );
  end loop;
end
$$;
