"""Generate value_tutorial.html: the Value factor, step by step in Excel.

Reads data/model_2019.json (produced by extract_model.py) and the sheet
layouts in value_sheets.py, and writes a self-contained page that teaches
Aaron Brown's Value factor the way a spreadsheet user would build it: one team,
one bracket slot, every cell and formula, and a plain-English "why" for each
step.

The page carries a small formula engine, so every value it shows is computed
from the formula shown beside it, the way Excel would. Its sheets link to
copies of Brown's input tabs at their real addresses ('Brackets - prob',
'Brackets - freq', 'Bracket'). The same layouts are written to
value_walkthrough.xlsx by build_value_workbook.py. Model numbers are
cross-checked against the slot calculations of extract_model.py, which
reproduce Brown's workbook cell for cell.

No external assets.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from value_sheets import (INPUT_COLS, MEANING, POINT_COLS, ROUND_CODES, ROUND_LABELS,
                          TEMPLATES)

HERE = Path(__file__).parent
DATA = HERE / "data" / "model_2019.json"
OUT = HERE / "value_tutorial.html"

CSS = r"""
:root {
  --bg: #f4f6f8; --card: #ffffff; --ink: #1c2733; --muted: #5f6b76;
  --accent: #134074; --gold: #c9920a; --good: #1e7d46; --bad: #b3372f;
  --border: #dce3ea; --hl: #fdf6e3; --chip: #eef4fb;
  --xl-line: #e0e0e0; --xl-head: #f3f3f3; --xl-headtext: #555;
  --xl-green: #217346; --xl-input: #1f3fd6; --xl-link: #0b7a2b;
  --xl-team: #fff2cc; --xl-fav: #ddebf7; --xl-heading: #e2efda; --xl-thead: #f2f2f2;
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  font-size: 15px; line-height: 1.55; }
.wrap { max-width: 1000px; margin: 0 auto; padding: 16px; }
header h1 { margin: 8px 0 2px; font-size: 26px; color: var(--accent); }
header p.sub { margin: 0 0 10px; color: var(--muted); }
.toc a { display: inline-block; background: var(--chip); color: var(--accent);
  border-radius: 12px; padding: 2px 10px; margin: 2px 6px 2px 0; font-size: 12.5px;
  text-decoration: none; }
.toc a:hover { background: #dfeafa; }
.card { background: var(--card); border: 1px solid var(--border); border-radius: 10px;
  padding: 14px 16px; margin: 14px 0; }
.card h2 { margin: 0 0 8px; font-size: 18px; color: var(--accent); }
.card h3 { margin: 14px 0 6px; font-size: 15px; }
.card p { margin: 8px 0; }
.stepbadge { display: inline-block; background: var(--accent); color: #fff;
  border-radius: 12px; font-size: 12px; padding: 1px 9px; vertical-align: 2px;
  margin-right: 7px; }
.lead { color: var(--muted); font-size: 14px; margin: 4px 0 8px; }
.why { border-left: 4px solid var(--gold); background: var(--hl);
  border-radius: 0 8px 8px 0; padding: 4px 14px; margin: 12px 0 2px; font-size: 14.5px; }
.why > .why-label { display: block; font-weight: 700; color: #8a6406; margin-top: 6px;
  font-size: 13px; letter-spacing: .02em; text-transform: uppercase; }
.why ul { margin: 6px 0; padding-left: 20px; }
.why li { margin: 4px 0; }
.note { font-size: 13px; color: var(--muted); }
code, .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12.5px; }
code { background: var(--chip); padding: 1px 5px; border-radius: 4px; }
a { color: var(--accent); }
.controls { display: flex; flex-wrap: wrap; gap: 10px 18px; align-items: flex-end;
  margin: 4px 0 8px; }
.controls label { display: flex; flex-direction: column; gap: 2px; font-size: 12px;
  color: var(--muted); }
