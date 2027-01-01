//! The last words typed, each as typed and as it is on screen now.

pub const BOUNDARY: &str = " .,!?;:)]}\"»…\u{201d}\u{2014}\u{2013}";

const MAX_CHARS: usize = 160;   // kept on screen, as context
const REVISABLE: usize = 6;     // only this many of the last words may still change

struct Token {
    typed: String,              // a word, or one boundary character
    shown: String,              // what is on screen for it
}

/// What the user has said about words, by where they start (in characters): taken back with
/// Backspace, or a new letter deleted and the old spelling typed again.
#[derive(Default)]
struct Memory {
    done: Vec<(usize, String, String)>,         // corrections on screen: start, as shown, as typed
    kept: Vec<(usize, String)>,                 // left as typed, while the word keeps beginning like this
    refused: Vec<(usize, usize, String)>,       // start, end of the deleted new letter, as typed
}

fn plain(s: &str) -> String {
    s.to_lowercase().replace(['\u{2018}', '\u{2019}', '\u{02bb}', '\u{02bc}', '`', '\u{00b4}', '\u{02b9}', '\u{2032}', '\u{201b}'], "'")
}

impl Memory {
    fn corrected(&mut self, start: usize, shown: &str, typed: &str) {
        self.done.retain(|d| d.0 != start);
        self.done.push((start, shown.to_string(), typed.to_string()));
    }

    fn reverted(&mut self, start: usize, typed: &str) {
        self.done.retain(|d| d.0 != start);
        self.kept.retain(|k| k.0 != start);
        self.kept.push((start, plain(typed)));
    }

    /// Text was deleted back to `end` characters.
    fn erased_to(&mut self, end: usize) {
        self.kept.retain(|(start, word)| *start + word.chars().count() <= end);
        for (start, shown, typed) in &mut self.done {
            let mut old = 0;                                // where the same letter is in the typed word
            for (i, c) in shown.chars().enumerate() {
                let new = "öğşçÖĞŞÇ".contains(c);
                old += if new { 2 } else { 1 };
                if new && *start + i >= end { self.refused.push((*start, old, plain(typed))); }
            }
            *shown = shown.chars().take(end.saturating_sub(*start)).collect();
        }
        self.done.retain(|d| !d.1.is_empty());
    }

    fn keeps(&mut self, start: usize, word: &str) -> bool {
        let word = plain(word);
        if let Some(k) = self.kept.iter_mut().find(|k| k.0 == start && word.starts_with(&k.1)) {
            k.1 = word;                                     // it grows: deleting any of it now counts
            return true;
        }
        self.refused.iter().any(|(s, len, typed)| {
            *s == start && word.chars().count() >= *len && (word.starts_with(typed) || typed.starts_with(&word))
        })
    }

    /// The first `n` characters are no longer remembered.
    fn forget_first(&mut self, n: usize) {
        self.done.retain(|d| d.0 >= n);
        self.kept.retain(|k| k.0 >= n);
        self.refused.retain(|r| r.0 >= n);
        self.done.iter_mut().for_each(|d| d.0 -= n);
        self.kept.iter_mut().for_each(|k| k.0 -= n);
        self.refused.iter_mut().for_each(|r| r.0 -= n);
    }
}

#[derive(Default)]
pub struct Words(Vec<Token>, Memory);

pub struct Plan {
    pub remove: usize,                      // Backspaces to press
    pub text: String,                       // then type this
    pub changes: Vec<(usize, String)>,      // token index and its new form
}

fn is_boundary(s: &str) -> bool {
    s.chars().next().map_or(false, |c| BOUNDARY.contains(c))
}

/// The smallest (characters to delete, text to type) that turns `from` into `to` at the cursor.
pub fn diff(from: &str, to: &str) -> (usize, String) {
    let common = from.chars().zip(to.chars()).take_while(|(a, b)| a == b).count();
    (from.chars().count() - common, to.chars().skip(common).collect())
}

