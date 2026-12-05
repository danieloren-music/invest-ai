"use client";

import { useEffect, useRef, useState } from "react";
import {
  ColorType,
  createChart,
  CrosshairMode,
  type IChartApi,
  type UTCTimestamp
} from "lightweight-charts";
import type { Candle, Timeframe } from "@/lib/types";
import { api } from "@/lib/api";
import { useTheme } from "@/components/ThemeProvider";

const timeframes: Timeframe[] = ["1D", "5D", "1M", "6M", "1Y"];

export default function StockChart({ ticker }: { ticker: string }) {
  const { theme } = useTheme();
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const [timeframe, setTimeframe] = useState<Timeframe>("1M");
  const [candles, setCandles] = useState<Candle[]>([]);
  const [showAverages, setShowAverages] = useState(true);
  const [showRsi, setShowRsi] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    api.history(ticker, timeframe)
      .then((data) => {
        if (active) {
          setCandles(data);
          setError("");
        }
      })
      .catch((reason: Error) => active && setError(reason.message));
    return () => {
      active = false;
    };
  }, [ticker, timeframe]);

  useEffect(() => {
    if (!containerRef.current || candles.length === 0) return;
    const chart = createChart(containerRef.current, {
      height: 300,
      layout: {
        background: {
          type: ColorType.Solid,
          color: theme === "dark" ? "#111B2B" : "#FFFFFF"
        },
        textColor: theme === "dark" ? "#9AAAC0" : "#64748B"
      },
      grid: {
        vertLines: { color: theme === "dark" ? "#263449" : "#F1F5F9" },
        horzLines: { color: theme === "dark" ? "#263449" : "#F1F5F9" }
      },
      crosshair: { mode: CrosshairMode.Normal },
      rightPriceScale: { borderColor: theme === "dark" ? "#334155" : "#E2E8F0" },
      timeScale: {
        borderColor: theme === "dark" ? "#334155" : "#E2E8F0",
        timeVisible: timeframe === "1D" || timeframe === "5D"
      }
    });
    chartRef.current = chart;
    const price = chart.addCandlestickSeries({
      upColor: "#10B981",
      downColor: "#F43F5E",
      borderUpColor: "#10B981",
      borderDownColor: "#F43F5E",
      wickUpColor: "#10B981",
      wickDownColor: "#F43F5E"
    });
    price.setData(candles.map((item) => ({
      time: item.time as UTCTimestamp,
      open: item.open,
      high: item.high,
      low: item.low,
      close: item.close
    })));
    if (showAverages) {
      const sma20 = chart.addLineSeries({ color: "#E11D48", lineWidth: 2, priceLineVisible: false });
      sma20.setData(candles.filter((item) => item.sma20 !== null).map((item) => ({
        time: item.time as UTCTimestamp,
        value: item.sma20 as number
      })));
      const sma50 = chart.addLineSeries({ color: "#94A3B8", lineWidth: 2, priceLineVisible: false });
      sma50.setData(candles.filter((item) => item.sma50 !== null).map((item) => ({
        time: item.time as UTCTimestamp,
        value: item.sma50 as number
      })));
    }
    const volume = chart.addHistogramSeries({
      priceFormat: { type: "volume" },
      priceScaleId: "",
      lastValueVisible: false,
      priceLineVisible: false
    });
    volume.priceScale().applyOptions({ scaleMargins: { top: 0.82, bottom: 0 } });
    volume.setData(candles.map((item) => ({
      time: item.time as UTCTimestamp,
      value: item.volume,
      color: item.close >= item.open ? "rgba(16,185,129,.22)" : "rgba(244,63,94,.22)"
    })));
    chart.timeScale().fitContent();
    const resize = new ResizeObserver((entries) => {
      if (entries[0]) chart.applyOptions({ width: entries[0].contentRect.width });
    });
    resize.observe(containerRef.current);
    return () => {
      resize.disconnect();
      chart.remove();
      chartRef.current = null;
    };
  }, [candles, showAverages, theme, timeframe]);

  const latest = candles.at(-1);
  return (
    <section className="card overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-100 px-5 py-4">
        <div>
          <h2 className="text-base font-semibold text-ink">{ticker} price action</h2>
          <p className="mt-1 text-xs text-slate-500">{candles.some((item) => item.is_demo) ? "Simulated fallback data — not live market prices" : "Candles, volume and trend context"}</p>
        </div>
        <div className="flex items-center gap-1 rounded-lg bg-slate-100 p-1">
          {timeframes.map((period) => (
            <button key={period} onClick={() => setTimeframe(period)}
              className={`rounded-md px-2.5 py-1.5 text-xs font-medium ${timeframe === period ? "bg-white text-rose shadow-sm" : "text-slate-500 hover:text-ink"}`}>
              {period}
            </button>
          ))}
        </div>
      </div>
      <div className="flex items-center gap-4 px-5 pt-4 text-xs text-slate-500">
        <span className="font-semibold text-rose">Price</span>
        {showAverages && <><span><i className="mr-1 inline-block h-0.5 w-3 bg-rose-600" />SMA 20</span><span><i className="mr-1 inline-block h-0.5 w-3 bg-slate-400" />SMA 50</span></>}
        <button className="ml-auto hover:text-ink" onClick={() => setShowAverages((value) => !value)}>
          {showAverages ? "Hide" : "Show"} averages
        </button>
        <button className="hover:text-ink" onClick={() => setShowRsi((value) => !value)}>
          RSI {showRsi ? "on" : "off"}
        </button>
      </div>
      <div ref={containerRef} className="w-full px-1" />
      {error && <p className="px-5 pb-3 text-xs text-rose-600">{error}</p>}
      <div className="grid grid-cols-3 gap-3 border-t border-slate-100 px-5 py-4 text-sm">
        {showRsi && <Metric label="RSI (14)" value={latest?.rsi14?.toFixed(1) ?? "—"} />}
        <Metric label="SMA (20)" value={latest?.sma20 ? `$${latest.sma20.toFixed(2)}` : "—"} />
        <Metric label="SMA (50)" value={latest?.sma50 ? `$${latest.sma50.toFixed(2)}` : "—"} />
      </div>
    </section>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return <div><p className="text-[11px] text-slate-500">{label}</p><p className="mt-1 font-semibold text-ink">{value}</p></div>;
}
