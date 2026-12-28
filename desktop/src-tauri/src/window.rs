// search-first: skip=窗口定位与尺寸控制，项目内部实现
use tauri::{AppHandle, LogicalSize, Manager, PhysicalPosition, WebviewWindow};

pub const COLLAPSED: (f64, f64) = (372.0, 92.0);
pub const EXPANDED: (f64, f64) = (424.0, 712.0);
const MARGIN: f64 = 12.0;

fn main_window(app: &AppHandle) -> Result<WebviewWindow, String> {
    app.get_webview_window("main")
        .ok_or_else(|| "主窗口不存在".to_string())
}

/// Resizes the panel and anchors it to the bottom-right of the work area.
pub fn place(win: &WebviewWindow, w: f64, h: f64) -> Result<(), String> {
    win.set_size(LogicalSize::new(w, h))
        .map_err(|e| format!("set_size: {e}"))?;
    let monitor = match win.current_monitor().map_err(|e| format!("current_monitor: {e}"))? {
        Some(m) => m,
        None => win
            .primary_monitor()
            .map_err(|e| format!("primary_monitor: {e}"))?
            .ok_or("找不到显示器")?,
    };
    let scale = monitor.scale_factor();
    let area = monitor.work_area();
    let pw = (w * scale).round() as i32;
    let ph = (h * scale).round() as i32;
    let margin = (MARGIN * scale).round() as i32;
    let x = area.position.x + area.size.width as i32 - pw - margin;
    let y = area.position.y + area.size.height as i32 - ph - margin;
    win.set_position(PhysicalPosition::new(x, y))
        .map_err(|e| format!("set_position({x},{y}): {e}"))?;
    Ok(())
}

pub fn toggle(app: &AppHandle) {
    if let Some(win) = app.get_webview_window("main") {
        let visible = win.is_visible().unwrap_or(false);
        if visible {
            let _ = win.hide();
        } else {
            let _ = win.show();
            let _ = win.set_focus();
        }
    }
}

#[tauri::command]
pub async fn set_expanded(app: AppHandle, expanded: bool) -> Result<(), String> {
    let win = main_window(&app)?;
    let (w, h) = if expanded { EXPANDED } else { COLLAPSED };
    place(&win, w, h)?;
    let _ = win.show();
    let _ = win.set_always_on_top(true);
    if expanded {
        let _ = win.set_focus();
    }
    Ok(())
}

#[tauri::command]
pub async fn hide_window(app: AppHandle) -> Result<(), String> {
    main_window(&app)?.hide().map_err(|e| e.to_string())
}

#[tauri::command]
pub async fn quit_app(app: AppHandle) -> Result<(), String> {
    app.exit(0);
    Ok(())
}
