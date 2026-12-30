// Release files offered on the website: the newest GitHub release, or VERSION when GitHub cannot be asked.
// A test checks that VERSION is the newest dated version in CHANGELOG.md.
export let VERSION = "0.1.7";
const names = (VERSION) => ({
  windows: `yozuv_${VERSION}_x64-setup.exe`,
  msi: `yozuv_${VERSION}_x64_en-US.msi`,
  mac: `yozuv_${VERSION}_universal.dmg`,
  deb: `yozuv_${VERSION}_amd64.deb`,
  rpm: `yozuv-${VERSION}-1.x86_64.rpm`,
  appimage: `yozuv_${VERSION}_amd64.AppImage`,
  extension: `yozuv-extension-${VERSION}.zip`,
});
export let FILES = names(VERSION);
/** Direct download link: the file starts downloading, no page opens. */
export const url = (key) => `https://github.com/umrzoq019/yozuv/releases/download/v${VERSION}/${FILES[key]}`;

/** Files the fallback release does not have. */
export const PENDING = ["mac"];
/** SHA-256 of each file, as GitHub reports it. */
export const checksums = {};

/**
 * Switch to the newest release that already has its installers and return the keys of the files it
 * lacks. A release published a moment ago, still being built, is passed over.
 */
export async function pendingFiles() {
  try {
    const r = await fetch("https://api.github.com/repos/umrzoq019/yozuv/releases?per_page=5");
    if (!r.ok) return PENDING;
    for (const release of await r.json()) {
      if (release.draft || release.prerelease) continue;
      const version = release.tag_name.replace(/^v/, ""), files = names(version);
      const assets = new Map(release.assets.map((a) => [a.name, a]));
      if (!assets.has(files.windows) || !assets.has(files.deb)) continue;
      VERSION = version;
      FILES = files;
      for (const [key, name] of Object.entries(files)) {
        const sum = assets.get(name)?.digest?.match(/^sha256:([0-9a-f]{64})$/)?.[1];
        if (sum) checksums[key] = sum;
      }
      return Object.keys(files).filter((key) => !assets.has(files[key]));
    }
  } catch { /* offline or rate limited */ }
  return PENDING;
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
