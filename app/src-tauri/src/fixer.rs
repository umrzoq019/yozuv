//! Runs the yozuv library (the same JavaScript as the website and npm) inside the app.

use rquickjs::loader::{BuiltinLoader, BuiltinResolver};
use rquickjs::{CatchResultExt, Context, Function, Module, Runtime};

const SOURCES: [(&str, &str); 4] = [
    ("autofix.js", include_str!("../js/autofix.js")),
    ("yozuv/index.js", include_str!("../../../telegram-bot/public/yozuv/index.js")),
    ("yozuv/brands.js", include_str!("../../../telegram-bot/public/yozuv/brands.js")),
    ("yozuv/cyrillic-words.js", include_str!("../../../telegram-bot/public/yozuv/cyrillic-words.js")),
];

pub struct Fixer {
    context: Context,
}

impl Fixer {
    pub fn new() -> Result<Self, String> {
        let runtime = Runtime::new().map_err(|e| e.to_string())?;
        runtime.set_max_stack_size(1024 * 1024);
        let (mut resolver, mut loader) = (BuiltinResolver::default(), BuiltinLoader::default());
        for (name, source) in SOURCES {
            resolver.add_module(name);
            loader.add_module(name, source);
        }
        runtime.set_loader(resolver, loader);
        let context = Context::full(&runtime).map_err(|e| e.to_string())?;
        context.with(|ctx| {
            let start = r#"import { fix } from "autofix.js"; globalThis.fix = fix;"#;
            Module::evaluate(ctx.clone(), "start", start)
                .and_then(|done| done.finish::<()>())
                .catch(&ctx)
                .map_err(|e| e.to_string())
        })?;
        Ok(Self { context })
    }

    /// `text` as typed, with its finished old-spelling words in the 2027 alphabet.
    pub fn fix(&self, text: &str, ignored: Vec<String>) -> Result<String, String> {
        self.context.with(|ctx| {
            let fix: Function = ctx.globals().get("fix").map_err(|e| e.to_string())?;
            fix.call::<_, String>((text, ignored)).catch(&ctx).map_err(|e| e.to_string())
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fix(text: &str) -> String {
        Fixer::new().unwrap().fix(text, vec![]).unwrap()
    }

    #[test]
    fn corrects_finished_words_only() {
        assert_eq!(fix("salom shahar choy"), "salom şahar choy");
        assert_eq!(fix("o'zbek tili, "), "özbek tili, ");
    }

    #[test]
    fn leaves_english_links_and_ignored_words() {
        assert_eq!(fix("watch the show "), "watch the show ");
        assert_eq!(fix("kun.uz/shahar va @shahar "), "kun.uz/shahar va @shahar ");
        assert_eq!(Fixer::new().unwrap().fix("Shahar choy ", vec!["shahar".into()]).unwrap(), "Shahar çoy ");
    }

    #[test]
    fn is_fast_enough_to_run_after_every_word() {
        let fixer = Fixer::new().unwrap();
        let text = "bugun men shahardagi choyxonaga bordim va o'zbek tilida gaplashdik ".repeat(3);
        fixer.fix(&text, vec![]).unwrap();
        let start = std::time::Instant::now();
        fixer.fix(&text, vec![]).unwrap();
        println!("fix of {} chars: {:?}", text.len(), start.elapsed());
        assert!(start.elapsed() < std::time::Duration::from_millis(500));
    }
}
