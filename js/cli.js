#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { check, convert, normalizeChat } from "./index.js";

const TARGETS = new Set(["new", "latin", "cyrillic", "check"]);
const PKG_VERSION = JSON.parse(fs.readFileSync(new URL("./package.json", import.meta.url), "utf8")).version;

function isDirTarget(out) {
  return out.endsWith("/") || out.endsWith("\\") || (fs.existsSync(out) && fs.statSync(out).isDirectory());
}

const USAGE = `Usage: yozuv <new|latin|cyrillic|check> [FILE ...] [options]

Options:
  -o, --out PATH    Output file (one input) or folder (several inputs)
  --keep WORD ...   Words to leave unchanged (put files before --keep, or use --keep=a,b)
  --chat            Normalize informal Uzbek chat spellings before converting
  --fail            Exit 1 when check finds any issues
  --json            Emit JSON output
  -h, --help        Show this help
  -V, --version     Show version

Reads stdin when no files are given. For .docx files, use Python: pip install "yozuv[docx]".`;

function lineCol(text, pos) {
  let line = 1;
  let lastNl = -1;
  for (let i = 0; i < pos && i < text.length; i++) {
    if (text.charCodeAt(i) === 10) {
      line++;
      lastNl = i;
    }
  }
  return { line, col: pos - lastNl };
}

function formatIssue(text, issue, file) {
  const { line, col } = lineCol(text, issue.start);
  const item = file !== undefined ? { file } : {};
  Object.assign(item, {
    line,
    col,
    start: issue.start,
    end: issue.end,
    kind: issue.kind,
    word: text.slice(issue.start, issue.end),
    message: issue.message,
    suggestion: issue.suggestion,
  });
  return item;
}

function parseArgs(argv) {
  const opts = { target: null, files: [], out: null, keep: [], chat: false, fail: false, json: false, help: false, version: false };
  let onlyFiles = false;

  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (onlyFiles) {
      opts.files.push(arg);
      continue;
    }
    if (arg === "--") {
      onlyFiles = true;
    } else if (arg === "-h" || arg === "--help") {
      opts.help = true;
    } else if (arg === "-V" || arg === "--version") {
      opts.version = true;
    } else if (arg === "--fail") {
      opts.fail = true;
    } else if (arg === "--chat") {
      opts.chat = true;
    } else if (arg === "--json") {
      opts.json = true;
    } else if (arg === "-o" || arg === "--out") {
      if (i + 1 >= argv.length) throw new Error(`${arg} requires a path`);
      opts.out = argv[++i];
    } else if (arg.startsWith("--out=")) {
      opts.out = arg.slice("--out=".length);
    } else if (arg.startsWith("--keep=")) {
      opts.keep.push(...arg.slice("--keep=".length).split(",").filter(Boolean));
    } else if (arg === "--keep") {
      while (i + 1 < argv.length && !argv[i + 1].startsWith("-")) {
        opts.keep.push(argv[++i]);
      }
    } else if (arg.startsWith("-")) {
      throw new Error(`Unknown option: ${arg}`);
    } else if (!opts.target) {
      opts.target = arg;
    } else {
      opts.files.push(arg);
    }
  }
  return opts;
}

