"""Build ic_consolidation.xlsx: the worked example as a live Excel workbook.

The workbook does the same consolidation as consolidate.py, with formulas,
so a change to a blue input cell flows through the IC matrix, the
eliminations, the consolidation and the thirteen checks. It is built from
data/, and its elimination lines are the ones consolidate.py generates.

Run:

    python3 build_workbook.py

openpyxl writes formulas without their values. Open the workbook in Excel and
save it (or recalculate it with LibreOffice) before running test_pipeline.py,
which checks the values the spreadsheet worked out.
"""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

import consolidate as pipe

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "ic_consolidation.xlsx"

FONT = "Arial"
BLUE, GREEN, BLACK = "0000FF", "008000", "000000"
HEADER_FILL = PatternFill("solid", fgColor="F3F3F3")
TOTAL_FILL = PatternFill("solid", fgColor="EAF1FB")
RED = {"fill": PatternFill("solid", fgColor="FDE2E1"), "font": Font(name=FONT, color="9C0006", bold=True)}
OK = {"fill": PatternFill("solid", fgColor="E3F4E6"), "font": Font(name=FONT, color="006100")}
MONEY = '#,##0;(#,##0);"-"'
PLAIN = '#,##0;(#,##0);0'
TBS, MAP, ELIMS, CONSOL, MATRIX = "'Company TBs'", "'Account map'", "Eliminations", "Consolidation", "'IC matrix'"
LINE = Side(style="medium")
COL = dict(zip(pipe.COLUMNS, "CDEFGHIJ"))     # Consolidation tab: Parent in C ... Consolidated last
LAYER_LABELS = {"L1": "L1 Plain IC", "L2": "L2 Capitalised"}


def put(ws, ref, value, *, bold=False, italic=False, size=10, color=BLACK, fmt=None,
        wrap=False, align=None, fill=None):
    cell = ws[ref]
    cell.value = value
    cell.font = Font(name=FONT, size=size, bold=bold, italic=italic, color=color)
    if fmt:
        cell.number_format = fmt
    if wrap or align:
        cell.alignment = Alignment(wrap_text=wrap, horizontal=align, vertical="top")
    if fill:
        cell.fill = fill
    return cell


def header(ws, row, labels):
    for column, label in enumerate(labels, start=1):
        put(ws, f"{get_column_letter(column)}{row}", label, bold=True, fill=HEADER_FILL)


def widths(ws, spec):
    for column, width in spec.items():
        ws.column_dimensions[column].width = width


def rule_above(ws, row, last_column):
    for column in range(1, last_column + 1):
        cell = ws.cell(row=row, column=column)
        cell.border = Border(top=LINE)


def sum_rows(column, rows):
    """SUM over the given rows, written as contiguous runs: SUM(C3:C10)+SUM(C22:C27)."""
    rows = sorted(rows)
    runs, start, previous = [], rows[0], rows[0]
    for row in rows[1:]:
        if row != previous + 1:
            runs.append((start, previous))
            start = row
        previous = row
    runs.append((start, previous))
    return "+".join(f"SUM({column}{a}:{column}{b})" for a, b in runs)


# ---------------------------------------------------------------------------
# The tabs
# ---------------------------------------------------------------------------

def account_map_tab(ws, accounts):
    put(ws, "A1", "Account map: every IC account has a mirror, a family, a layer and a "
                  "differences account", bold=True, size=12)
    header(ws, 2, ["Code", "Account", "IC?", "Mirror", "Family", "Layer", "Differences a/c",
                   "Type", "Note"])
    for row, (code, account) in enumerate(sorted(accounts.items()), start=3):
        put(ws, f"A{row}", code, align="left")
        for column, key in zip("BCDEFGHI", ("account", "ic", "mirror", "family", "layer",
                                            "differences_account", "type", "note")):
            put(ws, f"{column}{row}", account[key] or None, wrap=(key == "note"))
    widths(ws, {"A": 8, "B": 32, "C": 16, "D": 15, "E": 22, "F": 8, "G": 15, "H": 10, "I": 62})
    ws.freeze_panes = "A3"


