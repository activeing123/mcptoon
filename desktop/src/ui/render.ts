// search-first: 搜过=无 候选=无 结论=自建 理由=项目专用界面渲染逻辑，无复用库
import { formatAgo, formatClock, formatCount, formatTokens, shortTarget } from "../format";
import { icons } from "../icons";
import type { Footer, SkillRow, Snapshot } from "../types";

export type Tab = "activity" | "skills" | "servers" | "usage";

export interface ViewState {
  logo: string;
  expanded: boolean;
  snapshot: Snapshot | null;
  skills: SkillRow[];
  skillWarnings: number;
  tab: Tab;
  query: string;
  error?: string;
}

export function escapeHtml(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function cumulativeSaved(f: Footer): number {
  return Math.max(0, f.calls_recorded * (f.tokens_full - f.gateway_tokens));
}

export function perTurnSaved(f: Footer): number {
  return Math.max(
    0,
    f.tokens_full + f.skills_tokens_full - (f.gateway_tokens + f.skills_pointer_tokens),
  );
}

function liveState(s: Snapshot | null): boolean {
  if (!s) return false;
  const now = Date.now() / 1000;
  const last = s.lastActivityTs ?? 0;
  return now - last < 120 || s.todayCalls > 0;
}

export function renderCapsule(s: Snapshot | null, logo: string): string {
  const f = s?.footer ?? null;
  const live = liveState(s);
  const saved = f ? `≈省 ${formatTokens(cumulativeSaved(f))}` : "≈省 —";
  const calls = f ? `${formatCount(f.calls_recorded)} 次调用` : "等待 mcptoon 数据";
  return `
  <div class="glass capsule">
    <img class="logo" src="${logo}" alt="mcptoon" data-tauri-drag-region />
    <div class="main" data-tauri-drag-region>
      <div class="topline" data-tauri-drag-region>
        <span class="live-dot ${live ? "" : "idle"}"></span>
        <span>MCPTOON · ${s?.mode ? escapeHtml(s.mode.toUpperCase()) : "运行中"}</span>
      </div>
      <div class="big" data-tauri-drag-region>
        <strong data-bind="saved" data-value="${f ? cumulativeSaved(f) : 0}">${saved}</strong>
        <span>tokens · ${calls}</span>
      </div>
    </div>
    <div class="actions">
      <button class="icon-btn" data-action="expand" title="展开面板">${icons.chevronUp}</button>
      <button class="icon-btn" data-action="close" title="隐藏到托盘（后台继续记录，Ctrl+Alt+M 唤起）">${icons.x}</button>
    </div>
  </div>`;
}

function renderActivity(s: Snapshot | null): string {
  if (!s) return `<div class="empty">正在读取活动记录…</div>`;
  const hint = `<div class="section-hint">
    <span>最近调用 · 今天 ${formatCount(s.todayCalls)} 次 · ${formatTokens(s.todayTokens)} tokens</span>
    <span>${s.todayErrors > 0 ? `${s.todayErrors} 次失败` : "全部成功"}</span>
  </div>`;
  if (s.activity.length === 0) {
    return hint + `<div class="empty">还没有调用记录。让助手调用一次 MCP 工具，这里会实时亮起来。</div>`;
  }
  const rows = s.activity
    .map((e) => {
      const title = `<span>${escapeHtml(e.server)}</span> <span class="muted">/</span> <span>${escapeHtml(e.tool)}</span>`;
      const host = e.host ? escapeHtml(e.host) : "本机";
      return `<div class="row">
        <span class="${e.ok ? "dot-ok" : "dot-err"}"></span>
        <div class="body">
          <div class="title">${title}</div>
          <div class="meta">${host} · ${formatAgo(e.ts)}</div>
        </div>
        <div class="right">
          <span class="tok">${formatTokens(e.tokens)} tok</span>
          <span>${formatClock(e.ts)}</span>
        </div>
      </div>`;
    })
    .join("");
  return hint + rows;
}

function renderSkills(state: ViewState): string {
  const q = state.query.trim().toLowerCase();
  const filtered = q
    ? state.skills.filter(
        (s) =>
          s.slug.toLowerCase().includes(q) ||
          s.name.toLowerCase().includes(q) ||
          s.desc.toLowerCase().includes(q),
      )
    : state.skills;
  const hint = `<div class="section-hint">
    <span>显示 ${formatCount(filtered.length)} / ${formatCount(state.skills.length)} 个技能${state.skillWarnings ? ` · ${state.skillWarnings} 条索引警告` : ""}</span>
    <span>改名会同步目录、SKILL.md 与索引</span>
  </div>`;
  const search = `<div class="search">
    ${icons.search}
    <input id="skill-search" type="text" placeholder="搜索技能名称或说明…" value="${escapeHtml(state.query)}" autocomplete="off" spellcheck="false" />
  </div>`;
  if (filtered.length === 0) {
    return search + hint + `<div class="empty">没有匹配的技能</div>`;
  }
  const rows = filtered
    .slice(0, 400)
    .map((s) => {
      const badge = s.aliasOf
        ? `<span class="badge alias">别名 → ${escapeHtml(s.aliasOf)}</span>`
        : "";
      const uses = s.uses > 0 ? `${formatCount(s.uses)} 次` : "未用";
      return `<div class="row">
        <div class="body">
          <div class="title">${escapeHtml(s.slug)} ${badge}</div>
          <div class="meta">${escapeHtml(s.desc || "（无说明）")}</div>
        </div>
        <div class="right"><span class="tok">${uses}</span><span>${s.last ? escapeHtml(s.last.slice(5)) : "—"}</span></div>
        <div class="row-actions">
          <button class="icon-btn" data-action="rename-skill" data-slug="${escapeHtml(s.slug)}" title="重命名">${icons.pencil}</button>
          <button class="icon-btn danger" data-action="delete-skill" data-slug="${escapeHtml(s.slug)}" data-desc="${escapeHtml(s.desc.slice(0, 80))}" title="移除（移入归档，可恢复）">${icons.trash}</button>
        </div>
      </div>`;
    })
    .join("");
  const more =
    filtered.length > 400 ? `<div class="empty">只显示前 400 个，输入关键词缩小范围</div>` : "";
  return search + hint + rows + more;
}

function renderServers(state: ViewState): string {
  const servers = state.snapshot?.servers ?? [];
  const hint = `<div class="section-hint">
    <span>${formatCount(servers.length)} 个 MCP 服务 · 删除前自动备份配置</span>
    <span>重启 mcptoon 网关后生效</span>
  </div>`;
  if (servers.length === 0) {
    return hint + `<div class="empty">没有配置 MCP 服务</div>`;
  }
  const rows = servers
    .map(
      (s) => `<div class="row">
        <div class="body">
          <div class="title">${escapeHtml(s.name)} <span class="badge ${s.transport === "http" ? "http" : "stdio"}">${escapeHtml(s.transport)}</span></div>
          <div class="meta"><code>${escapeHtml(shortTarget(s.target, 60))}</code></div>
        </div>
        <div class="row-actions" style="opacity:1">
          <button class="icon-btn danger" data-action="delete-server" data-name="${escapeHtml(s.name)}" title="删除 MCP 服务">${icons.trash}</button>
        </div>
      </div>`,
    )
    .join("");
  return hint + rows;
}

function renderUsage(): string {
  const cmds: { cmd: string; desc: string }[] = [
    { cmd: "/mcptoon", desc: "在 agent 对话里直接输入，查看用法与当前状态" },
    { cmd: 'mcptoon skills resolve "<任务一句话>"', desc: "按任务找最合适的技能，本地检索" },
    { cmd: "mcptoon skills list --usage", desc: "列出技能与使用次数" },
    { cmd: "mcptoon manifest", desc: "看现在暴露给 agent 的工具清单" },
    { cmd: "mcptoon call <server> <tool> key=value", desc: "手动调一个 MCP 工具" },
    { cmd: "mcptoon footer-facts", desc: "看本轮的节省回执" },
    { cmd: "mcptoon savings --json", desc: "累计节省估算的完整明细" },
    { cmd: "mcptoon report --json", desc: "本轮对比：工具与技能各占多少 tokens" },
    { cmd: "mcptoon activity --summary", desc: "调用统计（只保留最近 2000 条）" },
  ];
  const intro = `<div class="guide">
    <div class="guide-title">${icons.spark} 日常这样用</div>
    <p>装好技能并接好网关后，agent 会按需通过 mcptoon 查技能、找工具、调 MCP——不用刻意操作；在 Claude Code 里也可以直接输入 <code>/mcptoon</code>。这个面板负责看状态、改名、删除。</p>
  </div>`;
  const promo = `<div class="promo">
    <div class="promo-text">
      <div class="promo-title">${icons.star} 觉得好用？</div>
      <p>推荐给朋友，或给项目点个星。</p>
    </div>
    <div class="promo-actions">
      <button class="promo-btn" data-action="share">${icons.copy}<span>复制推荐语</span></button>
      <button class="promo-btn star" data-action="star">${icons.star}<span>点星</span></button>
    </div>
  </div>`;
  const rows = cmds
    .map(
      (c) => `<div class="cmd">
        <div class="cmd-body"><code>${escapeHtml(c.cmd)}</code><span>${escapeHtml(c.desc)}</span></div>
        <button class="icon-btn" data-action="copy" data-cmd="${escapeHtml(c.cmd)}" title="复制命令">${icons.copy}</button>
      </div>`,
    )
    .join("");
  const audit = `<div class="guide">
    <div class="guide-title">${icons.check} 省 token 的数字从哪来</div>
    <p>估算 = 调用次数 × 每轮省下 tokens（tiktoken cl100k_base）。原始记录在本机 <code>~/.cache/mcptoon/usage.json</code> 和 <code>activity.jsonl</code>，用上面最后三条命令可以复算。</p>
  </div>`;
  return intro + promo + `<div class="section-hint"><span>可复制的命令</span><span>点右侧图标复制</span></div>` + rows + audit;
}

function renderTiles(s: Snapshot | null): string {
  const f = s?.footer ?? null;
  const tools = f ? formatCount(f.tools) : "—";
  const servers = f ? formatCount(f.servers) : "—";
  const skills = formatCount(s?.skillsCount ?? 0);
  const calls = s ? formatCount(s.todayCalls) : "—";
  const todayTok = s ? formatTokens(s.todayTokens) : "—";
  return `<div class="tiles">
    <div class="tile">
      <div class="k">${icons.plug} 工具</div>
      <div class="v">${tools}<small>/ ${servers} 服务</small></div>
    </div>
    <div class="tile">
      <div class="k">${icons.book} 技能</div>
      <div class="v">${skills}<small>个</small></div>
    </div>
    <div class="tile">
      <div class="k">${icons.bolt} 今日调用</div>
      <div class="v">${calls}<small>${todayTok} tok</small></div>
    </div>
  </div>`;
}

export function renderPanel(state: ViewState): string {
  const s = state.snapshot;
  const f = s?.footer ?? null;
  const live = liveState(s);
  const tabs: { id: Tab; label: string; count?: string }[] = [
    { id: "activity", label: "实时活动", count: formatCount(s?.todayCalls ?? 0) },
    { id: "skills", label: "技能", count: formatCount(state.skills.length) },
    { id: "servers", label: "MCP", count: formatCount(s?.servers.length ?? 0) },
    { id: "usage", label: "用法" },
  ];
  const tabHtml = tabs
    .map(
      (t) =>
        `<button class="tab ${state.tab === t.id ? "active" : ""}" data-action="tab" data-tab="${t.id}">${t.label}${t.count ? `<span class="count">${t.count}</span>` : ""}</button>`,
    )
    .join("");

  let body: string;
  if (state.tab === "skills") body = renderSkills(state);
  else if (state.tab === "servers") body = renderServers(state);
  else if (state.tab === "usage") body = renderUsage();
  else body = renderActivity(s);

  const hero = `<div class="hero">
    <div>
      <div class="label"><span class="live-dot ${live ? "" : "idle"}"></span> 累计估算节省</div>
      <div class="value" data-bind="saved" data-value="${f ? cumulativeSaved(f) : 0}">${f ? `≈省 ${formatTokens(cumulativeSaved(f))}` : "≈省 —"}</div>
      <div class="sub">${f ? `${formatCount(f.calls_recorded)} 次调用 · ${escapeHtml(f.token_caliber)} · 估算值` : "等待 mcptoon 数据"}</div>
    </div>
    <div class="side">
      <div class="rate">${f ? formatTokens(perTurnSaved(f)) : "—"}</div>
      <div class="rate-label">每轮省下 tokens</div>
    </div>
  </div>`;

  return `<div class="glass panel">
    <div class="header" data-tauri-drag-region>
      <img class="logo" src="${state.logo}" alt="mcptoon" data-tauri-drag-region />
      <div class="titles" data-tauri-drag-region>
        <span class="brand">mcptoon<span>v${escapeHtml(s?.version || "—")}</span></span>
        <span class="pill">${escapeHtml((s?.mode || "serve").toUpperCase())}</span>
      </div>
      <button class="icon-btn" data-action="refresh" title="刷新">${icons.refresh}</button>
      <button class="icon-btn" data-action="collapse" title="收起为右下角胶囊">${icons.chevronDown}</button>
      <button class="icon-btn" data-action="close" title="隐藏到托盘（Ctrl+Alt+M 唤起）">${icons.x}</button>
    </div>
    <div class="howto">
      <span class="howto-text">${icons.spark} 装好技能并接好网关，agent 会按需调用 mcptoon · 不用刻意操作</span>
      <button class="howto-link" data-action="tab" data-tab="usage">用法 →</button>
    </div>
    ${hero}
    ${renderTiles(s)}
    <div class="tabs">${tabHtml}</div>
    <div class="content">${body}</div>
    <div class="footer">
      <span><kbd>Ctrl</kbd>+<kbd>Alt</kbd>+<kbd>M</kbd> 唤起 · × 隐藏到托盘</span>
      <span>${f && f.servers_uncached ? `${f.servers_uncached} 个服务未缓存` : "数据已同步"}</span>
    </div>
  </div>`;
}

export function renderView(state: ViewState): string {
  if (state.error) {
    return `<div class="glass capsule"><div class="main"><div class="topline"><span class="live-dot"></span><span>MCPTOON · 连接异常</span></div><div class="big"><span style="font-size:11px;word-break:break-all">${escapeHtml(state.error)}</span></div></div></div>`;
  }
  return state.expanded ? renderPanel(state) : renderCapsule(state.snapshot, state.logo);
}
