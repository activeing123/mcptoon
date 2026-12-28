// search-first: 搜过=GitHub+本机bin+mcptoon源码 候选=无 结论=自建 理由=项目内专用的原生 DOM 弹窗与提示条，依赖本项目的 escapeHtml 与 Tauri 交互，无现有库可精确匹配
import { escapeHtml } from "./render";
import { strings, type Lang } from "../i18n";

function mountOverlay(html: string): { overlay: HTMLDivElement; close: () => void } {
  const overlay = document.createElement("div");
  overlay.className = "overlay";
  overlay.innerHTML = html;
  const host = document.getElementById("app") ?? document.body;
  host.appendChild(overlay);
  const close = () => overlay.remove();
  overlay.addEventListener("mousedown", (e) => {
    if (e.target === overlay) close();
  });
  return { overlay, close };
}

export function openRenameDialog(
  oldSlug: string,
  onSubmit: (newSlug: string) => Promise<string | null>,
  lang: Lang,
): void {
  const str = strings(lang);
  const { overlay, close } = mountOverlay(`
    <div class="dialog" role="dialog" aria-modal="true">
      <h3>${str.renameDialogTitle}</h3>
      <p>${str.renameDialogBody(escapeHtml(oldSlug))}</p>
      <input id="rename-input" type="text" value="${escapeHtml(oldSlug)}" autocomplete="off" spellcheck="false" />
      <div class="error" id="rename-error"></div>
      <div class="btns">
        <button class="btn" data-role="cancel">${str.cancel}</button>
        <button class="btn primary" data-role="ok">${str.save}</button>
      </div>
    </div>`);
  const input = overlay.querySelector<HTMLInputElement>("#rename-input")!;
  const error = overlay.querySelector<HTMLElement>("#rename-error")!;
  const okBtn = overlay.querySelector<HTMLButtonElement>('[data-role="ok"]')!;
  const cancelBtn = overlay.querySelector<HTMLButtonElement>('[data-role="cancel"]')!;
  input.focus();
  input.select();

  const submit = async () => {
    const value = input.value.trim();
    if (!value) {
      error.textContent = "请输入新名称";
      return;
    }
    if (value === oldSlug) {
      close();
      return;
    }
    okBtn.disabled = true;
    cancelBtn.disabled = true;
    error.textContent = "";
    try {
      const err = await onSubmit(value);
      if (err) {
        error.textContent = err;
        okBtn.disabled = false;
        cancelBtn.disabled = false;
      } else {
        close();
      }
    } catch (e) {
      error.textContent = String(e);
      okBtn.disabled = false;
      cancelBtn.disabled = false;
    }
  };

  okBtn.addEventListener("click", submit);
  cancelBtn.addEventListener("click", close);
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") void submit();
    if (e.key === "Escape") close();
  });
}

export function openConfirmDialog(opts: {
  title: string;
  bodyHtml: string;
  confirmLabel: string;
  danger?: boolean;
  lang: Lang;
  onConfirm: () => Promise<string | null>;
}): void {
  const str = strings(opts.lang);
  const { overlay, close } = mountOverlay(`
    <div class="dialog" role="dialog" aria-modal="true">
      <h3>${escapeHtml(opts.title)}</h3>
      <p>${opts.bodyHtml}</p>
      <div class="error" id="confirm-error"></div>
      <div class="btns">
        <button class="btn" data-role="cancel">${str.cancel}</button>
        <button class="btn ${opts.danger ? "danger" : "primary"}" data-role="ok">${escapeHtml(opts.confirmLabel)}</button>
      </div>
    </div>`);
  const error = overlay.querySelector<HTMLElement>("#confirm-error")!;
  const okBtn = overlay.querySelector<HTMLButtonElement>('[data-role="ok"]')!;
  const cancelBtn = overlay.querySelector<HTMLButtonElement>('[data-role="cancel"]')!;
  okBtn.focus();

  okBtn.addEventListener("click", async () => {
    okBtn.disabled = true;
    cancelBtn.disabled = true;
    error.textContent = "";
    try {
      const err = await opts.onConfirm();
      if (err) {
        error.textContent = err;
        okBtn.disabled = false;
        cancelBtn.disabled = false;
      } else {
        close();
      }
    } catch (e) {
      error.textContent = String(e);
      okBtn.disabled = false;
      cancelBtn.disabled = false;
    }
  });
  cancelBtn.addEventListener("click", close);
  overlay.addEventListener("keydown", (e) => {
    if (e.key === "Escape") close();
  });
}

export function showToast(message: string, kind: "ok" | "err" | "info" = "ok", note?: string | null): void {
  const host = document.getElementById("app") ?? document.body;
  let stack = host.querySelector<HTMLDivElement>(".toast-stack");
  if (!stack) {
    stack = document.createElement("div");
    stack.className = "toast-stack";
    host.appendChild(stack);
  }
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.innerHTML = `<div>${escapeHtml(message)}</div>${note ? `<div class="t-note">${escapeHtml(note)}</div>` : ""}`;
  stack.appendChild(el);
  window.setTimeout(() => el.remove(), 5200);
}
