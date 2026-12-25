//! System-wide "correct as I type". A keyboard listener (rdev) keeps the text typed since the last
//! pause (only while the cursor has not moved). When typing pauses, the finished words in it go to
//! the page (event "autotype-tail"), which converts the old-spelling ones with the same yozuv
//! library as everywhere else and calls autotype_apply; the text is then retyped with enigo.
//! Fixing at a pause, not mid-typing, keeps the user's keys from mixing with the fix.
//! Nothing is recorded or sent anywhere: only the last few words are kept, in memory.

use enigo::{Direction, Enigo, Key as EKey, Keyboard, Settings};
use rdev::{listen, Event, EventType, Key};
use serde::Serialize;
use std::collections::{HashSet, VecDeque};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{Arc, Mutex, OnceLock};
use std::time::{Duration, Instant};
use tauri::{AppHandle, Emitter, Manager};

const PAUSE: Duration = Duration::from_millis(350);   // fix after this long without a key
const MAX_TAIL: usize = 120;                           // characters kept since the last pause

#[derive(Clone, Copy, PartialEq)]
enum Echo { Back, Char(char) }

struct State {
    tail: String,                        // typed since the last pause, as it is on screen
    seq: u64,                            // changes on every key, so stale fixes are dropped
    last_key: Instant,
    sent: u64,                           // seq of the tail last sent to the page
    last: Option<(String, String)>,      // (typed, fixed) tail of the last fix, for Backspace
    echo: VecDeque<Echo>,                // keys we are typing ourselves, expected back
    echo_since: Option<Instant>,
    typing: bool,                        // a fix is being typed
}

static STATE: OnceLock<Arc<Mutex<State>>> = OnceLock::new();
static ENABLED: AtomicBool = AtomicBool::new(true);
static LISTEN_ERROR: AtomicBool = AtomicBool::new(false);
static SEEN: AtomicU64 = AtomicU64::new(0);   // words seen, for the status line

fn state() -> Arc<Mutex<State>> {
    STATE.get_or_init(|| Arc::new(Mutex::new(State {
        tail: String::new(), seq: 0, last_key: Instant::now(), sent: 0, last: None,
        echo: VecDeque::new(), echo_since: None, typing: false,
    }))).clone()
}

#[derive(Serialize, Clone)]
struct Tail { seq: u64, tail: String }

const BOUNDARY: &str = " .,!?;:)]}\"»…\u{201d}\u{2014}\u{2013}";

