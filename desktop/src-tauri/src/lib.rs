// search-first: skip=项目内部 Tauri 装配代码，无外部库选型
mod links;
mod lang;
mod mcptoon;
mod paths;
mod process;
mod servers;
mod skills;
mod tray;
mod update;
mod watcher;
mod window;

use serde_json::Value;
use std::sync::{Arc, Mutex};
use tauri::{Manager, WindowEvent};

pub type FooterCache = Arc<Mutex<Option<(Value, f64)>>>;

pub fn run() {
    let footer_cache: FooterCache = Arc::new(Mutex::new(None));
    let cache_for_setup = footer_cache.clone();

    tauri::Builder::default()
        .plugin(
            tauri_plugin_global_shortcut::Builder::new()
                .with_handler(|app, _shortcut, event| {
                    if event.state() == tauri_plugin_global_shortcut::ShortcutState::Pressed {
                        window::toggle(app);
                    }
                })
                .build(),
        )
        .manage(footer_cache)
        .setup(move |app| {
            let win = app
                .get_webview_window("main")
                .ok_or("main window missing")?;
            eprintln!("[setup] window found");
            window::place(&win, window::COLLAPSED.0, window::COLLAPSED.1).map_err(|e| {
                std::io::Error::new(std::io::ErrorKind::Other, format!("place failed: {e}"))
            })?;
            eprintln!("[setup] placed");
            win.show()?;
            eprintln!("[setup] shown");
            tray::build(app.handle())?;
            eprintln!("[setup] tray built");

            use tauri_plugin_global_shortcut::{Code, GlobalShortcutExt, Modifiers, Shortcut};
            let shortcut = Shortcut::new(Some(Modifiers::CONTROL | Modifiers::ALT), Code::KeyM);
            if let Err(e) = app.global_shortcut().register(shortcut) {
                eprintln!("register shortcut failed: {e}");
            }

            watcher::spawn(app.handle().clone(), cache_for_setup.clone());
            Ok(())
        })
        .on_window_event(|window, event| {
            if let WindowEvent::CloseRequested { api, .. } = event {
                api.prevent_close();
                let _ = window.hide();
            }
        })
        .invoke_handler(tauri::generate_handler![
            mcptoon::get_snapshot,
            skills::get_skills,
            skills::rename_skill,
            skills::delete_skill,
            servers::delete_server,
            window::set_expanded,
            window::hide_window,
            window::quit_app,
            links::open_url,
            lang::get_lang,
            lang::set_lang,
            update::update_panel,
            update::check_update
        ])
        .run(tauri::generate_context!())
        .expect("error while running mcptoon panel");
}
