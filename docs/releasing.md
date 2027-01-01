# Releasing

Publishing a GitHub release builds the package, attaches the files to the release and publishes to PyPI, npm and GitHub Packages (`.github/workflows/publish.yml`). No tokens are stored in the repository: both registries trust this workflow directly (trusted publishing).

## One-time setup

**PyPI:** done (0.1.0 was published by the workflow).

**GitHub Packages:** nothing to set up. Each release also publishes `@umrzoq019/yozuv` there with the workflow's own token, and it shows under **Packages** on the repository page. The first time, open the package's **Package settings** and check that its visibility is **Public**.

**npm:** 0.1.0 was published by hand, because npm only lets you link a package that already exists. Link it once:

1. Sign in at [npmjs.com](https://www.npmjs.com), open the `yozuv` package, then **Settings → Trusted Publisher → GitHub Actions**.
2. Fill in: organization or user `umrzoq019`, repository `yozuv`, workflow filename `publish.yml`, environment `npm`. Save.
   If you'd rather not link it, use a token instead: on npmjs.com, **Access Tokens → Generate New Token → Granular Access Token** with read and write access to `yozuv`, then save it on GitHub under **Settings → Secrets and variables → Actions → New repository secret**, named `NPM_TOKEN`. The workflow uses it when trusted publishing isn't linked.
3. Optional, on the same page: under **Publishing access**, choose to require two-factor authentication and disallow tokens. The workflow still works, and nobody can publish with a stolen token.

## Each release

1. Raise the version in `pyproject.toml`, `js/package.json`, `server.json`, `yozuv/__init__.py`, `extension/manifest.json`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `android/app/build.gradle` (also raise `versionCode`) and `telegram-bot/public/downloads.js` (the tests check they match). The website's download buttons point at that release's files, so they work once the release is published.
2. Add a section at the top of `CHANGELOG.md`.
3. Commit and push to `main`, and wait for the tests to pass.
4. On GitHub: **Releases → Draft a new release**, tag `vX.Y.Z` (the same version), title `yozuv X.Y.Z`, paste the changelog section, **Publish release**.
5. Check the **Actions** tab: the `publish` run should be green, and the new version should show on [PyPI](https://pypi.org/project/yozuv/), [npm](https://www.npmjs.com/package/yozuv), [GitHub Packages](https://github.com/umrzoq019/yozuv/packages) and the [MCP Registry](https://registry.modelcontextprotocol.io/v0/servers?search=io.github.umrzoq019/yozuv).

6. The Telegram bot, website and online MCP server run a copy of the library in `telegram-bot/yozuv/`, so a push deploys them without waiting for PyPI. After changing `yozuv/`, run `cp yozuv/*.py telegram-bot/yozuv/` (a test checks the two match).

If a job fails after the other registry has published, fix the cause and re-run only the failed job from the Actions tab: each job skips a version that is already published.

## README

PyPI shows `README.md` and npm shows `js/README.md`. Edit `README.md`, then copy it over `js/README.md`; the tests fail if the two differ.

## Website

The converter on the home page (`telegram-bot/public/`) runs a copy of the JavaScript library. After changing `js/index.js`, `js/cyrillic-words.js` or `js/brands.js`, copy them over (and when adding a file, list it in `telegram-bot/public/sw.js` and raise `CACHE`):

```bash
cp js/index.js js/cyrillic-words.js js/brands.js telegram-bot/public/yozuv/
```

The tests fail if the copies differ.

## Browser extension

`extension/` is the Chrome, Edge, Yandex, Opera and Brave extension. It runs its own copy of the JavaScript library in `extension/lib/`, refreshed the same way:

```bash
cp js/index.js js/cyrillic-words.js js/brands.js extension/lib/
```

Its version in `extension/manifest.json` must match the packages. Each release attaches `yozuv-extension-<version>.zip`. To list it in the Chrome Web Store (one-time US$5 developer registration) or Edge Add-ons (free), upload that zip; privacy answers: no data collected, no remote code, permissions `activeTab`, `scripting` and `contextMenus` only, used to read and replace the selected text when the person asks.

`tests/test_extension_browser.py` loads the extension in Google Chrome (`pip install playwright && python -m playwright install chromium`) and converts a text field, a rich-text editor, plain page text and the popup; it is skipped where Chromium is missing.

## Word add-in

`telegram-bot/public/word/` is the Microsoft Word add-in: `manifest.xml` (what people upload in Word), `taskpane.html` and `word.js` (the conversion, run through the Word JavaScript API). It is served by the website, so a deploy updates it for everyone; raise `<Version>` in the manifest only when the manifest itself changes. Listing it in Microsoft AppSource needs a Microsoft Partner Center account.

## Brand

The logo and every icon come from `tools/brand/assets.py` (see `tools/brand/README.md`).

