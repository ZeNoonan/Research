"""Independent check of TB/, recomputed from the raw CSVs.

consolidate.py publishes the consolidation as CSVs in output/, and
build_workbook.py publishes it again as ic_consolidation.xlsx, whose formulas
the spreadsheet works out. This file recomputes every figure in both from
data/ and reports any that disagree:

1. the inputs: three companies, every account mapped, every IC account with a
   family, a layer, a differences account and a mirror in the same family,
   P&L mirrors sharing their last three digits, and every IC line carrying a
   counterparty that is another group company;
2. the published CSVs: every cell of the consolidation, every elimination
   line and layer total, the IC matrix and pair check, and the thirteen checks;
3. the workbook: its inputs match data/, and every value the spreadsheet
   computed (the whole consolidation, the IC matrix, the pair check and the
   thirteen checks) matches;
4. the checks themselves, on the three problems in the README's "Try it":
   consolidate.py, run on each, must fail exactly the checks expected and
   report the group profit expected;
5. the web page (index.html): its inputs match data/, its three problems are
   the README's, it is template.html rebuilt, every link in it leads to a
   file in the repo, and its own arithmetic, the script in the page run under
   Node, gives every figure in sections 2 and 4 on the example and on each
   problem. So does its split of the consolidation by pair of companies, which
   the Consolidation tab colours: every row, worked out here line by line.

Independence is the point. This file never imports consolidate.py,
build_workbook.py or build_site.py and uses only the standard library, plus
Node to run the page's script. It works by account balance rather than
journal line: an IC account's consolidated balance is zero by rule, each
differences account holds the sum of its family's IC balances, and L2 puts
back the Studio's cost, the capitalised charge divided by (1 + markup).

Run after every change:

    python3 test_pipeline.py              # must end "All checks passed"
    python3 test_pipeline.py --self-test  # plant faults in a copy of the
                                          # outputs, workbook and page;
                                          # confirm each is caught

Exit status 0 means every check passed. With --self-test it means every
planted fault was caught.
"""

from __future__ import annotations

import argparse
import copy
import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
OUTPUT = HERE / "output"
WORKBOOK = HERE / "ic_consolidation.xlsx"
PIPELINE = HERE / "consolidate.py"
PAGE = HERE / "index.html"
TEMPLATE = HERE / "template.html"
OUTPUT_TABLES = ("consolidation", "eliminations", "ic_matrix", "ic_pairs", "checks")

# The worked example's facts, stated here and not read from the pipeline.
COMPANIES = ("Parent", "Studio", "ProdCo")
PAIRS = (("Parent", "Studio"), ("Parent", "ProdCo"), ("Studio", "ProdCo"))
LAYERS = ("L1", "L2")
COLUMNS = COMPANIES + ("Aggregate",) + LAYERS + ("Consolidated",)
CAPITALISED_IC, GROUP_COST, OWN_WORK = 1520, 1500, 4800
IC_FLAGS = ("Yes", "No", "Differences")
TYPES = ("BS", "Equity", "P&L", "Diff")
TOL = 0.005
FOOTERS = {"Total (should be 0)": "total", "Profit for the year": "profit", "Net assets": "net_assets"}

# The README's "Try it": each problem, the checks it must fail, the group profit it must give.
SCENARIOS = (
    ("both sides booked, but differently: ProdCo books its management fee at 54",
     [(("ProdCo", 7910, "Parent"), {"amount": 54}), (("ProdCo", 1900, "Parent"), {"amount": -54})],
     {4, 5, 6, 9, 10}, 1200.0),
    ("cash in transit: the Studio pays Parent 120, which Parent hasn't booked",
     [(("Studio", 1000, ""), {"amount": 80}), (("Studio", 1900, "Parent"), {"amount": 0})],
     {4, 5}, 1200.0),
    ("one side mis-coded: ProdCo's management fee in Staff costs",
     [(("ProdCo", 7910, "Parent"), {"code": 5000, "counterparty": ""})],
     {4, 6, 9, 10}, 1140.0),
)


# ---------------------------------------------------------------------------
# Collecting results
# ---------------------------------------------------------------------------

def short(value):
    text = repr(value)
    return text if len(text) <= 60 else text[:57] + "..."


class Checks:
    """Every check is counted; a failed one leaves a line saying what differs."""

    def __init__(self):
        self.failures = []
        self.sections = []

    def start(self, name):
        self.sections.append([name, 0])

    @property
    def count(self):
        return sum(n for _, n in self.sections)

    def ok(self, good, message):
        self.sections[-1][1] += 1
        if not good:
            self.failures.append(f"{self.sections[-1][0]}: {message}")
        return bool(good)

    def eq(self, what, published, mine):
        return self.ok(published == mine, f"{what}: published {short(published)}, recomputed {short(mine)}")

    def close(self, what, published, mine):
        good = isinstance(published, (int, float)) and abs(published - mine) < TOL
        return self.ok(good, f"{what}: published {short(published)}, recomputed {round(mine, 2) + 0.0:.2f}")


# ---------------------------------------------------------------------------
# The truth, recomputed from data/
# ---------------------------------------------------------------------------

def read_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read_data(data_dir):
    accounts = {int(r["code"]): r for r in read_rows(data_dir / "account_map.csv")}
    lines = [{"company": r["company"].strip(), "code": int(r["code"]),
              "counterparty": r["counterparty"].strip(), "amount": float(r["amount"])}
             for r in read_rows(data_dir / "company_tbs.csv")]
    markup = next(float(r["value"]) for r in read_rows(data_dir / "settings.csv")
                  if r["setting"] == "studio_markup")
    return accounts, lines, markup


