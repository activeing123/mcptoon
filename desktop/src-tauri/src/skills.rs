// search-first: 搜过=本机bin+mcptoon源码 候选=无 结论=自建 理由=与 mcptoon 内部索引格式绑定的项目专用代码，无第三方库可直接复用
use serde_json::{json, Value};
use std::fs;
use std::path::{Path, PathBuf};

use crate::paths;
use crate::process;

#[derive(serde::Serialize, Clone, Debug)]
#[serde(rename_all = "camelCase")]
pub struct SkillRow {
    pub slug: String,
    pub name: String,
    pub desc: String,
    pub alias_of: String,
    pub root: String,
    pub uses: u64,
    pub last: String,
}

#[derive(serde::Serialize, Debug)]
#[serde(rename_all = "camelCase")]
pub struct SkillList {
    pub skills: Vec<SkillRow>,
    pub warnings: usize,
}

#[derive(serde::Serialize, Debug, Clone)]
#[serde(rename_all = "camelCase")]
pub struct OpResult {
    pub message: String,
    pub archived_to: Option<String>,
    pub warning: Option<String>,
}

#[derive(Clone)]
pub struct SkillStore {
    pub index: PathBuf,
    pub usage: PathBuf,
}

impl SkillStore {
    pub fn default_store() -> Self {
        Self {
            index: paths::skills_index_path(),
            usage: paths::skills_usage_path(),
        }
    }

    fn read_index(&self) -> Result<Value, String> {
        let raw = fs::read_to_string(&self.index)
            .map_err(|e| format!("读取技能索引失败 {}: {e}", self.index.display()))?;
        serde_json::from_str(&raw).map_err(|e| format!("解析技能索引失败: {e}"))
    }

    fn read_usage(&self) -> Value {
        fs::read_to_string(&self.usage)
            .ok()
            .and_then(|s| serde_json::from_str(&s).ok())
            .unwrap_or_else(|| json!({}))
    }

    pub fn list(&self) -> Result<SkillList, String> {
        let idx = self.read_index()?;
        let usage = self.read_usage();
        let arr = idx
            .get("skills")
            .and_then(|v| v.as_array())
            .cloned()
            .unwrap_or_default();
        let mut rows = Vec::with_capacity(arr.len());
        for s in arr {
            let slug = s.get("slug").and_then(|v| v.as_str()).unwrap_or("").to_string();
            if slug.is_empty() {
                continue;
            }
            let u = usage.get(&slug);
            let uses = u
                .and_then(|x| x.get("count"))
                .and_then(|v| v.as_u64())
                .unwrap_or(0);
            let last = u
                .and_then(|x| x.get("last"))
                .and_then(|v| v.as_str())
                .unwrap_or("")
                .to_string();
            rows.push(SkillRow {
                name: s
                    .get("name")
                    .and_then(|v| v.as_str())
                    .unwrap_or(&slug)
                    .to_string(),
                desc: s.get("desc").and_then(|v| v.as_str()).unwrap_or("").to_string(),
                alias_of: s
                    .get("alias_of")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .to_string(),
                root: s.get("root").and_then(|v| v.as_str()).unwrap_or("").to_string(),
                slug,
                uses,
                last,
            });
        }
        rows.sort_by(|a, b| {
            b.uses
                .cmp(&a.uses)
                .then_with(|| a.alias_of.is_empty().cmp(&b.alias_of.is_empty()))
                .then_with(|| a.slug.to_lowercase().cmp(&b.slug.to_lowercase()))
        });
        let warnings = idx
            .get("warnings")
            .and_then(|v| v.as_array())
            .map(|a| a.len())
            .unwrap_or(0);
        Ok(SkillList { skills: rows, warnings })
    }

