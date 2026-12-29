// Release files offered on the website. Raise VERSION with each release (a test checks it).
export const VERSION = "0.1.7";
const BASE = `https://github.com/umrzoq019/yozuv/releases/download/v${VERSION}/`;
export const FILES = {
  windows: `yozuv_${VERSION}_x64-setup.exe`,
  msi: `yozuv_${VERSION}_x64_en-US.msi`,
  mac: `yozuv_${VERSION}_universal.dmg`,
  deb: `yozuv_${VERSION}_amd64.deb`,
  rpm: `yozuv-${VERSION}-1.x86_64.rpm`,
  appimage: `yozuv_${VERSION}_amd64.AppImage`,
  extension: `yozuv-extension-${VERSION}.zip`,
};
/** Direct download link: the file starts downloading, no page opens. */
export const url = (key) => BASE + FILES[key];

/** Files the release does not have yet (its build is still waiting for a runner, say). */
export const PENDING = ["mac"];

/** The keys of the missing files, asked from GitHub so the page heals by itself; PENDING if it cannot be asked. */
export async function pendingFiles() {
  try {
    const r = await fetch(`https://api.github.com/repos/umrzoq019/yozuv/releases/tags/v${VERSION}`);
    if (!r.ok) return PENDING;
    const names = new Set((await r.json()).assets.map((a) => a.name));
    return Object.keys(FILES).filter((key) => !names.has(FILES[key]));
  } catch { return PENDING; }
}

/** The visitor's system: windows, mac, linux, android, ios or null. */
export function detectOS() {
  const ua = navigator.userAgent, p = (navigator.userAgentData?.platform || navigator.platform || "").toLowerCase();
  if (/android/i.test(ua)) return "android";
  if (/iphone|ipad|ipod/i.test(ua) || (p === "macintel" && navigator.maxTouchPoints > 1)) return "ios";
  if (p.startsWith("win") || /windows/i.test(ua)) return "windows";
  if (p.startsWith("mac") || /mac os/i.test(ua)) return "mac";
  if (p.includes("linux") || /linux/i.test(ua)) return "linux";
  return null;
}
