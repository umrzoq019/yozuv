import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const DIR = path.dirname(fileURLToPath(import.meta.url));
const CLI = path.join(DIR, "cli.js");
const VERSION = JSON.parse(fs.readFileSync(path.join(DIR, "package.json"), "utf8")).version;

function runCli(args, input = undefined) {
  return spawnSync(process.execPath, [CLI, ...args], {
    input,
    encoding: "utf8",
  });
}

function makeTemp(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "yozuv-cli-"));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  return dir;
}

test("version flag", () => {
  const r = runCli(["--version"]);
  assert.equal(r.status, 0);
  assert.equal(r.stdout.trim(), `yozuv ${VERSION}`);
});

test("stdin convert and --keep=", () => {
  const r = runCli(["new", "--keep=Тошкент"], "Ўзбекистон, Тошкент шаҳри");
  assert.equal(r.status, 0);
  assert.equal(r.stdout, "Özbekiston, Тошкент şahri");
});

test("stdin -o rejects folder", (t) => {
  const dir = makeTemp(t);
  const r = runCli(["new", "-o", `${path.join(dir, "out")}/`], "salom");
  assert.equal(r.status, 2);
  assert.match(r.stderr, /folder/);
});

test("stdin check --json --fail", () => {
  const bad = runCli(["check", "--json", "--fail"], "Ўзбекистон");
  assert.equal(bad.status, 1);
  const rows = JSON.parse(bad.stdout);
  assert.equal(rows.length, 1);
  assert.equal(rows[0].line, 1);
  assert.equal(rows[0].col, 1);
  assert.equal(rows[0].word, "Ўзбекистон");
  assert.equal(rows[0].suggestion, "Özbekiston");

  const clean = runCli(["check", "--json", "--fail"], "Özbekiston");
  assert.equal(clean.status, 0);
  assert.deepEqual(JSON.parse(clean.stdout), []);
});

test("single file nested -o and trailing slash folder", (t) => {
  const dir = makeTemp(t);
  const src = path.join(dir, "in.txt");
  fs.writeFileSync(src, "Тошкент шаҳри", "utf8");

  const nested = path.join(dir, "a", "b", "out.txt");
  assert.equal(runCli(["new", src, "-o", nested]).status, 0);
  assert.equal(fs.readFileSync(nested, "utf8"), "Toşkent şahri");

  const slashDir = path.join(dir, "outdir");
  assert.equal(runCli(["new", src, "-o", `${slashDir}/`]).status, 0);
  assert.equal(fs.readFileSync(path.join(slashDir, "in.txt"), "utf8"), "Toşkent şahri");
});

test("multi-file output and exit code 2 errors", (t) => {
  const dir = makeTemp(t);
  const f1 = path.join(dir, "one.txt");
  const f2 = path.join(dir, "two.txt");
  fs.writeFileSync(f1, "Тошкент", "utf8");
  fs.writeFileSync(f2, "Самарқанд", "utf8");

  const outDir = path.join(dir, "multi");
  assert.equal(runCli(["new", f1, f2, "-o", outDir]).status, 0);
  assert.equal(fs.readFileSync(path.join(outDir, "one.txt"), "utf8"), "Toşkent");
  assert.equal(fs.readFileSync(path.join(outDir, "two.txt"), "utf8"), "Samarqand");

  const regular = path.join(dir, "file.txt");
  fs.writeFileSync(regular, "x", "utf8");
  assert.equal(runCli(["new", f1, f2, "-o", regular]).status, 2);
  assert.equal(runCli(["new", path.join(dir, "missing.txt")]).status, 2);

  const docx = path.join(dir, "doc.docx");
  fs.writeFileSync(docx, "x", "utf8");
  assert.equal(runCli(["new", docx]).status, 2);
});

test("file check flat JSON and trailing --keep", (t) => {
  const dir = makeTemp(t);
  const src = path.join(dir, "mix.txt");
  fs.writeFileSync(src, "Ўзбекистон Ўзbekiston", "utf8");
  const r = runCli(["check", "--json", "--fail", src]);
  assert.equal(r.status, 1);
  const rows = JSON.parse(r.stdout);
  assert.equal(rows.length, 2);
  assert.ok(rows.every((row) => row.file === src));

  const keepSrc = path.join(dir, "keep.txt");
  const out = path.join(dir, "kept.txt");
  fs.writeFileSync(keepSrc, "Тошкент Самарқанд шаҳри", "utf8");
  assert.equal(runCli(["new", keepSrc, "-o", out, "--keep", "Тошкент", "Самарқанд"]).status, 0);
  assert.equal(fs.readFileSync(out, "utf8"), "Тошкент Самарқанд şahri");
});