def counts_as_ic(account):
    return account["ic"] == "Yes"


def recompute(accounts, lines, markup):
    by_company = defaultdict(float)     # (company, code)
    ic_balance = defaultdict(float)     # code -> its IC lines
    family_sum = defaultdict(float)     # family -> its IC lines
    matrix = defaultdict(float)         # (family, company, counterparty)
    ic_lines = []
    for line in lines:
        account = accounts[line["code"]]
        by_company[(line["company"], line["code"])] += line["amount"]
        if counts_as_ic(account):
            ic_lines.append(line)
            ic_balance[line["code"]] += line["amount"]
            family_sum[account["family"]] += line["amount"]
            if line["counterparty"]:
                matrix[(account["family"], line["company"], line["counterparty"])] += line["amount"]

    cost = round(ic_balance[CAPITALISED_IC] / (1 + markup), 2)
    table = {}
    for code, account in accounts.items():
        row = {company: by_company[(company, code)] for company in COMPANIES}
        row["Aggregate"] = sum(row[c] for c in COMPANIES)
        row.update(dict.fromkeys(LAYERS, 0.0))
        if code in ic_balance:
            row[account["layer"]] -= ic_balance[code]
        if account["ic"] == "Differences":
            row[account["layer"]] += family_sum[account["family"]]
        if code == GROUP_COST:
            row["L2"] += cost
        if code == OWN_WORK:
            row["L2"] -= cost
        row["Consolidated"] = row["Aggregate"] + sum(row[layer] for layer in LAYERS)
        table[code] = row

    def column_sum(column, types):
        return sum(r[column] for code, r in table.items() if accounts[code]["type"] in types)
    totals = {column: {"total": sum(r[column] for r in table.values()),
                       "profit": -column_sum(column, ("P&L",)),
                       "net_assets": column_sum(column, ("BS", "Diff"))} for column in COLUMNS}

    families = [a["family"] for code, a in sorted(accounts.items()) if a["ic"] == "Differences"]
    pairs = {f: [matrix[(f, a, b)] + matrix[(f, b, a)] for a, b in PAIRS] for f in families}

    values = [sum(l["amount"] for l in lines if l["company"] == company) for company in COMPANIES]
    values.append(float(sum(abs(d) > TOL for diffs in pairs.values() for d in diffs)))
    values += [family_sum[f] for f in families]
    values.append(sum(abs(table[code]["Consolidated"]) for code, a in accounts.items() if a["ic"] == "Yes"))
    values += [totals["L1"]["profit"], totals["L1"]["net_assets"]]
    l2_check = len(values)
    values.append(totals["L2"]["profit"])
    values.append(max(abs(totals[layer]["total"]) for layer in LAYERS))
    values.append(totals["Consolidated"]["total"])
    should_be = [0.0] * len(values)
    should_be[l2_check] = -(ic_balance[CAPITALISED_IC] - cost)
    results = ["PASS" if abs(v - s) < TOL else "FAIL" for v, s in zip(values, should_be)]

    return {"table": table, "totals": totals, "matrix": matrix, "pairs": pairs,
            "families": families, "ic_lines": ic_lines, "cost": cost,
            "checks": list(zip(values, should_be, results))}


def pair_of(company, counterparty):
    """The pair of companies a line is between, in company order: "Parent|Studio"; "" for none."""
    if not counterparty:
        return ""
    first, second = sorted((company, counterparty), key=COMPANIES.index)
    return f"{first}|{second}"


def recompute_by_pair(accounts, lines, markup):
    """Every consolidation figure split by the pair of companies it comes from, for the page's
    colours: {(code, pair): {column: amount}}, rows that are all zero left out.

    Worked line by line from the TBs. An IC line is the pair's in its company's column, reversed
    in its layer, and lands in its family's differences account (one pair's lines cancel there
    if both sides agree). L2's put-back is the pair's whose capitalised charge it is."""
    split = defaultdict(lambda: defaultdict(float))
    differences = {a["family"]: code for code, a in accounts.items() if a["ic"] == "Differences"}
    for line in lines:
        account = accounts[line["code"]]
        ic = counts_as_ic(account)
        pair = pair_of(line["company"], line["counterparty"]) if ic else ""
        split[(line["code"], pair)][line["company"]] += line["amount"]
        if ic:
            split[(line["code"], pair)][account["layer"]] -= line["amount"]
            split[(differences[account["family"]], pair)][account["layer"]] += line["amount"]
    charges = [l for l in lines if l["code"] == CAPITALISED_IC]
    sources = {pair_of(l["company"], l["counterparty"]) for l in charges if l["amount"]}
    source = sources.pop() if len(sources) == 1 else ""
    cost = round(sum(l["amount"] for l in charges) / (1 + markup), 2)
    split[(GROUP_COST, source)]["L2"] += cost
    split[(OWN_WORK, source)]["L2"] -= cost

    rows = {}
    for key, part in split.items():
        row = {column: part[column] for column in COMPANIES + LAYERS}
        row["Aggregate"] = sum(row[c] for c in COMPANIES)
        row["Consolidated"] = row["Aggregate"] + sum(row[layer] for layer in LAYERS)
        if any(abs(v) >= TOL for v in row.values()):
            rows[key] = row
    return rows