/// Split like the tokens are built: runs of word characters and single boundary characters.
fn split(s: &str) -> Vec<String> {
    let mut out: Vec<String> = Vec::new();
    for c in s.chars() {
        match out.last_mut() {
            Some(last) if !BOUNDARY.contains(c) && !is_boundary(last) => last.push(c),
            _ => out.push(c.to_string()),
        }
    }
    out
}

impl Words {
    pub fn clear(&mut self) { self.0.clear(); self.1 = Memory::default(); }

    pub fn is_empty(&self) -> bool { self.0.is_empty() }

    fn start(&self, i: usize) -> usize { self.0[..i].iter().map(|t| t.shown.chars().count()).sum() }

    pub fn typed(&self) -> String { self.0.iter().map(|t| t.typed.as_str()).collect() }

    fn shown(&self) -> String { self.0.iter().map(|t| t.shown.as_str()).collect() }

    pub fn ends_word(&self) -> bool { self.0.last().map_or(false, |t| is_boundary(&t.typed)) }

    pub fn push(&mut self, c: char) {
        match self.0.last_mut() {
            Some(t) if !BOUNDARY.contains(c) && !is_boundary(&t.typed) => {
                t.typed.push(c);
                t.shown.push(c);
            }
            _ => self.0.push(Token { typed: c.to_string(), shown: c.to_string() }),
        }
        let mut total: usize = self.0.iter().map(|t| t.shown.chars().count()).sum();
        while total > MAX_CHARS && !self.0.is_empty() {
            let n = self.0.remove(0).shown.chars().count();
            self.1.forget_first(n);
            total -= n;
        }
    }

    /// Backspace: the user now edits what is on screen.
    pub fn erase(&mut self) {
        let Some(t) = self.0.last_mut() else { return };
        if t.typed != t.shown { t.typed = t.shown.clone(); }
        t.typed.pop();
        t.shown.pop();
        if t.shown.is_empty() { self.0.pop(); }
        let end = self.start(self.0.len());
        self.1.erased_to(end);
    }

    /// What to retype so the screen matches `fixed`, the conversion of `typed()`.
    pub fn plan(&mut self, fixed: &str) -> Option<Plan> {
        let new = split(fixed);
        if new.len() != self.0.len() { return None; }
        let mut seen = 0;
        let mut changes = Vec::new();
        for i in (0..self.0.len()).rev() {
            if is_boundary(&self.0[i].typed) { continue; }    // the fixer decides about an unfinished word
            seen += 1;
            if seen > REVISABLE { break; }
            let start = self.start(i);
            if new[i] != self.0[i].shown && !self.1.keeps(start, &self.0[i].typed) { changes.push((i, new[i].clone())); }
        }
        let first = changes.iter().map(|c| c.0).min()?;
        let old: String = self.0[first..].iter().map(|t| t.shown.as_str()).collect();
        let next: String = (first..self.0.len())
            .map(|i| changes.iter().find(|c| c.0 == i).map_or(self.0[i].shown.as_str(), |c| c.1.as_str()))
            .collect();
        let (remove, text) = diff(&old, &next);
        Some(Plan { remove, text, changes })
    }

    /// The plan is on screen. Returns what it replaced, for `undo`.
    pub fn apply(&mut self, plan: Plan) -> Vec<(usize, String)> {
        plan.changes.into_iter()
            .map(|(i, new)| {
                let start = self.start(i);
                self.1.corrected(start, &new, &self.0[i].typed);
                (i, std::mem::replace(&mut self.0[i].shown, new))
            })
            .collect()
    }

