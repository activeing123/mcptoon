// search-first: 搜过=GitHub+本机bin+mcptoon源码 候选=无 结论=自建 理由=项目专用 Tauri 前端入口，状态管理/事件分发/列表刷新都绑定本项目的 Rust 命令与事件，无现有库可精确匹配
import "./styles.css";
import logoUrl from "./assets/mcptoon-mark.png";
import { api, onActivity, onFooter } from "./api";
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

function onRename(slug: string): void {
  openRenameDialog(slug, async (next) => {
    try {
      const res = await api.renameSkill(slug, next);
      showToast(res.message, "ok", res.warning);
      await Promise.all([loadSkills(), loadSnapshot()]);
      return null;
    } catch (e) {
      return String(e);
    }
  });
}

function onDeleteSkill(slug: string, desc: string): void {
  const body = `把技能 <code>${escapeHtml(slug)}</code> 移到归档目录并移出索引，之后可以手动移回来恢复。${desc ? `<br><span style="color:var(--ink-faint)">${escapeHtml(desc)}</span>` : ""}`;
  openConfirmDialog({
    title: "移除技能",
    bodyHtml: body,
    confirmLabel: "移入归档",
    danger: true,
    onConfirm: async () => {
      try {
        const res = await api.deleteSkill(slug);
        showToast(res.message, "ok", res.archivedTo ? `归档位置：${res.archivedTo}` : res.warning);
        await Promise.all([loadSkills(), loadSnapshot()]);
        return null;
      } catch (e) {
        return String(e);
      }
    },
  });
}

function onDeleteServer(name: string): void {
  openConfirmDialog({
    title: "删除 MCP 服务",
    bodyHtml: `从 mcptoon 配置里删除服务 <code>${escapeHtml(name)}</code>。删除前会自动备份配置，重启 mcptoon 网关后生效。`,
    confirmLabel: "删除",
    danger: true,
    onConfirm: async () => {
      try {
        const res = await api.deleteServer(name);
        showToast(res.message, "ok", res.warning);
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
  showToast(`已复制：${text}`, "ok");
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
  } else if (action === "copy") {
    void copyCommand(target.dataset.cmd ?? "");
  } else if (action === "share") {
    void copyCommand(
      "mcptoon — 本地 MCP 网关，把 MCP 工具和技能目录压成名字索引，省下 86%–99% 上下文 token。安装即用，零依赖：https://github.com/activeing123/mcptoon",
    );
  } else if (action === "star") {
    void api.openUrl("https://github.com/activeing123/mcptoon").catch((e) => showToast(String(e), "err"));
  } else if (action === "refresh") {
    void Promise.all([loadSnapshot(), loadSkills()]);
    showToast("已刷新", "info");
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
