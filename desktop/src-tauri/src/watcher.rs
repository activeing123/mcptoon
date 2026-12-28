// search-first: skip=后台轮询 activity 与 footer 缓存，项目内部实现
use serde_json::Value;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};
use tauri::{AppHandle, Emitter};

use crate::paths;
use crate::process;
use crate::FooterCache;

fn now_secs() -> f64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs_f64())
        .unwrap_or(0.0)
}

fn activity_len() -> u64 {
    std::fs::metadata(paths::activity_path())
        .map(|m| m.len())
        .unwrap_or(0)
}

/// Watches activity.jsonl (sub-second) and refreshes cached footer facts
/// every 12 seconds. Emits `mcptoon://activity` and `mcptoon://footer`.
pub fn spawn(app: AppHandle, footer: FooterCache) {
    std::thread::spawn(move || {
        let mut last_len = activity_len();
        let mut last_footer: Option<Instant> = None;
        loop {
            std::thread::sleep(Duration::from_millis(900));
            let len = activity_len();
            if len != last_len {
                last_len = len;
                let _ = app.emit(
                    "mcptoon://activity",
                    serde_json::json!({ "at": now_secs() }),
                );
            }
            let due = last_footer
                .map(|t| t.elapsed() >= Duration::from_secs(12))
                .unwrap_or(true);
            if due {
                last_footer = Some(Instant::now());
                if let Ok(out) = process::run_cli(&["footer-facts", "--json"]) {
                    if let Some(v) = process::extract_json(&out) {
                        if let Ok(mut guard) = footer.lock() {
                            *guard = Some((v.clone(), now_secs()));
                        }
                        let _ = app.emit("mcptoon://footer", v);
                    }
                }
            }
        }
    });
}

#[allow(dead_code)]
fn _type_check(_: Value) {}
