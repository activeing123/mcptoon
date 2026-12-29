// search-first: skip=面板更新入口，复用 process::run_cli，无外部库选型
use std::thread;

/// Start an update in the background and return immediately. `kind == "cli"`
/// runs `mcptoon upgrade --yes` (updates the package and syncs the bundled
/// panel); anything else runs `mcptoon desktop update` (swaps the panel exe from
/// the release manifest). The CLI stops this panel and starts the new exe after
/// replacing the binary, so the caller never sees the result.
#[tauri::command]
pub fn update_panel(kind: Option<String>) -> Result<(), String> {
    let kind = kind.unwrap_or_default();
    thread::spawn(move || {
        let args: Vec<&str> = if kind == "cli" {
            vec!["upgrade", "--yes"]
        } else {
            vec!["desktop", "update"]
        };
        let _ = crate::process::run_cli(&args);
    });
    Ok(())
}

/// Runs a one-shot update check (panel manifest + PyPI) and returns the CLI's
/// JSON payload, so the panel can tell "up to date" from "update available"
/// right away instead of waiting for the next footer poll.
#[tauri::command]
pub fn check_update() -> Result<String, String> {
    crate::process::run_cli(&["desktop", "update", "--check", "--json"])
}
