//! System-wide "correct as I type". A keyboard listener (rdev) collects the word being typed; when
//! it ends with a space or punctuation the word goes to the page (event "autotype-word"), which
//! decides the correction with the same yozuv library as everywhere else and calls autotype_apply.
//! The fix is typed with enigo: backspaces over the word, then the corrected word.
//! Nothing is recorded or sent anywhere: only the current word is kept, in memory.

use enigo::{Direction, Enigo, Key as EKey, Keyboard, Settings};
use rdev::{listen, Event, EventType, Key};
use serde::Serialize;
use std::collections::HashSet;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, OnceLock};
use std::time::{Duration, Instant};
use tauri::{AppHandle, Emitter, Manager};

#[derive(Default)]
struct State {
    word: String,                                  // the word being typed
    seq: u64,                                      // changes on every key, so stale fixes are dropped
    last: Option<(String, String, String)>,        // (typed, corrected, boundary) of the last fix
    ignored: HashSet<String>,                      // words the user took back
    quiet_until: Option<Instant>,                  // our own typing echoes back; ignore it
}

static STATE: OnceLock<Arc<Mutex<State>>> = OnceLock::new();
static ENABLED: AtomicBool = AtomicBool::new(true);

fn state() -> Arc<Mutex<State>> { STATE.get_or_init(|| Arc::new(Mutex::new(State::default()))).clone() }

#[derive(Serialize, Clone)]
struct Word { seq: u64, word: String, boundary: String }

const BOUNDARY: &str = " .,!?;:)]}\"»…";

fn is_word_char(c: char) -> bool {
    c.is_alphabetic() || matches!(c, '\'' | '\u{2018}' | '\u{2019}' | '\u{02bb}' | '\u{02bc}' | '`' | '-')
}

fn settings_path(app: &AppHandle) -> Option<std::path::PathBuf> {
    app.path().app_config_dir().ok().map(|d| d.join("settings.json"))
}

pub fn load_enabled(app: &AppHandle) -> bool {
    let on = settings_path(app)
        .and_then(|p| std::fs::read_to_string(p).ok())
        .and_then(|s| serde_json::from_str::<serde_json::Value>(&s).ok())
        .and_then(|v| v.get("autotype").and_then(|b| b.as_bool()))
        .unwrap_or(true);
    ENABLED.store(on, Ordering::SeqCst);
    on
}

pub fn set_enabled(app: &AppHandle, on: bool) {
    ENABLED.store(on, Ordering::SeqCst);
    if let Some(p) = settings_path(app) {
        let _ = std::fs::create_dir_all(p.parent().unwrap());
        let _ = std::fs::write(p, serde_json::json!({ "autotype": on }).to_string());
    }
    let _ = app.emit("autotype-state", on);
}

#[tauri::command]
pub fn autotype_state() -> bool { ENABLED.load(Ordering::SeqCst) }

fn type_fix(remove: usize, text: &str) {
    let st = state();
    st.lock().unwrap().quiet_until = Some(Instant::now() + Duration::from_secs(5));
    if let Ok(mut e) = Enigo::new(&Settings::default()) {
        for _ in 0..remove { let _ = e.key(EKey::Backspace, Direction::Click); }
        let _ = e.text(text);
    }
    std::thread::sleep(Duration::from_millis(60));   // let the echoed key events arrive first
    st.lock().unwrap().quiet_until = Some(Instant::now() + Duration::from_millis(40));
}

/// Called by the page with its correction of a finished word.
#[tauri::command]
pub fn autotype_apply(seq: u64, word: String, out: String, boundary: String) {
    {
        let st = state();
        let s = st.lock().unwrap();
        if s.seq != seq || !ENABLED.load(Ordering::SeqCst) { return; }   // the user kept typing
    }
    std::thread::spawn(move || {
        type_fix(word.chars().count() + boundary.chars().count(), &format!("{out}{boundary}"));
        let st = state();
        let mut s = st.lock().unwrap();
        s.last = Some((word, out, boundary));
        s.word.clear();
        s.seq += 1;
    });
}

fn on_event(app: &AppHandle, ev: Event, mods: &mut u8) {
    let st = state();
    let mut s = st.lock().unwrap();
    if let Some(t) = s.quiet_until { if Instant::now() < t { return; } }
    match ev.event_type {
        EventType::ButtonPress(_) => { s.word.clear(); s.last = None; s.seq += 1; }
        EventType::KeyRelease(k) => {
            if matches!(k, Key::ControlLeft | Key::ControlRight | Key::Alt | Key::AltGr | Key::MetaLeft | Key::MetaRight) { *mods = mods.saturating_sub(1); }
        }
        EventType::KeyPress(k) => {
            s.seq += 1;
            match k {
                Key::ControlLeft | Key::ControlRight | Key::Alt | Key::MetaLeft | Key::MetaRight => { *mods += 1; return; }
                Key::ShiftLeft | Key::ShiftRight | Key::CapsLock | Key::AltGr => return,
                Key::Backspace => {
                    if let Some((typed, out, boundary)) = s.last.take() {
                        if s.word.is_empty() && ENABLED.load(Ordering::SeqCst) {
                            // the Backspace already removed the boundary: put the typed word back
                            s.ignored.insert(typed.to_lowercase());
                            drop(s);
                            std::thread::spawn(move || type_fix(out.chars().count(), &format!("{typed}{boundary}")));
                            return;
                        }
                    }
                    s.word.pop();
                    return;
                }
                _ => {}
            }
            if *mods > 0 { s.word.clear(); s.last = None; return; }   // shortcuts
            let ch = ev.name.as_deref().and_then(|n| { let mut c = n.chars(); let f = c.next()?; c.next().is_none().then_some(f) });
            match ch {
                Some(c) if is_word_char(c) => { s.word.push(c); s.last = None; }
                Some(c) if BOUNDARY.contains(c) && !s.word.is_empty() => {
                    let word = std::mem::take(&mut s.word);
                    s.last = None;
                    if ENABLED.load(Ordering::SeqCst) && word.chars().count() < 40 && !s.ignored.contains(&word.to_lowercase()) {
                        let _ = app.emit("autotype-word", Word { seq: s.seq, word, boundary: c.to_string() });
                    }
                }
                _ => { s.word.clear(); s.last = None; }        // Enter, Tab, arrows, digits…
            }
        }
        _ => {}
    }
}

pub fn start(app: AppHandle, enabled: bool) {
    ENABLED.store(enabled, Ordering::SeqCst);
    std::thread::spawn(move || {
        let mut mods = 0u8;
        if let Err(e) = listen(move |ev| on_event(&app, ev, &mut mods)) {
            eprintln!("keyboard listener unavailable: {e:?}");   // e.g. Wayland, or no macOS permission
        }
    });
}
