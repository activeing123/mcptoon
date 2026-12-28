// search-first: skip=项目内部路径解析，对齐 mcptoon 的环境变量约定
use std::env;
use std::path::PathBuf;

fn env_path(key: &str) -> Option<PathBuf> {
    env::var(key)
        .ok()
        .filter(|v| !v.trim().is_empty())
        .map(PathBuf::from)
}

pub fn home_dir() -> PathBuf {
    env_path("USERPROFILE")
        .or_else(|| env_path("HOME"))
        .unwrap_or_else(|| PathBuf::from("."))
}

pub fn config_dir() -> PathBuf {
    if let Some(home) = env_path("MCPTOON_HOME") {
        return home;
    }
    let legacy = home_dir().join(".mcptoon");
    if let Some(xdg) = env_path("XDG_CONFIG_HOME") {
        let cand = xdg.join("mcptoon");
        if cand.exists() || !legacy.exists() {
            return cand;
        }
    }
    legacy
}

pub fn cache_dir() -> PathBuf {
    if let Some(dir) = env_path("MCPTOON_CACHE_DIR") {
        return dir;
    }
    if let Some(home) = env_path("MCPTOON_HOME") {
        return home.join("cache");
    }
    let legacy = home_dir().join(".cache").join("mcptoon");
    if let Some(xdg) = env_path("XDG_CACHE_HOME") {
        let cand = xdg.join("mcptoon");
        if cand.exists() || !legacy.exists() {
            return cand;
        }
    }
    legacy
}

pub fn config_file() -> PathBuf {
    env_path("MCPTOON_CONFIG_FILE").unwrap_or_else(|| config_dir().join("config.json"))
}

pub fn skills_index_path() -> PathBuf {
    env_path("MCPTOON_SKILLS_INDEX").unwrap_or_else(|| config_dir().join("skills-index.json"))
}

pub fn skills_usage_path() -> PathBuf {
    config_dir().join("skills-usage.json")
}

pub fn activity_path() -> PathBuf {
    cache_dir().join("activity.jsonl")
}
