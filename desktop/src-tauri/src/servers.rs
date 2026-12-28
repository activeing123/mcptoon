// search-first: 搜过=本机bin+mcptoon源码 候选=无 结论=自建 理由=与 mcptoon config.json 绑定的项目专用逻辑，无第三方库可直接复用
use serde::Serialize;
use serde_json::Value;
use std::fs;
use std::path::{Path, PathBuf};

use crate::paths;
use crate::process;
use crate::skills::OpResult;

#[derive(Serialize, Clone, Debug)]
#[serde(rename_all = "camelCase")]
pub struct ServerInfo {
    pub name: String,
    pub transport: String,
    pub target: String,
}

fn read_config() -> Result<Value, String> {
    let path = paths::config_file();
    let raw = fs::read_to_string(&path)
        .map_err(|e| format!("读取 mcptoon 配置失败 {}: {e}", path.display()))?;
    serde_json::from_str(&raw).map_err(|e| format!("解析 mcptoon 配置失败: {e}"))
}

fn server_info(name: &str, v: &Value) -> ServerInfo {
    let transport = v
        .get("transport")
        .and_then(|x| x.as_str())
        .unwrap_or("stdio")
        .to_string();
    let target = if let Some(u) = v.get("url").and_then(|x| x.as_str()) {
        u.to_string()
    } else {
        let mut parts: Vec<String> = Vec::new();
        match v.get("command") {
            Some(Value::Array(a)) => {
                for x in a {
                    if let Some(s) = x.as_str() {
                        parts.push(s.to_string());
                    }
                }
            }
            Some(Value::String(s)) => parts.push(s.clone()),
            _ => {}
        }
        if let Some(Value::Array(a)) = v.get("args") {
            for x in a {
                if let Some(s) = x.as_str() {
                    parts.push(s.to_string());
                }
            }
        }
        parts.join(" ")
    };
    ServerInfo {
        name: name.to_string(),
        transport,
        target,
    }
}

pub fn list_servers() -> Result<Vec<ServerInfo>, String> {
    let cfg = read_config()?;
    let mut out = Vec::new();
    if let Some(servers) = cfg.get("servers").and_then(|v| v.as_object()) {
        for (name, v) in servers {
            out.push(server_info(name, v));
        }
    }
    out.sort_by(|a, b| a.name.to_lowercase().cmp(&b.name.to_lowercase()));
    Ok(out)
}

fn remove_from_config(cfg: &mut Value, name: &str) -> bool {
    cfg.get_mut("servers")
        .and_then(|v| v.as_object_mut())
        .map(|obj| obj.remove(name).is_some())
        .unwrap_or(false)
}

fn backup_config(cfg_path: &Path, backup_dir: &Path) -> Result<PathBuf, String> {
    fs::create_dir_all(backup_dir).map_err(|e| format!("创建备份目录失败: {e}"))?;
    let stamp = chrono::Utc::now().format("%Y%m%d-%H%M%S");
    let backup = backup_dir.join(format!("config-{stamp}.json"));
    fs::copy(cfg_path, &backup).map_err(|e| format!("备份配置失败: {e}"))?;
    Ok(backup)
}

fn write_json_atomic(path: &Path, value: &Value) -> Result<(), String> {
    let text = serde_json::to_string_pretty(value).map_err(|e| e.to_string())?;
    let tmp = path.with_extension(format!("tmp{}", std::process::id()));
    fs::write(&tmp, text).map_err(|e| format!("写入 {}: {e}", tmp.display()))?;
    fs::rename(&tmp, path).map_err(|e| format!("替换 {}: {e}", path.display()))
}

fn delete_server_impl(name: &str) -> Result<OpResult, String> {
    let cfg_path = paths::config_file();
    let mut cfg = read_config()?;
    let exists = cfg
        .get("servers")
        .and_then(|v| v.as_object())
        .map(|m| m.contains_key(name))
        .unwrap_or(false);
    if !exists {
        return Err(format!("配置里没有 MCP 服务 {name}"));
    }

    let backup = backup_config(&cfg_path, &paths::config_dir().join("backups"))?;

    // Prefer the official CLI so its schema cache is cleared too.
    let cli_result = process::run_cli(&["remove", name]);
    let after = read_config().unwrap_or(Value::Null);
    let still_there = after
        .get("servers")
        .and_then(|v| v.as_object())
        .map(|m| m.contains_key(name))
        .unwrap_or(false);

    let mut warning = None;
    let method = if !still_there && cli_result.is_ok() {
        "mcptoon remove"
    } else {
        if cli_result.is_err() {
            warning = Some(if crate::lang::is_en() {
                "mcptoon remove failed; edited the config file directly".to_string()
            } else {
                "mcptoon remove 未成功，已直接修改配置文件".to_string()
            });
        }
        let mut fresh = read_config()?;
        if !remove_from_config(&mut fresh, name) {
            return Err(format!("配置里没有 MCP 服务 {name}"));
        }
        write_json_atomic(&cfg_path, &fresh)?;
        "config edit"
    };

    Ok(OpResult {
        message: if crate::lang::is_en() {
            format!(
                "Removed MCP server {name} ({method}); restart the gateway to apply. Backup: {}",
                backup.to_string_lossy()
            )
        } else {
            format!(
                "已移除 MCP 服务 {name}（{method}），重启网关后生效；备份在 {}",
                backup.to_string_lossy()
            )
        },
        archived_to: None,
        warning,
    })
}

#[tauri::command]
pub async fn delete_server(name: String) -> Result<OpResult, String> {
    tauri::async_runtime::spawn_blocking(move || delete_server_impl(&name))
        .await
        .map_err(|e| format!("删除失败: {e}"))?
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn remove_from_config_drops_only_target() {
        let mut cfg = json!({
            "servers": {
                "a": {"transport": "stdio", "command": ["x"], "args": []},
                "b": {"transport": "http", "url": "http://example.invalid"}
            }
        });
        assert!(remove_from_config(&mut cfg, "a"));
        assert!(cfg["servers"].get("a").is_none());
        assert!(cfg["servers"].get("b").is_some());
        assert!(!remove_from_config(&mut cfg, "missing"));
    }

    #[test]
    fn backup_creates_copy() {
        let base = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("target")
            .join("test-tmp")
            .join(format!(
                "mcptoon-panel-cfg-{}-{}",
                std::process::id(),
                chrono::Utc::now().timestamp_nanos_opt().unwrap_or(0)
            ));
        fs::create_dir_all(&base).unwrap();
        let cfg = base.join("config.json");
        fs::write(&cfg, r#"{"servers": {}}"#).unwrap();
        let backup = backup_config(&cfg, &base.join("backups")).unwrap();
        assert!(backup.is_file());
        assert_eq!(fs::read_to_string(&backup).unwrap(), r#"{"servers": {}}"#);
        let _ = fs::remove_dir_all(base);
    }
}
