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
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{Arc, Mutex, OnceLock};
use std::time::{Duration, Instant};
use tauri::{AppHandle, Emitter, Manager};

const PAUSE: Duration = Duration::from_millis(350);   // fix after this long without a key
const MAX_TAIL: usize = 120;                           // characters kept since the last pause

#[derive(Clone, Copy, PartialEq, Debug)]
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
static FIX_LOCK: OnceLock<Mutex<()>> = OnceLock::new();
static IGNORED: OnceLock<Mutex<HashSet<String>>> = OnceLock::new();
static IGNORED_PATH: OnceLock<PathBuf> = OnceLock::new();
static ENABLED: AtomicBool = AtomicBool::new(true);
static LISTEN_ERROR: AtomicBool = AtomicBool::new(false);
static SEEN: AtomicU64 = AtomicU64::new(0);   // words seen, for the status line

fn state() -> Arc<Mutex<State>> {
    STATE.get_or_init(|| Arc::new(Mutex::new(State {
        tail: String::new(), seq: 0, last_key: Instant::now(), sent: 0, last: None,
        echo: VecDeque::new(), echo_since: None, typing: false,
    }))).clone()
}

fn fix_lock() -> &'static Mutex<()> {
    FIX_LOCK.get_or_init(|| Mutex::new(()))
}

fn ignored_set() -> &'static Mutex<HashSet<String>> {
    IGNORED.get_or_init(|| Mutex::new(HashSet::new()))
}

#[derive(Serialize, Clone)]
struct Tail { seq: u64, tail: String }

const BOUNDARY: &str = " .,!?;:)]}\"»…\u{201d}\u{2014}\u{2013}";

fn is_text_char(c: char) -> bool {
    c.is_alphanumeric()
        || BOUNDARY.contains(c)
        || "'\u{2018}\u{2019}\u{02bb}\u{02bc}`\u{00b4}\u{02b9}\u{2032}\u{201b}-(«[{\u{201c}/@_\\+#~".contains(c)
}

fn settings_path(app: &AppHandle) -> Option<PathBuf> {
    app.path().app_config_dir().ok().map(|d| d.join("settings.json"))
}

fn ignored_path(app: &AppHandle) -> Option<PathBuf> {
    app.path().app_config_dir().ok().map(|d| d.join("ignored.json"))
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
                        "words": SEEN.load(Ordering::SeqCst) })
}

/// Compute the minimal (remove_chars, insert_text) diff keeping the common prefix.
fn fix_diff(from: &str, to: &str) -> (usize, String) {
    let common = from.chars().zip(to.chars()).take_while(|(a, b)| a == b).count();
    let remove = from.chars().count() - common;
    let text: String = to.chars().skip(common).collect();
    (remove, text)
}

