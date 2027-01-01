//! System-wide "correct as I type". A keyboard listener (rdev) keeps the last words typed (only
//! while the cursor has not moved), both as typed and as they are on screen. Right after a word is
//! finished, the text as typed is converted (fixer.rs runs the same yozuv library as everywhere
//! else) and what differs from the screen is retyped with enigo. Because every check starts from
//! what was typed, a later word can also change the decision about an earlier one.
//! Nothing is recorded or sent anywhere: only the last few words are kept, in memory.

use enigo::{Direction, Enigo, Key as EKey, Keyboard, Settings};
use rdev::{listen, Event, EventType, Key};
use std::cell::RefCell;
use std::collections::{HashSet, VecDeque};
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{Arc, Mutex, OnceLock};
use std::time::{Duration, Instant};
use tauri::{AppHandle, Emitter, Manager};

use crate::fixer::Fixer;
use crate::words::{Words, BOUNDARY};

// wait after the space or punctuation that ends a word; X11 types slower, so it needs more room
const AFTER_WORD: Duration = Duration::from_millis(if cfg!(target_os = "linux") { 110 } else { 80 });
const PAUSE: Duration = Duration::from_millis(350);   // wait if a word is still being typed

#[derive(Clone, Copy, PartialEq, Debug)]
enum Echo { Back, Char(char) }

struct State {
    words: Words,                        // the last words, as typed and as on screen
    seq: u64,                            // changes on every key, so stale fixes are dropped
    last_key: Instant,
    sent: u64,                           // seq last checked
    last: Vec<(usize, String)>,          // what the last fix replaced, for Backspace
    echo: VecDeque<Echo>,                // keys we are typing ourselves, expected back
    echo_since: Option<Instant>,
    typing: bool,                        // a fix is being typed
    mixed: bool,                         // the user typed during a fix: the screen is unknown
}

// kept between fixes: on X11 a new one remaps the letters it types, and one could get lost
thread_local!(static ENIGO: RefCell<Option<Enigo>> = RefCell::new(None));   // macOS: not Send
static STATE: OnceLock<Arc<Mutex<State>>> = OnceLock::new();
static FIX_LOCK: OnceLock<Mutex<()>> = OnceLock::new();
static IGNORED: OnceLock<Mutex<HashSet<String>>> = OnceLock::new();
static IGNORED_PATH: OnceLock<PathBuf> = OnceLock::new();
static ENABLED: AtomicBool = AtomicBool::new(true);
static LISTEN_ERROR: AtomicBool = AtomicBool::new(false);
static SEEN: AtomicU64 = AtomicU64::new(0);   // words seen, for the status line
static FIXED: AtomicU64 = AtomicU64::new(0);  // words corrected
static BACKSPACE_DOWN: AtomicBool = AtomicBool::new(false);

fn state() -> Arc<Mutex<State>> {
    STATE.get_or_init(|| Arc::new(Mutex::new(State {
        words: Words::default(), seq: 0, last_key: Instant::now(), sent: 0, last: Vec::new(),
        echo: VecDeque::new(), echo_since: None, typing: false, mixed: false,
    }))).clone()
}

fn fix_lock() -> &'static Mutex<()> {
    FIX_LOCK.get_or_init(|| Mutex::new(()))
}

fn ignored_set() -> &'static Mutex<HashSet<String>> {
    IGNORED.get_or_init(|| Mutex::new(HashSet::new()))
}

fn is_text_char(c: char) -> bool {
    c.is_alphanumeric()
        || BOUNDARY.contains(c)
        || "'\u{2018}\u{2019}\u{02bb}\u{02bc}`\u{00b4}\u{02b9}\u{2032}\u{201b}-(«[{\u{201c}/@_\\+#~".contains(c)
}

fn settings_path(app: &AppHandle) -> Option<PathBuf> {
    app.path().app_config_dir().ok().map(|d| d.join("settings.json"))
}

