// search-first: 搜过=本机bin+mcptoon源码 候选=无 结论=自建 理由=聚合 mcptoon 缓存文件的快照命令，无第三方库可直接复用
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::fs;
use std::time::{SystemTime, UNIX_EPOCH};
use tauri::State;

use crate::paths;
use crate::servers::{self, ServerInfo};
use crate::skills::SkillStore;
use crate::FooterCache;

fn now_secs() -> f64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs_f64())
        .unwrap_or(0.0)
}

fn local_midnight() -> f64 {
    use chrono::{Local, TimeZone};
    let d = Local::now().date_naive();
    match d
        .and_hms_opt(0, 0, 0)
        .and_then(|ndt| Local.from_local_datetime(&ndt).single())
    {
        Some(dt) => dt.timestamp() as f64,
        None => 0.0,
    }
}

#[derive(Serialize, Deserialize, Clone, Debug)]
pub struct ActivityEntry {
    pub ts: f64,
    #[serde(default)]
    pub host: Option<String>,
    #[serde(default)]
    pub server: String,
    #[serde(default)]
    pub tool: String,
    #[serde(default)]
    pub ok: bool,
    #[serde(default)]
    pub tokens: u64,
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Snapshot {
    pub generated_at: f64,
    pub footer: Value,
    pub footer_age_seconds: Option<f64>,
    pub servers: Vec<ServerInfo>,
    pub skills_count: usize,
    pub skills_real: usize,
    pub activity: Vec<ActivityEntry>,
    pub activity_total: usize,
    pub today_calls: u64,
    pub today_tokens: u64,
    pub today_errors: u64,
    pub last_activity_ts: Option<f64>,
    pub mode: String,
    pub version: String,
}

pub fn build_snapshot(cached: Option<(Value, f64)>) -> Snapshot {
    let servers = servers::list_servers().unwrap_or_default();
    let (skills_count, skills_real) = SkillStore::default_store().counts().unwrap_or((0, 0));
    let (activity, activity_total, today_calls, today_tokens, today_errors, last_activity_ts) =
        read_activity();
    let (footer, footer_age_seconds) = match cached {
        Some((v, at)) => {
            let age = (now_secs() - at).max(0.0);
            (v, Some(age))
        }
        None => (Value::Null, None),
    };
    let mode = footer
        .get("delivery_mode")
        .and_then(|v| v.as_str())
        .unwrap_or("")
        .to_string();
    let version = footer
        .get("mcptoon_version")
        .and_then(|v| v.as_str())
        .unwrap_or("")
        .to_string();
    Snapshot {
        generated_at: now_secs(),
        footer,
        footer_age_seconds,
        servers,
        skills_count,
        skills_real,
        activity,
        activity_total,
        today_calls,
        today_tokens,
        today_errors,
        last_activity_ts,
        mode,
        version,
    }
}

fn read_activity() -> (Vec<ActivityEntry>, usize, u64, u64, u64, Option<f64>) {
    let raw = match fs::read_to_string(paths::activity_path()) {
        Ok(s) => s,
        Err(_) => return (Vec::new(), 0, 0, 0, 0, None),
    };
    let midnight = local_midnight();
    let mut all: Vec<ActivityEntry> = Vec::new();
    let mut today_calls = 0u64;
    let mut today_tokens = 0u64;
    let mut today_errors = 0u64;
    for line in raw.lines() {
        let line = line.trim();
        if line.is_empty() {
            continue;
        }
        let Ok(e) = serde_json::from_str::<ActivityEntry>(line) else {
            continue;
        };
        if e.ts >= midnight {
            today_calls += 1;
            today_tokens = today_tokens.saturating_add(e.tokens);
            if !e.ok {
                today_errors += 1;
            }
        }
        all.push(e);
    }
    let total = all.len();
    let last_ts = all.last().map(|e| e.ts);
    all.reverse();
    all.truncate(40);
    (all, total, today_calls, today_tokens, today_errors, last_ts)
}

#[tauri::command]
pub async fn get_snapshot(state: State<'_, FooterCache>) -> Result<Snapshot, String> {
    let cached = {
        let guard = state.lock().map_err(|e| e.to_string())?;
        guard.clone()
    };
    Ok(build_snapshot(cached))
}
