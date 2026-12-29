// search-first: skip=项目专用前端类型定义，无复用库

export interface Footer {
  servers: number;
  tools: number;
  tokens_full: number;
  tokens_slim: number;
  name_index_tokens: number;
  tokens_saved: number;
  savings_pct: number;
  gateway_tokens: number;
  gateway_saved: number;
  gateway_pct: number;
  token_caliber: string;
  calls_recorded: number;
  skills: number;
  skills_tokens_full: number;
  skills_pointer_tokens: number;
  delivery_mode: string;
  mcptoon_version: string;
  note: string | null;
  cache_age_seconds: number | null;
  servers_uncached: number | null;
  update?: {
    available: boolean;
    latest: string;
    cli?: boolean;
    panel?: boolean;
    version?: string;
    checked_at?: number | null;
  };
}

export interface ServerInfo {
  name: string;
  transport: string;
  target: string;
}

export interface ActivityEntry {
  ts: number;
  host: string | null;
  server: string;
  tool: string;
  ok: boolean;
  tokens: number;
}

export interface Snapshot {
  generatedAt: number;
  footer: Footer | null;
  footerAgeSeconds: number | null;
  servers: ServerInfo[];
  skillsCount: number;
  skillsReal: number;
  activity: ActivityEntry[];
  activityTotal: number;
  todayCalls: number;
  todayTokens: number;
  todayErrors: number;
  lastActivityTs: number | null;
  mode: string;
  version: string;
}

export interface SkillRow {
  slug: string;
  name: string;
  desc: string;
  aliasOf: string;
  root: string;
  uses: number;
  last: string;
}

export interface SkillList {
  skills: SkillRow[];
  warnings: number;
}

export interface OpResult {
  message: string;
  archivedTo: string | null;
  warning: string | null;
}
