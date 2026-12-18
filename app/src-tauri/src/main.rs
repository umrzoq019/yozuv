// The app is the web page in telegram-bot/public/app/ (it converts text in the page, offline).
// No Tauri APIs are used, so the window has no access to files or the system.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

fn main() {
    tauri::Builder::default()
        .run(tauri::generate_context!())
        .expect("error while running yozuv");
}
