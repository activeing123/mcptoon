// search-first: 搜过=无 候选=无 结论=自建 理由=项目专用界面渲染逻辑，无复用库
import { formatAgo, formatClock, formatCount, formatTokens, shortTarget } from "../format";
import { icons } from "../icons";
import { strings, type Lang, type Strings } from "../i18n";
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
  lang: Lang;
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

function updateChip(u: Footer["update"], str: Strings): string {
  if (!u?.available || !u.latest) return "";
  const kind = u.cli ? "cli" : "panel";
  return `<button class="update-chip" data-action="update" data-kind="${kind}" title="${escapeHtml(str.updateTitle(u.latest))}">${escapeHtml(str.updateChip(u.latest))}</button>`;
}

function versionRow(u: Footer["update"] | null | undefined, str: Strings, lang: Lang): string {
  const current = `v${u?.version || "—"}`;
  const available = !!(u?.available && u.latest);
  const ago = u?.checked_at ? str.lastChecked(formatAgo(u.checked_at, lang)) : str.neverChecked;
  const status = available ? str.updateAvailable(u.latest) : ago;
  const action = available
    ? `<button class="v-btn primary" data-action="update" data-kind="${u!.cli ? "cli" : "panel"}">${escapeHtml(str.updateNow)}</button>`
    : `<button class="v-btn" data-action="check-update" title="${escapeHtml(str.checkUpdateTitle)}">${escapeHtml(str.checkNow)}</button>`;
  return `<div class="version-row" title="${escapeHtml(str.versionTitle)}">
    <span class="v-cur">${escapeHtml(current)}</span>
    <span class="v-status${available ? " fresh" : ""}">${escapeHtml(status)}</span>
    <span class="v-spacer"></span>
    ${action}
  </div>`;
}

export function renderCapsule(s: Snapshot | null, logo: string, lang: Lang): string {
  const str = strings(lang);
  const f = s?.footer ?? null;
  const live = liveState(s);
  const saved = f ? str.saved(formatTokens(cumulativeSaved(f))) : str.savedEmpty;
  const calls = f ? str.calls(formatCount(f.calls_recorded)) : str.waiting;
  return `
  <div class="glass capsule">
    <img class="logo" src="${logo}" alt="mcptoon" data-tauri-drag-region />
    <div class="main" data-tauri-drag-region>
      <div class="topline" data-tauri-drag-region>
        <span class="live-dot ${live ? "" : "idle"}"></span>
        <span>MCPTOON · ${s?.mode ? escapeHtml(s.mode.toUpperCase()) : str.running}</span>
        ${updateChip(f?.update, str)}
      </div>
      <div class="big" data-tauri-drag-region>
        <strong data-bind="saved" data-value="${f ? cumulativeSaved(f) : 0}">${saved}</strong>
        <span>tokens · ${calls}</span>
      </div>
    </div>
    <div class="actions">
      <button class="icon-btn" data-action="expand" title="${str.expandTitle}">${icons.chevronUp}</button>
      <button class="icon-btn" data-action="close" title="${str.hideTrayTitle}">${icons.x}</button>
    </div>
  </div>`;
}

function renderActivity(s: Snapshot | null, lang: Lang): string {
  const str = strings(lang);
  if (!s) return `<div class="empty">${str.reading}</div>`;
  const hint = `<div class="section-hint">
    <span>${str.recentCalls(formatCount(s.todayCalls), formatTokens(s.todayTokens))}</span>
    <span>${s.todayErrors > 0 ? str.failed(String(s.todayErrors)) : str.allOk}</span>
  </div>`;
  if (s.activity.length === 0) {
    return hint + `<div class="empty">${str.noActivity}</div>`;
  }
  const rows = s.activity
    .map((e) => {
      const title = `<span>${escapeHtml(e.server)}</span> <span class="muted">/</span> <span>${escapeHtml(e.tool)}</span>`;
      const host = e.host ? escapeHtml(e.host) : str.local;
      return `<div class="row">
        <span class="${e.ok ? "dot-ok" : "dot-err"}"></span>
        <div class="body">
          <div class="title">${title}</div>
          <div class="meta">${host} · ${formatAgo(e.ts, lang)}</div>
        </div>
        <div class="right">
          <span class="tok">${formatTokens(e.tokens)} tok</span>
          <span>${formatClock(e.ts, lang)}</span>
        </div>
      </div>`;
    })
    .join("");
  return hint + rows;
}