def company_tbs_tab(ws, lines):
    put(ws, "A1", "Company trial balances (EUR 000; debits +, credits -). Blue cells are the "
                  "inputs.", bold=True, size=12)
    header(ws, 2, ["Company", "Code", "Account", "Counterparty", "Amount", "Family"])
    rows = {}
    previous = None
    for row, line in enumerate(lines, start=3):
        put(ws, f"A{row}", line["company"], color=BLUE)
        put(ws, f"B{row}", line["code"], color=BLUE, align="left")
        put(ws, f"C{row}", f"=VLOOKUP(B{row},{MAP}!$A:$B,2,FALSE)")
        put(ws, f"D{row}", line["counterparty"] or None, color=BLUE)
        put(ws, f"E{row}", line["amount"], color=BLUE, fmt=MONEY)
        put(ws, f"F{row}", f'=VLOOKUP(B{row},{MAP}!$A:$E,5,FALSE)&""')
        if previous and line["company"] != previous:
            rule_above(ws, row, 6)
        previous = line["company"]
        rows[(line["company"], line["code"], line["counterparty"])] = row
    widths(ws, {"A": 10, "B": 8, "C": 32, "D": 14, "E": 12, "F": 22})
    ws.freeze_panes = "A3"
    return rows


def ic_matrix_tab(ws, families):
    put(ws, "A1", "What each company says it has with each other company "
                  "(EUR 000; Dr + / Cr -)", bold=True, size=12)
    header(ws, 2, ["Family", "Company"] + list(pipe.COMPANIES))
    blocks = {}
    row = 3
    for family in families:
        blocks[family] = row
        if row > 3:
            rule_above(ws, row, 5)
        for company in pipe.COMPANIES:
            put(ws, f"A{row}", family)
            put(ws, f"B{row}", company)
            for column in "CDE":
                put(ws, f"{column}{row}",
                    f"=SUMIFS({TBS}!$E:$E,{TBS}!$A:$A,$B{row},{TBS}!$D:$D,{column}$2,"
                    f"{TBS}!$F:$F,$A{row})", fmt=MONEY)
            row += 1
    title = row + 1
    put(ws, f"A{title}", "Pair check: each cell plus its mirror. Every one should be zero.",
        bold=True, size=12)
    header(ws, title + 1, ["Family"] + [f"{a}-{b}" for a, b in pipe.PAIRS] + ["Result"])
    first = title + 2
    position = {company: index for index, company in enumerate(pipe.COMPANIES)}
    for offset, family in enumerate(families):
        row = first + offset
        put(ws, f"A{row}", family)
        start = blocks[family]
        for column, (a, b) in zip("BCD", pipe.PAIRS):
            a_says = f"{'CDE'[position[b]]}{start + position[a]}"
            b_says = f"{'CDE'[position[a]]}{start + position[b]}"
            put(ws, f"{column}{row}", f"={a_says}+{b_says}", fmt=PLAIN)
        put(ws, f"E{row}", f'=IF(AND(ABS(B{row})<0.005,ABS(C{row})<0.005,ABS(D{row})<0.005),'
                           f'"Agrees","Out")', align="center")
    last = first + len(families) - 1
    ws.conditional_formatting.add(
        f"B{first}:D{last}", CellIsRule(operator="notBetween", formula=["-0.005", "0.005"], **RED))
    ws.conditional_formatting.add(f"E{first}:E{last}", CellIsRule(operator="equal", formula=['"Out"'], **RED))
    ws.conditional_formatting.add(f"E{first}:E{last}", CellIsRule(operator="equal", formula=['"Agrees"'], **OK))
    widths(ws, {"A": 22, "B": 16, "C": 16, "D": 16, "E": 12})
    ws.freeze_panes = "A3"
    return first, last


