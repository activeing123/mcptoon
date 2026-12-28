// search-first: skip=系统托盘装配，项目内部实现
use tauri::menu::{Menu, MenuItem};
use tauri::tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent};
use tauri::{AppHandle, Manager};

pub fn build(app: &AppHandle) -> Result<(), Box<dyn std::error::Error>> {
    let lang = crate::lang::resolve_lang();
    let (show_label, quit_label, tip) = labels(&lang);
    let show = MenuItem::with_id(app, "show", show_label, true, None::<&str>)?;
    let quit = MenuItem::with_id(app, "quit", quit_label, true, None::<&str>)?;
    let menu = Menu::with_items(app, &[&show, &quit])?;
    let icon = tauri::image::Image::from_bytes(include_bytes!("../icons/tray.png"))?;

    TrayIconBuilder::with_id("main-tray")
        .icon(icon)
        .tooltip(tip)
        .menu(&menu)
        .show_menu_on_left_click(false)
        .on_menu_event(|app, event| match event.id().as_ref() {
            "show" => show_main(app),
            "quit" => app.exit(0),
            _ => {}
        })
        .on_tray_icon_event(|tray, event| {
            if let TrayIconEvent::Click {
                button: MouseButton::Left,
                button_state: MouseButtonState::Up,
                ..
            } = event
            {
                show_main(tray.app_handle());
            }
        })
        .build(app)?;
    Ok(())
}

fn labels(lang: &str) -> (&'static str, &'static str, &'static str) {
    if lang == "en" {
        ("Show panel", "Quit", "mcptoon · context gateway")
    } else {
        ("显示面板", "退出面板", "mcptoon · 上下文压缩网关")
    }
}

pub fn apply_lang(app: &AppHandle, lang: &str) {
    let (show_label, quit_label, tip) = labels(lang);
    let Some(tray) = app.tray_by_id("main-tray") else { return };
    let (Ok(show), Ok(quit)) = (
        MenuItem::with_id(app, "show", show_label, true, None::<&str>),
        MenuItem::with_id(app, "quit", quit_label, true, None::<&str>),
    ) else {
        return;
    };
    if let Ok(menu) = Menu::with_items(app, &[&show, &quit]) {
        let _ = tray.set_menu(Some(menu));
    }
    let _ = tray.set_tooltip(Some(tip));
}

pub fn show_main(app: &AppHandle) {
    if let Some(w) = app.get_webview_window("main") {
        let _ = w.show();
        let _ = w.set_focus();
    }
}