function renderSkills(state: ViewState): string {
  const str = strings(state.lang);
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
    <span>${str.showing(formatCount(filtered.length), formatCount(state.skills.length))}${state.skillWarnings ? str.warnings(String(state.skillWarnings)) : ""}</span>
    <span>${str.renameHint}</span>
  </div>`;
  const search = `<div class="search">
    ${icons.search}
    <input id="skill-search" type="text" placeholder="${str.searchPlaceholder}" value="${escapeHtml(state.query)}" autocomplete="off" spellcheck="false" />
  </div>`;
  if (filtered.length === 0) {
    return search + hint + `<div class="empty">${str.noMatch}</div>`;
  }
  const rows = filtered
    .slice(0, 400)
    .map((s) => {
      const badge = s.aliasOf
        ? `<span class="badge alias">${str.alias(escapeHtml(s.aliasOf))}</span>`
        : "";
      const uses = s.uses > 0 ? str.uses(formatCount(s.uses)) : str.unused;
      return `<div class="row">
        <div class="body">
          <div class="title">${escapeHtml(s.slug)} ${badge}</div>
          <div class="meta">${escapeHtml(s.desc || str.noDesc)}</div>
        </div>
        <div class="right"><span class="tok">${uses}</span><span>${s.last ? escapeHtml(s.last.slice(5)) : "—"}</span></div>
        <div class="row-actions">
          <button class="icon-btn" data-action="rename-skill" data-slug="${escapeHtml(s.slug)}" title="${str.renameTitle}">${icons.pencil}</button>
          <button class="icon-btn danger" data-action="delete-skill" data-slug="${escapeHtml(s.slug)}" data-desc="${escapeHtml(s.desc.slice(0, 80))}" title="${str.removeSkillTitle}">${icons.trash}</button>
        </div>
      </div>`;
    })
    .join("");
  const more = filtered.length > 400 ? `<div class="empty">${str.first400}</div>` : "";
  return search + hint + rows + more;
}

function renderServers(state: ViewState): string {
  const str = strings(state.lang);
  const servers = state.snapshot?.servers ?? [];
  const hint = `<div class="section-hint">
    <span>${str.serversHint(formatCount(servers.length))}</span>
    <span>${str.restartHint}</span>
  </div>`;
  if (servers.length === 0) {
    return hint + `<div class="empty">${str.noServers}</div>`;
  }
  const rows = servers
    .map(
      (s) => `<div class="row">
        <div class="body">
          <div class="title">${escapeHtml(s.name)} <span class="badge ${s.transport === "http" ? "http" : "stdio"}">${escapeHtml(s.transport)}</span></div>
          <div class="meta"><code>${escapeHtml(shortTarget(s.target, 60))}</code></div>
        </div>
        <div class="row-actions" style="opacity:1">
          <button class="icon-btn danger" data-action="delete-server" data-name="${escapeHtml(s.name)}" title="${str.deleteServerTitle}">${icons.trash}</button>
        </div>
      </div>`,
    )
    .join("");
  return hint + rows;
}

function renderUsage(state: ViewState): string {
  const lang = state.lang;
  const str = strings(lang);
  const intro = `<div class="guide">
    <div class="guide-title">${icons.spark} ${str.usageIntroTitle}</div>
    <p>${str.usageIntro}</p>
  </div>`;
  const promo = `<div class="promo">
    <div class="promo-text">
      <div class="promo-title">${icons.star} ${str.promoTitle}</div>
      <p>${str.promoText}</p>
    </div>
    <div class="promo-actions">
      <button class="promo-btn" data-action="share">${icons.copy}<span>${str.copyPromo}</span></button>
      <button class="promo-btn star" data-action="star">${icons.star}<span>${str.star}</span></button>
    </div>
  </div>`;
  const rows = str.cmds
    .map(
      (c) => `<div class="cmd">
        <div class="cmd-body"><code>${escapeHtml(c.cmd)}</code><span>${escapeHtml(c.desc)}</span></div>
        <button class="icon-btn" data-action="copy" data-cmd="${escapeHtml(c.cmd)}" title="${str.copyCmdTitle}">${icons.copy}</button>
      </div>`,
    )
    .join("");
  const audit = `<div class="guide">
    <div class="guide-title">${icons.check} ${str.auditTitle}</div>
    <p>${str.auditText}</p>
  </div>`;
  return (
    versionRow(state.snapshot?.footer?.update, str, lang) +
    intro +
    promo +
    `<div class="section-hint"><span>${str.cmdsHint}</span><span>${str.cmdsHintRight}</span></div>` +
    rows +
    audit
  );
}

function renderTiles(s: Snapshot | null, lang: Lang): string {
  const str = strings(lang);
  const f = s?.footer ?? null;
  const tools = f ? formatCount(f.tools) : "—";
  const servers = f ? formatCount(f.servers) : "—";
  const skills = formatCount(s?.skillsCount ?? 0);
  const calls = s ? formatCount(s.todayCalls) : "—";
  const todayTok = s ? formatTokens(s.todayTokens) : "—";
  return `<div class="tiles">
    <div class="tile">
      <div class="k">${icons.plug} ${str.tools}</div>
      <div class="v">${tools}<small>${str.serversUnit(servers)}</small></div>
    </div>
    <div class="tile">
      <div class="k">${icons.book} ${str.skills}</div>
      <div class="v">${skills}<small>${str.skillsUnit}</small></div>
    </div>
    <div class="tile">
      <div class="k">${icons.bolt} ${str.todayCalls}</div>
      <div class="v">${calls}<small>${todayTok} tok</small></div>
    </div>
  </div>`;
}

export function renderPanel(state: ViewState): string {
  const str = strings(state.lang);
  const s = state.snapshot;
  const f = s?.footer ?? null;
  const live = liveState(s);
  const tabs: { id: Tab; label: string; count?: string }[] = [
    { id: "activity", label: str.tabActivity, count: formatCount(s?.todayCalls ?? 0) },
    { id: "skills", label: str.tabSkills, count: formatCount(state.skills.length) },
    { id: "servers", label: "MCP", count: formatCount(s?.servers.length ?? 0) },
    { id: "usage", label: str.tabUsage },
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
  else if (state.tab === "usage") body = renderUsage(state);
  else body = renderActivity(s, state.lang);

  const hero = `<div class="hero">
    <div>
      <div class="label"><span class="live-dot ${live ? "" : "idle"}"></span> ${str.heroLabel}</div>
      <div class="value" data-bind="saved" data-value="${f ? cumulativeSaved(f) : 0}">${f ? str.saved(formatTokens(cumulativeSaved(f))) : str.savedEmpty}</div>
      <div class="sub">${f ? str.heroSub(formatCount(f.calls_recorded), escapeHtml(f.token_caliber)) : str.waiting}</div>
    </div>
    <div class="side">
      <div class="rate">${f ? formatTokens(perTurnSaved(f)) : "—"}</div>
      <div class="rate-label">${str.perTurn}</div>
    </div>
  </div>`;

  return `<div class="glass panel">
    <div class="header" data-tauri-drag-region>
      <img class="logo" src="${state.logo}" alt="mcptoon" data-tauri-drag-region />
      <div class="titles" data-tauri-drag-region>
        <span class="brand">mcptoon<span>v${escapeHtml(s?.version || "—")}</span></span>
        <span class="pill">${escapeHtml((s?.mode || "serve").toUpperCase())}</span>
      </div>
      <button class="icon-btn lang-btn" data-action="lang" title="${str.langTitle}">${str.langSwitch}</button>
      <button class="icon-btn" data-action="refresh" title="${str.refreshTitle}">${icons.refresh}</button>
      <button class="icon-btn" data-action="collapse" title="${str.collapseTitle}">${icons.chevronDown}</button>
      <button class="icon-btn" data-action="close" title="${str.closeTitle}">${icons.x}</button>
    </div>
    <div class="howto">
      <span class="howto-text">${icons.spark} ${str.howto}</span>
      <button class="howto-link" data-action="tab" data-tab="usage">${str.howtoLink}</button>
    </div>
    ${versionRow(f?.update, str, state.lang)}
    ${hero}
    ${renderTiles(s, state.lang)}
    <div class="tabs">${tabHtml}</div>
    <div class="content">${body}</div>
    <div class="footer">
      <span><kbd>Ctrl</kbd>+<kbd>Alt</kbd>+<kbd>M</kbd> ${str.footerKeys}</span>
      <span>${f && f.servers_uncached ? str.uncached(String(f.servers_uncached)) : str.synced}</span>
    </div>
  </div>`;
}

export function renderView(state: ViewState): string {
  const str = strings(state.lang);
  if (state.error) {
    return `<div class="glass capsule"><div class="main"><div class="topline"><span class="live-dot"></span><span>${str.connError}</span></div><div class="big"><span style="font-size:11px;word-break:break-all">${escapeHtml(state.error)}</span></div></div></div>`;
  }
  return state.expanded
    ? renderPanel(state)
    : renderCapsule(state.snapshot, state.logo, state.lang);
}