fn ignored_path(app: &AppHandle) -> Option<PathBuf> {
    app.path().app_config_dir().ok().map(|d| d.join("never-words.json"))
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

pub fn load_ignored(app: &AppHandle) {
    if let Some(p) = ignored_path(app) {
        if let Ok(s) = std::fs::read_to_string(&p) {
            if let Ok(words) = serde_json::from_str::<Vec<String>>(&s) {
                let mut set = ignored_set().lock().unwrap();
                for w in words {
                    let k = norm_ignore_key(&w);
                    if !k.is_empty() { set.insert(k); }
                }
            }
        }
        let _ = IGNORED_PATH.set(p);
    }
}

fn save_ignored(words: &HashSet<String>) {
    let Some(p) = IGNORED_PATH.get() else { return; };
    if let Some(parent) = p.parent() {
        let _ = std::fs::create_dir_all(parent);
    }
    let mut sorted: Vec<&String> = words.iter().collect();
    sorted.sort();
    if let Ok(json) = serde_json::to_string(&sorted) {
        let _ = std::fs::write(p, json);
    }
}

pub fn set_enabled(app: &AppHandle, on: bool) {
    ENABLED.store(on, Ordering::SeqCst);
    if let Some(p) = settings_path(app) {
        if let Some(parent) = p.parent() {
            let _ = std::fs::create_dir_all(parent);
        }
        let mut obj = std::fs::read_to_string(&p)
            .ok()
            .and_then(|s| serde_json::from_str::<serde_json::Value>(&s).ok())
            .and_then(|v| v.as_object().cloned())
            .unwrap_or_default();
        obj.insert("autotype".to_string(), serde_json::Value::Bool(on));
        let _ = std::fs::write(p, serde_json::Value::Object(obj).to_string());
    }
    let _ = app.emit("autotype-state", on);
}

/// For the status line in the window: on/off, whether the keyboard listener runs, words seen.
#[tauri::command]
pub fn autotype_state() -> serde_json::Value {
    serde_json::json!({ "enabled": ENABLED.load(Ordering::SeqCst), "listening": !LISTEN_ERROR.load(Ordering::SeqCst),
                        "words": SEEN.load(Ordering::SeqCst), "fixed": FIXED.load(Ordering::SeqCst) })
}

/// Delete `remove` characters before the cursor and type `text`, then atomically run `after`
/// while clearing `typing` so no keystroke can slip into a lock gap.
fn type_fix(remove: usize, text: &str, after: impl FnOnce(&mut State)) -> bool {
    let st = state();
    let typed = ENIGO.with(|kept| {
        let mut kept = kept.borrow_mut();
        if kept.is_none() {
            match Enigo::new(&Settings::default()) {
                Ok(e) => *kept = Some(e),
                Err(err) => eprintln!("enigo unavailable: {err:?}"),
            }
        }
        let Some(e) = kept.as_mut() else { return false };
        {
            let mut s = st.lock().unwrap();
            s.echo = std::iter::repeat(Echo::Back).take(remove).chain(text.chars().map(Echo::Char)).collect();
            s.echo_since = Some(Instant::now());
            s.typing = true;
            s.mixed = false;
        }
        // X11 maps a spare key for each new letter. Map them first and give the program time to
        // learn the keymap, or the first one can get lost.
        if cfg!(target_os = "linux") {
            for c in text.chars().filter(|c| !c.is_ascii()) { let _ = e.key(EKey::Unicode(c), Direction::Release); }
            if !text.is_ascii() { std::thread::sleep(Duration::from_millis(40)); }
        }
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
        true
    });
    if !typed {
        st.lock().unwrap().typing = false;
        return false;
    }
    std::thread::sleep(Duration::from_millis(30));
    let mut s = st.lock().unwrap();
    if s.mixed { reset(&mut s); } else { after(&mut s); }
    s.seq += 1;
    s.sent = s.seq;                      // nothing new to check until a key is typed
    s.typing = false;
    true
}

fn is_modifier(k: Key) -> bool {
    matches!(k, Key::ShiftLeft | Key::ShiftRight | Key::CapsLock | Key::AltGr)
}

/// Is this key press one we typed ourselves? Anything else during a fix is the user typing.
fn is_echo(s: &mut State, k: Key, name: Option<&str>) -> bool {
    if s.echo.is_empty() { return false; }
    if s.echo_since.map_or(true, |t| t.elapsed() > Duration::from_secs(2)) { s.echo.clear(); return false; }
    if is_modifier(k) { return false; }
    let ok = match s.echo[0] {
        Echo::Back => k == Key::Backspace,
        Echo::Char(c) => k != Key::Backspace && (!c.is_ascii() || name.map_or(true, |n| n.chars().next() == Some(c))),
    };
    if ok {
        s.echo.pop_front();
    } else if !s.typing {
        // Resync immediately so a single dropped/mismatched echo does not swallow user keys for 2s.
        s.echo.clear();
    }
    ok
}

fn reset(s: &mut State) { s.words.clear(); s.last.clear(); }

fn on_event(ev: Event, mods: &mut HashSet<Key>) {
    let st = state();
    let mut s = st.lock().unwrap();
    match ev.event_type {
        EventType::ButtonPress(_) => { reset(&mut s); s.seq += 1; }
        EventType::KeyRelease(k) => {
            if k == Key::Backspace { BACKSPACE_DOWN.store(false, Ordering::SeqCst); }
            mods.remove(&k);
        }
        EventType::KeyPress(k) => {
            if is_echo(&mut s, k, ev.name.as_deref()) { return; }
            if s.typing {                              // typed over a fix: unsure what is on screen
                if !is_modifier(k) { s.mixed = true; }
                return;
            }
            s.seq += 1;
            s.last_key = Instant::now();
            match k {
                Key::ControlLeft | Key::ControlRight | Key::Alt | Key::MetaLeft | Key::MetaRight => { mods.insert(k); return; }
                Key::ShiftLeft | Key::ShiftRight | Key::CapsLock | Key::AltGr => return,
                Key::Backspace => {
                    BACKSPACE_DOWN.store(true, Ordering::SeqCst);
                    let last = std::mem::take(&mut s.last);
                    if last.is_empty() || !ENABLED.load(Ordering::SeqCst) {
                        s.words.erase();
                        return;
                    }
                    // right after a fix: the Backspace removed one character, put the rest back
                    let (remove, text) = s.words.undo(&last);
                    s.typing = true;
                    s.mixed = false;
                    drop(s);
                    std::thread::spawn(move || {
                        let _guard = fix_lock().lock().unwrap();
                        // while the user still holds Backspace, one we press is swallowed
                        let pressed = Instant::now();
                        while BACKSPACE_DOWN.load(Ordering::SeqCst) && pressed.elapsed() < Duration::from_secs(1) {
                            std::thread::sleep(Duration::from_millis(5));
                        }
                        std::thread::sleep(Duration::from_millis(120));
                        {   // more keys already (Backspace again): the user is deleting, so leave the text alone
                            let st = state();
                            let mut s = st.lock().unwrap();
                            if s.mixed { reset(&mut s); s.typing = false; return; }
                        }
                        type_fix(remove, &text, |_| {});
                    });
                    return;
                }
                _ => {}
            }
            if !mods.is_empty() { reset(&mut s); return; }   // shortcuts
            let ch = ev.name.as_deref().and_then(|n| { let mut c = n.chars(); let f = c.next()?; c.next().is_none().then_some(f) });
            match ch {
                Some(c) if is_text_char(c) => {
                    // the space after a word corrected without waiting: Backspace still brings it back
                    if !(BOUNDARY.contains(c) && !s.words.ends_word()) { s.last.clear(); }
                    if BOUNDARY.contains(c) { SEEN.fetch_add(1, Ordering::SeqCst); }
                    s.words.push(c);
                }
                _ => reset(&mut s),            // Enter, Tab, arrows, Escape…: the cursor may have moved
            }
        }
        _ => {}
    }
}

fn norm_ignore_key(w: &str) -> String {
    w.trim_matches(|c: char| matches!(c,
        '\'' | '\u{2018}' | '\u{2019}' | '\u{02bb}' | '\u{02bc}' | '`' | '\u{00b4}'
        | '\u{02b9}' | '\u{2032}' | '\u{201b}' | '"' | '\u{201c}' | '\u{201d}' | '«' | '»' | '-'
    ))
    .to_lowercase()
    .replace(['\u{2018}', '\u{2019}', '\u{02bb}', '\u{02bc}', '`', '\u{00b4}', '\u{02b9}', '\u{2032}', '\u{201b}'], "'")
}

fn ignore_words_list(words: &[String]) {
    if words.is_empty() { return; }
    let snapshot = {
        let mut set = ignored_set().lock().unwrap();
        let mut changed = false;
        for w in words {
            let k = norm_ignore_key(w);
            if !k.is_empty() && set.insert(k) { changed = true; }
        }
        if changed { Some(set.clone()) } else { None }
    };
    if let Some(set) = snapshot { save_ignored(&set); }
}

#[tauri::command]
pub fn autotype_ignored() -> Vec<String> {
    let mut out: Vec<String> = ignored_set().lock().unwrap().iter().cloned().collect();
    out.sort();
    out
}

#[tauri::command]
pub fn autotype_ignore(word: String) {
    ignore_words_list(&word.split_whitespace().map(String::from).collect::<Vec<_>>());
}

#[tauri::command]
pub fn autotype_unignore(word: String) {
    let k = norm_ignore_key(&word);
    let snapshot = {
        let mut set = ignored_set().lock().unwrap();
        if set.remove(&k) { Some(set.clone()) } else { None }
    };
    if let Some(set) = snapshot { save_ignored(&set); }
}

#[tauri::command]
pub fn autotype_clear_ignored() {
    let snapshot = {
        let mut set = ignored_set().lock().unwrap();
        if set.is_empty() { None } else { set.clear(); Some(set.clone()) }
    };
    if let Some(set) = snapshot { save_ignored(&set); }
}

pub fn start(app: AppHandle, enabled: bool) {
    ENABLED.store(enabled, Ordering::SeqCst);
    load_ignored(&app);
    std::thread::spawn(move || {
        let mut mods: HashSet<Key> = HashSet::new();
        if let Err(e) = listen(move |ev| on_event(ev, &mut mods)) {
            eprintln!("keyboard listener unavailable: {e:?}");   // e.g. Wayland, or no macOS permission
            LISTEN_ERROR.store(true, Ordering::SeqCst);
        }
    });
    std::thread::spawn(move || correct_loop(app));
}

/// Check the words shortly after each one is finished, and retype what should change.
fn correct_loop(app: AppHandle) {
    let fixer = match Fixer::new() {
        Ok(f) => f,
        Err(e) => {
            eprintln!("corrections unavailable: {e}");
            LISTEN_ERROR.store(true, Ordering::SeqCst);
            let _ = app.emit("autotype-state", false);
            return;
        }
    };
    loop {
        std::thread::sleep(Duration::from_millis(10));
        if !ENABLED.load(Ordering::SeqCst) { continue; }
        let st = state();
        let (seq, typed) = {
            let mut s = st.lock().unwrap();
            if s.typing || s.sent == s.seq || s.words.is_empty() { continue; }
            let wait = if s.words.ends_word() { AFTER_WORD } else { PAUSE };
            if s.last_key.elapsed() < wait { continue; }
            s.sent = s.seq;
            (s.seq, s.words.typed())
        };
        let ignored = autotype_ignored();
        let fixed = match fixer.fix(&typed, ignored) {
            Ok(f) => f,
            Err(e) => { eprintln!("correction failed: {e}"); continue; }
        };
        let plan = {
            let mut s = st.lock().unwrap();
            if s.typing || s.seq != seq { continue; }      // the user typed on: check again later
            let Some(plan) = s.words.plan(&fixed) else { continue };
            s.typing = true;
            plan
        };
        let _guard = fix_lock().lock().unwrap();
        let (remove, text) = (plan.remove, plan.text.clone());
        type_fix(remove, &text, |s| {
            FIXED.fetch_add(plan.changes.len() as u64, Ordering::SeqCst);
            s.last = s.words.apply(plan);
        });
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fresh_state() -> State {
        State {
            words: Words::default(), seq: 0, last_key: Instant::now(), sent: 0, last: Vec::new(),
            echo: VecDeque::new(), echo_since: None, typing: false, mixed: false,
        }
    }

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

    #[test]
    fn tracks_urls_emails_and_identifiers() {
        for c in ['/', '@', '_', '\\', '+', '#', '~'] {
            assert!(is_text_char(c), "expected {c:?} to be tracked as a text char");
        }
        assert!(!is_text_char('\n'));
        assert!(!is_text_char('\t'));
    }

    #[test]
    fn is_echo_resyncs_on_mismatch_and_ignores_modifiers() {
        let mut s = fresh_state();
        s.echo = VecDeque::from([Echo::Back, Echo::Char('ş')]);
        s.echo_since = Some(Instant::now());

        // Modifier keys do not consume or clear expected echoes
        assert!(!is_echo(&mut s, Key::ShiftLeft, None));
        assert_eq!(s.echo.len(), 2);

        // Matching Backspace pops the first echo
        assert!(is_echo(&mut s, Key::Backspace, None));
        assert_eq!(s.echo.len(), 1);

        // Mismatch clears the queue immediately so user keys are not dropped for 2s
        assert!(!is_echo(&mut s, Key::Backspace, None));
        assert!(s.echo.is_empty());
    }
}
