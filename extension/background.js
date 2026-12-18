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

// Exposed for tests/test_extension_browser.py, which drives the extension in a real browser.
self.convertInPage = convertInPage;
