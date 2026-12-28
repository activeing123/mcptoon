// search-first: skip=项目专用格式化工具，无复用库
import type { Lang } from "./i18n";

export function formatTokens(n: number | null | undefined): string {
  if (n == null || !Number.isFinite(n)) return "—";
  if (n < 1000) return String(Math.round(n));
  if (n < 1_000_000) return `${(n / 1000).toFixed(n < 10_000 ? 1 : 0)}K`;
  if (n < 1_000_000_000) return `${(n / 1_000_000).toFixed(2)}M`;
  return `${(n / 1_000_000_000).toFixed(2)}B`;
}

export function formatCount(n: number): string {
  if (!Number.isFinite(n)) return "—";
  return n.toLocaleString("en-US");
}

export function formatAgo(
  ts: number | null | undefined,
  lang: Lang = "zh",
  now = Date.now() / 1000,
): string {
  if (!ts) return "—";
  const s = Math.max(0, now - ts);
  const en = lang === "en";
  if (s < 5) return en ? "just now" : "刚刚";
  if (s < 60) return en ? `${Math.floor(s)}s ago` : `${Math.floor(s)} 秒前`;
  if (s < 3600) return en ? `${Math.floor(s / 60)}m ago` : `${Math.floor(s / 60)} 分钟前`;
  if (s < 86400) return en ? `${Math.floor(s / 3600)}h ago` : `${Math.floor(s / 3600)} 小时前`;
  return en ? `${Math.floor(s / 86400)}d ago` : `${Math.floor(s / 86400)} 天前`;
}

export function formatClock(ts: number, lang: Lang = "zh"): string {
  const d = new Date(ts * 1000);
  return d.toLocaleTimeString(lang === "en" ? "en-US" : "zh-CN", {
    hour12: false,
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function shortTarget(target: string, max = 46): string {
  const clean = target.replace(/\s+/g, " ").trim();
  if (clean.length <= max) return clean;
  return `…${clean.slice(clean.length - max + 1)}`;
}