def check_by_pair(ck, published, accounts, mine, truth, where):
    """The page's split by pair: the same rows as mine, the same figures, adding up to the consolidation."""
    page = {}
    for row in published or []:
        page[(int(row.get("code")), row.get("pair"))] = row
    order = lambda key: (key[0], ([f"{a}|{b}" for a, b in PAIRS] + [""]).index(key[1]))
    ck.eq(f"{where}, by pair: the rows", sorted(page, key=order), sorted(mine, key=order))
    for key in sorted(set(page) & set(mine), key=order):
        for column in COLUMNS:
            ck.close(f"{where}, by pair {key[0]} {key[1] or 'no pair'} {column}", page[key].get(column), mine[key][column])
    for code in accounts:
        for column in COLUMNS:
            ck.close(f"{where}, by pair: {code} {column} adds up",
                     sum(row[column] for key, row in mine.items() if key[0] == code), truth["table"][code][column])


# ---------------------------------------------------------------------------
# What was published
# ---------------------------------------------------------------------------

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "p": "http://schemas.openxmlformats.org/package/2006/relationships"}


def number(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return text


def read_workbook(path):
    """Sheet name -> {cell: (has_formula, value)}, read from the file's XML."""
    def text_of(node):
        return "".join(t.text or "" for t in node.iter(f"{{{NS['m']}}}t"))

    with zipfile.ZipFile(path) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            shared = [text_of(si) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS)]
        targets = {r.get("Id"): r.get("Target")
                   for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels")).findall("p:Relationship", NS)}
        sheets = {}
        for sheet in ET.fromstring(z.read("xl/workbook.xml")).find("m:sheets", NS):
            target = targets[sheet.get(f"{{{NS['r']}}}id")].lstrip("/")
            target = target if target.startswith("xl/") else "xl/" + target
            cells = {}
            for c in ET.fromstring(z.read(target)).iter(f"{{{NS['m']}}}c"):
                kind, v = c.get("t"), c.find("m:v", NS)
                if kind == "s" and v is not None:
                    value = shared[int(v.text)]
                elif kind == "inlineStr":
                    value = text_of(c.find("m:is", NS))
                elif kind in ("str", "e"):
                    value = (v.text or "") if v is not None else None   # <v></v> is a blank result
                elif kind == "b":
                    value = v is not None and v.text == "1"
                else:
                    value = number(v.text) if v is not None else None
                cells[c.get("r")] = (c.find("m:f", NS) is not None, value)
            sheets[sheet.get("name")] = cells
    return sheets


def load_case():
    outputs = {name: read_rows(OUTPUT / f"{name}.csv") for name in OUTPUT_TABLES}
    workbook = read_workbook(WORKBOOK) if WORKBOOK.exists() else None
    site = None
    if PAGE.exists():
        site = {"html": PAGE.read_text(encoding="utf-8"),
                "template": TEMPLATE.read_text(encoding="utf-8") if TEMPLATE.exists() else ""}
    return {"outputs": outputs, "workbook": workbook, "site": site}


# ---------------------------------------------------------------------------
# The checks
# ---------------------------------------------------------------------------

def check_inputs(ck, accounts, lines):
    ck.start("inputs")
    families = {a["family"]: code for code, a in accounts.items() if a["ic"] == "Differences"}
    for code, a in sorted(accounts.items()):
        ck.ok(a["ic"] in IC_FLAGS, f"{code}: IC flag {a['ic']!r}")
        ck.ok(a["type"] in TYPES, f"{code}: type {a['type']!r}")
        if a["ic"] == "Yes":
            ck.ok(a["layer"] in LAYERS, f"{code}: layer {a['layer']!r}")
            ck.ok(families.get(a["family"]) == int(a["differences_account"] or 0),
                  f"{code}: differences account {a['differences_account']!r} is not its family's")
            mirrors = [int(m) for m in re.findall(r"\d{4}", a["mirror"])]
            ck.ok(mirrors and all(m in accounts and accounts[m]["family"] == a["family"] for m in mirrors),
                  f"{code}: mirror {a['mirror']!r} is not an account in the same family")
            for m in mirrors:
                if a["type"] == "P&L" and accounts.get(m, {}).get("type") == "P&L":
                    ck.ok(m % 1000 == code % 1000, f"{code}: P&L mirror {m} doesn't share its last three digits")
    for n, line in enumerate(lines, start=2):
        where = f"company_tbs.csv line {n}"
        ck.ok(line["company"] in COMPANIES, f"{where}: company {line['company']!r}")
        ck.ok(line["code"] in accounts, f"{where}: account {line['code']} is not mapped")
        if line["code"] in accounts and accounts[line["code"]]["ic"] == "Yes":
            ck.ok(line["counterparty"] in COMPANIES and line["counterparty"] != line["company"],
                  f"{where}: IC line without another group company as counterparty")


def check_outputs(ck, outputs, accounts, truth, section="published CSVs", names=None):
    """Every published figure against the recalculation. outputs holds the five tables as
    consolidate.py writes them; names says what to call each in a failure."""
    names = names or {name: f"{name}.csv" for name in OUTPUT_TABLES}
    ck.start(section)
    rows = {r["code"]: r for r in outputs["consolidation"]}
    for code, mine in truth["table"].items():
        row = rows.get(str(code))
        if not ck.ok(row is not None, f"{names['consolidation']} has no row for {code}"):
            continue
        ck.eq(f"{names['consolidation']} {code} name", row["account"], accounts[code]["account"])
        for column in COLUMNS:
            ck.close(f"{names['consolidation']} {code} {column}", number(row[column]), mine[column])
    ck.eq(names["consolidation"] + " account rows", sorted(k for k in rows if k), sorted(str(c) for c in accounts))
    footers = {r["account"]: r for r in outputs["consolidation"] if not r["code"]}
    for label, key in FOOTERS.items():
        row = footers.get(label)
        if ck.ok(row is not None, f"{names['consolidation']} has no {label!r} row"):
            for column in COLUMNS:
                ck.close(f"{names['consolidation']} {label} {column}", number(row[column]), truth["totals"][column][key])

    journal = outputs["eliminations"]
    reversals = sorted((r["layer"], r["company"], int(r["code"]), r["counterparty"], round(number(r["amount"]), 2))
                       for r in journal if r["company"] != "Group")
    expected = sorted((accounts[l["code"]]["layer"], l["company"], l["code"], l["counterparty"],
                       round(-l["amount"], 2) + 0.0) for l in truth["ic_lines"])
    ck.eq(names["eliminations"] + ": one reversal for every IC line", reversals, expected)
    posted = defaultdict(float)
    for r in journal:
        posted[(r["layer"], int(r["code"]))] += number(r["amount"])
    for code, mine in truth["table"].items():
        for layer in LAYERS:
            ck.close(f"{names['eliminations']} {layer} total on {code}", posted[(layer, code)], mine[layer])
    for layer in LAYERS:
        ck.close(f"{names['eliminations']} {layer} balances", sum(v for (l, _), v in posted.items() if l == layer), 0.0)

    matrix = {(r["family"], r["company"]): r for r in outputs["ic_matrix"]}
    for family in truth["families"]:
        for company in COMPANIES:
            row = matrix.get((family, company))
            if ck.ok(row is not None, f"{names['ic_matrix']} has no row for {family} / {company}"):
                for other in COMPANIES:
                    ck.close(f"{names['ic_matrix']} {family} {company} with {other}", number(row[other]),
                             truth["matrix"][(family, company, other)])
    pairs = {r["family"]: r for r in outputs["ic_pairs"]}
    for family, diffs in truth["pairs"].items():
        row = pairs.get(family)
        if ck.ok(row is not None, f"{names['ic_pairs']} has no row for {family}"):
            for (a, b), diff in zip(PAIRS, diffs):
                ck.close(f"{names['ic_pairs']} {family} {a}-{b}", number(row[f"{a}-{b}"]), diff)
            ck.eq(f"{names['ic_pairs']} {family} result", row["result"],
                  "Agrees" if all(abs(d) < TOL for d in diffs) else "Out")

    published = outputs["checks"]
    ck.eq(names["checks"] + ": number of checks", len(published), len(truth["checks"]))
    for n, (row, (value, should_be, result)) in enumerate(zip(published, truth["checks"]), start=1):
        ck.eq(f"{names['checks']} check {n} number", row["number"], str(n))
        ck.close(f"{names['checks']} check {n} value", number(row["value"]), value)
        ck.close(f"{names['checks']} check {n} should be", number(row["should_be"]), should_be)
        ck.eq(f"{names['checks']} check {n} result", row["result"], result)


def check_workbook(ck, workbook, accounts, lines, markup, truth):
    ck.start("workbook")
    if not ck.ok(workbook is not None, f"{WORKBOOK.name} is missing: run build_workbook.py"):
        return
    missing = [name for name in ("Account map", "Company TBs", "IC matrix", "Eliminations",
                                 "Consolidation", "Checks") if name not in workbook]
    if not ck.ok(not missing, f"tabs missing: {missing}"):
        return
    unworked = sum(1 for cells in workbook.values() for has_formula, value in cells.values()
                   if has_formula and value is None)
    ck.ok(unworked == 0, f"{unworked} formulas have no computed value: open {WORKBOOK.name} in "
                         "Excel and save it (or recalculate it with LibreOffice), then run this again")

    def at(tab, ref):
        return workbook[tab].get(ref, (False, None))[1]

    tbs = [(at("Company TBs", f"A{r}"), at("Company TBs", f"B{r}"), at("Company TBs", f"D{r}") or "",
            at("Company TBs", f"E{r}")) for r in range(3, 3 + len(lines))]
    mine = [(l["company"], float(l["code"]), l["counterparty"], l["amount"]) for l in lines]
    ck.eq("Company TBs inputs match data/company_tbs.csv", tbs, mine)
    ck.ok(at("Company TBs", f"A{3 + len(lines)}") is None, "Company TBs has more lines than data/")
    for r, (code, a) in enumerate(sorted(accounts.items()), start=3):
        published = tuple(at("Account map", f"{c}{r}") for c in "ABCEFG")
        expected = (float(code), a["account"], a["ic"], a["family"] or None, a["layer"] or None,
                    a["differences_account"] or None)
        ck.eq(f"Account map row {r}", published, expected)
    ck.close("Eliminations markup (F1)", at("Eliminations", "F1"), markup)

    consol = {}
    for ref, (_, value) in workbook["Consolidation"].items():
        column, row = re.match(r"([A-Z]+)(\d+)", ref).groups()
        if column == "A" and isinstance(value, float):
            consol[int(value)] = int(row)
        if column == "B" and value in FOOTERS:
            consol[FOOTERS[value]] = int(row)
    for code, expected in truth["table"].items():
        row = consol.get(code)
        if ck.ok(row is not None, f"Consolidation has no row for {code}"):
            for column, letter in zip(COLUMNS, "CDEFGHIJ"):
                ck.close(f"Consolidation {code} {column}", at("Consolidation", f"{letter}{row}"), expected[column])
    for key in FOOTERS.values():
        row = consol.get(key)
        if ck.ok(row is not None, f"Consolidation has no {key} row"):
            for column, letter in zip(COLUMNS, "CDEFGHIJ"):
                ck.close(f"Consolidation {key} {column}", at("Consolidation", f"{letter}{row}"),
                         truth["totals"][column][key])

    matrix_rows, pair_rows = {}, {}
    for ref, (_, value) in workbook["IC matrix"].items():
        column, row = re.match(r"([A-Z]+)(\d+)", ref).groups()
        if column == "A" and value in truth["families"]:
            company = at("IC matrix", f"B{row}")
            if company in COMPANIES:
                matrix_rows[(value, company)] = int(row)
            elif isinstance(company, float):
                pair_rows[value] = int(row)
    for family in truth["families"]:
        for company in COMPANIES:
            row = matrix_rows.get((family, company))
            if ck.ok(row is not None, f"IC matrix has no row for {family} / {company}"):
                for other, letter in zip(COMPANIES, "CDE"):
                    ck.close(f"IC matrix {family} {company} with {other}", at("IC matrix", f"{letter}{row}"),
                             truth["matrix"][(family, company, other)])
        row = pair_rows.get(family)
        if ck.ok(row is not None, f"IC matrix pair check has no row for {family}"):
            for (a, b), letter, diff in zip(PAIRS, "BCD", truth["pairs"][family]):
                ck.close(f"IC matrix pair {family} {a}-{b}", at("IC matrix", f"{letter}{row}"), diff)
            ck.eq(f"IC matrix pair {family} result", at("IC matrix", f"E{row}"),
                  "Agrees" if all(abs(d) < TOL for d in truth["pairs"][family]) else "Out")

    failing = sum(result == "FAIL" for _, _, result in truth["checks"])
    ck.eq("Checks B1", at("Checks", "B1"), "ALL PASS" if failing == 0 else f"{failing} FAILING")
    ck.close("Checks group profit (B2)", at("Checks", "B2"), truth["totals"]["Consolidated"]["profit"])
    ck.close("Checks net assets (B3)", at("Checks", "B3"), truth["totals"]["Consolidated"]["net_assets"])
    for n, (value, should_be, result) in enumerate(truth["checks"], start=1):
        row = 6 + n
        ck.ok(str(at("Checks", f"A{row}")).startswith(f"{n}. "), f"Checks row {row} is not check {n}")
        ck.eq(f"Checks {n} result", at("Checks", f"B{row}"), result)
        ck.close(f"Checks {n} value", at("Checks", f"C{row}"), value)
        ck.close(f"Checks {n} should be", at("Checks", f"D{row}"), should_be)

# ---------------------------------------------------------------------------
# The web page
# ---------------------------------------------------------------------------

DATA_BLOCK = re.compile(r"/\*__DATA__\*/(.*?)/\*__END_DATA__\*/", re.S)
EMPTY_BLOCK = "/*__DATA__*/null/*__END_DATA__*/"
ENGINE = re.compile(r'<script id="tb-engine">(.*?)</script>', re.S)
PROBLEMS = re.compile(r'<script type="application/json" id="tb-scenarios">(.*?)</script>', re.S)
REPO_LINK = re.compile(r"https://github\.com/ZeNoonan/Research/(?:blob|tree)/HEAD/(.+)")
PAGE_NAMES = {"consolidation": "page Consolidation", "eliminations": "page Eliminations",
              "ic_matrix": "page IC matrix", "ic_pairs": "page pair check", "checks": "page Checks"}

# Runs the page's consolidation script, and nothing else from the page, on each model.
NODE_HARNESS = r"""
const fs = require("fs"), vm = require("vm");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const sandbox = {};
vm.createContext(sandbox);
vm.runInContext(input.engine, sandbox, {filename: "tb-engine"});
process.stdout.write(JSON.stringify(input.models.map(m => sandbox.TB_ENGINE.run(m))));
"""


def run_page_engine(engine, models):
    """The page's engine on each model, under Node: (results, None), or (None, why not)."""
    try:
        run = subprocess.run(["node", "-e", NODE_HARNESS], capture_output=True, text=True, timeout=120,
                             input=json.dumps({"engine": engine, "models": models}))
    except FileNotFoundError:
        return None, "node is not installed, and it is what runs the page's arithmetic here"
    if run.returncode != 0:
        errors = [l.strip() for l in run.stderr.splitlines() if "Error" in l] or [run.stderr.strip()]
        return None, f"the page's script failed under node: {errors[0][:120]}"
    return json.loads(run.stdout), None


def as_published(result):
    """The engine's five tables, with codes and check numbers as text, as consolidate.py writes them."""
    def cell(key, value):
        if key in ("code", "number"):
            return "" if value in ("", None) else str(int(value))
        return value
    return {name: [{k: cell(k, v) for k, v in row.items()} for row in result.get(name, [])]
            for name in OUTPUT_TABLES}


def edited(lines, edits):
    """A copy of the TB lines with a problem's edits made, and any edit that found no single line."""
    lines = [dict(line) for line in lines]
    unmatched = []
    for (company, code, counterparty), change in edits:
        hits = [l for l in lines if (l.get("company"), l.get("code"), l.get("counterparty")) ==
                (company, code, counterparty)]
        if len(hits) == 1:
            hits[0].update(change)
        else:
            unmatched.append(f"{company} {code} {counterparty!r}")
    return lines, unmatched


def check_site(ck, site, accounts, lines, markup, truth):
    ck.start("web page")
    if not ck.ok(site is not None, f"{PAGE.name} is missing: run build_site.py"):
        return
    html = site["html"]
    block = DATA_BLOCK.search(html)
    if not ck.ok(block is not None, f"{PAGE.name} has no data block"):
        return
    ck.ok(DATA_BLOCK.sub(lambda _: EMPTY_BLOCK, html, count=1) == site["template"],
          f"{PAGE.name} is not {TEMPLATE.name} with the data dropped in: run build_site.py")
    try:
        data = json.loads(block.group(1))
    except ValueError as error:
        ck.ok(False, f"{PAGE.name}'s data block is not JSON: {error}")
        return

    # The inputs the page starts from, against data/.
    page_accounts, page_lines = data.get("accounts") or [], data.get("lines") or []
    mine = [{"code": code, **{k: v for k, v in a.items() if k != "code"}} for code, a in sorted(accounts.items())]
    ck.eq("page account map: the accounts", [a.get("code") for a in page_accounts], [a["code"] for a in mine])
    for page, expected in zip(page_accounts, mine):
        ck.eq(f"page account map {expected['code']}", page, expected)
    ck.eq("page TB: number of lines", len(page_lines), len(lines))
    for n, (page, line) in enumerate(zip(page_lines, lines), start=2):
        ck.eq(f"page TB, company_tbs.csv line {n}",
              (page.get("company"), page.get("code"), page.get("counterparty"), number(page.get("amount"))),
              (line["company"], line["code"], line["counterparty"], line["amount"]))
    ck.close("page markup", data.get("markup"), markup)

    # Every link leads somewhere.
    for href in sorted(set(re.findall(r'href="([^"#][^"]*)"', html))):
        repo = REPO_LINK.match(href)
        if repo:
            ck.ok((HERE.parent / repo.group(1)).exists(), f"page links to {href}, which isn't in the repo")
        elif not re.match(r"[a-z]+:", href):
            ck.ok((HERE / href).exists(), f"page links to {href}, which isn't in {HERE.name}/")

    # The three problems are the README's.
    found = PROBLEMS.search(html)
    try:
        problems = json.loads(found.group(1)) if found else None
    except ValueError:
        problems = None
    if not ck.ok(isinstance(problems, list), "page has no readable list of the README's problems"):
        return
    ck.eq("page problems: how many", len(problems), len(SCENARIOS))
    for n, (page, (_, edits, _, _)) in enumerate(zip(problems, SCENARIOS), start=1):
        ck.eq(f"page problem {n}: its edits", page.get("edits"), [[list(key), change] for key, change in edits])

    # The page's own arithmetic, on the example and on each problem as the page sets it.
    engine = ENGINE.search(html)
    if not ck.ok(engine is not None, "page has no tb-engine script"):
        return
    models = [{"accounts": page_accounts, "lines": page_lines, "markup": data.get("markup"),
               "catches": data.get("catches")}]
    for n, page in enumerate(problems, start=1):
        changed, unmatched = edited(page_lines, page.get("edits") or [])
        ck.ok(not unmatched, f"page problem {n}: no single TB line {', '.join(unmatched)}")
        models.append({**models[0], "lines": changed})
    results, why = run_page_engine(engine.group(1), models)
    if not ck.ok(results is not None, why or ""):
        return
    check_outputs(ck, as_published(results[0]), accounts, truth, "page, example", PAGE_NAMES)
    check_by_pair(ck, results[0].get("by_pair"), accounts, recompute_by_pair(accounts, lines, markup),
                  truth, "page, example")
    for n, ((_, edits, expect_fail, expect_profit), result) in enumerate(zip(SCENARIOS, results[1:]), start=1):
        changed_lines = edited(lines, edits)[0]
        mine = recompute(accounts, changed_lines, markup)
        check_outputs(ck, as_published(result), accounts, mine, f"page, problem {n}", PAGE_NAMES)
        check_by_pair(ck, result.get("by_pair"), accounts, recompute_by_pair(accounts, changed_lines, markup),
                      mine, f"page, problem {n}")
        failed = sorted(c["number"] for c in result["checks"] if c["result"] == "FAIL")
        ck.eq(f"page problem {n} failing checks", failed, sorted(expect_fail))
        ck.close(f"page problem {n} group profit", result["totals"]["Consolidated"]["profit"], expect_profit)


def check_case(case, data):
    accounts, lines, markup, truth = data
    ck = Checks()
    check_inputs(ck, accounts, lines)
    check_outputs(ck, case["outputs"], accounts, truth)
    check_workbook(ck, case["workbook"], accounts, lines, markup, truth)
    check_site(ck, case["site"], accounts, lines, markup, truth)
    return ck


def check_scenarios(ck):
    """Run consolidate.py on each planted problem; it must fail exactly the expected checks."""
    ck.start("scenarios")
    report = []
    with tempfile.TemporaryDirectory() as tmp:
        for n, (label, edits, expect_fail, expect_profit) in enumerate(SCENARIOS, start=1):
            folder = Path(tmp) / f"scenario_{n}"
            (folder / "data").mkdir(parents=True)
            for name in ("account_map.csv", "settings.csv"):
                shutil.copy(DATA / name, folder / "data" / name)
            rows = read_rows(DATA / "company_tbs.csv")
            for (company, code, counterparty), change in edits:
                hits = [r for r in rows if (r["company"], int(r["code"]), r["counterparty"]) ==
                        (company, code, counterparty)]
                if not ck.ok(len(hits) == 1, f"scenario {n}: no single TB line {company} {code} {counterparty!r}"):
                    continue
                for key, value in change.items():
                    hits[0][key] = str(value)
            with open(folder / "data" / "company_tbs.csv", "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)

            run = subprocess.run([sys.executable, str(PIPELINE), "--data", str(folder / "data"),
                                  "--out", str(folder / "out")], capture_output=True, text=True)
            ck.eq(f"scenario {n} exit status", run.returncode, 1)
            if not ck.ok((folder / "out" / "checks.csv").exists(), f"scenario {n}: no checks.csv ({run.stderr.strip()[:80]})"):
                continue
            failed = {int(r["number"]) for r in read_rows(folder / "out" / "checks.csv") if r["result"] == "FAIL"}
            profit = next(number(r["Consolidated"]) for r in read_rows(folder / "out" / "consolidation.csv")
                          if r["account"] == "Profit for the year")
            accounts, lines, markup = read_data(folder / "data")
            mine = recompute(accounts, lines, markup)
            my_failed = {i for i, (_, _, result) in enumerate(mine["checks"], start=1) if result == "FAIL"}
            ck.eq(f"scenario {n} failing checks", sorted(failed), sorted(expect_fail))
            ck.eq(f"scenario {n} failing checks, recomputed", sorted(my_failed), sorted(expect_fail))
            ck.close(f"scenario {n} group profit", profit, expect_profit)
            ck.close(f"scenario {n} group profit, recomputed", mine["totals"]["Consolidated"]["profit"], expect_profit)
            report.append(f"  {n}. {label}: fails {', '.join(map(str, sorted(failed)))}; group profit {profit:,.0f}")
    return report


# ---------------------------------------------------------------------------
# Running
# ---------------------------------------------------------------------------

def load_truth():
    accounts, lines, markup = read_data(DATA)
    return accounts, lines, markup, recompute(accounts, lines, markup)


def run():
    started = time.time()
    data = load_truth()
    truth = data[3]
    ck = check_case(load_case(), data)
    report = check_scenarios(ck)

    group = truth["totals"]["Consolidated"]
    own = truth["totals"]["Aggregate"]["profit"]
    print(f"TB: group profit {group['profit']:,.2f}, net assets {group['net_assets']:,.2f} "
          f"(companies' own profits {own:,.2f}, less {own - group['profit']:,.2f} markup in WIP)")
    print("The README's problems, run through consolidate.py:")
    print("\n".join(report))
    print()
    for name, count in ck.sections:
        print(f"  {name:<16} {count:>4} checks")
    print()
    if ck.failures:
        for failure in ck.failures:
            print("FAIL  " + failure)
        print(f"\n{len(ck.failures)} of {ck.count} checks failed ({time.time() - started:.1f}s)")
        return 1
    print(f"All checks passed ({ck.count} checks, {time.time() - started:.1f}s)")
    return 0


# ---------------------------------------------------------------------------
# --self-test: faults planted on purpose
# ---------------------------------------------------------------------------

def row_of(rows, **match):
    return next(r for r in rows if all(r[k] == v for k, v in match.items()))


def set_cell(case, tab, ref, value):
    case["workbook"][tab][ref] = (case["workbook"][tab].get(ref, (False, None))[0], value)


def fault_markup_left_in(case):
    """group WIP left at 1,100 in consolidation.csv: the markup never came out"""
    row_of(case["outputs"]["consolidation"], code="1500")["Consolidated"] = "1100.00"

def fault_profit_before_l2(case):
    """group profit published before the L2 layer (1,300, not 1,200)"""
    row_of(case["outputs"]["consolidation"], account="Profit for the year")["Consolidated"] = "1300.00"

def fault_opposite_errors(case):
    """+6 in 9901 and -6 in 9903: opposite errors that cancel in a grand total"""
    row_of(case["outputs"]["consolidation"], code="9901")["Consolidated"] = "6.00"
    row_of(case["outputs"]["consolidation"], code="9903")["Consolidated"] = "-6.00"

def fault_elimination_dropped(case):
    """ProdCo's management fee never eliminated: its line dropped from eliminations.csv"""
    case["outputs"]["eliminations"].remove(row_of(case["outputs"]["eliminations"], company="ProdCo", code="7910"))

def fault_elimination_one_sided(case):
    """an elimination posted to the wrong layer"""
    row_of(case["outputs"]["eliminations"], company="Parent", code="4910")["layer"] = "L2"

def fault_matrix_swapped(case):
    """Parent's current account with Studio and ProdCo swapped in ic_matrix.csv"""
    row = row_of(case["outputs"]["ic_matrix"], family="Current account", company="Parent")
    row["Studio"], row["ProdCo"] = row["ProdCo"], row["Studio"]

def fault_pair_result(case):
    """the management fees pair reported Out in ic_pairs.csv"""
    row_of(case["outputs"]["ic_pairs"], family="Management fees")["result"] = "Out"

def fault_check_flipped(case):
    """check 5 reported FAIL in checks.csv"""
    row_of(case["outputs"]["checks"], number="5")["result"] = "FAIL"

def fault_check_value(case):
    """check 9 (L1 and group profit) published as -6"""
    row_of(case["outputs"]["checks"], number="9")["value"] = "-6.00"

def workbook_row(case, tab, **columns):
    """The row of the first line on tab whose cells hold the values given, by column letter."""
    cells = case["workbook"][tab]
    rows = sorted({int(re.sub(r"\D", "", ref)) for ref in cells})
    return next(r for r in rows if all(cells.get(f"{c}{r}", (False, None))[1] == v for c, v in columns.items()))

def fault_workbook_input(case):
    """the workbook's ProdCo management fee typed over with 54 and never rebuilt"""
    set_cell(case, "Company TBs", f"E{workbook_row(case, 'Company TBs', A='ProdCo', B=7910.0)}", 54.0)

def fault_workbook_markup(case):
    """the workbook's markup set to 15%"""
    set_cell(case, "Eliminations", "F1", 0.15)

def fault_workbook_stale(case):
    """the workbook's consolidated WIP stale at 1,100"""
    consolidated = "CDEFGHIJ"[COLUMNS.index("Consolidated")]
    set_cell(case, "Consolidation", f"{consolidated}{workbook_row(case, 'Consolidation', A=1500.0)}", 1100.0)

def fault_workbook_status(case):
    """the workbook's checks reporting 1 FAILING"""
    set_cell(case, "Checks", "B1", "1 FAILING")

def fault_workbook_not_recalculated(case):
    """the workbook saved by openpyxl with no computed values"""
    for tab, cells in case["workbook"].items():
        for ref, (has_formula, value) in list(cells.items()):
            if has_formula:
                cells[ref] = (True, None)

def fault_workbook_missing(case):
    """the workbook missing altogether"""
    case["workbook"] = None

def plant_in_page(case, old, new, template_too=True):
    """Change the page; with template_too, the template as well, as if the page were rebuilt from it.
    If old isn't there nothing is planted, and the self-test reports the fault MISSED."""
    site = case["site"]
    if old in site["html"]:
        site["html"] = site["html"].replace(old, new)
        if template_too:
            site["template"] = site["template"].replace(old, new)

def fault_page_input_stale(case):
    """the page's data block with ProdCo's management fee at 54, never rebuilt from data/"""
    plant_in_page(case, '{"company": "ProdCo", "code": 7910, "counterparty": "Parent", "amount": 60}',
                  '{"company": "ProdCo", "code": 7910, "counterparty": "Parent", "amount": 54}', template_too=False)

def fault_page_markup_left_in(case):
    """the page's engine putting the whole charge back in WIP, markup and all"""
    plant_in_page(case, "round2(capitalised / (1 + markup))", "round2(capitalised)")

def fault_page_capitalised_kept(case):
    """the page's engine never eliminating ProdCo's capitalised charge"""
    plant_in_page(case, "if (!isIcLine(line)) return;",
                  "if (!isIcLine(line) || line.code === CAPITALISED_IC) return;")

def fault_page_pairs_one_sided(case):
    """the page's pair check reading only one side of each pair"""
    plant_in_page(case, "said(d[0], p[0], p[1]) + said(d[0], p[1], p[0])", "said(d[0], p[0], p[1])")

def fault_page_l2_check_sign(case):
    """the page's L2 check expecting the markup added, not taken out"""
    plant_in_page(case, "totals.L2.profit, -(capitalised - groupCost)", "totals.L2.profit, capitalised - groupCost")

def fault_page_put_back_unpaired(case):
    """the page's split by pair leaving L2's put-back out of the Studio and ProdCo's pair"""
    plant_in_page(case, "put(e.code, capPair, e.layer, e.amount);", 'put(e.code, "", e.layer, e.amount);')

def fault_page_difference_unpaired(case):
    """the page's split by pair never saying which pair a difference came from"""
    plant_in_page(case, "put(diffOf[byCode[e.code].family], pair, e.layer, -e.amount);",
                  'put(diffOf[byCode[e.code].family], "", e.layer, -e.amount);')

def fault_page_problem_changed(case):
    """the page's cash-in-transit problem taking the Studio's cash to 50, not 80"""
    plant_in_page(case, '[["Studio", 1000, ""], {"amount": 80}]', '[["Studio", 1000, ""], {"amount": 50}]')

def fault_page_dead_link(case):
    """the page linking to a workbook that isn't there"""
    plant_in_page(case, 'href="ic_consolidation.xlsx"', 'href="ic_consolidation_v2.xlsx"')

def fault_page_not_rebuilt(case):
    """template.html changed and index.html never rebuilt"""
    case["site"]["template"] += "\n<!-- edited after the build -->"

def fault_page_missing(case):
    """index.html missing altogether"""
    case["site"] = None


FAULTS = [
    fault_markup_left_in, fault_profit_before_l2, fault_opposite_errors, fault_elimination_dropped,
    fault_elimination_one_sided, fault_matrix_swapped, fault_pair_result, fault_check_flipped,
    fault_check_value, fault_workbook_input, fault_workbook_markup, fault_workbook_stale,
    fault_workbook_status, fault_workbook_not_recalculated, fault_workbook_missing,
    fault_page_input_stale, fault_page_markup_left_in, fault_page_capitalised_kept,
    fault_page_pairs_one_sided, fault_page_l2_check_sign, fault_page_put_back_unpaired,
    fault_page_difference_unpaired, fault_page_problem_changed,
    fault_page_dead_link, fault_page_not_rebuilt, fault_page_missing,
]


def self_test():
    started = time.time()
    data = load_truth()
    case = load_case()
    clean = check_case(case, data)
    if clean.failures:
        print("The outputs do not pass as they stand, so planted faults cannot be told apart from real ones:")
        for failure in clean.failures[:10]:
            print("FAIL  " + failure)
        return 1
    missed = 0
    for plant in FAULTS:
        trial = copy.deepcopy(case)
        plant(trial)
        found = check_case(trial, data).failures
        if found:
            print(f"caught  {plant.__doc__}\n          {found[0][:140]}"
                  + (f"  (+{len(found) - 1} more)" if len(found) > 1 else ""))
        else:
            missed += 1
            print(f"MISSED  {plant.__doc__}")
    print()
    if missed:
        print(f"{missed} of {len(FAULTS)} planted faults were not caught ({time.time() - started:.1f}s)")
        return 1
    print(f"Self-test passed: all {len(FAULTS)} planted faults caught ({time.time() - started:.1f}s)")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--self-test", action="store_true",
                        help="plant faults in a copy of the outputs, workbook and page; confirm each is caught")
    args = parser.parse_args(argv)
    return self_test() if args.self_test else run()


if __name__ == "__main__":
    sys.exit(main())