def eliminations_tab(ws, accounts, journal, markup):
    put(ws, "A1", "Studio's markup on production recharges (cost plus)")
    put(ws, "F1", markup, color=BLUE, bold=True, fmt="0%")
    put(ws, "G1", "Input: the transfer-pricing policy (illustrative)", italic=True)
    put(ws, "A3", "Elimination journals: generated from the company TBs, never typed "
                  "(EUR 000; Dr + / Cr -)", bold=True, size=12)
    header(ws, 4, ["Layer", "Company", "Code", "Account", "Counterparty", "Amount", "What it does"])
    diffs = set(code for code, account in accounts.items() if account["ic"] == "Differences")
    block_start, capitalised_rows, recap_row = None, [], None
    previous_layer = None
    for row, entry in enumerate(journal, start=5):
        code = entry["code"]
        put(ws, f"A{row}", entry["layer"])
        put(ws, f"B{row}", entry["company"])
        put(ws, f"C{row}", code, align="left")
        put(ws, f"D{row}", f"=VLOOKUP($C{row},{MAP}!$A:$B,2,FALSE)")
        put(ws, f"E{row}", entry["counterparty"] or None)
        put(ws, f"G{row}", entry["what"], wrap=True)
        if entry["company"] != "Group":
            block_start = block_start or row
            formula = (f"=-SUMIFS({TBS}!$E:$E,{TBS}!$A:$A,$B{row},{TBS}!$B:$B,$C{row},"
                       f"{TBS}!$D:$D,$E{row})")
            if code == pipe.CAPITALISED_IC:
                capitalised_rows.append(row)
        elif code in diffs:
            formula = f"=-SUM(F{block_start}:F{row - 1})"
            block_start = None
            for column in "ABCDEFG":
                ws[f"{column}{row}"].font = Font(name=FONT, italic=True)
        elif code == pipe.GROUP_COST:
            charges = "+".join(f"F{r}" for r in capitalised_rows) or "0"
            formula = f"=-ROUND(({charges})/(1+$F$1),2)"
            recap_row = row
        else:                                     # pipe.OWN_WORK
            formula = f"=-F{recap_row}"
        put(ws, f"F{row}", formula, fmt=MONEY, italic=(code in diffs))
        if previous_layer and entry["layer"] != previous_layer:
            rule_above(ws, row, 7)
        previous_layer = entry["layer"]
    widths(ws, {"A": 7, "B": 10, "C": 8, "D": 32, "E": 14, "F": 12, "G": 50})
    ws.freeze_panes = "A5"
    return capitalised_rows, recap_row


def consolidation_tab(ws, accounts):
    put(ws, "A1", "Consolidation worksheet (EUR 000; debits +, credits -)", bold=True, size=12)
    labels = (["Code", "Account"] + list(pipe.COMPANIES) + ["Aggregate"]
              + [LAYER_LABELS[layer] for layer in pipe.LAYERS] + ["Consolidated"])
    header(ws, 2, labels)
    first_company, last_company = COL[pipe.COMPANIES[0]], COL[pipe.COMPANIES[-1]]
    aggregate, last_layer, consolidated = COL["Aggregate"], COL[pipe.LAYERS[-1]], COL["Consolidated"]
    rows = {}
    for row, code in enumerate(sorted(accounts), start=3):
        rows[code] = row
        put(ws, f"A{row}", code, align="left")
        put(ws, f"B{row}", f"=VLOOKUP($A{row},{MAP}!$A:$B,2,FALSE)")
        for company in pipe.COMPANIES:
            column = COL[company]
            put(ws, f"{column}{row}",
                f"=SUMIFS({TBS}!$E:$E,{TBS}!$A:$A,{column}$2,{TBS}!$B:$B,$A{row})", fmt=MONEY)
        put(ws, f"{aggregate}{row}", f"=SUM({first_company}{row}:{last_company}{row})", fmt=MONEY)
        for layer in pipe.LAYERS:
            put(ws, f"{COL[layer]}{row}",
                f'=SUMIFS({ELIMS}!$F:$F,{ELIMS}!$A:$A,"{layer}",{ELIMS}!$C:$C,$A{row})', fmt=MONEY)
        put(ws, f"{consolidated}{row}", f"=SUM({aggregate}{row}:{last_layer}{row})", fmt=MONEY,
            bold=True, fill=TOTAL_FILL)
    first, last = 3, 2 + len(accounts)
    total, profit, assets = last + 1, last + 2, last + 3
    pl_rows = [r for code, r in rows.items() if accounts[code]["type"] == "P&L"]
    asset_rows = [r for code, r in rows.items() if accounts[code]["type"] in ("BS", "Diff")]
    rule_above(ws, total, 2 + len(pipe.COLUMNS))
    for row, label in ((total, "Total (should be 0)"), (profit, "Profit for the year"),
                       (assets, "Net assets")):
        put(ws, f"B{row}", label, bold=True)
        for column in COL.values():
            if row == total:
                formula = f"=SUM({column}{first}:{column}{last})"
            elif row == profit:
                formula = f"=-({sum_rows(column, pl_rows)})"
            else:
                formula = f"={sum_rows(column, asset_rows)}"
            put(ws, f"{column}{row}", formula, fmt=MONEY, bold=True,
                fill=TOTAL_FILL if column == consolidated else None)
    watch = [f"{consolidated}{rows[code]}" for code, account in accounts.items()
             if account["ic"] in ("Yes", "Differences")]
    watch += [f"{first_company}{total}:{consolidated}{total}", f"{COL['L1']}{profit}:{COL['L1']}{assets}"]
    ws.conditional_formatting.add(
        " ".join(watch), CellIsRule(operator="notBetween", formula=["-0.005", "0.005"], **RED))
    widths(ws, {"A": 8, "B": 32, **dict.fromkeys(COL.values(), 13), consolidated: 14})
    ws.freeze_panes = "C3"
    return rows, total, profit, assets


