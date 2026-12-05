"""Write value_walkthrough.xlsx: the Value-factor tutorial as a real workbook.

Sheets: Read me; Walkthrough (steps 1-9 for Texas Tech in the Sweet 16 column,
the tutorial's worked example); Every round (Texas Tech's whole path, rounds
across); Sandbox (one game, editable inputs); and Brown's input tabs at their
original addresses ('Brackets - prob', 'Brackets - freq', and the cells of
'Bracket' the formulas use). The layouts come from value_sheets.py, the same
templates the tutorial page uses, so the formulas match the page exactly.

openpyxl stores formulas without their computed values. Excel recalculates on
open; for viewers that only show stored values (phone previews), recalculate
the file once in LibreOffice after building it.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

from value_sheets import ROUND_CODES, POINT_COLS, build_sheets

HERE = Path(__file__).parent
DATA = HERE / "data" / "model_2019.json"
OUT = HERE / "value_walkthrough.xlsx"
TEAM, ROUND = 26, 2          # Texas Tech, Sweet 16: the tutorial's worked example
TUTORIAL_URL = "https://zenoonan.github.io/Research/march_madness/value_tutorial.html"

FONT = "Arial"
BLUE, GREEN, BLACK, GREY = "0000FF", "008000", "000000", "595959"
LINK = re.compile(r"^='?[^'!]+'?!\$?[A-Z]{1,3}\$?\d+$")
THIN = Side(style="thin", color="7F7F7F")
FILLS = {"heading": "E2EFDA", "head": "F2F2F2", "team": "FFF2CC", "fav": "DDEBF7",
         "input": "FFFF00"}
NOTE_COL = {"Walkthrough": "G", "Every round": "H", "Sandbox": "D"}
WIDTHS = {"Walkthrough": {"A": 60, "B": 7, "C": 14, "D": 14, "E": 14, "F": 26, "G": 100},
          "Every round": {"A": 46, "B": 13, "C": 13, "D": 13, "E": 13, "F": 13, "G": 13,
                          "H": 100},
          "Sandbox": {"A": 46, "B": 3, "C": 14, "D": 100}}


def font(color=BLACK, bold=False, italic=False, size=10):
    return Font(name=FONT, color=color, bold=bold, italic=italic, size=size)


def write_sheet(ws, sheet):
    """Write one instantiated template: values, formulas, formats and styles."""
    ncols = len(sheet["cols"])
    note_col = NOTE_COL[sheet["name"]]
    for col, width in WIDTHS[sheet["name"]].items():
        ws.column_dimensions[col].width = width
    for row in sheet["rows"]:
        r, kind, cls = row["r"], row["kind"], row["cls"].split()
        fill = FILLS.get(kind) or next((FILLS[c] for c in cls if c in FILLS), None)
        if fill:
            for c in sheet["cols"][:ncols]:
                ws[f"{c}{r}"].fill = PatternFill("solid", fgColor=fill)
        note = None
        for col, cell in row["cells"].items():
            xl = ws[f"{col}{r}"]
            if "f" in cell:
                xl.value = cell["f"]
                color = GREEN if LINK.match(cell["f"]) else BLACK
            elif "n" in cell:
                xl.value = cell["n"]
                color = BLUE
                if cell.get("in"):
                    xl.fill = PatternFill("solid", fgColor=FILLS["input"])
            else:
                if not cell["t"]:
                    continue
                xl.value = cell["t"]
                color = BLACK
            fmt = cell.get("fmt")
            if fmt and fmt != "@":
                xl.number_format = fmt
            bold = kind in ("title", "heading", "head", "total") or cell.get("id") in (
                "verdict", "plain", "star")
            size = 14 if kind == "title" else 11 if kind == "heading" else 10
            xl.font = font(GREY if kind == "sub" else color, bold=bold,
                           italic=kind == "sub", size=size)
            if kind == "head":
                xl.border = Border(bottom=THIN)
                xl.alignment = Alignment(horizontal="left" if col == "A" else "right")
            elif kind == "total":
                xl.border = Border(top=THIN)
            if note is None and cell.get("desc") and col != "A":
                note = cell["desc"]
        if note:
            ws[f"{note_col}{r}"] = note
            ws[f"{note_col}{r}"].font = font(GREY, italic=True, size=9)
    ws.sheet_view.showGridLines = True
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def write_inputs(wb, model):
    """Brown's input tabs, at the same addresses his formulas use."""
    teams = model["teams"]
    for title, key, source in (
            ("Brackets - prob", "prob", "win probabilities"),
            ("Brackets - freq", "freq", "pick shares (share of ESPN pool entries picking "
                                        "each team to win each round)")):
        ws = wb.create_sheet(title)
        ws["A1"] = "Team"
        ws["A1"].font = font(bold=True)
        for k, code in enumerate(ROUND_CODES):
            cell = ws.cell(row=1, column=2 + k, value=code)
            cell.font = font(bold=True)
        for i, t in enumerate(teams):
            ws.cell(row=i + 2, column=1, value=t["longName"]).font = font(BLUE)
            for k in range(6):
                cell = ws.cell(row=i + 2, column=2 + k, value=t[key][k])
                cell.font, cell.number_format = font(BLUE), "0.000"
        ws["I1"] = (f"Source: copied as values from Aaron Brown's March_Madness_20190318.xlsx, "
                    f"'{title}' tab, same cells: {source}.")
        ws["I1"].font = font(GREY, italic=True, size=9)
        ws.column_dimensions["A"].width = 28
    ws = wb.create_sheet("Bracket")
    ws["A1"], ws["A2"] = "Input parameters", "Points per round"
    ws["A1"].font = font(bold=True)
    for k, code in enumerate(ROUND_CODES):
        ws[f"{POINT_COLS[k]}1"] = code
        ws[f"{POINT_COLS[k]}1"].font = font(bold=True)
        ws[f"{POINT_COLS[k]}2"] = model["points"][k]
        ws[f"{POINT_COLS[k]}2"].font = font(BLUE)
    ws["A12"], ws["B12"] = "Seed", "Team"
    ws["A12"].font = ws["B12"].font = font(bold=True)
    for i, t in enumerate(teams):
        ws.cell(row=i + 14, column=1, value=t["seed"]).font = font(BLUE)
        ws.cell(row=i + 14, column=2, value=t["name"]).font = font(BLUE)
    ws["L1"] = ("Trimmed copy of Brown's 'Bracket' tab: only the cells these sheets use "
                "(points per round in E2:J2, seeds and names in A14:B77), at the same "
                "addresses. Source: March_Madness_20190318.xlsx.")
    ws["L1"].font = font(GREY, italic=True, size=9)
    ws.column_dimensions["B"].width = 20


