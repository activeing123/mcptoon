// search-first: 搜过=本机mcptoon源码config.py 候选=无 结论=自建 理由=面板语言解析要与 mcptoon CLI 的 resolve_lang 同序（设置 > MCPTOON_LANG > 系统 UI 语言 > LANG > en），无现成库可复用
use serde_json::Value;
use std::env;
use std::fs;
use std::path::PathBuf;

use crate::paths;

pub fn settings_file() -> PathBuf {
    env::var("MCPTOON_SETTINGS_FILE")
        .ok()
        .filter(|v| !v.trim().is_empty())
        .map(PathBuf::from)
        .unwrap_or_else(|| paths::config_dir().join("settings.json"))
}

fn tag_lang(tag: &str) -> Option<&'static str> {
    let t = tag.trim().to_lowercase();
    if t.starts_with("zh") || t.starts_with("chinese") {
        Some("zh")
    } else if t.starts_with("en") || t.starts_with("english") {
        Some("en")
    } else {
        None
    }
}

fn setting_lang() -> Option<String> {
    let raw = fs::read_to_string(settings_file()).ok()?;
    let v: Value = serde_json::from_str(&raw).ok()?;
    v.get("lang").and_then(|x| x.as_str()).map(|s| s.to_string())
}

#[cfg(windows)]
fn os_ui_lang() -> Option<&'static str> {
    let langid = unsafe { windows_sys::Win32::Globalization::GetUserDefaultUILanguage() };
    match langid & 0x3FF {
        0x04 => Some("zh"),
        0x09 => Some("en"),
        _ => None,
    }
}

#[cfg(not(windows))]
fn os_ui_lang() -> Option<&'static str> {
    None
}

pub fn resolve_lang() -> String {
    if let Some(set) = setting_lang() {
        let s = set.trim().to_lowercase();
        if s == "zh" || s == "en" {
            return s;
        }
    }
    if let Some(l) = env::var("MCPTOON_LANG").ok().and_then(|v| tag_lang(&v)) {
        return l.to_string();
    }
    if let Some(l) = os_ui_lang() {
        return l.to_string();
    }
    for key in ["LC_ALL", "LC_MESSAGES", "LANG"] {
        if let Some(l) = env::var(key).ok().and_then(|v| tag_lang(&v)) {
            return l.to_string();
        }
    }
    "en".to_string()
}

pub fn write_lang(lang: &str) -> Result<String, String> {
    let v = lang.trim().to_lowercase();
    if !matches!(v.as_str(), "auto" | "zh" | "en") {
        return Err(format!("unsupported language: {lang}"));
    }
    let path = settings_file();
    let mut data = if path.exists() {
        fs::read_to_string(&path)
            .ok()
            .and_then(|s| serde_json::from_str::<Value>(&s).ok())
            .and_then(|v| v.as_object().cloned())
            .unwrap_or_default()
    } else {
        serde_json::Map::new()
    };
    data.insert("lang".into(), Value::String(v));
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).map_err(|e| format!("创建配置目录失败: {e}"))?;
    }
    let tmp = path.with_extension("json.tmp");
    let body = serde_json::to_string_pretty(&Value::Object(data))
        .map_err(|e| format!("序列化设置失败: {e}"))?;
    fs::write(&tmp, body).map_err(|e| format!("写入设置失败: {e}"))?;
    fs::rename(&tmp, &path).map_err(|e| format!("替换设置文件失败: {e}"))?;
    Ok(resolve_lang())
}

pub fn is_en() -> bool {
    resolve_lang() == "en"
}

#[tauri::command]
pub fn get_lang() -> String {
    resolve_lang()
}

#[tauri::command]
pub fn set_lang(app: tauri::AppHandle, lang: String) -> Result<String, String> {
    let resolved = write_lang(&lang)?;
    let _ = crate::tray::apply_lang(&app, &resolved);
    Ok(resolved)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn tag_maps_prefixes() {
        assert_eq!(tag_lang("zh-CN"), Some("zh"));
        assert_eq!(tag_lang("Chinese (Simplified)_China"), Some("zh"));
        assert_eq!(tag_lang("en_US.UTF-8"), Some("en"));
        assert_eq!(tag_lang("fr_FR"), None);
    }

    #[test]
    fn write_rejects_unknown_language() {
        assert!(write_lang("klingon").is_err());
    }
}