def checks_tab(ws, accounts, checks, consol_rows, total, profit, assets, pairs, capitalised_rows,
               recap_row):
    first, last = 7, 6 + len(checks)
    put(ws, "A1", "All checks", bold=True, size=12)
    put(ws, "B1", f'=IF(COUNTIF(B{first}:B{last},"FAIL")=0,"ALL PASS",'
                  f'COUNTIF(B{first}:B{last},"FAIL")&" FAILING")', bold=True, size=12, align="center")
    put(ws, "A2", "Group profit for the year", bold=True, size=12)
    consolidated = COL["Consolidated"]
    put(ws, "B2", f"={CONSOL}!{consolidated}{profit}", bold=True, size=12, color=GREEN, fmt=PLAIN)
    put(ws, "A3", "Group net assets", bold=True, size=12)
    put(ws, "B3", f"={CONSOL}!{consolidated}{assets}", bold=True, size=12, color=GREEN, fmt=PLAIN)
    put(ws, "A5", "The checks", bold=True, size=12)
    header(ws, 6, ["Check", "Result", "Value", "Should be", "What it catches"])

    differences = [code for code, account in sorted(accounts.items()) if account["ic"] == "Differences"]
    ic_cells = "+".join(f"ABS({CONSOL}!{consolidated}{consol_rows[code]})"
                        for code, account in sorted(accounts.items()) if account["ic"] == "Yes")
    pair_first, pair_last = pairs
    values = (
        [(f"={CONSOL}!{COL[company]}{total}", "0") for company in pipe.COMPANIES]
        + [(f"=SUMPRODUCT(--(ABS({MATRIX}!B{pair_first}:D{pair_last})>0.005))", "0")]
        + [(f"={CONSOL}!{consolidated}{consol_rows[code]}", "0") for code in differences]
        + [(f"={ic_cells}", "0"),
           (f"={CONSOL}!{COL['L1']}{profit}", "0"),
           (f"={CONSOL}!{COL['L1']}{assets}", "0"),
           (f"={CONSOL}!{COL['L2']}{profit}",
            "=" + "+".join(f"{ELIMS}!F{r}" for r in capitalised_rows + [recap_row])),
           ("=MAX(" + ",".join(f"ABS({CONSOL}!{COL[layer]}{total})" for layer in pipe.LAYERS) + ")", "0"),
           (f"={CONSOL}!{consolidated}{total}", "0")]
    )
    assert len(values) == len(checks), "the workbook's checks must line up with consolidate.py's"
    for row, check, (value, should_be) in zip(range(first, last + 1), checks, values):
        put(ws, f"A{row}", f"{check['number']}. {check['check']}", wrap=True)
        put(ws, f"B{row}", f'=IF(ABS(C{row}-D{row})<0.005,"PASS","FAIL")', align="center")
        put(ws, f"C{row}", value, fmt=PLAIN, color=GREEN)
        put(ws, f"D{row}", int(should_be) if should_be == "0" else should_be, fmt=PLAIN)
        put(ws, f"E{row}", check["what_it_catches"], wrap=True)
    for target in ("B1", f"B{first}:B{last}"):
        anchor = target.split(":")[0]
        ws.conditional_formatting.add(target, FormulaRule(formula=[f'ISNUMBER(SEARCH("FAIL",{anchor}))'], **RED))
        ws.conditional_formatting.add(target, FormulaRule(formula=[f'ISNUMBER(SEARCH("PASS",{anchor}))'], **OK))
    widths(ws, {"A": 52, "B": 13, "C": 11, "D": 11, "E": 62})
    ws.freeze_panes = "A7"