fn is_text_char(c: char) -> bool {
    c.is_alphanumeric() || BOUNDARY.contains(c) || "'\u{2018}\u{2019}\u{02bb}\u{02bc}`\u{00b4}\u{02b9}\u{2032}\u{201b}-(«[{\u{201c}".contains(c)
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

/// For the status line in the window: on/off, whether the keyboard listener runs, words seen.
#[tauri::command]
pub fn autotype_state() -> serde_json::Value {
    serde_json::json!({ "enabled": ENABLED.load(Ordering::SeqCst), "listening": !LISTEN_ERROR.load(Ordering::SeqCst),
                        "words": SEEN.load(Ordering::SeqCst) })
}

/// Delete `remove` characters before the cursor and type `text`.
fn type_fix(remove: usize, text: &str) {
    let st = state();
    {
        let mut s = st.lock().unwrap();
        s.echo = std::iter::repeat(Echo::Back).take(remove).chain(text.chars().map(Echo::Char)).collect();
        s.echo_since = Some(Instant::now());
        s.typing = true;
    }
    if let Ok(mut e) = Enigo::new(&Settings::default()) {
        for _ in 0..remove {
            let _ = e.key(EKey::Backspace, Direction::Click);
            if cfg!(target_os = "linux") { std::thread::sleep(Duration::from_millis(3)); }   // X11 can merge repeats
        }
        // Windows and macOS type the whole text at once. X11 can stop text() halfway through at a
        // letter missing from the keymap, so there each character is typed on its own.
        if cfg!(target_os = "linux") || e.text(text).is_err() {
            for c in text.chars() {
                if let Err(err) = e.key(EKey::Unicode(c), Direction::Click) { eprintln!("typing failed: {err:?}"); }
                if !c.is_ascii() { std::thread::sleep(Duration::from_millis(8)); }   // X11 remaps a key for it
            }
        }
    }
    std::thread::sleep(Duration::from_millis(30));
    st.lock().unwrap().typing = false;
}

/// Called by the page with the fixed version of a tail it was sent.
#[tauri::command]
pub fn autotype_apply(seq: u64, tail: String, fixed: String) {
    {
        let st = state();
        let s = st.lock().unwrap();
        if s.seq != seq || s.tail != tail || !ENABLED.load(Ordering::SeqCst) { return; }   // typing went on
    }
    std::thread::spawn(move || {
        let st = state();
        // keep the common start: retype only from the first changed character
        let common = tail.chars().zip(fixed.chars()).take_while(|(a, b)| a == b).count();
        let remove = tail.chars().count() - common;
        let text: String = fixed.chars().skip(common).collect();
        type_fix(remove, &text);
        let mut s = st.lock().unwrap();
        s.last = Some((tail, fixed));
        s.tail.clear();
        s.seq += 1;
    });
}

/// Is this key press one we typed ourselves? Anything else during a fix is the user typing.
fn is_echo(s: &mut State, k: Key, name: Option<&str>) -> bool {
    if s.echo.is_empty() { return false; }
    if s.echo_since.map_or(true, |t| t.elapsed() > Duration::from_secs(2)) { s.echo.clear(); return false; }
    let ok = match s.echo[0] {
        Echo::Back => k == Key::Backspace,
        Echo::Char(c) => k != Key::Backspace && (!c.is_ascii() || name.map_or(true, |n| n.chars().next() == Some(c))),
    };
    if ok { s.echo.pop_front(); }
    ok
}

fn reset(s: &mut State) { s.tail.clear(); s.last = None; }

fn on_event(ev: Event, mods: &mut HashSet<Key>) {
    let st = state();
    let mut s = st.lock().unwrap();
    match ev.event_type {
        EventType::ButtonPress(_) => { reset(&mut s); s.seq += 1; }
        EventType::KeyRelease(k) => { mods.remove(&k); }
        EventType::KeyPress(k) => {
            if is_echo(&mut s, k, ev.name.as_deref()) { return; }
            s.seq += 1;
            s.last_key = Instant::now();
            if s.typing { reset(&mut s); return; }    // typed over a fix: unsure what is on screen
            match k {
                Key::ControlLeft | Key::ControlRight | Key::Alt | Key::MetaLeft | Key::MetaRight => { mods.insert(k); return; }
                Key::ShiftLeft | Key::ShiftRight | Key::CapsLock | Key::AltGr => return,
                Key::Backspace => {
                    if let Some((typed, fixed)) = s.last.take() {
                        if s.tail.is_empty() && ENABLED.load(Ordering::SeqCst) && typed.chars().count() > 1 {
                            // the Backspace removed the last character: put back what was typed
                            let back: String = typed.chars().take(typed.chars().count() - 1).collect();
                            let remove = fixed.chars().count().saturating_sub(1);
                            drop(s);
                            ignore_words(&typed);
                            std::thread::spawn(move || { std::thread::sleep(Duration::from_millis(40)); type_fix(remove, &back) });
                            return;
                        }
                    }
                    s.tail.pop();
                    return;
                }
                _ => {}
            }
            if !mods.is_empty() { reset(&mut s); return; }   // shortcuts
            let ch = ev.name.as_deref().and_then(|n| { let mut c = n.chars(); let f = c.next()?; c.next().is_none().then_some(f) });
            match ch {
                Some(c) if is_text_char(c) => {
                    s.last = None;
                    if BOUNDARY.contains(c) { SEEN.fetch_add(1, Ordering::SeqCst); }
                    s.tail.push(c);
                    let n = s.tail.chars().count();
                    if n > MAX_TAIL { s.tail = s.tail.chars().skip(n - MAX_TAIL).collect(); }
                }
                _ => reset(&mut s),            // Enter, Tab, arrows, Escape…: the cursor may have moved
            }
        }
        _ => {}
    }
}

static IGNORED: OnceLock<Mutex<HashSet<String>>> = OnceLock::new();
fn norm_ignore_key(w: &str) -> String {
    w.trim_matches(|c: char| matches!(c,
        '\'' | '\u{2018}' | '\u{2019}' | '\u{02bb}' | '\u{02bc}' | '`' | '\u{00b4}'
        | '\u{02b9}' | '\u{2032}' | '\u{201b}' | '"' | '\u{201c}' | '\u{201d}' | '«' | '»' | '-'
    ))
    .to_lowercase()
    .replace(['\u{2018}', '\u{2019}', '\u{02bb}', '\u{02bc}', '`', '\u{00b4}', '\u{02b9}', '\u{2032}', '\u{201b}'], "'")
}

fn ignore_words(text: &str) {
    let mut set = IGNORED.get_or_init(|| Mutex::new(HashSet::new())).lock().unwrap();
    for w in text.split(|c: char| BOUNDARY.contains(c)) {
        let k = norm_ignore_key(w);
        if !k.is_empty() { set.insert(k); }
    }
}

#[tauri::command]
pub fn autotype_ignored() -> Vec<String> {
    IGNORED.get_or_init(|| Mutex::new(HashSet::new())).lock().unwrap().iter().cloned().collect()
}

pub fn start(app: AppHandle, enabled: bool) {
    ENABLED.store(enabled, Ordering::SeqCst);
    std::thread::spawn(move || {
        let mut mods: HashSet<Key> = HashSet::new();
        if let Err(e) = listen(move |ev| on_event(ev, &mut mods)) {
            eprintln!("keyboard listener unavailable: {e:?}");   // e.g. Wayland, or no macOS permission
            LISTEN_ERROR.store(true, Ordering::SeqCst);
        }
    });
    // After a pause, send the finished words to the page.
    std::thread::spawn(move || loop {
        std::thread::sleep(Duration::from_millis(60));
        if !ENABLED.load(Ordering::SeqCst) { continue; }
        let st = state();
        let mut s = st.lock().unwrap();
        if s.typing || s.tail.is_empty() || s.sent == s.seq || s.last_key.elapsed() < PAUSE { continue; }
        if !s.tail.chars().any(|c| BOUNDARY.contains(c)) { continue; }   // no finished word yet
        s.sent = s.seq;
        let _ = app.emit("autotype-tail", Tail { seq: s.seq, tail: s.tail.clone() });
    });
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn boundaries_and_quotes() {
        assert!(BOUNDARY.contains('\u{201d}'));
        assert!(BOUNDARY.contains('—'));
        assert!(is_text_char('“'));
        assert!(is_text_char('′'));
        assert_eq!(norm_ignore_key("“Oʻzbekiston”"), "o'zbekiston");
        assert_eq!(norm_ignore_key("«shahar»"), "shahar");
        assert_eq!(norm_ignore_key("o’zi"), "o'zi");
    }
}
