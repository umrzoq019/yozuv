import { convert } from "./lib/index.js";

const t = (key) => chrome.i18n.getMessage(key);
document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => { el.placeholder = t(el.dataset.i18nPlaceholder); });

const input = document.getElementById("in");
const out = document.getElementById("out");
const target = () => document.querySelector("input[name=to]:checked").value;
const update = () => { out.textContent = convert(input.value, target()).text; };
input.addEventListener("input", update);
document.querySelectorAll("input[name=to]").forEach((r) => r.addEventListener("change", update));
document.getElementById("copy").addEventListener("click", async () => {
  await navigator.clipboard.writeText(out.textContent);
  document.getElementById("copy").textContent = t("copied");
  setTimeout(() => { document.getElementById("copy").textContent = t("copy"); }, 1500);
});
