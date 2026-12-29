// search-first: 搜过=GitHub+本机bin+mcptoon源码 候选=无 结论=自建 理由=项目专用 Tauri 前端入口，状态管理/事件分发/列表刷新都绑定本项目的 Rust 命令与事件，无现有库可精确匹配
import "./styles.css";
import logoUrl from "./assets/mcptoon-mark.png";
import { api, onActivity, onFooter } from "./api";
import { strings, type Lang } from "./i18n";
import { openConfirmDialog, openRenameDialog, showToast } from "./ui/modals";
import { escapeHtml, renderView, type Tab, type ViewState } from "./ui/render";

const app = document.getElementById("app") as HTMLDivElement;
const view = document.createElement("div");
view.id = "view";
app.appendChild(view);

const state: ViewState = {
  logo: logoUrl,
  expanded: false,
  snapshot: null,
  skills: [],
  skillWarnings: 0,
  tab: "activity",
  query: "",
  lang: "zh",
};

function render(): void {
  const active = document.activeElement as HTMLInputElement | null;
  const searching = !!active && active.id === "skill-search";
  const caret = searching ? active!.selectionStart : null;
  view.innerHTML = renderView(state);
  if (searching) {
    const el = document.getElementById("skill-search") as HTMLInputElement | null;
    if (el) {
      el.focus();
      if (caret != null) el.setSelectionRange(caret, caret);
    }
  }
}

async function loadLang(): Promise<void> {
  try {
    const lang = await api.getLang();
    state.lang = lang === "en" ? "en" : "zh";
    render();
  } catch (e) {
    console.error("lang failed", e);
  }
}

async function loadSnapshot(): Promise<void> {
  try {
    state.snapshot = await api.snapshot();
    state.error = undefined;
    render();
  } catch (e) {
    console.error("snapshot failed", e);
    state.error = `snapshot: ${String(e)}`;
    render();
  }
}

async function loadSkills(): Promise<void> {
  try {
    const list = await api.skills();
    state.skills = list.skills;
    state.skillWarnings = list.warnings;
    state.error = undefined;
    render();
  } catch (e) {
    console.error("skills failed", e);
    state.error = `skills: ${String(e)}`;
    render();
  }
}

let pending: number | null = null;
function scheduleRefresh(): void {
  if (pending != null) window.clearTimeout(pending);
  pending = window.setTimeout(() => {
    pending = null;
    void loadSnapshot();
  }, 250);
}

async function setExpanded(expanded: boolean): Promise<void> {
  try {
    await api.setExpanded(expanded);
    state.expanded = expanded;
    render();
  } catch (e) {
    showToast(String(e), "err");
  }
}

async function toggleLang(): Promise<void> {
  const next: Lang = state.lang === "zh" ? "en" : "zh";
  try {
    const resolved = await api.setLang(next);
    state.lang = resolved === "en" ? "en" : "zh";
    render();
  } catch (e) {
    showToast(String(e), "err");
  }
}

function onRename(slug: string): void {
  openRenameDialog(
    slug,
    async (next) => {
      try {
        const res = await api.renameSkill(slug, next);
        const str = strings(state.lang);
        showToast(str.renamed(slug, next), "ok", res.warning);
        await Promise.all([loadSkills(), loadSnapshot()]);
        return null;
      } catch (e) {
        return String(e);
      }
    },
    state.lang,
  );
}

function onDeleteSkill(slug: string, desc: string): void {
  const str = strings(state.lang);
  openConfirmDialog({
    title: str.deleteSkillDialogTitle,
    bodyHtml: str.deleteSkillBody(escapeHtml(slug), escapeHtml(desc)),
    confirmLabel: str.moveToArchive,
    danger: true,
    lang: state.lang,
    onConfirm: async () => {
      try {
        const res = await api.deleteSkill(slug);
        showToast(
          str.removedSkill(slug),
          "ok",
          res.archivedTo ? str.archivedAt(res.archivedTo) : res.warning,
        );
        await Promise.all([loadSkills(), loadSnapshot()]);
        return null;
      } catch (e) {
        return String(e);
      }
    },
  });
}