    /// Returns (total entries, real skills without alias_of).
    pub fn counts(&self) -> Result<(usize, usize), String> {
        let idx = self.read_index()?;
        let arr = idx
            .get("skills")
            .and_then(|v| v.as_array())
            .cloned()
            .unwrap_or_default();
        let total = arr.len();
        let real = arr
            .iter()
            .filter(|s| {
                s.get("alias_of")
                    .and_then(|v| v.as_str())
                    .map(|a| a.is_empty())
                    .unwrap_or(true)
            })
            .count();
        Ok((total, real))
    }

    pub fn rename(&self, old_slug: &str, new_slug: &str) -> Result<OpResult, String> {
        let new_slug = new_slug.trim();
        validate_slug(new_slug)?;
        if new_slug == old_slug {
            return Err("新名称和旧名称相同".into());
        }
        let idx = self.read_index()?;
        let arr = idx
            .get("skills")
            .and_then(|v| v.as_array())
            .cloned()
            .unwrap_or_default();
        let entry = arr
            .iter()
            .find(|s| s.get("slug").and_then(|v| v.as_str()) == Some(old_slug))
            .ok_or_else(|| format!("索引里找不到技能 {old_slug}"))?;
        let root = entry.get("root").and_then(|v| v.as_str()).unwrap_or("");
        let (dir, _real_root) =
            locate_skill(root, old_slug).ok_or_else(|| format!("找不到技能目录 {old_slug}"))?;
        let parent = dir.parent().ok_or("技能路径异常")?.to_path_buf();
        let target = parent.join(new_slug);
        if target.exists() {
            return Err(format!("已经存在同名技能 {new_slug}"));
        }

        let md_path = dir.join("SKILL.md");
        let original_md =
            fs::read_to_string(&md_path).map_err(|e| format!("读取 SKILL.md 失败: {e}"))?;
        let updated_md = set_frontmatter_field(&original_md, "name", new_slug);

        // Alias skills that point at the old slug must follow the rename.
        let mut alias_edits: Vec<(PathBuf, String, String)> = Vec::new();
        for s in &arr {
            if s.get("alias_of").and_then(|v| v.as_str()) == Some(old_slug) {
                let slug = s.get("slug").and_then(|v| v.as_str()).unwrap_or("");
                let aroot = s.get("root").and_then(|v| v.as_str()).unwrap_or("");
                if let Some((ad, _)) = locate_skill(aroot, slug) {
                    let p = ad.join("SKILL.md");
                    if let Ok(c) = fs::read_to_string(&p) {
                        let nc = set_frontmatter_field(&c, "alias_of", new_slug);
                        if nc != c {
                            alias_edits.push((p, c, nc));
                        }
                    }
                }
            }
        }

        let mut usage = self.read_usage();
        let original_usage = usage.clone();
        let mut usage_changed = false;
        if let Some(map) = usage.as_object_mut() {
            if let Some(v) = map.remove(old_slug) {
                map.insert(new_slug.to_string(), v);
                usage_changed = true;
            }
        }

        fs::rename(&dir, &target).map_err(|e| format!("重命名目录失败: {e}"))?;

        let rollback = |reason: String| -> Result<OpResult, String> {
            let _ = fs::write(target.join("SKILL.md"), &original_md);
            let _ = fs::rename(&target, &dir);
            for (p, orig, _) in &alias_edits {
                let _ = fs::write(p, orig);
            }
            if usage_changed {
                let _ = write_json_atomic(&self.usage, &original_usage);
            }
            Err(reason)
        };

        if let Err(e) = fs::write(target.join("SKILL.md"), &updated_md) {
            return rollback(format!("写入 SKILL.md 失败: {e}"));
        }
        for (p, _orig, nc) in &alias_edits {
            if let Err(e) = fs::write(p, nc) {
                return rollback(format!("更新别名技能失败 {}: {e}", p.display()));
            }
        }
        if usage_changed {
            if let Err(e) = write_json_atomic(&self.usage, &usage) {
                return rollback(format!("更新技能使用记录失败: {e}"));
            }
        }

        let mut new_idx = idx.clone();
        if let Some(list) = new_idx.get_mut("skills").and_then(|v| v.as_array_mut()) {
            for s in list.iter_mut() {
                let is_old = s.get("slug").and_then(|v| v.as_str()) == Some(old_slug);
                let alias_old = s.get("alias_of").and_then(|v| v.as_str()) == Some(old_slug);
                if let Some(o) = s.as_object_mut() {
                    if is_old {
                        o.insert("slug".into(), json!(new_slug));
                        if o.get("name").and_then(|v| v.as_str()) == Some(old_slug)
                            || !o.contains_key("name")
                        {
                            o.insert("name".into(), json!(new_slug));
                        }
                    }
                    if alias_old {
                        o.insert("alias_of".into(), json!(new_slug));
                    }
                }
            }
        }
        if let Err(e) = write_json_atomic(&self.index, &new_idx) {
            return rollback(format!("更新技能索引失败: {e}"));
        }

        Ok(OpResult {
            message: if crate::lang::is_en() {
                format!("Renamed {old_slug} to {new_slug}")
            } else {
                format!("已把 {old_slug} 重命名为 {new_slug}")
            },
            archived_to: None,
            warning: None,
        })
    }