def read_me_tab(ws, tb_rows, lines, n_checks):
    def amount(key):
        return next(f"{l['amount']:g}" for l in lines
                    if (l["company"], l["code"], l["counterparty"]) == key)

    keys = {"fee": ("ProdCo", 7910, "Parent"), "owes_parent": ("ProdCo", 1900, "Parent"),
            "cash": ("Studio", 1000, ""), "studio_owes": ("Studio", 1900, "Parent")}
    found = all(key in tb_rows for key in keys.values())
    cell = {name: tb_rows.get(key) for name, key in keys.items()}

    text = [
        ("Intercompany consolidation: worked example", "title"),
        ("Three companies, figures in EUR 000. Debits are positive and credits negative, so every "
         "trial balance adds up to zero. Blue cells are inputs. Everything else is a formula, so "
         "a change flows all the way through.", None),
        ("Built by build_workbook.py from the CSVs in data/. consolidate.py does the same "
         "consolidation in Python, and test_pipeline.py checks both against its own "
         "recalculation.", None),
        (None, None),
        ("The group", "head"),
        ("Parent is the parent company. It charges the other two management fees.", None),
        ("Studio is the animation studio. It has outside clients, and it recharges ProdCo for "
         "production work at cost plus 10%.", None),
        ("ProdCo is the production company. It capitalises everything the Studio charges into "
         "production WIP.", None),
        ("No intercompany charge has been settled yet, so each one also sits in the IC current "
         "account (1900). There is no share capital and no opening balance: every company starts "
         "the year with nothing, so its net assets equal its profit for the year.", None),
        (None, None),
        ("The rule", "head"),
        ("Every intercompany account goes to zero on consolidation. The eliminations are "
         "generated from the TBs, never typed in. Whatever won't cancel lands in an IC "
         "differences account. There is one per family, so opposite errors can't hide behind "
         "each other.", None),
        (None, None),
        ("The tabs, left to right", "head"),
        ("Account map: each account, whether it is IC, what it mirrors, its family, its layer and "
         "its differences account.", None),
        ("Company TBs: the only real inputs. Every IC line carries a counterparty.", None),
        ("IC matrix: what each company says it has with each of the others. Each pair must "
         "cancel. This is the monthly rec.", None),
        ("Eliminations: the journals, in two layers. L1 is plain IC. L2 is the capitalised "
         "recharge, where the Studio's markup comes out.", None),
        ("Consolidation: company TBs, then the aggregate, then the two layers, then the "
         "consolidated TB, with profit and net assets for every column.", None),
        (f"Checks: {n_checks} pass/fail tests. Group profit is 1,200: the companies' profits of "
         "1,300, less the Studio's 100 markup sitting in ProdCo's WIP.", None),
    ]
    if found:
        text += [
            (None, None),
            ("Try it", "head"),
            (f"1. Both sides booked, but differently. ProdCo books its management fee at 54, not "
             f"60. On Company TBs, set E{cell['fee']} to 54 and E{cell['owes_parent']} to -54. "
             "ProdCo still balances and group profit doesn't move, but five checks fail. Look at "
             "9901 and 9903: they're out by 6 in opposite directions. A single differences "
             "account would have shown zero.", None),
            (f"2. Cash in transit. The Studio pays Parent its 120 on 31 December, and Parent "
             f"hasn't booked it yet. Set E{cell['cash']} to 80 and E{cell['studio_owes']} to 0. "
             "Two checks fail, and 9901 holds 120. That 120 is real money in transit, so it needs "
             "a consolidation entry to cash, not a write-off.", None),
            (f"3. One side mis-coded. ProdCo puts the management fee in Staff costs. "
             f"Set B{cell['fee']} to 5000 and clear D{cell['fee']}. Group profit falls to 1,140, "
             "because a one-sided error reaches the group numbers. The checks still catch it, "
             "because Parent coded its side correctly. If both sides were mis-coded, nothing "
             "would catch it. That's why coding has to be controlled at source.", None),
            (f"Put the numbers back after each test. The originals are E{cell['cash']} "
             f"{amount(keys['cash'])}, E{cell['owes_parent']} {amount(keys['owes_parent'])}, "
             f"E{cell['studio_owes']} {amount(keys['studio_owes'])}, E{cell['fee']} "
             f"{amount(keys['fee'])}, B{cell['fee']} 7910 and D{cell['fee']} Parent.", None),
        ]
    text += [
        (None, None),
        ("What this leaves out", "head"),
        ("Share capital and the investments it eliminates against, IC loans and interest, FX, IC "
         "leases under IFRS 16, dividends, and the markup running through amortisation once the "
         "production is finished. Each adds a line or a layer, but the pattern is the same: flag "
         "it, give it a mirror, give it a differences account.", None),
    ]
    for row, (line, kind) in enumerate(text, start=1):
        if line is None:
            continue
        put(ws, f"A{row}", line, bold=kind is not None, size={"title": 14, "head": 12}.get(kind, 10),
            wrap=True)
    widths(ws, {"A": 110})


