// search-first: skip=项目专用 Tauri 命令封装，无复用库

import { invoke } from "@tauri-apps/api/core";
import { listen, type UnlistenFn } from "@tauri-apps/api/event";
import type { OpResult, SkillList, Snapshot } from "./types";

export const api = {
  snapshot: () => invoke<Snapshot>("get_snapshot"),
  skills: () => invoke<SkillList>("get_skills"),
  renameSkill: (oldSlug: string, newSlug: string) =>
    invoke<OpResult>("rename_skill", { oldSlug, newSlug }),
  deleteSkill: (slug: string) => invoke<OpResult>("delete_skill", { slug }),
  deleteServer: (name: string) => invoke<OpResult>("delete_server", { name }),
  setExpanded: (expanded: boolean) => invoke<void>("set_expanded", { expanded }),
  hide: () => invoke<void>("hide_window"),
  quit: () => invoke<void>("quit_app"),
  openUrl: (url: string) => invoke<void>("open_url", { url }),
  getLang: () => invoke<string>("get_lang"),
  setLang: (lang: string) => invoke<string>("set_lang", { lang }),
  updatePanel: (kind: string) => invoke<void>("update_panel", { kind }),
  checkUpdate: () => invoke<string>("check_update"),
};

export function onActivity(handler: () => void): Promise<UnlistenFn> {
  return listen("mcptoon://activity", handler);
}

export function onFooter(handler: () => void): Promise<UnlistenFn> {
  return listen("mcptoon://footer", handler);
}