    pub fn delete(&self, slug: &str) -> Result<OpResult, String> {
        let mut idx = self.read_index()?;
        let arr = idx
            .get("skills")
            .and_then(|v| v.as_array())
            .cloned()
            .unwrap_or_default();
        let entry = arr
            .iter()
            .find(|s| s.get("slug").and_then(|v| v.as_str()) == Some(slug))
            .ok_or_else(|| format!("索引里找不到技能 {slug}"))?;
        let root = entry.get("root").and_then(|v| v.as_str()).unwrap_or("");
        let (dir, real_root) =
            locate_skill(root, slug).ok_or_else(|| format!("找不到技能目录 {slug}"))?;
        let archive_root = real_root
            .parent()
            .ok_or("技能根路径异常")?
            .join("_archive")
            .join("removed");
        fs::create_dir_all(&archive_root).map_err(|e| format!("创建归档目录失败: {e}"))?;
        let stamp = chrono::Utc::now().format("%Y%m%d%H%M%S");
        let dest = archive_root.join(format!("{stamp}_{slug}"));
        fs::rename(&dir, &dest).map_err(|e| format!("移入归档失败: {e}"))?;

        if let Some(list) = idx.get_mut("skills").and_then(|v| v.as_array_mut()) {
            list.retain(|s| {
                let is_slug = s.get("slug").and_then(|v| v.as_str()) == Some(slug);
                let alias = s.get("alias_of").and_then(|v| v.as_str()) == Some(slug);
                !(is_slug || alias)
            });
        }
        if let Err(e) = write_json_atomic(&self.index, &idx) {
            let _ = fs::rename(&dest, &dir);
            return Err(format!("更新技能索引失败: {e}"));
        }
        Ok(OpResult {
            message: if crate::lang::is_en() {
                format!("Removed skill {slug}")
            } else {
                format!("已移除技能 {slug}")
            },
            archived_to: Some(display_path(&dest)),
            warning: None,
        })
    }
}

fn validate_slug(s: &str) -> Result<(), String> {
    if s.is_empty() || s.chars().count() > 64 {
        return Err("名称长度需在 1-64 个字符之间".into());
    }
    if s.starts_with('.') {
        return Err("名称不能以点开头".into());
    }
    let ok = s
        .chars()
        .all(|c| c.is_alphanumeric() || c == '-' || c == '_' || c == '.');
    if !ok {
        return Err("名称只能包含字母、数字、中文、- _ .".into());
    }
    Ok(())
}

/// Resolves a skill directory under a (possibly junctioned) root and returns
/// both the real directory and the real root.
fn locate_skill(root: &str, slug: &str) -> Option<(PathBuf, PathBuf)> {
    if root.is_empty() || slug.is_empty() {
        return None;
    }
    let real_root = fs::canonicalize(root).ok()?;
    for cand in [real_root.join(slug), real_root.join("skills").join(slug)] {
        if cand.join("SKILL.md").is_file() {
            return Some((cand, real_root.clone()));
        }
    }
    None
}