def write_readme(ws, model):
    t = model["teams"][TEAM]["longName"]
    lines = [
        ("Value factor walkthrough: companion workbook", "title"),
        ("", None),
        (f"Aaron Brown's Value factor (from his 2019 'Quants go mad in March' bracket "
         f"model), worked step by step for one pick: {t} in the Sweet 16 column, i.e. "
         f"{t} to win its Sweet 16 game and reach the Elite 8.", None),
        ("The tutorial page explains every step and lets you follow any team and round:",
         None),
        (TUTORIAL_URL, "link"),
        ("", None),
        ("Sheets", "head"),
        ("Walkthrough: steps 1-9 for this pick. Start here; read the notes in column G.",
         None),
        ("Every round: the same calculation for every round on the team's path, rounds "
         "across. Brown's 'Slot calculations' tab is this sheet turned on its side "
         f"({t} is row {TEAM + 3} there).", None),
        ("Sandbox: one game and three yellow input cells. Change them and watch the "
         "Value verdict.", None),
        ("Brackets - prob, Brackets - freq, Bracket: copies of Brown's input tabs at the "
         "same cell addresses (Bracket trimmed to the cells used), so every link matches "
         "his workbook.", None),
        ("", None),
        ("Colour code", "head"),
        ("Blue text = typed-in number (an input). Green text = a link to another sheet. "
         "Black text = a formula. Yellow fill = a cell you are meant to change.", None),
        ("", None),
        ("Sources", "head"),
        ("Win probabilities, ESPN pick shares and round points: Aaron Brown, "
         "March_Madness_20190318.xlsx. The source lists the South 8 seed as "
         "'Mississippi State' (it was Mississippi); kept as in the source.", None),
        ("Check: Walkthrough C56 = -17.43 and C57 = '★ Value', matching Brown's fixed "
         "workbook, 'Slot calculations' cells AZ29 and BF29.", None),
    ]
    ws.column_dimensions["A"].width = 120
    for r, (text, kind) in enumerate(lines, start=1):
        cell = ws.cell(row=r, column=1, value=text)
        if kind == "title":
            cell.font = font(bold=True, size=14)
        elif kind == "head":
            cell.font = font(bold=True, size=11)
        elif kind == "link":
            cell.hyperlink, cell.font = text, Font(name=FONT, color="0563C1", underline="single")
        else:
            cell.font = font()
        cell.alignment = Alignment(wrap_text=True, vertical="top")


def main():
    model = json.loads(DATA.read_text())
    sheets = build_sheets(model, TEAM, ROUND)
    wb = Workbook()
    write_readme(wb.active, model)
    wb.active.title = "Read me"
    for key in ("walk", "every", "sandbox"):
        ws = wb.create_sheet(sheets[key]["name"])
        write_sheet(ws, sheets[key])
    sandbox = wb["Sandbox"]
    ids = sheets["sandbox"]["ids"]
    for cid, kind, lo, hi in (("pts", "whole", 1, 50), ("pA", "decimal", 0.51, 0.99),
                              ("fA", "decimal", 0.01, 0.99)):
        dv = DataValidation(type=kind, operator="between", formula1=str(lo),
                            formula2=str(hi), showErrorMessage=True,
                            error=f"Enter a value between {lo} and {hi}.")
        sandbox.add_data_validation(dv)
        dv.add(ids[cid])
    write_inputs(wb, model)
    wb.save(OUT)
    print(f"Wrote {OUT} ({OUT.stat().st_size / 1024:.0f} kB)")


if __name__ == "__main__":
    main()