function main() {
  let opts;
  try {
    opts = parseArgs(process.argv.slice(2));
  } catch (err) {
    console.error(`Error: ${err.message}\n\n${USAGE}`);
    return 2;
  }

  if (opts.help) {
    console.log(USAGE);
    return 0;
  }
  if (opts.version) {
    console.log(`yozuv ${PKG_VERSION}`);
    return 0;
  }
  if (!opts.target || !TARGETS.has(opts.target)) {
    console.error(`${USAGE}`);
    return 2;
  }

  const keep = opts.keep.length ? opts.keep : undefined;
  if (opts.chat && opts.target === "check") {
    console.error("Error: --chat applies to conversion targets (new, latin, cyrillic), not check.");
    return 2;
  }

  if (opts.files.length === 0) {
    const text = fs.readFileSync(0, "utf8");
    if (opts.target === "check") {
      const issues = check(text);
      if (opts.json) {
        console.log(JSON.stringify(issues.map((i) => formatIssue(text, i)), null, 2));
      } else {
        for (const i of issues) {
          const { line, col } = lineCol(text, i.start);
          console.log(`${line}:${col}\t${i.kind}\t${text.slice(i.start, i.end)}\t-> ${i.suggestion ?? ""}`);
        }
      }
      return opts.fail && issues.length > 0 ? 1 : 0;
    }

    const srcText = opts.chat ? normalizeChat(text, null, keep) : text;
    const res = convert(srcText, opts.target, keep);
    if (opts.out) {
      if (isDirTarget(opts.out)) {
        console.error(`Error: ${opts.out} is a folder; pass a file path when reading stdin.`);
        return 2;
      }
      try {
        fs.mkdirSync(path.dirname(opts.out), { recursive: true });
        fs.writeFileSync(opts.out, res.text, "utf8");
      } catch (err) {
        console.error(`Error: cannot write ${opts.out}: ${err.message}`);
        return 2;
      }
    }
    if (opts.json) {
      console.log(JSON.stringify({
        text: res.text,
        issues: res.issues.map((i) => formatIssue(srcText, i)),
      }, null, 2));
    } else if (!opts.out) {
      process.stdout.write(res.text);
    }
    return 0;
  }

  if (opts.target !== "check" && opts.out && opts.files.length > 1) {
    if (fs.existsSync(opts.out) && !fs.statSync(opts.out).isDirectory()) {
      console.error(`Error: ${opts.out} is a file; pass a folder for multiple inputs.`);
      return 2;
    }
  }

  let foundIssues = false;
  const jsonRows = [];

  for (const file of opts.files) {
    if (!fs.existsSync(file) || !fs.statSync(file).isFile()) {
      console.error(`Error: file not found: ${file}`);
      return 2;
    }
    const ext = path.extname(file).toLowerCase();
    if (ext === ".docx" || ext === ".pptx") {
      console.error(
        `Error: ${ext} files require Python: pip install "yozuv[${ext.slice(1)}]" (or use https://yozuv-bot.vercel.app).`
      );
      return 2;
    }

    if (opts.target === "check") {
      let text;
      try {
        text = fs.readFileSync(file, "utf8");
      } catch (err) {
        console.error(`Error: cannot read ${file}: ${err.message}`);
        return 2;
      }
      const issues = check(text);
      if (issues.length > 0) foundIssues = true;
      if (opts.json) {
        jsonRows.push(...issues.map((i) => formatIssue(text, i, file)));
      } else {
        for (const i of issues) {
          const { line, col } = lineCol(text, i.start);
          console.log(`${file}:${line}:${col}\t${i.kind}\t${text.slice(i.start, i.end)}\t-> ${i.suggestion ?? ""}`);
        }
      }
      continue;
    }

    let dst;
    if (opts.out && (opts.files.length > 1 || isDirTarget(opts.out))) {
      dst = path.join(opts.out, path.basename(file));
    } else if (opts.out) {
      dst = opts.out;
    } else {
      const parsed = path.parse(file);
      dst = path.join(parsed.dir, `${parsed.name}.${opts.target}${parsed.ext}`);
    }

    let src;
    try {
      src = fs.readFileSync(file, "utf8");
    } catch (err) {
      console.error(`Error: cannot read ${file}: ${err.message}`);
      return 2;
    }
    const srcText = opts.chat ? normalizeChat(src, null, keep) : src;
    const res = convert(srcText, opts.target, keep);
    try {
      fs.mkdirSync(path.dirname(dst), { recursive: true });
      fs.writeFileSync(dst, res.text, "utf8");
    } catch (err) {
      console.error(`Error: cannot write ${dst}: ${err.message}`);
      return 2;
    }

    if (opts.json) {
      jsonRows.push({
        file,
        out: dst,
        issues: res.issues.map((i) => formatIssue(srcText, i)),
      });
    } else {
      console.log(`${file} -> ${dst} (${res.issues.length} issues to review)`);
      for (const i of res.issues) {
        const { line, col } = lineCol(srcText, i.start);
        console.log(`  ${line}:${col}\t${i.kind}\t${i.message}`);
      }
    }
  }

  if (opts.json) console.log(JSON.stringify(jsonRows, null, 2));
  return opts.target === "check" && opts.fail && foundIssues ? 1 : 0;
}

process.stdout.on("error", (err) => {
  if (err && err.code === "EPIPE") process.exit(0);
  throw err;
});
process.exitCode = main();
