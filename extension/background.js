import { convert } from "./lib/index.js";
import { readSelection, writeSelection } from "./page.js";

const t = (key) => chrome.i18n.getMessage(key);
const MENUS = [["new", "menuNew"], ["latin", "menuLatin"], ["cyrillic", "menuCyrillic"]];

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.removeAll(() => {
    for (const [id, key] of MENUS) chrome.contextMenus.create({ id, title: t(key), contexts: ["selection", "editable"] });
  });
});

chrome.contextMenus.onClicked.addListener((info, tab) => convertInPage(tab, info.frameId ?? 0, info.menuItemId));
chrome.commands.onCommand.addListener((command, tab) => {
  if (command === "convert-new") convertInPage(tab, 0, "new");
});

async function convertInPage(tab, frameId, to) {
  if (!tab || tab.id == null) return;
  const target = { tabId: tab.id, frameIds: [frameId] };
  try {
    const [read] = await chrome.scripting.executeScript({ target, func: readSelection });
    const text = read && read.result && read.result.text;
    if (!text) return;
    const out = convert(text, to).text;
    await chrome.scripting.executeScript({ target, func: writeSelection, args: [out, t("copied"), t("notEditable")] });
  } catch (e) {
    // Pages the browser protects (chrome://, the web store) cannot be scripted.
    console.warn("yozuv:", e && e.message);
  }
}

// As-you-type mode (autotype.js): runs in every page only after the user turns it on in the popup and
// grants access to all sites; turning it off removes the script and gives the access back.
const AUTOTYPE = "yozuv-autotype";
async function setAutotype(on, matches = ["<all_urls>"]) {
  const registered = (await chrome.scripting.getRegisteredContentScripts({ ids: [AUTOTYPE] })).length > 0;
  if (on && !registered) {
    await chrome.scripting.registerContentScripts([{ id: AUTOTYPE, js: ["autotype.js"], matches, allFrames: true, runAt: "document_idle" }]);
  } else if (!on && registered) {
    await chrome.scripting.unregisterContentScripts({ ids: [AUTOTYPE] });
  }
  await chrome.storage.local.set({ autotype: on });
}
chrome.runtime.onMessage.addListener((msg, _sender, reply) => {
  if (msg?.type === "word" && typeof msg.word === "string" && msg.word.length < 80) {
    // the text before the word is context: "with" or "the" in front of "chill" marks it as English
    const before = typeof msg.before === "string" ? msg.before.slice(-60) : "";
    reply(convert(before + msg.word, "new").text.match(/[\p{L}\p{M}\p{N}ʻʼ'’‘`\u00b4\u02b9\u2032\u201b-]*$/u)[0]);
    return;
  }
  if (msg?.type === "autotype") { setAutotype(msg.on).then(() => reply({ ok: true }), (e) => reply({ ok: false, error: e.message })); return true; }
});
// Access taken back in the browser's settings: stop the mode too
chrome.permissions.onRemoved.addListener((p) => { if (p.origins?.includes("<all_urls>")) setAutotype(false); });

// Exposed for tests/test_extension_browser.py, which drives the extension in a real browser.
self.convertInPage = convertInPage;
self.setAutotype = setAutotype;