function onDeleteServer(name: string): void {
  const str = strings(state.lang);
  openConfirmDialog({
    title: str.deleteServerDialogTitle,
    bodyHtml: str.deleteServerBody(escapeHtml(name)),
    confirmLabel: str.delete,
    danger: true,
    lang: state.lang,
    onConfirm: async () => {
      try {
        const res = await api.deleteServer(name);
        showToast(str.removedServer(name), "ok", res.warning);
        await loadSnapshot();
        return null;
      } catch (e) {
        return String(e);
      }
    },
  });
}

async function copyCommand(text: string): Promise<void> {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try {
      document.execCommand("copy");
    } finally {
      ta.remove();
    }
  }
  showToast(strings(state.lang).copied(text), "ok");
}

view.addEventListener("click", (event) => {
  const target = (event.target as HTMLElement).closest<HTMLElement>("[data-action]");
  if (!target) return;
  const action = target.dataset.action;
  if (action === "expand") {
    void setExpanded(true);
  } else if (action === "collapse") {
    void setExpanded(false);
  } else if (action === "close") {
    void api.hide();
  } else if (action === "lang") {
    void toggleLang();
  } else if (action === "update") {
    const kind = target.dataset.kind === "cli" ? "cli" : "panel";
    void api
      .updatePanel(kind)
      .then(() => showToast(strings(state.lang).updating, "info"))
      .catch((e) => showToast(String(e), "err"));
  } else if (action === "check-update") {
    const str = strings(state.lang);
    showToast(str.checking, "info");
    void api
      .checkUpdate()
      .then((raw) => {
        const res = JSON.parse(raw) as {
          error?: string | null;
          update_available?: boolean;
          cli_available?: boolean;
          cli_latest?: string | null;
          latest?: string | null;
        };
        return loadSnapshot().then(() => {
          if (res.cli_available || res.update_available) {
            showToast(str.updateFound((res.cli_available ? res.cli_latest : res.latest) || ""), "ok");
          } else if (res.error) {
            showToast(str.checkFailed(res.error), "err");
          } else {
            showToast(str.upToDate, "ok");
          }
        });
      })
      .catch((e) => showToast(String(e), "err"));
  } else if (action === "copy") {
    void copyCommand(target.dataset.cmd ?? "");
  } else if (action === "share") {
    void copyCommand(strings(state.lang).shareText);
  } else if (action === "star") {
    void api.openUrl("https://github.com/activeing123/mcptoon").catch((e) => showToast(String(e), "err"));
  } else if (action === "refresh") {
    void Promise.all([loadSnapshot(), loadSkills()]);
    showToast(strings(state.lang).refreshed, "info");
  } else if (action === "tab") {
    state.tab = (target.dataset.tab ?? "activity") as Tab;
    render();
  } else if (action === "rename-skill") {
    onRename(target.dataset.slug ?? "");
  } else if (action === "delete-skill") {
    onDeleteSkill(target.dataset.slug ?? "", target.dataset.desc ?? "");
  } else if (action === "delete-server") {
    onDeleteServer(target.dataset.name ?? "");
  }
});

view.addEventListener("input", (event) => {
  const el = event.target as HTMLElement;
  if (el.id === "skill-search") {
    state.query = (el as HTMLInputElement).value;
    render();
  }
});

view.addEventListener("keydown", (event) => {
  if ((event as KeyboardEvent).key === "Escape" && state.expanded) {
    void setExpanded(false);
  }
});

async function boot(): Promise<void> {
  render();
  await loadLang();
  try {
    await Promise.all([loadSnapshot(), loadSkills()]);
    await onActivity(scheduleRefresh);
    await onFooter(scheduleRefresh);
    window.setInterval(scheduleRefresh, 20_000);
  } catch (e) {
    state.error = String(e);
    render();
  }
}

void boot();
