"""Consolidate the three-company worked example and run its sixteen checks.

The rule: every intercompany account goes to zero on consolidation. Nobody
writes an elimination journal. The journals are generated from the company
trial balances, line by line and counterparty by counterparty, and whatever
won't cancel lands in that family's IC differences account.

Inputs, in data/:

    account_map.csv   every account: IC flag, mirror, family, layer and
                      differences account
    company_tbs.csv   the three trial balances (debits +, credits -); every
                      IC line carries a counterparty
    settings.csv      the Studio's markup on production recharges

Outputs, in output/:

    eliminations.csv   the generated journals, in three layers
    consolidation.csv  company TBs -> aggregate -> L1, L2, L3 -> consolidated
    ic_matrix.csv      what each company says it has with each other company
    ic_pairs.csv       each pair's two views added together (should be 0)
    checks.csv         the sixteen checks

Run:

    python3 consolidate.py
    python3 consolidate.py --data other_data --out other_output

Exit status 0 means every check passed. Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMPANIES = ("Parent", "Studio", "ProdCo")
PAIRS = (("Parent", "Studio"), ("Parent", "ProdCo"), ("Studio", "ProdCo"))
LAYERS = ("L1", "L2", "L3")
COLUMNS = COMPANIES + ("Aggregate",) + LAYERS + ("Consolidated",)
CAPITALISED_IC = 1520   # ProdCo's WIP sub-account for the Studio's charges
GROUP_COST = 1500       # where L2 puts the Studio's own cost back
OWN_WORK = 4800         # the P&L credit that goes with it
TOLERANCE = 0.005

WHAT_IT_CATCHES = {
    "tb": "A company TB that doesn't add up to zero",
    "pairs": "Which pair is out, and in which family: the monthly rec",
    "diff": "Mismatches, one family at a time, so opposite errors can't cancel each other out",
    "goodwill": "Investment cost not equal to the share capital acquired: goodwill, or an error",
    "ic_zero": "An IC line nobody eliminated",
    "l1_profit": "One company booked a different amount from the other, or coded its side elsewhere",
    "l1_assets": "The same, seen from the balance sheet",
    "l2": "Markup left in the asset, or taken out twice",
    "layers": "A one-legged elimination journal",
    "total": "Anything that fell through",
}


# ---------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------

def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load(data_dir):
    accounts = {int(row["code"]): row for row in read_csv(data_dir / "account_map.csv")}
    lines = []
    for number, row in enumerate(read_csv(data_dir / "company_tbs.csv"), start=2):
        where = f"company_tbs.csv line {number}"
        code = int(row["code"])
        company = row["company"].strip()
        counterparty = row["counterparty"].strip()
        if code not in accounts:
            sys.exit(f"{where}: account {code} is not in account_map.csv")
        if company not in COMPANIES:
            sys.exit(f"{where}: unknown company {company!r}")
        if counterparty and (counterparty not in COMPANIES or counterparty == company):
            sys.exit(f"{where}: counterparty {counterparty!r} must be another group company")
        lines.append({"company": company, "code": code, "counterparty": counterparty,
                      "amount": float(row["amount"])})
    settings = {row["setting"]: float(row["value"]) for row in read_csv(data_dir / "settings.csv")}
    return accounts, lines, settings["studio_markup"]


def is_ic_line(line, accounts):
    """On an IC account, or a group-held line (share capital owned by a group company)."""
    flag = accounts[line["code"]]["ic"]
    return flag == "Yes" or (flag == "Group-held lines" and line["counterparty"] != "")


def differences_accounts(accounts):
    """Family -> its differences account, in code order."""
    return {row["family"]: code for code, row in sorted(accounts.items())
            if row["ic"] == "Differences"}


# ---------------------------------------------------------------------------
# The eliminations: generated, never typed
# ---------------------------------------------------------------------------

def eliminations(accounts, lines, markup):
    diffs = differences_accounts(accounts)
    reversals = defaultdict(list)                  # (layer, family) -> entries
    for line in lines:
        if is_ic_line(line, accounts):
            account = accounts[line["code"]]
            reversals[(account["layer"], account["family"])].append({
                "layer": account["layer"], "company": line["company"], "code": line["code"],
                "counterparty": line["counterparty"], "amount": -line["amount"],
                "what": "Reverse"})

    capitalised = sum(l["amount"] for l in lines if l["code"] == CAPITALISED_IC)
    group_cost = round(capitalised / (1 + markup), 2)

    journal = []
    for layer in LAYERS:
        for family, diff_code in diffs.items():
            entries = reversals.get((layer, family))
            if not entries:
                continue
            journal += entries
            journal.append({"layer": layer, "company": "Group", "code": diff_code,
                            "counterparty": "", "amount": -sum(e["amount"] for e in entries),
                            "what": "Whatever didn't cancel: should be 0"})
        if layer == "L2":
            journal.append({"layer": "L2", "company": "Group", "code": GROUP_COST,
                            "counterparty": "", "amount": group_cost,
                            "what": "Put back the Studio's own cost: charge / (1 + markup)"})
            journal.append({"layer": "L2", "company": "Group", "code": OWN_WORK,
                            "counterparty": "", "amount": -group_cost,
                            "what": "...and credit the P&L as own work capitalised"})
    return journal, capitalised, group_cost


# ---------------------------------------------------------------------------
# The consolidation and the IC matrix
# ---------------------------------------------------------------------------

def consolidate(accounts, lines, journal):
    table = {code: dict.fromkeys(COLUMNS, 0.0) for code in sorted(accounts)}
    for line in lines:
        table[line["code"]][line["company"]] += line["amount"]
    for entry in journal:
        table[entry["code"]][entry["layer"]] += entry["amount"]
    for row in table.values():
        row["Aggregate"] = sum(row[c] for c in COMPANIES)
        row["Consolidated"] = row["Aggregate"] + sum(row[layer] for layer in LAYERS)
    return table


def summary(accounts, table):
    """Per column: the total (should be 0), profit, and net assets."""
    def total(column, types):
        return sum(row[column] for code, row in table.items() if accounts[code]["type"] in types)
    return {column: {"total": sum(row[column] for row in table.values()),
                     "profit": -total(column, ("P&L",)),
                     "net_assets": total(column, ("BS", "Diff"))}
            for column in COLUMNS}


def ic_matrix(accounts, lines):
    matrix = defaultdict(float)     # (family, company, counterparty) -> amount
    for line in lines:
        if is_ic_line(line, accounts) and line["counterparty"]:
            family = accounts[line["code"]]["family"]
            matrix[(family, line["company"], line["counterparty"])] += line["amount"]
    return matrix


def pair_differences(accounts, matrix):
    return {family: [matrix[(family, a, b)] + matrix[(family, b, a)] for a, b in PAIRS]
            for family in differences_accounts(accounts)}


# ---------------------------------------------------------------------------
# The sixteen checks
# ---------------------------------------------------------------------------

def run_checks(accounts, lines, table, totals, pairs, capitalised, group_cost):
    checks = []

    def add(name, kind, value, should_be=0.0):
        checks.append({"number": len(checks) + 1, "check": name, "value": value,
                       "should_be": should_be,
                       "result": "PASS" if abs(value - should_be) < TOLERANCE else "FAIL",
                       "what_it_catches": WHAT_IT_CATCHES[kind]})

    for company in COMPANIES:
        add(f"{company} TB balances", "tb",
            sum(l["amount"] for l in lines if l["company"] == company))
    add("IC pairs out of balance (IC matrix)", "pairs",
        float(sum(abs(d) > TOLERANCE for diffs in pairs.values() for d in diffs)))
    for family, code in differences_accounts(accounts).items():
        kind = "goodwill" if family == "Investments & equity" else "diff"
        add(f"{accounts[code]['account']} ({code})", kind, table[code]["Consolidated"])
    add("Every IC account is zero after eliminations", "ic_zero",
        sum(abs(row["Consolidated"]) for code, row in table.items() if accounts[code]["ic"] == "Yes"))
    add("Plain IC layer (L1) doesn't change group profit", "l1_profit", totals["L1"]["profit"])
    add("Plain IC layer (L1) doesn't change net assets", "l1_assets", totals["L1"]["net_assets"])
    add("Capitalised IC layer (L2) removes exactly the markup", "l2",
        totals["L2"]["profit"], -(capitalised - group_cost))
    add("Every elimination layer balances", "layers",
        max(abs(totals[layer]["total"]) for layer in LAYERS))
    add("Consolidated TB balances", "total", totals["Consolidated"]["total"])
    return checks


# ---------------------------------------------------------------------------
# Outputs
# ---------------------------------------------------------------------------

def money(value):
    return f"{round(value, 2) + 0.0:.2f}"


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def write_outputs(out_dir, accounts, journal, table, totals, matrix, pairs, checks):
    out_dir.mkdir(parents=True, exist_ok=True)
    name = lambda code: accounts[code]["account"]
    write_csv(out_dir / "eliminations.csv",
              ["layer", "company", "code", "account", "counterparty", "amount", "what"],
              [[e["layer"], e["company"], e["code"], name(e["code"]), e["counterparty"],
                money(e["amount"]), e["what"]] for e in journal])
    rows = [[code, name(code)] + [money(row[c]) for c in COLUMNS] for code, row in table.items()]
    for key, label in (("total", "Total (should be 0)"), ("profit", "Profit for the year"),
                       ("net_assets", "Net assets")):
        rows.append(["", label] + [money(totals[c][key]) for c in COLUMNS])
    write_csv(out_dir / "consolidation.csv", ["code", "account"] + list(COLUMNS), rows)
    write_csv(out_dir / "ic_matrix.csv", ["family", "company"] + list(COMPANIES),
              [[family, company] + [money(matrix[(family, company, other)]) for other in COMPANIES]
               for family in pairs for company in COMPANIES])
    write_csv(out_dir / "ic_pairs.csv", ["family"] + [f"{a}-{b}" for a, b in PAIRS] + ["result"],
              [[family] + [money(d) for d in diffs]
               + ["Agrees" if all(abs(d) < TOLERANCE for d in diffs) else "Out"]
               for family, diffs in pairs.items()])
    write_csv(out_dir / "checks.csv",
              ["number", "check", "result", "value", "should_be", "what_it_catches"],
              [[c["number"], c["check"], c["result"], money(c["value"]), money(c["should_be"]),
                c["what_it_catches"]] for c in checks])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--data", type=Path, default=HERE / "data", help="input folder")
    parser.add_argument("--out", type=Path, default=HERE / "output", help="output folder")
    args = parser.parse_args(argv)

    accounts, lines, markup = load(args.data)
    journal, capitalised, group_cost = eliminations(accounts, lines, markup)
    table = consolidate(accounts, lines, journal)
    totals = summary(accounts, table)
    matrix = ic_matrix(accounts, lines)
    pairs = pair_differences(accounts, matrix)
    checks = run_checks(accounts, lines, table, totals, pairs, capitalised, group_cost)
    write_outputs(args.out, accounts, journal, table, totals, matrix, pairs, checks)

    group = totals["Consolidated"]
    print(f"Group profit {group['profit']:,.2f}, net assets {group['net_assets']:,.2f} "
          f"(companies' own profits {totals['Aggregate']['profit']:,.2f}, "
          f"less markup in WIP {capitalised - group_cost:,.2f})")
    for c in checks:
        print(f"  {c['number']:>2}  {c['result']}  {c['check']:<56} {round(c['value'], 2) + 0.0:>10,.2f}")
    failed = [c for c in checks if c["result"] == "FAIL"]
    if failed:
        print(f"\n{len(failed)} of {len(checks)} checks failed")
        return 1
    print(f"\nAll {len(checks)} checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
