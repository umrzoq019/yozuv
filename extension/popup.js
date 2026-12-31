import { convert } from "./lib/index.js";

const t = (key) => chrome.i18n.getMessage(key);
document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => { el.placeholder = t(el.dataset.i18nPlaceholder); });

const input = document.getElementById("in");
const out = document.getElementById("out");
const target = () => document.querySelector("input[name=to]:checked").value;
const keep = document.getElementById("keep");
const update = () => { out.textContent = convert(input.value, target(), keep.value.split(/[\s,;]+/).filter(Boolean)).text; };
keep.addEventListener("input", () => { chrome.storage.local.set({ keep: keep.value }); update(); });
chrome.storage.local.get({ keep: "" }).then((cfg) => { keep.value = cfg.keep; update(); });
input.addEventListener("input", update);
document.querySelectorAll("input[name=to]").forEach((r) => r.addEventListener("change", update));
document.getElementById("copy").addEventListener("click", async () => {
  await navigator.clipboard.writeText(out.textContent);
  document.getElementById("copy").textContent = t("copied");
  setTimeout(() => { document.getElementById("copy").textContent = t("copy"); }, 1500);
});

// As-you-type mode: needs access to all sites, asked for only when switched on
const auto = document.getElementById("auto"), siteRow = document.getElementById("site-row"), siteOff = document.getElementById("site-off");
const msg = document.getElementById("auto-msg");
let host = "";
chrome.tabs?.query({ active: true, currentWindow: true }).then(([tab]) => {
  try { host = new URL(tab.url).hostname; } catch {}
  document.getElementById("site-name").textContent = host;
  refresh();
}).catch(refresh);
async function refresh() {
  const cfg = await chrome.storage.local.get({ autotype: false, off: [] });
  auto.checked = cfg.autotype;
  siteRow.hidden = !cfg.autotype || !host;
  siteOff.checked = cfg.off.includes(host);
}
auto.addEventListener("change", async () => {
  msg.textContent = "";
  if (auto.checked) {
    const granted = await chrome.permissions.request({ origins: ["<all_urls>"] });
    if (!granted) { auto.checked = false; msg.textContent = t("autoTypeDenied"); return; }
    await chrome.runtime.sendMessage({ type: "autotype", on: true });
  } else {
    await chrome.runtime.sendMessage({ type: "autotype", on: false });
    await chrome.permissions.remove({ origins: ["<all_urls>"] });
  }
  refresh();
});
siteOff.addEventListener("change", async () => {
  const { off } = await chrome.storage.local.get({ off: [] });
  const next = siteOff.checked ? [...new Set([...off, host])] : off.filter((h) => h !== host);
  await chrome.storage.local.set({ off: next });
});