.controls select { padding: 5px 7px; font-size: 14px; border: 1px solid var(--border);
  border-radius: 6px; background: #fff; color: var(--ink); max-width: 280px; }
.chips button { background: var(--chip); color: var(--accent); border: 1px solid #d3e2f3;
  border-radius: 14px; padding: 3px 11px; margin: 3px 6px 3px 0; font-size: 12.5px;
  cursor: pointer; font-family: inherit; }
.chips button:hover { background: #dfeafa; }
.summary { border-radius: 8px; padding: 9px 12px; margin: 8px 0 2px; font-size: 14.5px;
  background: var(--chip); }
.summary b.yes { color: var(--good); }
.summary b.no { color: var(--bad); }
.legend-row { display: flex; flex-wrap: wrap; gap: 6px 22px; margin: 6px 0;
  font-size: 13.5px; }
.legend-row span.sw { font-family: Calibri, Carlito, "Segoe UI", Arial, sans-serif;
  border: 1px solid var(--xl-line); padding: 0 6px; margin-right: 6px; background: #fff; }

/* ---------------- the Excel look ---------------- */
.xl { border: 1px solid #c8c8c8; border-radius: 6px; background: #fff; margin: 8px 0;
  overflow: hidden; }
.xl-bar { display: flex; align-items: stretch; border-bottom: 1px solid #d6d6d6;
  background: #fbfbfb; min-height: 30px; }
.xl-name { flex: 0 0 64px; border-right: 1px solid #d6d6d6; padding: 5px 8px;
  font-family: Calibri, Carlito, "Segoe UI", Arial, sans-serif; font-size: 13px; }
.xl-fx { flex: 0 0 30px; border-right: 1px solid #d6d6d6; padding: 5px 0; color: #777;
  font-style: italic; font-family: Georgia, serif; text-align: center; font-size: 13px; }
.xl-formula { flex: 1; padding: 5px 9px; font-family: ui-monospace, SFMono-Regular, Menlo,
  Consolas, monospace; font-size: 12.5px; word-break: break-all; white-space: pre-wrap; }
.xl-explain { padding: 6px 10px 7px; border-bottom: 1px solid #d6d6d6; background: #fcfdfe;
  font-size: 13px; min-height: 24px; }
.xl-explain .xl-what { color: var(--ink); }
.xl-explain .xl-nums { color: #33424f; margin-top: 2px; font-family: ui-monospace,
  SFMono-Regular, Menlo, Consolas, monospace; font-size: 12.5px; word-break: break-word; }
.xl-explain .lbl { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto,
  sans-serif; font-size: 11px; text-transform: uppercase; letter-spacing: .04em;
  color: var(--muted); margin-right: 6px; }
.xl-scroll { overflow-x: auto; }
.xl-scroll.tall { max-height: 520px; overflow-y: auto; }
table.xl-grid { border-collapse: separate; border-spacing: 0; table-layout: fixed;
  font-family: Calibri, Carlito, "Segoe UI", Arial, sans-serif; font-size: 13.5px;
  outline: none; }
.xl-grid col.xl-rh { width: 38px; }
.xl-grid th { background: var(--xl-head); color: var(--xl-headtext); font-weight: 400;
  font-size: 12px; border-right: 1px solid #d4d4d4; border-bottom: 1px solid #d4d4d4;
  padding: 2px 4px; text-align: center; position: sticky; top: 0; z-index: 2; }
.xl-grid th.xl-corner { left: 0; z-index: 4; }
.xl-grid th.xl-colh[data-col="A"] { left: 38px; z-index: 4; }
.xl-grid th.xl-rowh { top: auto; left: 0; z-index: 3; }
.xl-grid td.c-a { position: sticky; left: 38px; z-index: 1; background-color: #fff;
  box-shadow: inset -1px 0 0 #d0d0d0; }
.xl-grid th.on { background: #d3d3d3; color: #222; }
.xl-grid th.xl-colh.on { box-shadow: inset 0 -2px 0 var(--xl-green); }
.xl-grid th.xl-rowh.on { box-shadow: inset -2px 0 0 var(--xl-green); }
.xl-grid td { border-right: 1px solid var(--xl-line); border-bottom: 1px solid var(--xl-line);
  padding: 3px 6px; height: 24px; vertical-align: middle; cursor: cell; }
.xl-grid td.c-num { text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }
.xl-grid td.c-text { text-align: left; }
.xl-grid td.c-input { color: var(--xl-input); }
.xl-grid td.c-link { color: var(--xl-link); }
.xl-grid td.c-key { font-weight: 700; }
.xl-grid tr.k-title td { font-weight: 700; font-size: 15px; border-bottom-color: transparent; }
.xl-grid tr.k-sub td { font-style: italic; color: var(--muted); font-size: 12.5px; }
.xl-grid tr.k-heading td { background: var(--xl-heading); font-weight: 700; }
.xl-grid tr.k-head td { background: var(--xl-thead); font-weight: 700;
  border-bottom: 1px solid #8f8f8f; }
.xl-grid tr.k-head td + td { text-align: right; }
.xl-grid tr.k-total td { border-top: 1px solid #8f8f8f; font-weight: 700; }
.xl-grid tr.team td { background: var(--xl-team); }
.xl-grid tr.fav td { background: var(--xl-fav); }
.xl-grid tr.team.fav td { background: linear-gradient(var(--xl-team), var(--xl-fav)); }
.xl-grid td.hlcol { background-color: #f1f7ec; }
.xl-grid tr.xl-gap td, .xl-grid tr.xl-gap th { height: 12px; padding: 0; font-size: 10px;
  line-height: 11px; background: #ececec; color: #888; cursor: default; }
.xl-grid tr.ctx:not(.team):not(.fav) td { background-color: #f4f5f6; }
.xl-grid tr.ctx th.xl-rowh { color: #9a9a9a; }
.xl-grid td.sel { outline: 2px solid var(--xl-green); outline-offset: -2px; }
.xl-grid td.c-edit { padding: 0; background: #fffbe0; }
.xl-in { width: 100%; height: 100%; min-height: 26px; border: 0; background: transparent;
  color: var(--xl-input); font: inherit; text-align: right; padding: 3px 6px; }
.xl-in:focus { outline: 2px solid var(--xl-green); outline-offset: -2px; background: #fff; }
.xl-tabs { border-top: 1px solid #d6d6d6; background: #f3f3f3; padding: 0 0 0 38px;
  font-size: 12px; font-family: Calibri, Carlito, "Segoe UI", Arial, sans-serif; }
.xl-tab { display: inline-block; background: #fff; padding: 3px 14px; color: var(--xl-green);
  font-weight: 700; border-bottom: 2px solid var(--xl-green); }
.xl-msg { color: var(--bad); font-size: 12.5px; padding: 0 10px 6px; min-height: 0; }

/* ---------------- tables outside the grids ---------------- */
table.plain { border-collapse: collapse; width: 100%; font-size: 13px; }
table.plain th, table.plain td { border-bottom: 1px solid var(--border); padding: 4px 7px;
  text-align: left; vertical-align: top; }
table.plain th { background: var(--chip); font-weight: 600; }
table.plain td.num, table.plain th.num { text-align: right; font-variant-numeric: tabular-nums;
  white-space: nowrap; }
table.plain td.f { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12px; word-break: break-all; }
table.plain tr.valuerow td { background: #edf7ef; }
table.plain tr.selrow td { box-shadow: inset 0 0 0 9999px rgba(201,146,10,.16); }
table.plain tr.click { cursor: pointer; }
table.plain tr.click:hover td { background: #f2f7fc; }
table.plain th button { all: unset; cursor: pointer; }
table.plain th button:hover { text-decoration: underline; }
.board { max-height: 430px; overflow-y: auto; border: 1px solid var(--border); border-radius: 6px; }
.board th { position: sticky; top: 0; }
.bugbox { border-left: 4px solid var(--gold); }
.diff { background: #fbeae8; color: var(--bad); border-radius: 3px; padding: 0 2px; }
.okfix { background: #e8f5ee; color: var(--good); border-radius: 3px; padding: 0 2px; }
.yes { color: var(--good); font-weight: 700; }
.no { color: var(--bad); font-weight: 700; }
details > summary { cursor: pointer; color: var(--accent); font-weight: 600; margin: 4px 0; }
footer { color: var(--muted); font-size: 12.5px; margin: 20px 0; }
"""

JS = r"""
const MODEL = __DATA__;
const TPL = __TEMPLATES__;
const C = __CONSTS__;
const N = 64, BUG_OFFSET = 38, POINTS = MODEL.points;

/* ===================== Brown's slot calculations =====================
   Same maths as index.html and extract_model.py (verified against the
   workbook); used for the whole-board table, the bug comparison and as the
   reference the sheets below are checked against. */
function slotCalcs(mode) {
  const T = MODEL.teams, S = [], P0 = [], P0F0 = [];
  for (let i = 0; i < N; i++) { S.push([]); P0.push([]); P0F0.push([]); }
  for (let k = 0; k < 6; k++) {
    const size = 2 ** (k + 1);
    for (let g = 0; g < N; g += size) {
      let s = 0, mx = -Infinity;
      for (let i = g; i < g + size; i++) { s += T[i].prob[k] * T[i].freq[k]; if (T[i].prob[k] > mx) mx = T[i].prob[k]; }
      let fs = 0, fn = 0;
      for (let i = g; i < g + size; i++) if (T[i].prob[k] === mx) { fs += T[i].freq[k]; fn++; }
      for (let i = g; i < g + size; i++) { S[i][k] = s; P0[i][k] = mx; P0F0[i][k] = fs / fn * mx; }
    }
  }
  return T.map((t, i) => {
    const expDiff = [], variance = [], varDiff = [], sUsed = [];
    for (let k = 0; k < 6; k++) {
      const p = t.prob[k], f = t.freq[k], s = S[i][k];
      expDiff.push(POINTS[k] * (p - P0[i][k]));
      variance.push(p * (1 - p - 2 * f + 2 * s) + s - s * s);
      let su = s;
      if (mode === "published") { const j = i + BUG_OFFSET; su = j < N ? S[j][k] : 0; }
      sUsed.push(su);
      varDiff.push(POINTS[k] ** 2 * ((p - P0[i][k]) * (1 + 2 * su) - p * p + P0[i][k] ** 2
        - 2 * (p * f - P0F0[i][k])));
    }
    const cumExp = [], cumVar = [];
    let ce = 0, cv = 0;
    for (let k = 0; k < 6; k++) { ce += expDiff[k]; cv += varDiff[k]; cumExp.push(ce); cumVar.push(cv); }
    const ratio = cumExp.map((e, k) => e === 0 ? 0 : cumVar[k] / e);
    const value = ratio.map(r => mode === "published" ? ((r === 0 || r > 1) ? 1 : 0)
                                                      : ((r === 0 || r <= -1) ? 1 : 0));
    return { S: S[i], p0: P0[i], p0f0: P0F0[i], expDiff, variance, varDiff, sUsed,
             cumExp, cumVar, ratio, value };
  });
}
const SLOTS = { fixed: slotCalcs("fixed"), published: slotCalcs("published") };

/* ============================ formula engine ============================
   A small spreadsheet: sheets of cells holding a typed number, text or an
   Excel formula. Supports the functions the tutorial uses. */
const WB = {};
const ERR = e => ({ err: e });
const isErr = x => x !== null && typeof x === "object" && "err" in x;
function colNum(s) { let n = 0; for (const ch of s) n = n * 26 + ch.charCodeAt(0) - 64; return n; }
function colLet(n) { let s = ""; while (n > 0) { const m = (n - 1) % 26; s = String.fromCharCode(65 + m) + s; n = Math.floor((n - 1) / 26); } return s; }

function tokenize(src) {
  const s = src[0] === "=" ? src.slice(1) : src, toks = [];
  let i = 0;
  while (i < s.length) {
    const ch = s[i], rest = s.slice(i);
    if (ch === " ") { i++; continue; }
    if (ch === '"' || ch === "'") {
      let j = i + 1, out = "";
      while (j < s.length) {
        if (s[j] === ch) { if (s[j + 1] === ch) { out += ch; j += 2; continue; } break; }
        out += s[j++];
      }
      i = j + 1;
      if (ch === '"') { toks.push({ t: "str", v: out }); continue; }
      if (s[i] !== "!") throw new Error("expected ! after sheet name");
      i++; toks.push({ t: "sheet", v: out }); continue;
    }
    let m;
    if ((m = /^\d+(\.\d+)?([eE][+-]?\d+)?/.exec(rest))) { toks.push({ t: "num", v: parseFloat(m[0]) }); i += m[0].length; continue; }
    if ((m = /^(\$?)([A-Z]{1,3})(\$?)(\d+)(?![A-Za-z0-9_(])/.exec(rest))) {
      toks.push({ t: "ref", col: m[2], row: +m[4], raw: m[0] }); i += m[0].length; continue;
    }
    if ((m = /^[A-Za-z_][A-Za-z0-9_.]*/.exec(rest))) {
      const w = m[0]; i += w.length;
      if (s[i] === "!") { i++; toks.push({ t: "sheet", v: w }); continue; }
      if (s[i] === "(") { toks.push({ t: "fn", v: w.toUpperCase() }); continue; }
      if (/^(TRUE|FALSE)$/i.test(w)) { toks.push({ t: "bool", v: w.toUpperCase() === "TRUE" }); continue; }
      throw new Error("unknown name " + w);
    }
    const two = s.slice(i, i + 2);
    if (two === "<=" || two === ">=" || two === "<>") { toks.push({ t: "op", v: two }); i += 2; continue; }
    if ("+-*/^&=<>(),:".includes(ch)) { toks.push({ t: "op", v: ch }); i++; continue; }
    throw new Error("unexpected character " + ch);
  }
  return toks;
}

function parse(src) {
  const toks = tokenize(src);
  let p = 0;
  const isOp = v => toks[p] && toks[p].t === "op" && toks[p].v === v;
  const expect = v => { if (!isOp(v)) throw new Error("expected " + v); p++; };
  function expr() { return comparison(); }
  function comparison() {
    let a = concat();
    while (toks[p] && toks[p].t === "op" && ["=", "<>", "<", ">", "<=", ">="].includes(toks[p].v)) {
      const op = toks[p++].v; a = { k: "bin", op, a, b: concat() };
    }
    return a;
  }
  function concat() { let a = additive(); while (isOp("&")) { p++; a = { k: "bin", op: "&", a, b: additive() }; } return a; }
  function additive() { let a = mult(); while (isOp("+") || isOp("-")) { const op = toks[p++].v; a = { k: "bin", op, a, b: mult() }; } return a; }
  function mult() { let a = power(); while (isOp("*") || isOp("/")) { const op = toks[p++].v; a = { k: "bin", op, a, b: power() }; } return a; }
  function power() { let a = unary(); while (isOp("^")) { p++; a = { k: "bin", op: "^", a, b: unary() }; } return a; }
  function unary() {
    if (isOp("-")) { p++; return { k: "neg", a: unary() }; }
    if (isOp("+")) { p++; return unary(); }
    return primary();
  }
  function refNode(sheet) {
    const r1 = toks[p++];
    if (!r1 || r1.t !== "ref") throw new Error("expected a cell reference");
    if (isOp(":")) {
      p++; const r2 = toks[p++];
      return { k: "range", sheet, c1: colNum(r1.col), r1: r1.row, c2: colNum(r2.col), r2: r2.row,
               raw: r1.raw + ":" + r2.raw };
    }
    return { k: "ref", sheet, c: colNum(r1.col), r: r1.row, raw: r1.raw };
  }
  function primary() {
    const t = toks[p];
    if (!t) throw new Error("unexpected end of formula");
    if (t.t === "num" || t.t === "str" || t.t === "bool") { p++; return { k: t.t, v: t.v }; }
    if (t.t === "sheet") { p++; return refNode(t.v); }
    if (t.t === "ref") return refNode(null);
    if (t.t === "fn") {
      p++; expect("(");
      const args = [];
      if (!isOp(")")) { args.push(expr()); while (isOp(",")) { p++; args.push(expr()); } }
      expect(")");
      return { k: "fn", name: t.v, args };
    }
    if (isOp("(")) { p++; const e = expr(); expect(")"); return { k: "paren", e }; }
    throw new Error("unexpected token");
  }
  const ast = expr();
  if (p !== toks.length) throw new Error("unexpected trailing text");
  return ast;
}

function setSheet(name, cells) { WB[name] = { cells, cache: {} }; }
function recalcAll() { for (const s of Object.values(WB)) s.cache = {}; }
function astOf(cell) { if (!cell.ast) cell.ast = parse(cell.f); return cell.ast; }

function cellValue(sheet, addr) {
  const S = WB[sheet];
  if (!S) return ERR("#REF!");
  if (addr in S.cache) return S.cache[addr];
  const cell = S.cells[addr];
  let v = null;
  if (cell) {
    if ("f" in cell) {
      S.cache[addr] = ERR("#CIRC!");
      try {
        v = evalNode(astOf(cell), sheet);
        if (v && v.range) v = ERR("#VALUE!");
      } catch (e) { console.error(sheet + "!" + addr, cell.f, e); v = ERR("#ERR!"); }
    } else if ("n" in cell) v = cell.n;
    else if ("t" in cell) v = cell.t;
  }
  S.cache[addr] = v;
  return v;
}

function toNum(v) {
  if (isErr(v)) return v;
  if (v === null || v === undefined || v === "") return 0;
  if (typeof v === "number") return v;
  if (typeof v === "boolean") return v ? 1 : 0;
  if (typeof v === "string") { const x = Number(v); return isNaN(x) ? ERR("#VALUE!") : x; }
  return ERR("#VALUE!");
}
function toStr(v) {
  if (v === null || v === undefined) return "";
  if (typeof v === "number") return String(Number(v.toPrecision(15)));
  if (typeof v === "boolean") return v ? "TRUE" : "FALSE";
  return String(v);
}
function truthy(v) { return typeof v === "string" ? v.length > 0 : !!toNum(v); }
function typeRank(v) { return typeof v === "boolean" ? 2 : typeof v === "string" ? 1 : 0; }
function cmp(a, b) {
  if (a === null || a === undefined) a = typeof b === "string" ? "" : 0;
  if (b === null || b === undefined) b = typeof a === "string" ? "" : 0;
  const ta = typeRank(a), tb = typeRank(b);
  if (ta !== tb) return ta - tb;
  if (ta === 1) { const x = a.toLowerCase(), y = b.toLowerCase(); return x < y ? -1 : x > y ? 1 : 0; }
  const x = +a, y = +b;
  return x < y ? -1 : x > y ? 1 : 0;
}
function binop(op, a, b) {
  if (isErr(a)) return a;
  if (isErr(b)) return b;
  if (op === "&") return toStr(a) + toStr(b);
  if ("+-*/^".includes(op)) {
    a = toNum(a); b = toNum(b);
    if (isErr(a)) return a;
    if (isErr(b)) return b;
    switch (op) {
      case "+": return a + b;
      case "-": return a - b;
      case "*": return a * b;
      case "/": return b === 0 ? ERR("#DIV/0!") : a / b;
      case "^": return Math.pow(a, b);
    }
  }
  const c = cmp(a, b);
  return { "=": c === 0, "<>": c !== 0, "<": c < 0, ">": c > 0, "<=": c <= 0, ">=": c >= 0 }[op];
}
function rangeVals(rv) {
  const n = rv.range, out = [];
  for (let r = n.r1; r <= n.r2; r++) for (let c = n.c1; c <= n.c2; c++) out.push(cellValue(rv.sheet, colLet(c) + r));
  return out;
}
function critTest(crit) {
  if (typeof crit === "number") return x => typeof x === "number" && x === crit;
  const m = /^(<=|>=|<>|=|<|>)?(.*)$/.exec(toStr(crit)), op = m[1] || "=", rhs = m[2];
  const rn = Number(rhs), isNum = rhs !== "" && !isNaN(rn);
  return x => {
    const c = isNum ? (typeof x === "number" ? (x < rn ? -1 : x > rn ? 1 : 0) : null)
                    : cmp(toStr(x), rhs);
    if (c === null) return op === "<>";
    return { "=": c === 0, "<>": c !== 0, "<": c < 0, ">": c > 0, "<=": c <= 0, ">=": c >= 0 }[op];
  };
}
function callFn(name, args, sh) {
  const ev = a => evalNode(a, sh);
  const asRange = v => { if (!v || !v.range) throw new Error(name + " needs a range"); return v; };
  switch (name) {
    case "SUM": {
      let s = 0;
      for (const a of args) {
        const v = ev(a);
        if (v && v.range) { for (const x of rangeVals(v)) { if (isErr(x)) return x; if (typeof x === "number") s += x; } }
        else { const x = toNum(v); if (isErr(x)) return x; s += x; }
      }
      return s;
    }
    case "SUMPRODUCT": {
      const arrs = args.map(a => rangeVals(asRange(ev(a))));
      if (arrs.some(x => x.length !== arrs[0].length)) return ERR("#VALUE!");
      let s = 0;
      for (let j = 0; j < arrs[0].length; j++) {
        let prod = 1;
        for (const arr of arrs) { const x = arr[j]; if (isErr(x)) return x; prod *= typeof x === "number" ? x : 0; }
        s += prod;
      }
      return s;
    }
    case "MAX": {
      let m = -Infinity;
      for (const a of args) {
        const v = ev(a);
        const xs = v && v.range ? rangeVals(v).filter(x => typeof x === "number" || isErr(x)) : [toNum(v)];
        for (const x of xs) { if (isErr(x)) return x; if (x > m) m = x; }
      }
      return m === -Infinity ? 0 : m;
    }
    case "AVERAGEIF": {
      const rv = asRange(ev(args[0])), test = critTest(ev(args[1]));
      const xs = rangeVals(rv), ys = rangeVals(args[2] ? asRange(ev(args[2])) : rv);
      let s = 0, n = 0;
      xs.forEach((x, j) => { if (test(x) && typeof ys[j] === "number") { s += ys[j]; n++; } });
      return n ? s / n : ERR("#DIV/0!");
    }
    case "INDEX": {
      const rv = asRange(ev(args[0])), n = rv.range;
      let r = toNum(ev(args[1])), c = args[2] ? toNum(ev(args[2])) : 1;
      if (isErr(r)) return r;
      if (n.r1 === n.r2 && !args[2]) { c = r; r = 1; }
      if (r < 1 || r > n.r2 - n.r1 + 1 || c < 1 || c > n.c2 - n.c1 + 1) return ERR("#REF!");
      return cellValue(rv.sheet, colLet(n.c1 + c - 1) + (n.r1 + r - 1));
    }
    case "MATCH": {
      const v = ev(args[0]);
      if (isErr(v)) return v;
      const xs = rangeVals(asRange(ev(args[1])));
      for (let j = 0; j < xs.length; j++) if (xs[j] !== null && cmp(v, xs[j]) === 0) return j + 1;
      return ERR("#N/A");
    }
    case "IF": {
      const c = ev(args[0]);
      if (isErr(c)) return c;
      return truthy(c) ? (args.length > 1 ? ev(args[1]) : true) : (args.length > 2 ? ev(args[2]) : false);
    }
    case "OR": case "AND": {
      for (const a of args) {
        const v = ev(a);
        if (isErr(v)) return v;
        if (name === "OR" && truthy(v)) return true;
        if (name === "AND" && !truthy(v)) return false;
      }
      return name === "AND";
    }
    case "ABS": { const x = toNum(ev(args[0])); return isErr(x) ? x : Math.abs(x); }
  }
  return ERR("#NAME?");
}
function evalNode(n, sh) {
  switch (n.k) {
    case "num": case "str": case "bool": return n.v;
    case "paren": return evalNode(n.e, sh);
    case "ref": return cellValue(n.sheet || sh, colLet(n.c) + n.r);
    case "range": return { range: n, sheet: n.sheet || sh };
    case "neg": { const v = toNum(evalNode(n.a, sh)); return isErr(v) ? v : -v; }
    case "bin": return binop(n.op, evalNode(n.a, sh), evalNode(n.b, sh));
    case "fn": return callFn(n.name, n.args, sh);
  }
  throw new Error("bad node");
}

/* number formats: 0, 0.0, 0.00, 0.000, 0.0%, 0.00%, @ */
function roundFixed(x, d) {
  const r = Math.round(Number((Math.abs(x) * 10 ** d).toPrecision(15))) / 10 ** d;
  return (x < 0 && r !== 0 ? "-" : "") + r.toFixed(d);
}
function fmtVal(v, fmt) {
  if (v === null || v === undefined) return "";
  if (isErr(v)) return v.err;
  if (typeof v === "boolean") return v ? "TRUE" : "FALSE";
  if (typeof v === "string") return v;
  if (!fmt || fmt === "@" || fmt === "General") return String(Number(v.toPrecision(10)));
  const pct = fmt.endsWith("%"), dec = (fmt.split(".")[1] || "").replace("%", "").length;
  return roundFixed(pct ? v * 100 : v, dec) + (pct ? "%" : "");
}

/* ======================= sheet templates → sheets ======================= */
const PH = /\{(@?[A-Za-z0-9_.:]+)\}/g;
function subst(text, env, rowmap, row) {
  return text.replace(PH, (_, key) => {
    if (key[0] === "@") {
      key = key.slice(1);
      if (key === "r") return String(row);
      if (key.includes(":")) { const [alias, name] = key.split(":"); return String(env.rowmaps[alias][name]); }
      if (!(key in rowmap)) throw new Error("unknown row " + key);
      return String(rowmap[key]);
    }
    let val = env;
    for (const part of key.split(".")) val = val[part];
    if (val === undefined) throw new Error("unknown variable " + key);
    return String(val);
  });
}
function cellOf(spec, env, rowmap, row) {
  const out = {};
  for (const [k, v] of Object.entries(spec)) out[k] = typeof v === "string" && k !== "fmt" ? subst(v, env, rowmap, row) : v;
  return out;
}
function instantiate(tpl, ctx) {
  const rowmap = {}, plan = [];
  let row = 1;
  for (const spec of tpl.rows) {
    const rep = spec.repeat, members = rep ? ctx[rep] : [null], start = row;
    members.forEach((m, j) => { plan.push([spec, m, row, j === members.length - 1]); row++; });
    if (rep === "group") { rowmap.g0 = start; rowmap.g1 = row - 1; rowmap.team = start + ctx.team_pos; }
    else if (rep === "path") { rowmap.path0 = start; rowmap.path1 = row - 1; }
    if (spec.key) rowmap[spec.key] = start;
  }
  const rows = [], ids = {}, base = Object.assign({}, ctx.vars || {}, { rowmaps: ctx.rowmaps || {} });
  for (const [spec, m, r, isLast] of plan) {
    const env = Object.assign({}, base, { m: m || {} });
    const cs = Object.assign({}, spec.cells || {});
    if (spec.repeat === "path" && isLast) Object.assign(cs, spec.current || {});
    const cells = {};
    for (const [col, c] of Object.entries(cs)) cells[col] = cellOf(c, env, rowmap, r);
    if (spec.each) for (const cv of ctx.cols) cells[cv.c] = cellOf(spec.each, Object.assign({}, env, cv), rowmap, r);
    for (const [col, c] of Object.entries(cells)) if (c.id) ids[c.id] = col + r;
    rows.push({ r, kind: spec.kind || null, step: spec.step || null, key: spec.key || null,
                cls: subst(spec.cls || "", env, rowmap, r), cells });
  }
  return { name: tpl.name, cols: tpl.cols, rows, ids, rowmap };
}
function groupBounds(i, k) { const n = 2 ** (k + 1); return [Math.floor(i / n) * n, n]; }
function walkCtx(i, k, everyRowmap) {
  const T = MODEL.teams, [g, n] = groupBounds(i, k);
  let p0 = -Infinity;
  for (let j = g; j < g + n; j++) p0 = Math.max(p0, T[j].prob[k]);
  const group = [];
  for (let j = g; j < g + n; j++) {
    const isTeam = j === i, isFav = T[j].prob[k] === p0;
    const mark = isTeam && isFav ? "◀ our pick (and the favorite)" : isTeam ? "◀ our pick" : isFav ? "◀ favorite" : "";
    group.push({ prow: j + 2, brow: j + 14, mark, cls: [isTeam ? "team" : "", isFav ? "fav" : ""].filter(Boolean).join(" ") });
  }
  const path = [];
  for (let j = 0; j <= k; j++) path.push({ label: C.ROUND_LABELS[j], col: C.INPUT_COLS[j] });
  return { vars: { team: T[i].longName, round: C.ROUND_LABELS[k], rcode: C.ROUND_CODES[k],
                   meaning: C.MEANING[k], X: C.INPUT_COLS[k], pcol: C.POINT_COLS[k] },
           group, team_pos: i - g, path, rowmaps: { ER: everyRowmap } };
}
function everyCtx(i) {
  const cols = [];
  for (let k = 0; k < 6; k++) {
    const [g, n] = groupBounds(i, k);
    cols.push({ c: C.INPUT_COLS[k], pc: C.POINT_COLS[k], a: g + 2, b: g + n + 1, rlabel: C.ROUND_LABELS[k] });
  }
  return { vars: { team: MODEL.teams[i].longName, srow: i + 3, prow: i + 2 }, cols };
}

const INST = {};
function loadInst(inst) {
  const cells = {};
  for (const row of inst.rows) for (const [col, c] of Object.entries(row.cells)) cells[col + row.r] = c;
  INST[inst.name] = inst;
  setSheet(inst.name, cells);
}
function loadInputSheets() {
  const prob = { A1: { t: "Team" } }, freq = { A1: { t: "Team" } };
  const br = { A1: { t: "Input parameters" }, A2: { t: "Points per round" }, A12: { t: "Seed" }, B12: { t: "Team" } };
  C.ROUND_CODES.forEach((code, k) => {
    prob[C.INPUT_COLS[k] + 1] = { t: code };
    freq[C.INPUT_COLS[k] + 1] = { t: code };
    br[C.POINT_COLS[k] + 1] = { t: code };
    br[C.POINT_COLS[k] + 2] = { n: POINTS[k], fmt: "0" };
  });
  MODEL.teams.forEach((t, i) => {
    prob["A" + (i + 2)] = { t: t.longName };
    freq["A" + (i + 2)] = { t: t.longName };
    for (let k = 0; k < 6; k++) {
      prob[C.INPUT_COLS[k] + (i + 2)] = { n: t.prob[k], fmt: "0.000" };
      freq[C.INPUT_COLS[k] + (i + 2)] = { n: t.freq[k], fmt: "0.000" };
    }
    br["A" + (i + 14)] = { n: t.seed, fmt: "0" };
    br["B" + (i + 14)] = { t: t.name };
  });
  setSheet("Brackets - prob", prob);
  setSheet("Brackets - freq", freq);
  setSheet("Bracket", br);
}

/* ============================ display helpers =========================== */
function esc(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}
const minus = s => s.replace(/^-/, "−");
const P1 = x => minus(fmtVal(x, "0.0%"));
const P2 = x => minus(fmtVal(x, "0.00%"));
const D2 = x => minus(fmtVal(x, "0.00"));
const D3 = x => minus(fmtVal(x, "0.000"));
const LINK_RE = /^='?[^'!]+'?!\$?[A-Z]{1,3}\$?\d+$/;
const OPS = { "+": "+", "-": "−", "*": "×", "/": "÷", "^": "^", "&": "&", "=": "=", "<>": "≠",
              "<": "<", ">": ">", "<=": "≤", ">=": "≥" };
function shownValue(sheet, addr) {
  const cell = WB[sheet] && WB[sheet].cells[addr];
  const txt = fmtVal(cellValue(sheet, addr), cell && cell.fmt);
  return txt.startsWith("-") ? "(" + minus(txt) + ")" : (txt === "" ? "0" : txt);
}
function rangeLabel(n) {
  const q = n.sheet ? (/[^A-Za-z0-9_]/.test(n.sheet) ? "'" + n.sheet + "'!" : n.sheet + "!") : "";
  return q + n.raw;
}
function rangeCells(n, sh) {
  const s = n.sheet || sh, out = [];
  for (let r = n.r1; r <= n.r2; r++) for (let c = n.c1; c <= n.c2; c++) out.push(shownValue(s, colLet(c) + r));
  return out;
}
function show(n, sh) {
  switch (n.k) {
    case "num": return String(n.v);
    case "str": return "“" + n.v + "”";
    case "bool": return n.v ? "TRUE" : "FALSE";
    case "paren": return "(" + show(n.e, sh) + ")";
    case "ref": return shownValue(n.sheet || sh, colLet(n.c) + n.r);
    case "range": return rangeLabel(n);
    case "neg": return "−" + show(n.a, sh);
    case "bin":
      if (n.op === "^" && n.b.k === "num" && n.b.v === 2) return show(n.a, sh) + "²";
      return show(n.a, sh) + " " + OPS[n.op] + " " + show(n.b, sh);
    case "fn": {
      const a = n.args;
      if (n.name === "SUMPRODUCT" && a.every(x => x.k === "range")) {
        const lists = a.map(x => rangeCells(x, sh));
        if (lists[0].length <= 8) return "(" + lists[0].map((_, j) => lists.map(L => L[j]).join(" × ")).join(" + ") + ")";
        return "SUMPRODUCT(" + a.map(rangeLabel).join(", ") + ") [" + lists[0].length + " products added up]";
      }
      if ((n.name === "SUM" || n.name === "MAX") && a.length === 1 && a[0].k === "range") {
        const L = rangeCells(a[0], sh);
        if (L.length <= 8) return n.name === "SUM" ? "(" + L.join(" + ") + ")" : "MAX(" + L.join(", ") + ")";
      }
      return n.name + "(" + a.map(x => x.k === "range" ? rangeLabel(x) : show(x, sh)).join(", ") + ")";
    }
  }
  return "";
}
function explainFormula(sheet, addr) {
  const cell = WB[sheet].cells[addr];
  return "= " + show(astOf(cell), sheet) + "  →  " + (fmtVal(cellValue(sheet, addr), cell.fmt) || "(blank)");
}
function collectRefs(n, sh, out) {
  if (!n) return;
  if (n.k === "ref" && (!n.sheet || n.sheet === sh)) out.push([n.c, n.r, n.c, n.r]);
  else if (n.k === "range" && (!n.sheet || n.sheet === sh)) out.push([n.c1, n.r1, n.c2, n.r2]);
  else { ["a", "b", "e"].forEach(key => collectRefs(n[key], sh, out)); (n.args || []).forEach(x => collectRefs(x, sh, out)); }
}
const REF_COLORS = ["#1f6fd1", "#c0392b", "#7b3fb5", "#16884a", "#d1701d", "#0e8c8c"];

/* ================================ grid views ============================ */
const COLW = { Walkthrough: { A: 330, B: 50, C: 96, D: 96, E: 104, F: 150 },
               "Every round": { A: 300, B: 92, C: 92, D: 92, E: 92, F: 92, G: 92 },
               Sandbox: { A: 320, B: 20, C: 104 } };
const VIEWS = {};
const PHONE = window.matchMedia("(max-width: 639px)");
PHONE.addEventListener("change", () => Object.values(VIEWS).forEach(draw));

function showView(hostId, sheet, opts) {
  const host = document.getElementById(hostId);
  let v = VIEWS[hostId];
  if (!v) {
    v = VIEWS[hostId] = { host, sheet, opts, sel: null };
    host.classList.add("xl");
    host.addEventListener("click", e => {
      const td = e.target.closest("td[data-addr]");
      if (td && host.contains(td)) select(v, td.dataset.addr);
    });
    host.addEventListener("keydown", e => moveSel(v, e));
    host.addEventListener("focusin", e => { if (e.target.classList.contains("xl-in")) select(v, e.target.dataset.addr); });
    host.addEventListener("change", e => { if (e.target.classList.contains("xl-in")) editCell(v, e.target); });
  }
  v.sheet = sheet; v.opts = opts; v.sel = opts.select || v.sel;
  draw(v);
}
function shownRows(v) {
  const inst = INST[v.sheet];
  return v.opts.rows ? inst.rows.filter(r => v.opts.rows.includes(r.r)) : inst.rows;
}
function draw(v) {
  const cols = v.opts.cols.split(""), colw = Object.assign({}, COLW[v.sheet]);
  if (PHONE.matches) colw.A = v.sheet === "Sandbox" ? 150 : 170;
  const width = 38 + cols.reduce((sum, c) => sum + colw[c], 0);
  let h = `<div class="xl-bar"><span class="xl-name"></span><span class="xl-fx">fx</span><span class="xl-formula"></span></div>`
    + `<div class="xl-explain"></div><div class="xl-msg"></div>`
    + `<div class="xl-scroll${v.opts.tall ? " tall" : ""}"><table class="xl-grid" tabindex="0" aria-label="${esc(v.sheet)} sheet" style="width:${width}px">`
    + `<colgroup><col class="xl-rh">${cols.map(c => `<col style="width:${colw[c]}px">`).join("")}</colgroup>`
    + `<thead><tr><th class="xl-corner"></th>${cols.map(c => `<th class="xl-colh" data-col="${c}">${c}</th>`).join("")}</tr></thead><tbody>`;
  let prev = null;
  const ctx = new Set(v.opts.ctx || []);
  for (const row of shownRows(v)) {
    if (prev !== null && row.r !== prev + 1) h += `<tr class="xl-gap"><th class="xl-rowh">⋮</th><td colspan="${cols.length}"></td></tr>`;
    prev = row.r;
    h += `<tr class="${row.kind ? "k-" + row.kind : ""} ${row.cls}${ctx.has(row.r) ? " ctx" : ""}"><th class="xl-rowh" data-row="${row.r}">${row.r}</th>`;
    for (let ci = 0; ci < cols.length; ci++) {
      const c = cols[ci], cell = row.cells[c], addr = c + row.r;
      if (cell && cell.span) {
        const span = Math.min(cell.span, cols.length - ci);
        h += `<td data-addr="${addr}" colspan="${span}" class="c-text">${esc(cell.t)}</td>`;
        ci += span - 1;
        continue;
      }
      h += cellHTML(v, addr, cell, c);
    }
    h += `</tr>`;
  }
  h += `</tbody></table></div><div class="xl-tabs"><span class="xl-tab">${esc(v.sheet)}</span></div>`;
  v.host.innerHTML = h;
  if (v.sel) { select(v, v.sel); revealSel(v, colw.A); }
}
/* On a narrow screen, scroll the grid sideways so the selected cell sits
   beside the frozen label column. */
function revealSel(v, frozenA) {
  const sc = v.host.querySelector(".xl-scroll"), td = v.host.querySelector("td.sel");
  if (!sc || !td || td.classList.contains("c-a")) return;
  const frozen = 38 + frozenA, left = td.offsetLeft, right = left + td.offsetWidth;
  if (right > sc.scrollLeft + sc.clientWidth) sc.scrollLeft = right - sc.clientWidth + 8;
  else if (left < sc.scrollLeft + frozen) sc.scrollLeft = Math.max(0, left - frozen - 8);
}
function cellHTML(v, addr, cell, col) {
  const hl = (v.opts.hlCol === col ? " hlcol" : "") + (col === "A" ? " c-a" : "");
  if (!cell) return `<td data-addr="${addr}" class="${hl}"></td>`;
  const val = cellValue(v.sheet, addr), txt = fmtVal(val, cell.fmt);
  let cls = (typeof val === "number" ? "c-num" : "c-text") + hl;
  if ("f" in cell) cls += LINK_RE.test(cell.f) ? " c-link" : " c-formula";
  else if ("n" in cell) cls += " c-input";
  if (["verdict", "plain", "star"].includes(cell.id)) cls += " c-key";
  if (cell.in && v.opts.editable) {
    return `<td data-addr="${addr}" class="${cls} c-edit"><input class="xl-in" data-addr="${addr}" value="${esc(txt)}" inputmode="decimal" aria-label="${esc(addr)}"></td>`;
  }
  return `<td data-addr="${addr}" class="${cls}">${esc(txt)}</td>`;
}
function select(v, addr) {
  v.sel = addr;
  const host = v.host, cell = WB[v.sheet].cells[addr];
  host.querySelectorAll("td.sel").forEach(el => el.classList.remove("sel"));
  host.querySelectorAll("td[data-ref]").forEach(el => { el.style.boxShadow = ""; el.style.backgroundColor = ""; el.removeAttribute("data-ref"); });
  host.querySelectorAll("th.on").forEach(el => el.classList.remove("on"));
  const td = host.querySelector(`td[data-addr="${addr}"]`);
  if (td) td.classList.add("sel");
  const m = /^([A-Z]+)(\d+)$/.exec(addr);
  const ch = host.querySelector(`.xl-colh[data-col="${m[1]}"]`), rh = host.querySelector(`.xl-rowh[data-row="${m[2]}"]`);
  if (ch) ch.classList.add("on");
  if (rh) rh.classList.add("on");
  host.querySelector(".xl-name").textContent = addr;
  host.querySelector(".xl-formula").textContent = !cell ? "" : "f" in cell ? cell.f : "n" in cell ? String(cell.n) : cell.t;
  let html = "";
  if (cell && cell.desc) html += `<div class="xl-what">${esc(cell.desc)}</div>`;
  if (cell && "f" in cell) {
    html += `<div class="xl-nums"><span class="lbl">With the numbers</span>${esc(explainFormula(v.sheet, addr))}</div>`;
    highlightRefs(v, cell);
  } else if (cell && "n" in cell) {
    html += `<div class="xl-nums"><span class="lbl">Typed-in value</span>${cell.in ? "type a new number in the cell to change it" : ""}</div>`;
  } else if (cell && cell.t) {
    html += `<div class="xl-nums"><span class="lbl">Label</span></div>`;
  }
  host.querySelector(".xl-explain").innerHTML = html;
}
function highlightRefs(v, cell) {
  const refs = [];
  collectRefs(astOf(cell), v.sheet, refs);
  const seen = new Set(), style = {};
  refs.forEach(ref => {
    const key = ref.join(",");
    if (seen.has(key)) return;
    const color = REF_COLORS[seen.size % REF_COLORS.length];
    seen.add(key);
    const [c1, r1, c2, r2] = ref;
    for (let r = r1; r <= r2; r++) for (let c = c1; c <= c2; c++) {
      const addr = colLet(c) + r, s = style[addr] || (style[addr] = { sh: [], bg: color });
      if (r === r1) s.sh.push(`inset 0 2px 0 ${color}`);
      if (r === r2) s.sh.push(`inset 0 -2px 0 ${color}`);
      if (c === c1) s.sh.push(`inset 2px 0 0 ${color}`);
      if (c === c2) s.sh.push(`inset -2px 0 0 ${color}`);
    }
  });
  for (const [addr, s] of Object.entries(style)) {
    const td = v.host.querySelector(`td[data-addr="${addr}"]`);
    if (!td) continue;
    td.setAttribute("data-ref", "1");
    td.style.boxShadow = s.sh.join(", ");
    td.style.backgroundColor = s.bg + "1f";
  }
}
function moveSel(v, e) {
  const dirs = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] };
  if (!dirs[e.key] || e.target.classList.contains("xl-in") || !v.sel) return;
  const rows = shownRows(v).map(r => r.r), cols = v.opts.cols.split("");
  const m = /^([A-Z]+)(\d+)$/.exec(v.sel);
  let ci = cols.indexOf(m[1]), ri = rows.indexOf(+m[2]);
  ci = Math.max(0, Math.min(cols.length - 1, ci + dirs[e.key][0]));
  ri = Math.max(0, Math.min(rows.length - 1, ri + dirs[e.key][1]));
  e.preventDefault();
  select(v, cols[ci] + rows[ri]);
}
function parseInput(text, cell) {
  let s = String(text).trim().replace(/,/g, ""), pct = false;
  if (s.endsWith("%")) { pct = true; s = s.slice(0, -1).trim(); }
  let x = Number(s);
  if (s === "" || isNaN(x)) return null;
  if (cell.fmt && cell.fmt.endsWith("%") && (pct || x > 1)) x /= 100;
  if (cell.int && !Number.isInteger(x)) return null;
  if (x < cell.min || x > cell.max) return null;
  return x;
}
function editCell(v, input) {
  const addr = input.dataset.addr, cell = WB[v.sheet].cells[addr];
  const x = parseInput(input.value, cell);
  const msg = v.host.querySelector(".xl-msg");
  if (x === null) {
    const show = val => cell.fmt.endsWith("%") ? fmtVal(val, "0%") : String(val);
    msg.textContent = `${addr}: enter a number between ${show(cell.min)} and ${show(cell.max)}${cell.int ? " (whole number)" : ""}.`;
    input.value = fmtVal(cell.n, cell.fmt);
    return;
  }
  msg.textContent = "";
  cell.n = x;
  recalcAll();
  draw(v);
  renderSandboxText();
}

/* ============================ the walkthrough =========================== */
const state = { team: 26, round: 2, boardSort: { key: "ratio", dir: 1 } };
const REGION_PAIR = { East: "West", West: "East", South: "Midwest", Midwest: "South" };

function facts() {
  const sh = "Walkthrough", inst = INST[sh], ids = inst.ids, rm = inst.rowmap;
  const v = id => cellValue(sh, ids[id]);
  const i = state.team, k = state.round, T = MODEL.teams, t = T[i], [g, n] = groupBounds(i, k);
  const F = { i, k, t, team: t.longName, round: C.ROUND_LABELS[k], meaning: C.MEANING[k], g, n,
              ids, rm, region: t.region, X: C.INPUT_COLS[k] };
  ["pts", "S", "p0", "fav", "f0", "evt", "evf", "cost", "tg", "tl", "tn", "tavg", "tvar", "fg", "fl", "fn",
   "favg", "fvar", "xvar", "totcost", "totvar", "ratio", "verdict", "plain", "sumP", "sumF"].forEach(id => F[id] = v(id));
  F.p = cellValue(sh, "C" + rm.team);
  F.f = cellValue(sh, "D" + rm.team);
  F.favIdx = [];
  for (let j = g; j < g + n; j++) if (T[j].prob[k] === F.p0) F.favIdx.push(j);
  F.isFav = F.favIdx.includes(i);
  F.star = F.verdict === "★ Value";
  return F;
}
function groupDesc(F) {
  return ["the two teams in this first-round game", "the four teams in its first-weekend pod",
          `the eight teams in its half of the ${F.region} region`, `the 16 teams of the ${F.region} region`,
          `the 32 teams in its half of the bracket (the ${F.region} and ${REGION_PAIR[F.region]} regions)`,
          "all 64 teams in the field"][F.k];
}
const TE = F => `<b>${esc(F.team)}</b>`;
const FV = F => `<b>${esc(F.fav)}</b>`;
const quote = s => `<i>&ldquo;${s}&rdquo;</i>`;

const STEP_TEXT = {
  1: F => ({
    lead: `${F.n === 64 ? "All 64 teams" : "These " + F.n + " teams"} could win this slot (${groupDesc(F)}), and exactly one of them will. One row per team; the numbers are green links to Brown's input tabs.`,
    why: `<p>Picking ${TE(F)} in Brown's <b>${F.round}</b> column means betting it will ${F.meaning}, worth <b>${F.pts} points</b> if it does. Brown prices every pick against the other teams that could fill the same slot, so the first job is to line them up.</p>
<p>Column C is each team's chance of winning the slot; column D is the share of pool entries that picked it. Both are links (click a green cell): Brown keeps them on two input tabs, <code>'Brackets - prob'</code> and <code>'Brackets - freq'</code>, one row per team and one column per round, and column ${F.X} is the ${F.round}.</p>
<p>The totals in row ${F.rm.gtot} are a check. Exactly one team wins the slot, so the win probabilities add up to 100%. Every entry picks exactly one team, so the pick shares add up to 100% too (here ${P1(F.sumF)}, give or take rounding in ESPN's data). If either total is off, a range is wrong. That check is worth keeping in any sheet like this.</p>
<p>You need both columns because a pick only gains you ground on your rivals when it comes in <i>and they didn't have it</i>. Column C says how often it comes in; column D says how many rivals have it too. Column E multiplies the two, and step 2 adds it up.</p>`,
  }),
  2: F => {
    const T = MODEL.teams, k = F.k;
    let top = F.g;
    for (let j = F.g; j < F.g + F.n; j++) if (T[j].prob[k] * T[j].freq[k] > T[top].prob[k] * T[top].freq[k]) top = j;
    let mostPicked = F.g;
    for (let j = F.g; j < F.g + F.n; j++) if (T[j].freq[k] > T[mostPicked].freq[k]) mostPicked = j;
    const isTopFav = F.favIdx.includes(top);
    const reason = isTopFav && top === mostPicked ? "it is both the likeliest winner and the most popular pick"
      : isTopFav ? "it is the likeliest winner" : top === mostPicked ? "it is the most popular pick"
      : "of its mix of win chance and popularity";
    const first = T[F.g].longName;
    return {
      lead: `One formula in ${F.ids.S}: <code>SUMPRODUCT</code> multiplies column C by column D, row by row, and adds up the results. It equals the total of column E. The grey rows are step 1's table, shown because the formula uses them.`,
      why: `<p>Draw one rival entry at random from the pool. The chance it gets this slot right is the chance it picked ${esc(first)} × the chance ${esc(first)} wins, plus the same for every other team in the group. That multiply-each-row-then-add is exactly what SUMPRODUCT does.</p>
<p>Here it comes to <b>${P2(F.S)}</b>: about ${Math.round(F.S * 100)} in every 100 rivals will collect these ${F.pts} points. <b>${esc(T[top].longName)}</b> alone contributes ${P2(T[top].prob[k] * T[top].freq[k])} of that, because ${reason}.</p>
<p>This number matters because in a pool you aren't trying to score points, you're trying to outscore everyone else, so every pick is judged against what the field does. This is that benchmark, and it comes back in steps 5 and 6. Brown calls it S: ${quote("the expected number of wins this slot will produce for the average pool participant")}.</p>`,
    };
  },
  3: F => ({
    lead: `Three formulas: <code>MAX</code> for the top win probability, <code>INDEX</code>/<code>MATCH</code> to look up whose it is, and <code>AVERAGEIF</code> for that team's pick share.`,
    why: `<p>The favorite is ${FV(F)}, with a ${P1(F.p0)} chance of winning the slot; ${P1(F.f0)} of the pool picked it.${F.isFav ? ` That's ${TE(F)} itself, so in steps 4 to 7 ${esc(F.team)} is compared with itself: nothing is given up and nothing is gained.` : ""} The sheet uses AVERAGEIF rather than a plain lookup because if two teams tied for the top probability, it would average their pick shares. That's how Brown's workbook handles ties (there are none in 2019).</p>
<p>The favorite matters because it is the default pick, the one with the most expected points. Brown: ${quote("The maximum expected value strategy is to choose the favorite in every slot.")} But he notes it typically finishes in the 60th to 80th percentile of a pool, which wins nothing in all but the smallest pools. The Value factor is about when it's worth deviating from that default, so every other team is judged against the favorite: what do you give up, and what do you gain, by not picking ${esc(F.fav)}?</p>`,
  }),
  4: F => {
    let price;
    if (F.isFav) price = `${TE(F)} is the favorite, so nothing is given up: its ${D3(F.evt)} expected points are the most any team in the group offers.`;
    else if (F.p === 0) price = `The forecast gives ${esc(F.team)} no chance of winning this slot, so picking it gives up the favorite's entire ${D3(F.evf)} expected points.`;
    else if (F.p / F.p0 >= 0.75) price = `That's a small price: ${esc(F.team)} is nearly as likely to win this slot as ${esc(F.fav)} (${P1(F.p)} vs ${P1(F.p0)}).`;
    else { const x = F.p0 / F.p; price = `That's a steeper price: ${esc(F.fav)} is ${x < 10 ? x.toFixed(1) : Math.round(x)} times as likely to win this slot (${P1(F.p0)} vs ${P1(F.p)}).`; }
    return {
      lead: `Expected points for each pick, and the difference between them.`,
      why: `<p>Expected points = points on offer × the chance the pick comes in. ${esc(F.team)}: ${F.pts} × ${P1(F.p)} = ${D3(F.evt)}. ${esc(F.fav)}: ${F.pts} × ${P1(F.p0)} = ${D3(F.evf)}.${F.isFav ? "" : ` So picking ${esc(F.team)} gives up <b>${D3(-F.cost)} points</b> on average. That's the price of being different here.`} ${price}</p>
<p>Two details. Your rivals' expected points don't appear in the sheet because they're the same whichever team you pick, so they cancel out of the comparison. And, like Brown's workbook, the sheet stores the cost as a negative number (points lost). That sign matters in step 9.</p>`,
    };
  },
  5: F => ({
    lead: `A three-row table: the only things that can happen on this slot between you and one random rival. Column F adds up to the variance.`,
    why: `<p>This is the heart of the factor. Points only matter relative to your rivals, so instead of your score, track the <i>gap</i> between your score and one random rival's on this slot. Call it the swing. With ${TE(F)} picked, only three things can happen:</p>
<ul>
<li><b>+${F.pts}</b> (row ${F.rm.tg}): ${esc(F.team)} wins and the rival had someone else. Chance = win prob × (1 − pick share) = ${P1(F.p)} × ${P1(1 - F.f)} = ${P1(F.tg)}.</li>
<li><b>−${F.pts}</b> (row ${F.rm.tl}): the rival's team wins and it isn't ${esc(F.team)}. Chance = the field's hit rate minus the cases where the rival's winning pick <i>was</i> ${esc(F.team)} (then you both score) = ${P2(F.S)} − ${P1(F.p)} × ${P1(F.f)} = ${P1(F.tl)}.</li>
<li><b>0</b> (row ${F.rm.tn}): everything else, meaning you both had ${esc(F.team)} or neither of your teams won = ${P1(F.tn)}.</li>
</ul>
<p>Column E (probability × swing) adds up to the average swing, ${D3(F.tavg)} points. Column F takes each outcome's distance from that average, squares it and weights it by its probability; it adds up to the <b>variance: ${D3(F.tvar)}</b>. It's the same idea as Excel's VAR.P, except each outcome is weighted by how likely it is instead of counting once. Squaring makes a +${F.pts} and a −${F.pts} count the same, because both separate you from the rival. It also makes big gaps count far more than small ones.</p>
<p><b>Why variance is the thing to buy:</b> the pool pays only first place, so finishing 2nd or 100th pays the same: nothing. A pick that might drop you behind the pack costs you little; a pick that might carry you clear of it is the only way to win. In Brown's words, value picks ${quote("are intended to make you first or last, not above-average")}. Variance against the field measures exactly that ability to break away.</p>`,
  }),
  6: F => {
    let body;
    if (F.isFav) body = `<p>${TE(F)} is the favorite, so this table is identical to step 5: same probabilities, same variance (${D3(F.fvar)}).</p>`;
    else {
      const crowd = F.f0 >= 0.5
        ? `${P1(F.f0)} of your rivals picked ${esc(F.fav)} too, so when it wins, most of the pool scores with you. Picking the crowd's favorite keeps your score glued to the pack's.`
        : `${P1(F.f0)} of the pool picked ${esc(F.fav)}, against ${P1(F.f)} for ${esc(F.team)}.`;
      const cmpTxt = F.fvar < F.tvar
        ? `So picking ${esc(F.fav)} gives a variance of only ${D3(F.fvar)}, against ${D3(F.tvar)} for ${esc(F.team)}.`
        : `This time the favorite actually gives the <i>bigger</i> variance: ${D3(F.fvar)}, against ${D3(F.tvar)} for ${esc(F.team)}.`;
      body = `<p>Compare the "no change" rows: ${P1(F.fn)} with ${FV(F)} against ${P1(F.tn)} with ${TE(F)}. ${crowd}</p><p>${cmpTxt}</p>`;
    }
    return {
      lead: `The same three-row table, with the favorite (${esc(F.fav)}) picked instead.`,
      why: body + `<p>We need this baseline because Value is about the <i>deviation</i>: what picking ${esc(F.team)} adds compared with the default pick.</p>`,
    };
  },
  7: F => {
    let body;
    const b = brownCells(F.i, F.k, "fixed");
    if (F.isFav) body = `<p>Zero: ${TE(F)} is the favorite, so there is nothing extra to buy.</p>`;
    else if (F.xvar > 0) body = `<p>${D3(F.tvar)} − ${D3(F.fvar)} = <b>${D3(F.xvar)}</b>. That's the extra spread between you and the field that you buy by picking ${esc(F.team)} instead of ${esc(F.fav)}.</p>`;
    else {
      const longshot = F.p < 0.15 || F.p / F.p0 < 0.3;
      body = `<p>${D3(F.tvar)} − ${D3(F.fvar)} = <b>${D3(F.xvar)}</b>, which is negative. ${esc(F.team)} is picked by so many rivals relative to its chances that choosing it moves you <i>closer</i> to the pack instead of away from it. ${longshot
        ? `Brown: ${quote("Picking longshots reduces your expected score, and your expected deviation from average score.")}`
        : `Brown: ${quote("No underdog with a high pick frequency relative to its probability of winning has ever won the tournament.")}`}</p>`;
    }
    return {
      lead: `One subtraction: the variance from step 5 minus the variance from step 6.`,
      why: body + `<p>Brown's workbook calls this the "Variance difference" (cell <code>${b.cells.AL}</code> for this pick) and works it out in a single cell with an algebraic shortcut. It always gives the same number; see <a href="#brown">Find it in Brown's workbook</a>.</p>`,
    };
  },
  8: F => {
    const fx = SLOTS.fixed[F.i];
    const costly = [];
    for (let j = 0; j < F.k; j++) if (fx.expDiff[j] !== 0) costly.push(C.ROUND_LABELS[j]);
    let comment;
    if (F.k === 0) comment = `In the Round of 64 there is nothing earlier to add, so the totals are just this game's numbers.`;
    else if (!costly.length) comment = `${esc(F.team)} was the favorite in ${F.k === 1 ? "its first-round game" : "each of its " + F.k + " earlier rounds"}, so they add nothing: the totals equal this round's numbers.`;
    else comment = `${esc(F.team)} wasn't the favorite in the ${costly.join(", ")} either, so ${costly.length === 1 ? "that round adds" : "those rounds add"} to the bill. The totals are <b>${D3(-F.totcost)} points</b> given up for <b>${D3(F.totvar)}</b> of extra variance.`;
    return {
      lead: F.k === 0 ? `This is the first round, so the path is just this game.`
                      : `Earlier rounds link to the <a href="#every">Every round</a> sheet below; the last row links to steps 4 and 7 on this sheet. Then add up.`,
      why: `${F.k > 0 ? `<p>A bracket pick isn't a standalone bet. Picking ${TE(F)} to ${F.meaning.replace(/ \(and .*\)$/, "")} commits you to ${esc(F.team)} winning ${F.k === 1 ? "its first-round game" : "all " + F.k + " of its earlier games"} too, so the whole path is priced together. Each earlier round has its own cost and extra variance, worked out exactly as in steps 2 to 7 but on that round's own group. Choose that round above to see it, or look at the Every round sheet.</p>` : ""}
<p>${comment}</p>
${F.k > 0 ? `<p>Adding them up is allowed because, in Brown's words, he uses variance rather than standard deviation ${quote("because variance adds over picks assuming the slot results are independent")}. That's a simplification, since the games on one team's path aren't truly independent, but it keeps the rule simple and additive.</p>` : ""}`,
    };
  },
  9: F => {
    let rc;
    if (F.star && F.totcost === 0) rc = `The ratio is 0 because nothing is given up: <b class="yes">★ Value</b> (the favorite).`;
    else if (F.star) { const a = Math.abs(F.ratio); rc = `That means ${a.toFixed(a < 10 ? 2 : 1)} units of variance for every point given up, ${a >= 5 ? "a bargain" : "a fair price or better"}: <b class="yes">★ Value</b>.`; }
    else if (F.ratio < 0) rc = `That's only ${Math.abs(F.ratio).toFixed(2)} units of variance per point given up. Too expensive: <b class="no">no star</b>.`;
    else rc = `The ratio is positive because the extra variance is negative: you'd give up points <i>and</i> move closer to the pack. <b class="no">No star</b>.`;
    return {
      lead: `Brown's test two ways: in plain English (row ${F.rm.plain}), and as the ratio his workbook uses (rows ${F.rm.ratio} and ${F.rm.verdict}).`,
      why: `<p>Brown's rule: to earn the Value star, a pick ${quote("must increase variance by at least as much as it reduces expected value")}, so at least one unit of variance for every point given up. Row ${F.rm.plain} asks exactly that. Is the extra variance (${D3(F.totvar)}) at least as big as the points given up (${D3(-F.totcost)})? <b class="${F.plain === "Yes" ? "yes" : "no"}">${F.plain}</b>.</p>
<p>His workbook asks the same question as a ratio (row ${F.rm.ratio}): extra variance ÷ points given up = ${D3(F.totvar)} ÷ ${D3(F.totcost)} = <b>${D2(F.ratio)}</b>. Because the cost is a negative number, the ratio comes out negative, so "at least 1 unit of variance per point" becomes "a ratio of −1 or lower". ${rc}</p>
<p>The favorite gets the star automatically: picking it gives up nothing, so the ratio is set to 0, and a ratio of 0 counts as a pass.</p>
<p>The threshold of 1 unit per point is, Brown admits, a judgment call. Variance is in points² and expected value is in points, so ${quote("the number 1 is arbitrary. I chose it because it eliminates some very marginal value picks that depend crucially on the accuracy of the probability and frequency estimates.")} A side effect of the units: doubling a round's points doubles the cost but quadruples the variance, so picks in the big late rounds pass more easily. Try it in the <a href="#sandbox">sandbox</a>.</p>
<p>It's worth doing because in Brown's data, ${quote("All 32 tournament winners have been value picks")}. Each one was either the favorite or a team picked rarely enough that it added more variance than it cost.</p>`,
    };
  },
};
const STEP_DEFAULT = (s, ids, rm) => ({ 1: "C" + rm.team, 2: ids.S, 3: ids.p0, 4: ids.cost, 5: ids.tvar, 6: ids.fvar,
                                        7: ids.xvar, 8: ids.totvar, 9: ids.ratio })[s];

/* A step's own rows, plus the earlier rows its formulas read (and the header
   row of the table each of those sits in), so every input is on screen. */
function stepRows(inst, s) {
  const own = inst.rows.filter(r => r.step === s && r.kind !== "heading").map(r => r.r);
  const ownSet = new Set(own), ctx = new Set(), byR = {};
  inst.rows.forEach(r => { byR[r.r] = r; });
  for (const r of own) for (const cell of Object.values(byR[r].cells)) {
    if (!("f" in cell)) continue;
    const refs = [];
    collectRefs(astOf(cell), inst.name, refs);
    for (const [, r1, , r2] of refs) for (let q = r1; q <= r2; q++) if (!ownSet.has(q)) ctx.add(q);
  }
  for (const r of [...ctx]) {
    for (let q = r - 1; q >= 1; q--) {
      const h = byR[q];
      if (!h || h.step !== byR[r].step || h.kind === "heading") break;
      if (h.kind === "head") { ctx.add(q); break; }
    }
  }
  const rows = [...own, ...ctx].sort((a, b) => a - b);
  let last = 3;
  rows.forEach(r => Object.keys(byR[r].cells).forEach(c => { last = Math.max(last, colNum(c)); }));
  const cols = inst.cols.slice(0, last);
  return { rows, ctx: [...ctx], cols };
}

function renderSteps() {
  const inst = INST.Walkthrough, F = facts();
  for (let s = 1; s <= 9; s++) {
    const head = inst.rows.find(r => r.step === s && r.kind === "heading");
    document.getElementById(`step${s}-title`).textContent = head.cells.A.t.replace(/^STEP \d+ · /, "");
    const sr = stepRows(inst, s);
    showView(`step${s}-sheet`, "Walkthrough", { rows: sr.rows, ctx: sr.ctx, cols: sr.cols,
      select: STEP_DEFAULT(s, inst.ids, inst.rowmap), tall: sr.rows.length > 30 });
    const txt = STEP_TEXT[s](F);
    document.getElementById(`step${s}-lead`).innerHTML = txt.lead;
    document.getElementById(`step${s}-why`).innerHTML = `<span class="why-label">Why</span>` + txt.why;
  }
  showView("whole-sheet", "Walkthrough", { cols: "ABCDEF", select: inst.ids.verdict, tall: true });
}

function renderSelector() {
  const F = facts();
  document.getElementById("pick-summary").innerHTML =
    `Picking ${TE(F)} in the <b>${F.round}</b> column means betting it will ${F.meaning}: <b>${F.pts} points</b> if it does. `
    + `Result: <b class="${F.star ? "yes" : "no"}">${F.star ? "★ Value pick" : "no Value star"}</b> (ratio ${D2(F.ratio)}).`;
  document.getElementById("sel-team").value = state.team;
  document.getElementById("sel-round").value = state.round;
}

/* ======================= Brown's workbook, cell by cell ================= */
function brownCells(i, k, mode) {
  const R = i + 3, pr = i + 2, X = C.INPUT_COLS[k], P = C.POINT_COLS[k];
  const [g, n] = groupBounds(i, k), first = g + 3, a = g + 2, b = g + n + 1;
  const col = base => colLet(base + k);
  const Sc = col(2), P0c = col(8), PFc = col(14), Tc = col(20), Zc = col(26), AFc = col(32),
        ALc = col(38), ARc = col(44), AXc = col(50), BDc = col(56);
  const prob = "'Brackets - prob'!", freq = "'Brackets - freq'!";
  const isFirst = R === first;
  const sRef = mode === "original" ? Sc + (R + BUG_OFFSET) : Sc + R;
  const f = {
    S: isFirst ? `=SUMPRODUCT(${prob}${X}${a}:${X}${b},${freq}${X}${a}:${X}${b})` : `=${Sc}${R - 1}`,
    P0: isFirst ? `=MAX(${prob}${X}${a}:${X}${b})` : `=${P0c}${R - 1}`,
    PF: isFirst ? `=AVERAGEIF(${prob}${X}${a}:${X}${b},"="&${P0c}${R},${freq}${X}${a}:${X}${b})*${P0c}${R}` : `=${PFc}${R - 1}`,
    T: `=Bracket!${P}$2*(${prob}${X}${pr}-${P0c}${R})`,
    Z: k === 0 ? `=SUM(T${R}:$T${R})` : `=SUM($T${R}:${Tc}${R})`,
    AF: `=${prob}${X}${pr}*(1-${prob}${X}${pr}-2*${freq}${X}${pr}+2*${Sc}${R})+${Sc}${R}-${Sc}${R}^2`,
    AL: `=Bracket!${P}$2^2*((${prob}${X}${pr}-${P0c}${R})*(1+2*${sRef})-${prob}${X}${pr}^2+${P0c}${R}^2-2*(${prob}${X}${pr}*${freq}${X}${pr}-${PFc}${R}))`,
    AR: `=SUM($AL${R}:${ALc}${R})`,
    AX: `=IF(${Zc}${R}=0,0,${ARc}${R}/${Zc}${R})`,
    BD: mode === "original" ? `=IF(OR(${AXc}${R}=0,${AXc}${R}>1),1,0)` : `=IF(OR(${AXc}${R}=0,${AXc}${R}<=-1),1,0)`,
  };
  const firstF = {
    S: `=SUMPRODUCT(${prob}${X}${a}:${X}${b},${freq}${X}${a}:${X}${b})`,
    P0: `=MAX(${prob}${X}${a}:${X}${b})`,
    PF: `=AVERAGEIF(${prob}${X}${a}:${X}${b},"="&${P0c}${first},${freq}${X}${a}:${X}${b})*${P0c}${first}`,
  };
  return { R, first, isFirst, sRef, f, firstF,
           cells: { S: Sc + R, P0: P0c + R, PF: PFc + R, T: Tc + R, Z: Zc + R, AF: AFc + R, AL: ALc + R,
                    AR: ARc + R, AX: AXc + R, BD: BDc + R, Sfirst: Sc + first, P0first: P0c + first, PFfirst: PFc + first } };
}

function renderBrown() {
  const F = facts(), i = F.i, k = F.k, b = brownCells(i, k, "fixed"), fx = SLOTS.fixed[i], w = F.ids;
  const chain = key => b.isFirst ? "" : `<br><span class="note">Copies the row above; the group's first row, <code>${b.cells[key + "first"]}</code>, holds <span class="mono">${esc(b.firstF[key])}</span></span>`;
  const rows = [
    ["2", "Field's hit rate", `${w.S}`, b.cells.S, b.f.S + "", chain("S"), P2(fx.S[k])],
    ["3", "Favorite's win prob", `${w.p0}`, b.cells.P0, b.f.P0, chain("P0"), P1(fx.p0[k])],
    ["3", "Favorite's win prob × pick share", `${w.p0} × ${w.f0}`, b.cells.PF, b.f.PF, chain("PF") + `<br><span class="note">Brown stores the product, ${P1(F.p0)} × ${P1(F.f0)}.</span>`, fmtVal(fx.p0f0[k], "0.0000")],
    ["4", "Points given up (this round)", `${w.cost}`, b.cells.T, b.f.T, "", D3(fx.expDiff[k])],
    ["5", "Variance of picking the team, per point²", `${w.tvar} ÷ ${F.pts}²`, b.cells.AF, b.f.AF, `<br><span class="note">Brown leaves the points out: × ${F.pts}² = ${D3(F.tvar)}, the step 5 total.</span>`, fmtVal(fx.variance[k], "0.0000")],
    ["7", "Extra variance (this round)", `${w.xvar}`, b.cells.AL, b.f.AL, `<br><span class="note">A one-cell shortcut for steps 5 to 7: same number.</span>`, D3(fx.varDiff[k])],
    ["8", "Points given up, running total", `${w.totcost}`, b.cells.Z, b.f.Z, "", D3(fx.cumExp[k])],
    ["8", "Extra variance, running total", `${w.totvar}`, b.cells.AR, b.f.AR, "", D3(fx.cumVar[k])],
    ["9", "Ratio", `${w.ratio}`, b.cells.AX, b.f.AX, "", D2(fx.ratio[k])],
    ["9", "Value flag (1 = star)", `${w.verdict}`, b.cells.BD, b.f.BD, "", String(fx.value[k])],
  ];
  document.getElementById("brown-intro").innerHTML =
    `Open <a href="March_Madness_20190318_fixed.xlsx">Brown's workbook (fixed version)</a>, go to the <b>Slot calculations</b> tab and find <b>row ${b.R}: ${esc(F.team)}</b>. `
    + `The tab has one block of six columns per step, one column per round; the ${F.round} column of each block holds this pick's numbers. `
    + `Brown's formulas are more compact than our Walkthrough sheet, but every value matches.`;
  document.getElementById("brown-table").innerHTML =
    `<tr><th>Step</th><th>What</th><th>Our cell</th><th>Brown's cell</th><th>Brown's formula</th><th class="num">Value</th></tr>`
    + rows.map(r => `<tr><td>${r[0]}</td><td>${r[1]}</td><td class="mono">Walkthrough!${esc(r[2])}</td><td class="mono">${r[3]}</td>`
      + `<td><span class="mono" style="word-break:break-all">${esc(r[4])}</span>${r[5]}</td><td class="num">${r[6]}</td></tr>`).join("");
}

function renderEvery() {
  const inst = INST["Every round"], col = C.INPUT_COLS[state.round];
  showView("every-sheet", "Every round", { cols: "ABCDEFG", select: col + inst.rowmap.xvar, hlCol: col });
  const fx = SLOTS.fixed[state.team];
  const stars = fx.value.filter(Boolean).length;
  document.getElementById("every-note").innerHTML =
    `${esc(MODEL.teams[state.team].longName)} earns the Value star in <b>${stars} of 6</b> rounds. `
    + `The highlighted column is the round chosen above; its running totals (rows ${inst.rowmap.ccost}–${inst.rowmap.cvar}) are the step 8 totals.`;
}

/* ============================ the whole board =========================== */
function renderBoard() {
  const k = state.round, fx = SLOTS.fixed, s = state.boardSort;
  const rows = MODEL.teams.map((t, i) => ({ i, name: t.longName, seed: t.seed, region: t.region,
    cost: fx[i].cumExp[k], xvar: fx[i].cumVar[k], ratio: fx[i].ratio[k], star: fx[i].value[k] }));
  rows.sort((a, b) => {
    const x = a[s.key], y = b[s.key];
    if (typeof x === "string") return s.dir * x.localeCompare(y);
    return s.dir * (x - y) || a.i - b.i;
  });
  const b = brownCells(0, k, "fixed");
  document.getElementById("board-note").innerHTML =
    `Every team in the <b>${C.ROUND_LABELS[k]}</b> column (change the round above). These are Brown's columns `
    + `<code>${b.cells.Z.replace(/\d+$/, "")}</code> (points given up), <code>${b.cells.AR.replace(/\d+$/, "")}</code> (extra variance), `
    + `<code>${b.cells.AX.replace(/\d+$/, "")}</code> (ratio) and <code>${b.cells.BD.replace(/\d+$/, "")}</code> (Value). Click a column to sort, or a team to walk through it.`;
  const head = [["name", "Team"], ["seed", "Seed"], ["region", "Region"], ["cost", "Points given up"],
                ["xvar", "Extra variance"], ["ratio", "Ratio"], ["star", "Value"]];
  const arrow = key => s.key === key ? (s.dir > 0 ? " ▲" : " ▼") : "";
  document.getElementById("board-table").innerHTML =
    `<thead><tr>${head.map(([key, lbl]) => `<th class="${["name", "region"].includes(key) ? "" : "num"}"><button data-sort="${key}">${lbl}${arrow(key)}</button></th>`).join("")}</tr></thead><tbody>`
    + rows.map(r => `<tr class="click${r.star ? " valuerow" : ""}${r.i === state.team ? " selrow" : ""}" data-i="${r.i}"><td>${esc(r.name)}</td><td class="num">${r.seed}</td><td>${r.region}</td>`
      + `<td class="num">${D3(r.cost)}</td><td class="num">${D3(r.xvar)}</td><td class="num">${D2(r.ratio)}</td><td class="num">${r.star ? "★" : ""}</td></tr>`).join("")
    + `</tbody>`;
}

/* =============================== sandbox ================================ */
const SANDBOX_PRESETS = [
  { label: "Start: 70% favorite, 80% of the pool on it, 2 points", pts: 2, pA: 0.7, fA: 0.8 },
  { label: "The crowd only leans 60% to the favorite", pts: 2, pA: 0.7, fA: 0.6 },
  { label: "The crowd prefers the underdog (35% on the favorite)", pts: 2, pA: 0.7, fA: 0.35 },
  { label: "That 60% lean in a 21-point championship slot", pts: 21, pA: 0.7, fA: 0.6 },
  { label: "Heavy favorite: 90% to win, 95% of the pool on it", pts: 2, pA: 0.9, fA: 0.95 },
];
function setSandbox(pr) {
  const ids = INST.Sandbox.ids, cells = WB.Sandbox.cells;
  cells[ids.pts].n = pr.pts; cells[ids.pA].n = pr.pA; cells[ids.fA].n = pr.fA;
  recalcAll();
  showView("sandbox-sheet", "Sandbox", { cols: "ABC", editable: true, select: ids.star });
  renderSandboxText();
}
function renderSandboxText() {
  const ids = INST.Sandbox.ids, v = id => cellValue("Sandbox", ids[id]);
  const star = v("star") === "★ Value", cost = v("cost"), xvar = v("xvar"), ratio = v("ratio");
  let why;
  if (xvar <= 0) why = `the underdog adds no variance (${D3(xvar)}): with no more than half the pool on the favorite, picking the underdog doesn't separate you from the crowd`;
  else if (star) why = `the underdog buys ${D3(xvar)} of extra variance for ${D3(-cost)} points, ${Math.abs(ratio).toFixed(2)} units per point`;
  else why = `the underdog buys ${D3(xvar)} of extra variance, but costs ${D3(-cost)} points: only ${Math.abs(ratio).toFixed(2)} units per point`;
  document.getElementById("sandbox-verdict").innerHTML =
    `Team B: <b class="${star ? "yes" : "no"}">${star ? "★ Value" : "no star"}</b>. ${why[0].toUpperCase() + why.slice(1)}.`;
}

/* ===================== two Excel mistakes (the bugs) ==================== */
function renderBugs() {
  const i = state.team, k = state.round, F = facts(), R = i + 3;
  const pub = SLOTS.published[i], fix = SLOTS.fixed[i];
  const bo = brownCells(i, k, "original"), bf = brownCells(i, k, "fixed");
  const j = i + BUG_OFFSET, borrowed = j < N
    ? `row ${R + BUG_OFFSET}, which is <b>${esc(MODEL.teams[j].longName)}</b>'s field hit rate for this round (${P2(SLOTS.fixed[j].S[k])}) instead of ${esc(F.team)}'s own (${P2(fix.S[k])})`
    : `row ${R + BUG_OFFSET}, an <b>empty cell</b> below the last team (row 66), which Excel reads as 0 instead of ${esc(F.team)}'s field hit rate (${P2(fix.S[k])})`;
  const hiS = s => esc(s).replace(esc("*(1+2*" + bo.sRef + ")"), `*(1+2*<span class="diff">${bo.sRef}</span>)`);
  const hiF = s => esc(s).replace(esc("*(1+2*" + bf.sRef + ")"), `*(1+2*<span class="okfix">${bf.sRef}</span>)`);
  const flagO = esc(bo.f.BD).replace(esc(">1"), `<span class="diff">&gt;1</span>`);
  const flagF = esc(bf.f.BD).replace(esc("<=-1"), `<span class="okfix">&lt;=-1</span>`);
  document.getElementById("bug1").innerHTML =
    `<p>In the original workbook, the first cell of the Variance-difference block, <code>AL3</code>, reads <code>(1+2*B41)</code> instead of <code>(1+2*B3)</code>: the field's hit rate from <b>38 rows further down</b>. `
    + `Filled down the column, every row kept that 38-row offset, so each team's extra variance used another team's hit rate. From row 29 onward the reference runs past the last team (row 66) into empty cells, which Excel reads as 0. Texas Tech is row 29, the first team to read a blank.</p>`
    + `<p>For ${esc(F.team)} in the ${F.round}, cell <code>${bo.cells.AL}</code> reads ${borrowed}:</p>`
    + `<p class="mono" style="word-break:break-all">original: ${hiS(bo.f.AL)}<br>fixed: ${hiF(bf.f.AL)}</p>`;
  document.getElementById("bug2").innerHTML =
    `<p>The Value flag (<code>BD:BI</code>) tested <code>ratio &gt; 1</code>. But the cost is stored as a negative number, so a genuine Value pick, with variance gained at least as large as points lost, has a ratio of <b>−1 or lower</b>. `
    + `As published, the flag fired for picks that <i>lose</i> variance faster than they lose points, the opposite of Brown's rule.</p>`
    + `<p class="mono" style="word-break:break-all">original: ${flagO}<br>fixed: ${flagF}</p>`;
  const yn = x => x ? "★" : "no star";
  document.getElementById("bug-effect").innerHTML =
    `<tr><th>${esc(F.team)}, ${F.round}</th><th class="num">Original workbook</th><th class="num">Fixed</th></tr>`
    + `<tr><td>Extra variance this round (<code>${bf.cells.AL}</code>)</td><td class="num">${D3(pub.varDiff[k])}</td><td class="num">${D3(fix.varDiff[k])}</td></tr>`
    + `<tr><td>Extra variance, running total (<code>${bf.cells.AR}</code>)</td><td class="num">${D3(pub.cumVar[k])}</td><td class="num">${D3(fix.cumVar[k])}</td></tr>`
    + `<tr><td>Ratio (<code>${bf.cells.AX}</code>)</td><td class="num">${D2(pub.ratio[k])}</td><td class="num">${D2(fix.ratio[k])}</td></tr>`
    + `<tr><td>Value flag (<code>${bf.cells.BD}</code>)</td><td class="num">${yn(pub.value[k])}</td><td class="num">${yn(fix.value[k])}</td></tr>`;
  let changed = 0, gained = 0;
  for (let a = 0; a < N; a++) for (let r = 0; r < 6; r++) if (SLOTS.published[a].value[r] !== SLOTS.fixed[a].value[r]) { changed++; if (SLOTS.fixed[a].value[r]) gained++; }
  const champs = mode => MODEL.teams.map((t, a) => SLOTS[mode][a].value[5] ? esc(t.longName) : null).filter(Boolean);
  const pubChamps = champs("published"), list = xs => xs.length > 1 ? xs.slice(0, -1).join(", ") + " and " + xs[xs.length - 1] : xs[0];
  document.getElementById("bug-total").innerHTML =
    `Across the whole board, the two fixes change <b>${changed} of 384</b> Value flags (${gained} gained, ${changed - gained} lost). `
    + `As published, the championship column's Value ${pubChamps.length === 1 ? "pick was only " + pubChamps[0] : "picks were " + list(pubChamps)}; `
    + `fixed, they are ${list(champs("fixed"))}. Virginia beat Texas Tech in the 2019 final.`;
}

/* ================================= boot ================================= */
function selectPick(i, k, scroll) {
  state.team = i; state.round = k;
  loadInst(instantiate(TPL.every, everyCtx(i)));
  loadInst(instantiate(TPL.walk, walkCtx(i, k, INST["Every round"].rowmap)));
  recalcAll();
  renderSelector(); renderSteps(); renderEvery(); renderBrown(); renderBoard(); renderBugs();
  if (scroll) document.getElementById("pick").scrollIntoView({ behavior: "smooth", block: "start" });
}
function initControls() {
  const sel = document.getElementById("sel-team");
  ["East", "West", "South", "Midwest"].forEach(rg => {
    const og = document.createElement("optgroup");
    og.label = rg;
    MODEL.teams.forEach((t, i) => {
      if (t.region !== rg) return;
      const o = document.createElement("option");
      o.value = i; o.textContent = `${t.seed} ${t.longName}${t.note ? " *" : ""}`;
      og.appendChild(o);
    });
    sel.appendChild(og);
  });
  const rsel = document.getElementById("sel-round");
  C.ROUND_LABELS.forEach((r, k) => {
    const o = document.createElement("option");
    o.value = k; o.textContent = `${r} (${POINTS[k]} pts)`;
    rsel.appendChild(o);
  });
  sel.addEventListener("change", () => selectPick(+sel.value, state.round));
  rsel.addEventListener("change", () => selectPick(state.team, +rsel.value));
  const find = name => MODEL.teams.findIndex(t => t.name === name);
  const quick = [["Texas Tech", 2, "Texas Tech · Sweet 16 (the worked example)"], ["Virginia", 5, "Virginia · Championship (won it all)"],
                 ["Duke", 5, "Duke · Championship (the favorite)"], ["Michigan", 2, "Michigan · Sweet 16 (Texas Tech's favorite)"],
                 ["Murray State", 0, "Murray State · Round of 64 (too expensive)"], ["UCF", 0, "UCF · Round of 64 (over-picked)"]];
  document.getElementById("quick").innerHTML = quick.filter(q => find(q[0]) >= 0)
    .map(q => `<button data-i="${find(q[0])}" data-k="${q[1]}">${esc(q[2])}</button>`).join("");
  document.getElementById("quick").addEventListener("click", e => {
    const b = e.target.closest("button");
    if (b) selectPick(+b.dataset.i, +b.dataset.k);
  });
  document.getElementById("board-table").addEventListener("click", e => {
    const sb = e.target.closest("button[data-sort]");
    if (sb) {
      const key = sb.dataset.sort, s = state.boardSort;
      state.boardSort = { key, dir: s.key === key ? -s.dir : (["cost", "xvar", "star"].includes(key) ? -1 : 1) };
      renderBoard();
      return;
    }
    const tr = e.target.closest("tr[data-i]");
    if (tr) selectPick(+tr.dataset.i, state.round, true);
  });
  document.getElementById("sandbox-presets").innerHTML =
    SANDBOX_PRESETS.map((p, j) => `<button data-j="${j}">${esc(p.label)}</button>`).join("");
  document.getElementById("sandbox-presets").addEventListener("click", e => {
    const b = e.target.closest("button");
    if (b) setSandbox(SANDBOX_PRESETS[+b.dataset.j]);
  });
}

loadInputSheets();
loadInst(instantiate(TPL.sandbox, { vars: {} }));
initControls();
selectPick(state.team, state.round);
setSandbox(SANDBOX_PRESETS[0]);
"""

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>The Value factor in Excel, step by step</title>
<style>{css}</style>
</head>
<body>
<div class="wrap">

<header>
<h1>The Value factor, step by step in Excel</h1>
<p class="sub">One team, one bracket slot, every cell and formula, and <b>why</b> each step is
there. Built from Aaron Brown's <em>&ldquo;Quants go mad in March&rdquo;</em> workbook (March 18,
2019). Companion to the <a href="index.html">main model page</a>. Download the same sheets as a
<a href="value_walkthrough.xlsx">real Excel workbook</a>.</p>
<nav class="toc">
<a href="#idea">The idea</a><a href="#read">How to read the sheets</a><a href="#pick">Choose a pick</a>
<a href="#step1">1 Teams</a><a href="#step2">2 Field</a><a href="#step3">3 Favorite</a><a href="#step4">4 Cost</a>
<a href="#step5">5 Swing</a><a href="#step6">6 Baseline</a><a href="#step7">7 Extra variance</a>
<a href="#step8">8 Path</a><a href="#step9">9 Verdict</a><a href="#every">Every round</a>
<a href="#brown">Brown's workbook</a><a href="#board">Whole board</a><a href="#sandbox">Sandbox</a>
<a href="#bugs">Two Excel mistakes</a><a href="#files">Downloads</a>
</nav>
</header>

<section class="card" id="idea">
<h2>The idea in one minute</h2>
<p>Every pick other than the favorite costs you expected points, because the favorite is, by
definition, the most likely winner. So why ever deviate? Because a bracket pool pays only the
<b>winner</b>. Pick the favorite in every slot and, in Brown's experience, you finish somewhere
between the 60th and 80th percentile: comfortably above average, and out of the money in all
but the smallest pools. To win you need your score to break away from the pack, and you only
break away by being right where most of your rivals were wrong.</p>
<p>The Value factor puts a price on that. For each pick it asks two questions: <b>how many
expected points does this cost</b>, and <b>how much does it spread my score away from the
field's</b> (the variance)? A pick earns the Value star if it buys at least one unit of variance
for every point it gives up, or if it's the favorite, which costs nothing. It's the bracket
version of value investing. Like a cheap stock, a Value pick is a team the crowd (its pick share)
underrates relative to its fundamentals (its chance of winning).</p>
</section>

<section class="card" id="read">
<h2>How to read the sheets</h2>
<p>Every calculation below is a small Excel sheet. The colours follow the usual spreadsheet
convention:</p>
<div class="legend-row">
<span><span class="sw" style="color:var(--xl-input)">0.340</span>blue: a number typed in</span>
<span><span class="sw" style="color:var(--xl-link)">34.0%</span>green: a link to another sheet</span>
<span><span class="sw">-0.355</span>black: a formula</span>
</div>
<p><b>Click any cell.</b> As in Excel, the bar above the grid shows its address and formula.
Below that you get a line saying what the cell means, and the same formula <b>with the numbers
plugged in</b>, so you can follow the arithmetic. Coloured boxes mark the cells the formula
uses. The arrow keys move around the grid.</p>
<p>All nine steps are one sheet, called Walkthrough, so the row numbers carry on from step to
step. Each step shows its new rows plus, <b>in grey, the earlier rows its formulas use</b>; a
thin <b>⋮</b> row marks rows that are skipped, like hidden rows in Excel.</p>
<p class="note">The sheets link to copies of Brown's own input tabs at their real addresses:
<code>'Brackets - prob'</code> (win probabilities), <code>'Brackets - freq'</code> (pick shares
from ESPN's &ldquo;Who Picked Whom&rdquo;) and <code>Bracket</code> (points per round: 2, 3, 5,
8, 13, 21). Every value is computed from the formula shown, and the results match Brown's
workbook cell for cell.</p>
</section>

<section class="card" id="pick">
<h2>Choose the pick to walk through</h2>
<div class="controls">
<label>Team<select id="sel-team"></select></label>
<label>Round (Brown's column)<select id="sel-round"></select></label>
</div>
<div class="chips" id="quick"></div>
<div class="summary" id="pick-summary"></div>
<p class="note">The worked example is Texas Tech in the Sweet 16 column. It's the first round
in which Texas Tech isn't the favorite, so every step has something to show. Texas Tech reached
the 2019 final. Every step below follows whatever pick you choose here.</p>
</section>

<section class="card" id="step1"><h2><span class="stepbadge">Step 1</span><span id="step1-title"></span></h2>
<p class="lead" id="step1-lead"></p><div id="step1-sheet"></div><div class="why" id="step1-why"></div></section>
<section class="card" id="step2"><h2><span class="stepbadge">Step 2</span><span id="step2-title"></span></h2>
<p class="lead" id="step2-lead"></p><div id="step2-sheet"></div><div class="why" id="step2-why"></div></section>
<section class="card" id="step3"><h2><span class="stepbadge">Step 3</span><span id="step3-title"></span></h2>
<p class="lead" id="step3-lead"></p><div id="step3-sheet"></div><div class="why" id="step3-why"></div></section>
<section class="card" id="step4"><h2><span class="stepbadge">Step 4</span><span id="step4-title"></span></h2>
<p class="lead" id="step4-lead"></p><div id="step4-sheet"></div><div class="why" id="step4-why"></div></section>
<section class="card" id="step5"><h2><span class="stepbadge">Step 5</span><span id="step5-title"></span></h2>
<p class="lead" id="step5-lead"></p><div id="step5-sheet"></div><div class="why" id="step5-why"></div></section>
<section class="card" id="step6"><h2><span class="stepbadge">Step 6</span><span id="step6-title"></span></h2>
<p class="lead" id="step6-lead"></p><div id="step6-sheet"></div><div class="why" id="step6-why"></div></section>
<section class="card" id="step7"><h2><span class="stepbadge">Step 7</span><span id="step7-title"></span></h2>
<p class="lead" id="step7-lead"></p><div id="step7-sheet"></div><div class="why" id="step7-why"></div></section>
<section class="card" id="step8"><h2><span class="stepbadge">Step 8</span><span id="step8-title"></span></h2>
<p class="lead" id="step8-lead"></p><div id="step8-sheet"></div><div class="why" id="step8-why"></div></section>
<section class="card" id="step9"><h2><span class="stepbadge">Step 9</span><span id="step9-title"></span></h2>
<p class="lead" id="step9-lead"></p><div id="step9-sheet"></div><div class="why" id="step9-why"></div></section>

<section class="card">
<details><summary>Show the whole Walkthrough sheet in one view</summary>
<p class="note">All nine steps on one sheet, the way they'd sit in Excel. This is the
Walkthrough tab of the <a href="value_walkthrough.xlsx">downloadable workbook</a> (for Texas
Tech · Sweet 16).</p>
<div id="whole-sheet"></div>
</details>
</section>

<section class="card" id="every">
<h2>Every round at once: the shape of Brown's workbook</h2>
<p>Brown's workbook doesn't lay the calculation out as a story. His <b>Slot calculations</b> tab
puts each team on one row and each step in a block of six columns, one per round. This sheet turns
that on its side for the chosen team: rounds across, steps down. Each column repeats steps 2 to 9
for that round in compact single-cell formulas. The variance row, for example, is the three rows of
the step 5 table added up in one cell.</p>
<div id="every-sheet"></div>
<p class="note" id="every-note"></p>
</section>

<section class="card" id="brown">
<h2>Find it in Brown's workbook</h2>
<p id="brown-intro"></p>
<div style="overflow-x:auto"><table class="plain" id="brown-table"></table></div>
</section>

<section class="card" id="board">
<h2>The whole board</h2>
<p class="note" id="board-note"></p>
<div class="board"><table class="plain" id="board-table"></table></div>
</section>

<section class="card" id="sandbox">
<h2>Sandbox: one game, your numbers</h2>
<p>Type into the yellow cells (or use the buttons) and the sheet recalculates like Excel. Team A
is the favorite; the question is whether picking Team B, the underdog, is a Value pick.</p>
<div class="chips" id="sandbox-presets"></div>
<div id="sandbox-sheet"></div>
<div class="summary" id="sandbox-verdict"></div>
<div class="why"><span class="why-label">What the sandbox shows</span>
<ul>
<li><b>The crowd's lean is what creates variance.</b> In a one-game slot the underdog adds
variance only when more than half the pool is on the favorite. If the pool is split, picking
either team moves you with half of it.</li>
<li><b>The lean has to be big enough to pay for the points.</b> At 2 points, a 70% favorite with
80% of the pool on it makes the underdog a Value pick; with only 60% on it, the underdog costs
more than it buys.</li>
<li><b>Bigger rounds make variance cheaper.</b> Variance is in points², so doubling the points
doubles the cost but quadruples the variance. The same 60% lean that fails at 2 points passes
easily at 21. This is one reason Brown's &ldquo;1&rdquo; is, in his word, arbitrary.</li>
<li><b>Strong favorites are expensive to fade.</b> Against a 90% favorite, the underdog costs a
lot of points per game, so even a 95% crowd doesn't pay for it at 2 points.</li>
</ul></div>
</section>

<section class="card bugbox" id="bugs">
<h2>Two Excel mistakes in the original workbook</h2>
<p class="note">Both are fixed in <a href="March_Madness_20190318_fixed.xlsx">the fixed
workbook</a> and in every sheet on this page. Shown for the pick chosen above.</p>
<h3>1. A fill-down that drifted 38 rows</h3>
<div id="bug1"></div>
<h3>2. A comparison with the wrong sign</h3>
<div id="bug2"></div>
<h3>What it changes</h3>
<div style="overflow-x:auto"><table class="plain" id="bug-effect"></table></div>
<p id="bug-total" style="font-size:14px"></p>
</section>

<section class="card" id="files">
<h2>Downloads: open it in Excel</h2>
<ul>
<li><a href="value_walkthrough.xlsx"><b>value_walkthrough.xlsx</b></a>: this page's sheets as a
real workbook (Walkthrough, Every round and Sandbox for Texas Tech · Sweet 16), every formula
live, linked to copies of Brown's input tabs at the same addresses. Column G of the Walkthrough
explains each row.</li>
<li><a href="March_Madness_20190318_fixed.xlsx">March_Madness_20190318_fixed.xlsx</a>: Brown's
full workbook with both fixes. Texas Tech is row 29 of the Slot calculations tab.</li>
<li><a href="reference/March_Madness_20190318.xlsx">March_Madness_20190318.xlsx</a>: the
original, bugs included. <a href="reference/Quants_Mad_March.pdf">Brown's paper</a> (the Value
section is on pages 5 to 7).</li>
</ul>
</section>

<footer>
Built {today} &middot; <code>python3 build_value_tutorial.py</code> regenerates this page from
<code>data/model_2019.json</code> and the sheet layouts in <code>value_sheets.py</code>
&middot; <code>python3 build_value_workbook.py</code> writes the workbook &middot; the South 8
seed is listed as &ldquo;Mississippi State&rdquo; in Brown's workbook (it was Mississippi),
marked * and kept as in the source.
</footer>

</div>
<script>{js}</script>
</body>
</html>
"""


def main():
    data = json.loads(DATA.read_text())
    consts = {"ROUND_CODES": ROUND_CODES, "ROUND_LABELS": ROUND_LABELS, "MEANING": MEANING,
              "INPUT_COLS": INPUT_COLS, "POINT_COLS": POINT_COLS}
    js = (JS.replace("__DATA__", json.dumps(data, separators=(",", ":")))
            .replace("__TEMPLATES__", json.dumps(TEMPLATES, separators=(",", ":"),
                                                 ensure_ascii=False))
            .replace("__CONSTS__", json.dumps(consts, ensure_ascii=False)))
    OUT.write_text(HTML.format(css=CSS, js=js, today=date.today().isoformat()))
    print(f"Wrote {OUT} ({OUT.stat().st_size / 1024:.0f} kB)")


if __name__ == "__main__":
    main()
