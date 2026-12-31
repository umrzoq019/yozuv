// Functions injected into the page by background.js. They only read and write the
// selection: the conversion itself runs in the extension. Each must be self-contained.

/** Return the selected text (or the whole field/editor when nothing is selected). */
export function readSelection() {
  const el = document.activeElement;
  const isField = el && (el.tagName === "TEXTAREA" ||
    (el.tagName === "INPUT" && /^(text|search|url|email|)$/i.test(el.getAttribute("type") || "")));
  if (isField) {
    let s = el.selectionStart, e = el.selectionEnd;
    if (s === e) { s = 0; e = el.value.length; }
    window.__yozuv = { kind: "field", s, e };
    return { text: el.value.slice(s, e) };
  }
  const sel = window.getSelection();
  const editable = el && el.isContentEditable;
  if (editable && sel && sel.isCollapsed) document.execCommand("selectAll");
  window.__yozuv = { kind: editable ? "editable" : "page" };
  return { text: sel ? sel.toString() : "" };
}

/** Put `out` where the selection was; on read-only text, copy it and show a notice. */
export function writeSelection(out, copiedMsg, notEditableMsg) {
  const st = window.__yozuv || {};
  const el = document.activeElement;
  if (st.kind === "field" && el && typeof el.setRangeText === "function") {
    el.focus();
    el.setRangeText(out, st.s, st.e, "select");
    el.dispatchEvent(new Event("input", { bubbles: true }));
    return "replaced";
  }
  if (st.kind === "editable" && document.execCommand("insertText", false, out)) return "replaced";

  const copyFallback = () => {
    const ta = document.createElement("textarea");
    ta.value = out; ta.style.position = "fixed"; ta.style.opacity = "0";
    document.body.appendChild(ta); ta.select();
    try { document.execCommand("copy"); } finally { ta.remove(); }
  };
  (navigator.clipboard ? navigator.clipboard.writeText(out) : Promise.reject()).catch(copyFallback);

  const host = document.createElement("div");
  host.style.cssText = "position:fixed;right:16px;bottom:16px;z-index:2147483647";
  const box = host.attachShadow({ mode: "closed" });
  box.innerHTML = `<style>
    div{font:14px/1.45 system-ui,sans-serif;background:#0b4f6c;color:#fff;padding:12px 14px;border-radius:10px;
        max-width:360px;box-shadow:0 6px 24px rgba(0,0,0,.25)}
    b{display:block;margin-bottom:6px} p{margin:0;white-space:pre-wrap;user-select:text;max-height:9em;overflow:auto}
  </style><div><b></b><p></p></div>`;
  box.querySelector("b").textContent = st.kind === "page" ? copiedMsg : notEditableMsg;
  box.querySelector("p").textContent = out.length > 600 ? out.slice(0, 600) + "…" : out;
  document.documentElement.appendChild(host);
  setTimeout(() => host.remove(), 7000);
  return "copied";
}

/** The page's visible text, piece by piece. Fields, editors and code are left out. */
export function collectPageText() {
  const skip = "script,style,noscript,textarea,input,select,code,pre,kbd,samp,[translate=no],[contenteditable]:not([contenteditable=false])";
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
    acceptNode: (n) => (n.data.trim() && !n.parentElement?.closest(skip) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT),
  });
  const nodes = [];
  while (walker.nextNode()) nodes.push(walker.currentNode);
  window.__yozuvNodes = nodes;
  return nodes.map((n) => n.data);
}

/** Put the converted pieces back, in the order collectPageText gave them. */
export function writePageText(texts) {
  (window.__yozuvNodes || []).forEach((n, i) => { if (n.data !== texts[i]) n.data = texts[i]; });
  delete window.__yozuvNodes;
}
