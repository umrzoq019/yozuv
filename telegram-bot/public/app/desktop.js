// Desktop app only (Tauri): the "As you type" tab. The corrections themselves happen in the app
// (app/src-tauri/src/autotype.rs), which keeps working with this window closed.
import { t, onLang, applyI18n } from "/i18n.js";

const ISSUE_URL = "https://github.com/umrzoq019/yozuv/issues/new?template=wrong-word.yml";

const tauri = typeof window !== "undefined" ? window.__TAURI__ : null;
/** The "As you type" tab: the switch, what it is doing, and the words it has been told to leave. */
export function mountDesktop(ui) {
  const panel = document.createElement("div");
  panel.innerHTML = `
    <label class="yz-switch"><input type="checkbox" role="switch"><span data-i="typing_on"></span></label>
    <p class="yz-typing-status" role="status"></p>
    <p class="yz-example"><span>shahar choy</span> <b>şahar çoy</b></p>
    <p class="yz-hint" data-i="typing_note"></p>
    <h3 data-i="never_title"></h3>
    <form class="yz-add"><input type="text" spellcheck="false" data-i-ph="never_ph"><button class="yz-btn yz-small" data-i="never_add"></button></form>
    <p class="yz-hint yz-never-empty" data-i="never_empty"></p>
    <ul class="yz-never"></ul>
    <p><a class="yz-report" href="${ISSUE_URL}" target="_blank" rel="noopener" data-i="report"></a></p>`;
  ui.addView("typing", "tab_typing", panel);
  const box = panel.querySelector("input"), status = panel.querySelector(".yz-typing-status");
  const list = panel.querySelector(".yz-never"), empty = panel.querySelector(".yz-never-empty");
  box.addEventListener("change", async () => { await tauri.core.invoke("autotype_set_enabled", { on: box.checked }); show(); });

  const add = panel.querySelector(".yz-add");
  add.addEventListener("submit", async (e) => {
    e.preventDefault();
    const field = add.querySelector("input");
    await tauri.core.invoke("autotype_ignore", { word: field.value });
    field.value = "";
    show();
  });

  let shown = "";
  async function show() {
    try {
      const s = await tauri.core.invoke("autotype_state");
      box.checked = s.enabled;
      status.textContent = !s.listening ? t("typing_blocked") : !s.enabled ? t("typing_off") : t("typing_counts", s.words, s.fixed);
      const words = await tauri.core.invoke("autotype_ignored");
      empty.hidden = words.length > 0;
      if (shown === JSON.stringify(words) + t("remove")) return;   // keep focus on the buttons
      shown = JSON.stringify(words) + t("remove");
      list.replaceChildren(...words.map((word) => {
        const li = document.createElement("li");
        const b = Object.assign(document.createElement("button"), { type: "button", className: "yz-btn yz-small", textContent: t("remove") });
        b.addEventListener("click", async () => { await tauri.core.invoke("autotype_unignore", { word }); show(); });
        li.append(Object.assign(document.createElement("b"), { textContent: word }), b);
        return li;
      }));
    } catch (e) { status.textContent = "⚠ " + e; }
  }
  onLang(() => { applyI18n(panel); show(); });
  applyI18n(panel);
  show(); setInterval(show, 2000);
}
