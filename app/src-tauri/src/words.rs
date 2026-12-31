//! The last words typed, each as typed and as it is on screen now.

pub const BOUNDARY: &str = " .,!?;:)]}\"»…\u{201d}\u{2014}\u{2013}";

const MAX_CHARS: usize = 160;   // kept on screen, as context
const REVISABLE: usize = 6;     // only this many of the last words may still change

struct Token {
    typed: String,              // a word, or one boundary character
    shown: String,              // what is on screen for it
    kept: bool,                 // the user took a correction back
}

#[derive(Default)]
pub struct Words(Vec<Token>);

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
    pub fn clear(&mut self) { self.0.clear(); }

    pub fn typed(&self) -> String { self.0.iter().map(|t| t.typed.as_str()).collect() }

    fn shown(&self) -> String { self.0.iter().map(|t| t.shown.as_str()).collect() }

    pub fn ends_word(&self) -> bool { self.0.last().map_or(false, |t| is_boundary(&t.typed)) }

    pub fn has_finished_word(&self) -> bool {
        self.0.windows(2).any(|w| !is_boundary(&w[0].typed) && is_boundary(&w[1].typed))
    }

    pub fn push(&mut self, c: char) {
        match self.0.last_mut() {
            Some(t) if !BOUNDARY.contains(c) && !is_boundary(&t.typed) => {
                t.typed.push(c);
                t.shown.push(c);
                t.kept = false;           // a longer word is a new word
            }
            _ => self.0.push(Token { typed: c.to_string(), shown: c.to_string(), kept: false }),
        }
        let mut total: usize = self.0.iter().map(|t| t.shown.chars().count()).sum();
        while total > MAX_CHARS && !self.0.is_empty() {
            total -= self.0.remove(0).shown.chars().count();
        }
    }

    /// Backspace: the user now edits what is on screen.
    pub fn erase(&mut self) {
        let Some(t) = self.0.last_mut() else { return };
        if t.typed != t.shown { t.typed = t.shown.clone(); }
        t.typed.pop();
        t.shown.pop();
        if t.shown.is_empty() { self.0.pop(); }
    }

    /// What to retype so the screen matches `fixed`, the conversion of `typed()`.
    pub fn plan(&self, fixed: &str) -> Option<Plan> {
        let new = split(fixed);
        if new.len() != self.0.len() { return None; }
        let mut seen = 0;
        let mut changes = Vec::new();
        for i in (0..self.0.len()).rev() {
            let finished = !is_boundary(&self.0[i].typed) && i + 1 < self.0.len();
            if !finished { continue; }
            seen += 1;
            if seen > REVISABLE { break; }
            if !self.0[i].kept && new[i] != self.0[i].shown { changes.push((i, new[i].clone())); }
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
            .map(|(i, new)| (i, std::mem::replace(&mut self.0[i].shown, new)))
            .collect()
    }

    /// Backspace right after a fix, which has already removed one character: put the earlier forms
    /// back and keep them. Returns what to retype and the words (as typed) that were refused.
    pub fn undo(&mut self, last: &[(usize, String)]) -> (usize, String, Vec<String>) {
        let mut screen = self.shown();
        screen.pop();
        let mut words = Vec::new();
        for (i, before) in last {
            if let Some(t) = self.0.get_mut(*i) {
                t.shown = before.clone();
                t.kept = true;
                words.push(t.typed.clone());
            }
        }
        self.erase();
        let (remove, text) = diff(&screen, &self.shown());
        (remove, text, words)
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

    #[test]
    fn an_unfinished_word_is_left_alone() {
        let mut w = typed("choy shah");
        let (remove, text, _) = apply(&mut w, "çoy şah");
        assert_eq!((remove, text.as_str()), (9, "çoy shah"));
    }

    #[test]
    fn backspace_takes_a_fix_back_and_keeps_the_word() {
        let mut w = typed("shahar ");
        let (_, _, last) = apply(&mut w, "şahar ");
        let (remove, text, words) = w.undo(&last);          // screen was "şahar"
        assert_eq!((remove, text.as_str()), (5, "shahar"));
        assert_eq!(words, vec!["shahar"]);
        w.push(' ');
        assert!(w.plan("şahar ").is_none());
        w.erase();
        "lik ".chars().for_each(|c| w.push(c));             // a longer word is checked again
        assert!(w.plan("şaharlik ").is_some());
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