fn display_path(p: &Path) -> String {
    p.to_string_lossy().trim_start_matches(r"\\?\").to_string()
}

fn write_json_atomic(path: &Path, value: &Value) -> Result<(), String> {
    let text = serde_json::to_string_pretty(value).map_err(|e| e.to_string())?;
    let tmp = path.with_extension(format!("tmp{}", std::process::id()));
    fs::write(&tmp, text).map_err(|e| format!("写入 {}: {e}", tmp.display()))?;
    fs::rename(&tmp, path).map_err(|e| format!("替换 {}: {e}", path.display()))
}

/// Sets a top-level frontmatter field, inserting it when the key is missing.
/// Returns the input unchanged when there is no frontmatter block.
fn set_frontmatter_field(content: &str, key: &str, value: &str) -> String {
    let mut lines: Vec<String> = content
        .split_inclusive('\n')
        .map(|s| s.to_string())
        .collect();
    if lines.is_empty() {
        return content.to_string();
    }
    let first = lines[0].trim_end_matches(['\r', '\n']).trim();
    if first != "---" {
        return content.to_string();
    }
    let mut close_idx: Option<usize> = None;
    for (i, line) in lines.iter().enumerate().skip(1) {
        let t = line.trim_end_matches(['\r', '\n']).trim();
        if t == "---" || t == "..." {
            close_idx = Some(i);
            break;
        }
    }
    let Some(close) = close_idx else {
        return content.to_string();
    };
    let prefix = format!("{key}:");
    let mut replaced = false;
    for i in 1..close {
        let trimmed = lines[i].trim_start();
        if trimmed.starts_with(&prefix) {
            let nl = if lines[i].ends_with("\r\n") {
                "\r\n"
            } else if lines[i].ends_with('\n') {
                "\n"
            } else {
                ""
            };
            lines[i] = format!("{key}: {value}{nl}");
            replaced = true;
            break;
        }
    }
    if !replaced {
        let nl = if lines[0].ends_with("\r\n") { "\r\n" } else { "\n" };
        lines.insert(1, format!("{key}: {value}{nl}"));
    }
    lines.concat()
}

#[tauri::command]
pub async fn get_skills() -> Result<SkillList, String> {
    tauri::async_runtime::spawn_blocking(|| SkillStore::default_store().list())
        .await
        .map_err(|e| format!("读取技能失败: {e}"))?
}

#[tauri::command]
pub async fn rename_skill(old_slug: String, new_slug: String) -> Result<OpResult, String> {
    tauri::async_runtime::spawn_blocking(move || {
        let store = SkillStore::default_store();
        let mut res = store.rename(&old_slug, &new_slug)?;
        if let Err(e) = process::run_cli(&["skills", "index"]) {
            res.warning = Some(format!("索引已更新，但 mcptoon 重建索引未成功：{e}"));
        }
        Ok::<OpResult, String>(res)
    })
    .await
    .map_err(|e| format!("重命名失败: {e}"))?
}

#[tauri::command]
pub async fn delete_skill(slug: String) -> Result<OpResult, String> {
    tauri::async_runtime::spawn_blocking(move || {
        let store = SkillStore::default_store();
        let mut res = store.delete(&slug)?;
        if let Err(e) = process::run_cli(&["skills", "index"]) {
            res.warning = Some(format!("索引已更新，但 mcptoon 重建索引未成功：{e}"));
        }
        Ok::<OpResult, String>(res)
    })
    .await
    .map_err(|e| format!("移除失败: {e}"))?
}

#[cfg(test)]
mod tests {
    use super::*;

    fn setup() -> (PathBuf, SkillStore, PathBuf) {
        let base = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("target")
            .join("test-tmp")
            .join(format!(
                "mcptoon-panel-test-{}-{}",
                std::process::id(),
                chrono::Utc::now().timestamp_nanos_opt().unwrap_or(0)
            ));
        let root = base.join("skills");
        let cfg = base.join("cfg");
        fs::create_dir_all(root.join("alpha")).unwrap();
        fs::create_dir_all(root.join("beta")).unwrap();
        fs::create_dir_all(&cfg).unwrap();
        fs::write(
            root.join("alpha").join("SKILL.md"),
            "---\nname: alpha\ndescription: \"a skill\"\n---\n# alpha\n",
        )
        .unwrap();
        fs::write(
            root.join("beta").join("SKILL.md"),
            "---\nname: beta\ndescription: b\nalias_of: alpha\n---\n# beta\n",
        )
        .unwrap();
        let index = json!({
            "version": 1,
            "roots": [root.to_string_lossy()],
            "warnings": [],
            "skills": [
                {"slug": "alpha", "name": "alpha", "desc": "a skill", "alias_of": null, "root": root.to_string_lossy(), "triggers": [], "tools": []},
                {"slug": "beta", "name": "beta", "desc": "b", "alias_of": "alpha", "root": root.to_string_lossy(), "triggers": [], "tools": []}
            ]
        });
        let index_path = cfg.join("skills-index.json");
        let usage_path = cfg.join("skills-usage.json");
        fs::write(&index_path, serde_json::to_string_pretty(&index).unwrap()).unwrap();
        fs::write(
            &usage_path,
            r#"{"alpha": {"count": 3, "last": "2026-12-27"}}"#,
        )
        .unwrap();
        (
            base.clone(),
            SkillStore {
                index: index_path,
                usage: usage_path,
            },
            root,
        )
    }

    #[test]
    fn rename_updates_dir_frontmatter_usage_alias_and_index() {
        let (base, store, root) = setup();
        let res = store.rename("alpha", "gamma").unwrap();
        assert!(res.message.contains("gamma"));
        assert!(!root.join("alpha").exists());
        assert!(root.join("gamma").join("SKILL.md").is_file());
        let md = fs::read_to_string(root.join("gamma").join("SKILL.md")).unwrap();
        assert!(md.contains("name: gamma"));
        let alias_md = fs::read_to_string(root.join("beta").join("SKILL.md")).unwrap();
        assert!(alias_md.contains("alias_of: gamma"));
        let usage: Value =
            serde_json::from_str(&fs::read_to_string(&store.usage).unwrap()).unwrap();
        assert!(usage.get("gamma").is_some());
        assert!(usage.get("alpha").is_none());
        let idx: Value =
            serde_json::from_str(&fs::read_to_string(&store.index).unwrap()).unwrap();
        let arr = idx["skills"].as_array().unwrap();
        assert!(arr.iter().any(|s| s["slug"] == "gamma"));
        assert!(arr.iter().any(|s| s["alias_of"] == "gamma"));
        assert!(!arr.iter().any(|s| s["slug"] == "alpha"));
        let _ = fs::remove_dir_all(base);
    }

    #[test]
    fn rename_rejects_existing_target() {
        let (base, store, _root) = setup();
        assert!(store.rename("alpha", "beta").is_err());
        let _ = fs::remove_dir_all(base);
    }

    #[test]
    fn delete_archives_and_removes_from_index() {
        let (base, store, root) = setup();
        let res = store.delete("alpha").unwrap();
        assert!(!root.join("alpha").exists());
        let archived = res.archived_to.unwrap();
        assert!(PathBuf::from(&archived).is_dir(), "archived dir missing: {archived}");
        let idx: Value =
            serde_json::from_str(&fs::read_to_string(&store.index).unwrap()).unwrap();
        assert!(!idx["skills"]
            .as_array()
            .unwrap()
            .iter()
            .any(|s| s["slug"] == "alpha"));
        let _ = fs::remove_dir_all(base);
    }

    #[test]
    fn frontmatter_inserts_when_missing() {
        let out = set_frontmatter_field("---\ndescription: x\n---\nbody\n", "name", "delta");
        assert!(out.contains("name: delta"));
    }
}
