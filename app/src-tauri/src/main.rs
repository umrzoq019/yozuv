// yozuv desktop app: the converter page (telegram-bot/public/app/) in a window, plus
// "correct as I type": in any program, a word typed in the old spelling is replaced by the 2027
// alphabet when you finish it with a space or punctuation (shahar -> şahar). Backspace right after
// takes it back (twice for the same word: it is never corrected again). Closing the window keeps yozuv running in the tray; Quit from the tray menu stops it.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod autotype;
mod files;
mod fixer;
mod words;

use tauri::menu::{CheckMenuItem, Menu, MenuItem};
use tauri::tray::TrayIconBuilder;
use tauri::{Manager, WindowEvent};
use tauri_plugin_autostart::{MacosLauncher, ManagerExt};

fn show(app: &tauri::AppHandle) {
    if let Some(w) = app.get_webview_window("main") {
        let _ = w.show();
        let _ = w.unminimize();
        let _ = w.set_focus();
    }
}

/// The switch in the window; the tray menu's check mark follows it.
#[tauri::command]
fn autotype_set_enabled(app: tauri::AppHandle, tray: tauri::State<CheckMenuItem<tauri::Wry>>, on: bool) {
    let _ = tray.set_checked(on);
    autotype::set_enabled(&app, on);
}

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_autostart::init(MacosLauncher::LaunchAgent, Some(vec!["--hidden"])))
        .invoke_handler(tauri::generate_handler![
            files::save_file,
            autotype_set_enabled,
            autotype::autotype_state,
            autotype::autotype_ignored,
            autotype::autotype_ignore,
            autotype::autotype_unignore,
            autotype::autotype_clear_ignored,
        ])
        .setup(|app| {
            let handle = app.handle().clone();
            let enabled = autotype::load_enabled(&handle);
            autotype::start(handle.clone(), enabled);

            let open = MenuItem::with_id(app, "open", "yozuv oynasini ochish", true, None::<&str>)?;
            let auto = CheckMenuItem::with_id(app, "auto", "Yozayotganda tuzatish", true, enabled, None::<&str>)?;
            let boot = CheckMenuItem::with_id(app, "boot", "Kompyuter yoqilganda ishga tushsin", true,
                app.autolaunch().is_enabled().unwrap_or(false), None::<&str>)?;
            let quit = MenuItem::with_id(app, "quit", "Chiqish", true, None::<&str>)?;
            let menu = Menu::with_items(app, &[&open, &auto, &boot, &quit])?;
            app.manage(auto.clone());
            let auto2 = auto.clone();
            let boot2 = boot.clone();
            TrayIconBuilder::with_id("yozuv")
                .icon(app.default_window_icon().unwrap().clone())
                .tooltip("yozuv")
                .menu(&menu)
                .on_menu_event(move |app, e| match e.id().as_ref() {
                    "open" => show(app),
                    "auto" => {
                        let on = auto2.is_checked().unwrap_or(false);
                        autotype::set_enabled(app, on);
                    }
                    "boot" => {
                        let al = app.autolaunch();
                        let _ = if boot2.is_checked().unwrap_or(false) { al.enable() } else { al.disable() };
                    }
                    "quit" => app.exit(0),
                    _ => {}
                })
                .build(app)?;

            if std::env::args().any(|a| a == "--hidden") {
                if let Some(w) = app.get_webview_window("main") { let _ = w.hide(); }
            }
            Ok(())
        })
        .on_window_event(|window, event| {
            if let WindowEvent::CloseRequested { api, .. } = event {
                api.prevent_close();          // keep running in the tray
                let _ = window.hide();
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running yozuv");
}