    /// Backspace right after a fix, which has already removed one character: put the earlier forms
    /// (and that character) back and keep them. Returns what to retype.
    pub fn undo(&mut self, last: &[(usize, String)]) -> (usize, String) {
        let mut screen = self.shown();
        screen.pop();
        for (i, before) in last {
            if *i < self.0.len() {
                self.0[*i].shown = before.clone();
                let start = self.start(*i);
                self.1.reverted(start, &self.0[*i].typed);
            }
        }
        diff(&screen, &self.shown())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn typed(s: &str) -> Words {
        let mut w = Words::default();
        s.chars().for_each(|c| w.push(c));
        w
    }

    fn apply(w: &mut Words, fixed: &str) -> (usize, String, Vec<(usize, String)>) {
        let plan = w.plan(fixed).expect("a change");
        let (remove, text) = (plan.remove, plan.text.clone());
        (remove, text, w.apply(plan))
    }

    #[test]
    fn retypes_from_the_first_changed_letter() {
        let mut w = typed("salom shahar ");
        let (remove, text, _) = apply(&mut w, "salom şahar ");
        assert_eq!((remove, text.as_str()), (7, "şahar "));
        assert_eq!((w.shown().as_str(), w.typed().as_str()), ("salom şahar ", "salom shahar "));
        assert!(w.plan("salom şahar ").is_none());
    }

    #[test]
    fn a_later_word_can_give_the_typed_form_back() {
        let mut w = typed("show ");
        apply(&mut w, "şow ");
        "time ".chars().for_each(|c| w.push(c));
        let (remove, text, _) = apply(&mut w, "show time ");
        assert_eq!((remove, text.as_str()), (9, "show time "));
    }

    fn type_in(w: &mut Words, s: &str) { s.chars().for_each(|c| w.push(c)); }

    #[test]
    fn a_certain_word_is_corrected_before_the_space() {
        let mut w = typed("shahar");
        let (remove, text, last) = apply(&mut w, "şahar");
        assert_eq!((remove, text.as_str()), (6, "şahar"));
        assert_eq!(w.undo(&last), (4, "shahar".to_string()));      // screen was "şaha"
        type_in(&mut w, "lar ");
        assert!(w.plan("şaharlar ").is_none());
    }

    #[test]
    fn backspace_brings_the_typed_word_back_and_it_stays() {
        let mut w = typed("shahar ");
        let (_, _, last) = apply(&mut w, "şahar ");
        assert_eq!(w.undo(&last), (5, "shahar ".to_string()));     // screen was "şahar"
        w.erase();
        type_in(&mut w, "lik shahar ");                            // typing on keeps it; elsewhere it is corrected
        let (_, _, changed) = apply(&mut w, "şaharlik şahar ");
        assert_eq!(changed.len(), 1);
        assert_eq!(w.shown(), "shaharlik şahar ");
    }

    #[test]
    fn fixing_a_typo_in_a_kept_word_corrects_it_again() {
        let mut w = typed("shahar ");
        let (_, _, last) = apply(&mut w, "şahar ");
        w.undo(&last);
        w.erase();
        w.erase();
        type_in(&mut w, "r ");
        assert!(w.plan("şahar ").is_some());
    }

    #[test]
    fn retyping_the_old_spelling_of_a_deleted_letter_keeps_it() {
        let mut w = typed("salom shahar ");
        apply(&mut w, "salom şahar ");
        (0..6).for_each(|_| w.erase());                            // "şahar " is gone
        type_in(&mut w, "shahar shahar ");
        let (_, _, changed) = apply(&mut w, "salom şahar şahar ");
        assert_eq!(changed.len(), 1);
        assert_eq!(w.shown(), "salom shahar şahar ");
    }

    #[test]
    fn another_word_in_the_same_place_is_corrected() {
        let mut w = typed("shahar ");
        apply(&mut w, "şahar ");
        (0..6).for_each(|_| w.erase());
        type_in(&mut w, "shirin ");
        assert!(w.plan("şirin ").is_some());
    }

    #[test]
    fn backspace_edits_what_is_on_screen() {
        let mut w = typed("shahar ");
        apply(&mut w, "şahar ");
        w.erase();
        w.erase();
        assert_eq!(w.typed(), "şaha");
    }
}