# ---------------------------------------------------------------------------

def main():
    accounts, lines, markup = pipe.load(HERE / "data")
    journal, capitalised, group_cost = pipe.eliminations(accounts, lines, markup)
    table = pipe.consolidate(accounts, lines, journal)
    totals = pipe.summary(accounts, table)
    matrix = pipe.ic_matrix(accounts, lines)
    pairs = pipe.pair_differences(accounts, matrix)
    checks = pipe.run_checks(accounts, lines, table, totals, pairs, capitalised, group_cost)
    families = list(pipe.differences_accounts(accounts))

    wb = Workbook()
    wb._named_styles["Normal"].font = Font(name=FONT, size=10)
    read_me = wb.active
    read_me.title = "Read me"
    tabs = {name: wb.create_sheet(name) for name in
            ("Account map", "Company TBs", "IC matrix", "Eliminations", "Consolidation", "Checks")}

    account_map_tab(tabs["Account map"], accounts)
    tb_rows = company_tbs_tab(tabs["Company TBs"], lines)
    pair_rows = ic_matrix_tab(tabs["IC matrix"], families)
    capitalised_rows, recap_row = eliminations_tab(tabs["Eliminations"], accounts, journal, markup)
    consol_rows, total, profit, assets = consolidation_tab(tabs["Consolidation"], accounts)
    checks_tab(tabs["Checks"], accounts, checks, consol_rows, total, profit, assets, pair_rows,
               capitalised_rows, recap_row)
    read_me_tab(read_me, tb_rows, lines, len(checks))

    wb.calculation.fullCalcOnLoad = True
    wb.save(OUTPUT)
    print(f"Wrote {OUTPUT.name}: {len(lines)} TB lines, {len(journal)} elimination lines, "
          f"{len(checks)} checks. Open it in Excel and save it before running test_pipeline.py.")


if __name__ == "__main__":
    main()