/// Delete `remove` characters before the cursor and type `text`, then atomically run `after`
/// while clearing `typing` so no keystroke can slip into a lock gap.
fn type_fix(remove: usize, text: &str, after: impl FnOnce(&mut State)) -> bool {
    let st = state();
    let mut e = match Enigo::new(&Settings::default()) {
        Ok(e) => e,
        Err(err) => {
            eprintln!("enigo unavailable: {err:?}");
            let mut s = st.lock().unwrap();
            s.typing = false;
            return false;
        }
    };
    {
        let mut s = st.lock().unwrap();
        s.echo = std::iter::repeat(Echo::Back).take(remove).chain(text.chars().map(Echo::Char)).collect();
        s.echo_since = Some(Instant::now());
        s.typing = true;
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
    std::thread::sleep(Duration::from_millis(30));
    let mut s = st.lock().unwrap();
    after(&mut s);
    s.typing = false;
    true
}

/// Called by the page with the fixed version of a tail it was sent.
/// Returns `true` if the fix was accepted for typing, `false` if dropped as stale.
#[tauri::command]
pub fn autotype_apply(seq: u64, tail: String, fixed: String) -> bool {
    {
        let st = state();
        let mut s = st.lock().unwrap();
        if s.typing || s.seq != seq || s.tail != tail || tail == fixed || !ENABLED.load(Ordering::SeqCst) {
            return false;
        }
        s.typing = true;   // claim the slot before spawning so another apply cannot race in
    }
    std::thread::spawn(move || {
        let _guard = fix_lock().lock().unwrap();
        let (remove, text) = fix_diff(&tail, &fixed);
        type_fix(remove, &text, |s| {
            s.last = Some((tail, fixed));
            s.tail.clear();
            s.seq += 1;
        });
    });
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
    } else {
        // Resync immediately so a single dropped/mismatched echo does not swallow user keys for 2s.
        s.echo.clear();
    }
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
                        if s.tail.is_empty() && ENABLED.load(Ordering::SeqCst)
                            && typed.chars().count() > 1 && fixed.chars().count() > 0
                        {
                            // the Backspace removed the last character: put back what was typed
                            let back: String = typed.chars().take(typed.chars().count() - 1).collect();
                            let cur: String = fixed.chars().take(fixed.chars().count() - 1).collect();
                            let (remove, text) = fix_diff(&cur, &back);
                            let to_ignore = changed_words(&typed, &fixed);
                            s.typing = true;
                            drop(s);
                            ignore_words_list(&to_ignore);
                            std::thread::spawn(move || {
                                let _guard = fix_lock().lock().unwrap();
                                std::thread::sleep(Duration::from_millis(40));
                                type_fix(remove, &text, |s| {
                                    s.last = None;
                                    s.tail.clear();
                                    s.seq += 1;
                                });
                            });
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

fn norm_ignore_key(w: &str) -> String {
    w.trim_matches(|c: char| matches!(c,
        '\'' | '\u{2018}' | '\u{2019}' | '\u{02bb}' | '\u{02bc}' | '`' | '\u{00b4}'
        | '\u{02b9}' | '\u{2032}' | '\u{201b}' | '"' | '\u{201c}' | '\u{201d}' | '«' | '»' | '-'
    ))
    .to_lowercase()
    .replace(['\u{2018}', '\u{2019}', '\u{02bb}', '\u{02bc}', '`', '\u{00b4}', '\u{02b9}', '\u{2032}', '\u{201b}'], "'")
}

/// Return normalized keys for only the words that actually changed between `typed` and `fixed`.
fn changed_words(typed: &str, fixed: &str) -> Vec<String> {
    let t_words: Vec<&str> = typed.split(|c: char| BOUNDARY.contains(c)).filter(|w| !w.is_empty()).collect();
    let f_words: Vec<&str> = fixed.split(|c: char| BOUNDARY.contains(c)).filter(|w| !w.is_empty()).collect();
    let pairs: Vec<String> = if t_words.len() == f_words.len() {
        t_words.iter().zip(f_words.iter())
            .filter(|(t, f)| t != f)
            .map(|(t, _)| norm_ignore_key(t))
            .filter(|k| !k.is_empty())
            .collect()
    } else {
        t_words.iter()
            .map(|t| norm_ignore_key(t))
            .filter(|k| !k.is_empty())
            .collect()
    };
    pairs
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

    fn fresh_state() -> State {
        State {
            tail: String::new(),
            seq: 0,
            last_key: Instant::now(),
            sent: 0,
            last: None,
            echo: VecDeque::new(),
            echo_since: None,
            typing: false,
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
    fn fix_diff_keeps_common_prefix() {
        assert_eq!(fix_diff("salom shahar ", "salom şahar "), (7, "şahar ".to_string()));
        assert_eq!(fix_diff("o'zbek ", "özbek "), (7, "özbek ".to_string()));
        assert_eq!(fix_diff("şahar", "shahar"), (5, "shahar".to_string()));
        assert_eq!(fix_diff("salom ", "salom "), (0, String::new()));
    }

    #[test]
    fn changed_words_ignores_only_modified_words() {
        assert_eq!(changed_words("salom shahar ", "salom şahar "), vec!["shahar"]);
        assert_eq!(changed_words("salom, Oʻzbekiston!", "salom, Özbekiston!"), vec!["o'zbekiston"]);
        assert_eq!(changed_words("bir shahar choy ", "bir şahar çoy "), vec!["shahar", "choy"]);
        assert!(changed_words("salom ", "salom ").is_empty());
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
