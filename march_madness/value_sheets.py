"""Sheet layouts shared by the Value-factor tutorial page and its workbook.

The tutorial teaches Aaron Brown's Value factor as a spreadsheet: one team,
one bracket slot, every cell and formula. The layouts live here as data so the
page (build_value_tutorial.py, which instantiates them in JavaScript for any
team and round) and the companion workbook (build_value_workbook.py, which
writes the worked example with openpyxl) always show the same formulas.

Formulas reference Brown's own input tabs at their real addresses
('Brackets - prob', 'Brackets - freq' and the points row of 'Bracket'), so a
reader can find every input in his workbook.

Template format
---------------
A template is {"name", "cols", "rows"}. A row may have:
  key      name for its row number, usable in formulas as {@key}
  step     walkthrough step the row belongs to (1-9)
  kind     title | sub | heading | head | total | blank   (styling only)
  cls      extra style class (may use {m.*} member variables)
  repeat   "group": one row per team in the slot's group;
           "path":  one row per round on the team's path, the last row
                    taking the cells in "current"
  cells    {column: cell}
  each     a cell repeated across the round columns listed in ctx["cols"]
A cell is {"t": text}, {"f": "=formula"} or {"n": number}, plus optional
fmt (Excel number format), desc (what the cell means), id, span, and for
editable inputs "in": True with min / max / int.

Placeholders: {@key} row of a keyed row, {@r} this row, {@g0} / {@g1} first
and last group row, {@team} the picked team's row, {@path0} / {@path1} first
and last path row, {@ER:key} a row on the 'Every round' sheet, {name} and
{m.name} context and member variables.
"""

from __future__ import annotations

import re

ROUND_CODES = ["R64", "R32", "S16", "E8", "F4", "C6"]
ROUND_LABELS = ["Round of 64", "Round of 32", "Sweet 16", "Elite 8",
                "Final Four", "Championship"]
MEANING = [
    "win its first-round game (and reach the Round of 32)",
    "win its second-round game (and reach the Sweet 16)",
    "win its Sweet 16 game (and reach the Elite 8)",
    "win its Elite 8 game (and reach the Final Four)",
    "win its Final Four game (and reach the championship game)",
    "win the championship",
]
INPUT_COLS = "BCDEFG"   # round columns on 'Brackets - prob' / 'Brackets - freq'
POINT_COLS = "EFGHIJ"   # round columns of the points row (row 2) on 'Bracket'

PCT1, PCT2, DEC2, DEC3 = "0.0%", "0.00%", "0.00", "0.000"


def T(text, **kw):
    return {"t": text, **kw}


def F(formula, fmt=None, **kw):
    cell = {"f": formula, **kw}
    if fmt:
        cell["fmt"] = fmt
    return cell


def N(value, fmt=None, **kw):
    cell = {"n": value, **kw}
    if fmt:
        cell["fmt"] = fmt
    return cell


BLANK = {"kind": "blank", "cells": {}}


def heading(step, text, span=6):
    return {"kind": "heading", "step": step, "cells": {"A": T(text, span=span)}}


SWING_HEAD = {"A": T("Outcome on this slot (you vs. one random rival)"),
              "C": T("Probability"), "D": T("Your swing (pts)"),
              "E": T("Prob × swing"), "F": T("Prob × (swing − avg)²")}


def swing_table(step, who, p, f, pre):
    """Head, three outcome rows and a totals row for picking `who`.

    p and f are the cells holding that pick's win probability and pick share.
    """
    g, l, n, t = pre + "g", pre + "l", pre + "n", pre + "t"
    Who = who[:1].upper() + who[1:]
    e_cell = F("=C{@r}*D{@r}", DEC3,
               desc="Probability × swing. The column adds up to the average swing.")
    f_cell = F("=C{@r}*(D{@r}-E{@" + t + "})^2", DEC3,
               desc="Probability × (swing − average swing)². The column adds up "
                    "to the variance.")
    return [
        {"kind": "head", "step": step, "cells": SWING_HEAD},
        {"key": g, "step": step, "cells": {
            "A": T(Who + " wins, rival picked someone else"),
            "C": F("=" + p + "*(1-" + f + ")", PCT1, id=g,
                   desc=Who + " wins the slot AND the rival didn't pick it: "
                        "win prob × (1 − pick share)."),
            "D": F("=C{@pts}", "0", desc="You score the points and the rival doesn't."),
            "E": e_cell, "F": f_cell}},
        {"key": l, "step": step, "cells": {
            "A": T("Rival's team wins, and it isn't " + who),
            "C": F("=C{@S}-" + p + "*" + f, PCT1, id=l,
                   desc="The field's hit rate minus the cases where the rival's "
                        "winning pick was " + who + " (then you both score)."),
            "D": F("=-C{@pts}", "0", desc="The rival scores the points and you don't."),
            "E": e_cell, "F": f_cell}},
        {"key": n, "step": step, "cells": {
            "A": T("No change (same pick, or neither team won)"),
            "C": F("=1-C{@" + g + "}-C{@" + l + "}", PCT1, id=n,
                   desc="Everything else: 100% minus the two rows above."),
            "D": N(0, "0", desc="Same result for both of you."),
            "E": e_cell, "F": f_cell}},
        {"kind": "total", "key": t, "step": step, "cells": {
            "A": T("Totals, picking " + who + ": probability · average swing · variance"),
            "C": F("=SUM(C{@" + g + "}:C{@" + n + "})", PCT1,
                   desc="Check: the three outcomes cover everything, so 100%."),
            "E": F("=SUM(E{@" + g + "}:E{@" + n + "})", DEC3, id=pre + "avg",
                   desc="Average swing against one random rival on this slot."),
            "F": F("=SUM(F{@" + g + "}:F{@" + n + "})", DEC3, id=pre + "var",
                   desc="Variance of the swing if you pick " + who + ": how widely "
                        "your score moves against the field.")}},
    ]


WALK = {"name": "Walkthrough", "cols": "ABCDEF", "rows": [
    {"kind": "title", "cells": {"A": T("Value walkthrough: {team} in the {round} column", span=6)}},
    {"kind": "sub", "cells": {"A": T("Picking {team} here = betting it will {meaning}. "
                                     "Blue = typed-in number · green = linked from another "
                                     "sheet · black = formula.", span=6)}},
    {"key": "pts", "cells": {
        "A": T("Points for a correct pick in the {round}"),
        "C": F("=Bracket!{pcol}2", "0", id="pts",
               desc="Linked from Brown's 'Bracket' tab, row 2, which sets the points "
                    "per round: 2, 3, 5, 8, 13, 21.")}},
    BLANK,
    heading(1, "STEP 1 · Which teams are competing for this slot?"),
    {"kind": "head", "step": 1, "key": "ghead", "cells": {
        "A": T("Team"), "B": T("Seed"), "C": T("Win prob"), "D": T("Pick share"),
        "E": T("Win prob × pick share")}},
    {"repeat": "group", "step": 1, "cls": "{m.cls}", "cells": {
        "A": F("='Brackets - prob'!A{m.prow}", "@",
               desc="Team name, linked from Brown's 'Brackets - prob' tab, row {m.prow}."),
        "B": F("=Bracket!A{m.brow}", "0", desc="Seed, linked from Brown's 'Bracket' tab."),
        "C": F("='Brackets - prob'!{X}{m.prow}", PCT1,
               desc="Chance this team wins the {round} slot. Linked from "
                    "'Brackets - prob', column {X} ({rcode})."),
        "D": F("='Brackets - freq'!{X}{m.prow}", PCT1,
               desc="Share of pool entries that picked this team for the slot "
                    "(ESPN 'Who Picked Whom'). Linked from 'Brackets - freq'."),
        "E": F("=C{@r}*D{@r}", PCT2,
               desc="Chance that a random rival picked this team AND it wins."),
        "F": T("{m.mark}")}},
    {"kind": "total", "step": 1, "key": "gtot", "cells": {
        "A": T("Totals (C and D should each be 100%)"),
        "C": F("=SUM(C{@g0}:C{@g1})", PCT1, id="sumP",
               desc="Exactly one team wins the slot, so the win probabilities add up to 100%."),
        "D": F("=SUM(D{@g0}:D{@g1})", PCT1, id="sumF",
               desc="Every entry picks exactly one team, so the pick shares add up to "
                    "100% (give or take rounding in ESPN's data)."),
        "E": F("=SUM(E{@g0}:E{@g1})", PCT2,
               desc="The total of column E is the field's hit rate (step 2).")}},
    BLANK,
    heading(2, "STEP 2 · How often does a typical rival get this slot right?"),
    {"key": "S", "step": 2, "cells": {
        "A": T("Field's hit rate: chance a random rival picked the winner"),
        "C": F("=SUMPRODUCT(C{@g0}:C{@g1},D{@g0}:D{@g1})", PCT2, id="S",
               desc="Multiply each team's win prob by its pick share, then add up. "
                    "Brown calls this S.")}},
    BLANK,
    heading(3, "STEP 3 · Who is the favorite?"),
    {"key": "p0", "step": 3, "cells": {
        "A": T("Favorite's win prob (the highest in column C)"),
        "C": F("=MAX(C{@g0}:C{@g1})", PCT1, id="p0",
               desc="The highest win probability in the group.")}},
    {"key": "fav", "step": 3, "cells": {
        "A": T("Favorite"),
        "C": F("=INDEX(A{@g0}:A{@g1},MATCH(C{@p0},C{@g0}:C{@g1},0))", "@", id="fav",
               desc="Whose probability that is: MATCH finds its position in column C, "
                    "INDEX reads the team name at that position.")}},
    {"key": "f0", "step": 3, "cells": {
        "A": T("Favorite's pick share"),
        "C": F("=AVERAGEIF(C{@g0}:C{@g1},C{@p0},D{@g0}:D{@g1})", PCT1, id="f0",
               desc="The favorite's pick share. AVERAGEIF averages the shares of every "
                    "team whose win prob equals the maximum, which is how Brown's "
                    "workbook handles a tie.")}},
    BLANK,
    heading(4, "STEP 4 · What does picking {team} cost in expected points?"),
    {"key": "evt", "step": 4, "cells": {
        "A": T("Expected points if you pick {team}"),
        "C": F("=C{@pts}*C{@team}", DEC3, id="evt",
               desc="Points on offer × the chance {team} wins the slot.")}},
    {"key": "evf", "step": 4, "cells": {
        "A": T("Expected points if you pick the favorite"),
        "C": F("=C{@pts}*C{@p0}", DEC3, id="evf",
               desc="Points on offer × the favorite's chance.")}},
    {"key": "cost", "step": 4, "cells": {
        "A": T("Points given up by picking {team} (negative = a cost)"),
        "C": F("=C{@evt}-C{@evf}", DEC3, id="cost",
               desc="Expected points lost by picking {team} instead of the favorite. "
                    "Zero if {team} is the favorite.")}},
    BLANK,
    heading(5, "STEP 5 · Pick {team}: how far does your score swing against a rival?"),
    *swing_table(5, "{team}", "C{@team}", "D{@team}", "t"),
    BLANK,
    heading(6, "STEP 6 · The same table if you pick the favorite instead"),
    *swing_table(6, "the favorite", "C{@p0}", "C{@f0}", "f"),
    BLANK,
    heading(7, "STEP 7 · How much extra variance does {team} buy?"),
    {"key": "xvar", "step": 7, "cells": {
        "A": T("Extra variance: {team}'s variance minus the favorite's"),
        "C": F("=F{@tt}-F{@ft}", DEC3, id="xvar",
               desc="The extra spread against the field you buy by picking {team} "
                    "instead of the favorite. Brown's 'Variance difference'.")}},
    BLANK,
    heading(8, "STEP 8 · Add up {team}'s whole path to this slot"),
    {"kind": "head", "step": 8, "cells": {
        "A": T("Round on {team}'s path"), "C": T("Points given up"),
        "D": T("Extra variance")}},
    {"repeat": "path", "step": 8, "cells": {
        "A": T("{m.label} (linked from the 'Every round' sheet)"),
        "C": F("='Every round'!{m.col}{@ER:cost}", DEC3,
               desc="Points given up in the {m.label}, worked out on that round's own "
                    "group. Linked from the 'Every round' sheet."),
        "D": F("='Every round'!{m.col}{@ER:xvar}", DEC3,
               desc="Extra variance from the {m.label}. Linked from the 'Every round' "
                    "sheet.")},
     "current": {
        "A": T("{m.label} (this sheet: steps 4 and 7)"),
        "C": F("=C{@cost}", DEC3, desc="This sheet's step 4."),
        "D": F("=C{@xvar}", DEC3, desc="This sheet's step 7.")}},
    {"kind": "total", "step": 8, "key": "pt", "cells": {
        "A": T("Total along the path"),
        "C": F("=SUM(C{@path0}:C{@path1})", DEC3, id="totcost",
               desc="Total expected points given up along the path (Brown's running "
                    "total in columns Z:AE)."),
        "D": F("=SUM(D{@path0}:D{@path1})", DEC3, id="totvar",
               desc="Total extra variance along the path (Brown's columns AR:AW).")}},
    BLANK,
    heading(9, "STEP 9 · Is the price right?"),
    {"key": "plain", "step": 9, "cells": {
        "A": T("Does the extra variance pay for the points given up?"),
        "C": F('=IF(OR(C{@pt}=0,D{@pt}>=-C{@pt}),"Yes","No")', "@", id="plain",
               desc="Brown's rule in plain English: Yes if the pick costs nothing, or if "
                    "the extra variance is at least as big as the points given up.")}},
    {"key": "ratio", "step": 9, "cells": {
        "A": T("Brown's ratio: extra variance ÷ points given up"),
        "C": F("=IF(C{@pt}=0,0,D{@pt}/C{@pt})", DEC2, id="ratio",
               desc="Extra variance per point given up. Negative because the cost is a "
                    "negative number. Brown's 'Value ratio' (columns AX:BC).")}},
    {"key": "verdict", "step": 9, "cells": {
        "A": T("Brown's Value test: ratio = 0 or ratio ≤ −1"),
        "C": F('=IF(OR(C{@ratio}=0,C{@ratio}<=-1),"★ Value","No star")', "@", id="verdict",
               desc="Brown's test (columns BD:BI): a star if the ratio is 0 (the favorite) "
                    "or −1 or lower (at least 1 unit of variance per point given up).")}},
]}


def every_row(key, label, formula, fmt, desc):
    return {"key": key, "cells": {"A": T(label)}, "each": F(formula, fmt, desc=desc)}


VARIANCE_ONE_CELL = ("={c}{@G}*({c}{@pts}-{c}{@A})^2+{c}{@L}*(-{c}{@pts}-{c}{@A})^2"
                     "+(1-{c}{@G}-{c}{@L})*(0-{c}{@A})^2")


def variance_formula(g, l, a):
    return (VARIANCE_ONE_CELL.replace("{@G}", "{@" + g + "}")
            .replace("{@L}", "{@" + l + "}").replace("{@A}", "{@" + a + "}"))


EVERY = {"name": "Every round", "cols": "ABCDEFG", "rows": [
    {"kind": "title", "cells": {"A": T("Every round at once: {team}", span=7)}},
    {"kind": "sub", "cells": {"A": T("Steps 2-9 for each round, one column per round. Brown's "
                                     "'Slot calculations' tab is this sheet turned on its side: "
                                     "one row per team ({team} is row {srow}), one block of six "
                                     "columns per step.", span=7)}},
    {"kind": "head", "key": "h", "cells": {"A": T("Step")}, "each": T("{rlabel}")},
    every_row("pts", "Points for a correct pick", "=Bracket!{pc}2", "0",
              "Points for the {rlabel}, linked from Brown's 'Bracket' tab."),
    every_row("p", "{team}'s win prob", "='Brackets - prob'!{c}{prow}", PCT1,
              "{team}'s chance of winning its {rlabel} slot, linked from 'Brackets - prob'."),
    every_row("f", "{team}'s pick share", "='Brackets - freq'!{c}{prow}", PCT1,
              "Share of the pool that picked {team} for the {rlabel} slot, linked from "
              "'Brackets - freq'."),
    every_row("S", "Field's hit rate (step 2)",
              "=SUMPRODUCT('Brackets - prob'!{c}{a}:{c}{b},'Brackets - freq'!{c}{a}:{c}{b})",
              PCT2, "Step 2 for the {rlabel}: SUMPRODUCT over this round's group, rows "
                    "{a}-{b} of the input tabs."),
    every_row("p0", "Favorite's win prob (step 3)", "=MAX('Brackets - prob'!{c}{a}:{c}{b})",
              PCT1, "Step 3: the highest win prob in this round's group."),
    every_row("fav", "Favorite (step 3)",
              "=INDEX('Brackets - prob'!$A{a}:$A{b},MATCH({c}{@p0},"
              "'Brackets - prob'!{c}{a}:{c}{b},0))", "@",
              "Step 3: the name of the favorite in this round's group."),
    every_row("f0", "Favorite's pick share (step 3)",
              "=AVERAGEIF('Brackets - prob'!{c}{a}:{c}{b},{c}{@p0},"
              "'Brackets - freq'!{c}{a}:{c}{b})", PCT1,
              "Step 3: the favorite's pick share (averaged if teams tie)."),
    every_row("cost", "Points given up (step 4)", "={c}{@pts}*({c}{@p}-{c}{@p0})", DEC3,
              "Step 4: points × (team's win prob − favorite's win prob)."),
    every_row("tg", "Pick {team}: chance you gain (step 5)", "={c}{@p}*(1-{c}{@f})", PCT1,
              "Step 5, first row: {team} wins and the rival didn't pick it."),
    every_row("tl", "Pick {team}: chance you lose (step 5)", "={c}{@S}-{c}{@p}*{c}{@f}", PCT1,
              "Step 5, second row: the rival's team wins and it isn't {team}."),
    every_row("ta", "Pick {team}: average swing (step 5)",
              "={c}{@pts}*{c}{@tg}-{c}{@pts}*{c}{@tl}", DEC3,
              "Step 5, column E total: points × (chance you gain − chance you lose)."),
    every_row("tv", "Pick {team}: variance (step 5)", variance_formula("tg", "tl", "ta"), DEC3,
              "Step 5, column F total in one cell: the three outcomes (gain, lose, no "
              "change), each probability × (swing − average)²."),
    every_row("fg", "Pick the favorite: chance you gain (step 6)", "={c}{@p0}*(1-{c}{@f0})",
              PCT1, "Step 6, first row: the favorite wins and the rival didn't pick it."),
    every_row("fl", "Pick the favorite: chance you lose (step 6)",
              "={c}{@S}-{c}{@p0}*{c}{@f0}", PCT1,
              "Step 6, second row: the rival's team wins and it isn't the favorite."),
    every_row("fa", "Pick the favorite: average swing (step 6)",
              "={c}{@pts}*{c}{@fg}-{c}{@pts}*{c}{@fl}", DEC3,
              "Step 6, column E total."),
    every_row("fv", "Pick the favorite: variance (step 6)", variance_formula("fg", "fl", "fa"),
              DEC3, "Step 6, column F total in one cell."),
    every_row("xvar", "Extra variance (step 7)", "={c}{@tv}-{c}{@fv}", DEC3,
              "Step 7: {team}'s variance minus the favorite's. Brown's 'Variance "
              "difference'."),
    every_row("ccost", "Points given up, running total (step 8)",
              "=SUM($B{@cost}:{c}{@cost})", DEC3,
              "Step 8: points given up from the Round of 64 through the {rlabel}."),
    every_row("cvar", "Extra variance, running total (step 8)",
              "=SUM($B{@xvar}:{c}{@xvar})", DEC3,
              "Step 8: extra variance from the Round of 64 through the {rlabel}."),
    every_row("ratio", "Ratio (step 9)", "=IF({c}{@ccost}=0,0,{c}{@cvar}/{c}{@ccost})", DEC2,
              "Step 9: Brown's ratio, running totals only."),
    every_row("star", "Value star? (step 9)",
              '=IF(OR({c}{@ratio}=0,{c}{@ratio}<=-1),"★","–")', "@",
              "Step 9: Brown's Value test for the {rlabel} column."),
]}


def sandbox_row(key, label, cell):
    return {"key": key, "cells": {"A": T(label), "C": cell}}


SANDBOX = {"name": "Sandbox", "cols": "ABC", "rows": [
    {"kind": "title", "cells": {"A": T("One-game sandbox: type new numbers into the yellow cells",
                                       span=3)}},
    {"kind": "sub", "cells": {"A": T("Two teams, one game. Should you pick Team B, the underdog? "
                                     "Every black cell is a formula from the walkthrough.",
                                     span=3)}},
    sandbox_row("pts", "Points for a correct pick",
                N(2, "0", id="pts", **{"in": True, "min": 1, "max": 50, "int": True},
                  desc="Typed input: 2 in the Round of 64 up to 21 for the champion.")),
    sandbox_row("pA", "Team A (the favorite): win prob",
                N(0.7, PCT1, id="pA", **{"in": True, "min": 0.51, "max": 0.99},
                  desc="Typed input between 51% and 99%, so Team A stays the favorite.")),
    sandbox_row("fA", "Team A: share of the pool that picked it",
                N(0.8, PCT1, id="fA", **{"in": True, "min": 0.01, "max": 0.99},
                  desc="Typed input: how much of the pool is on the favorite.")),
    sandbox_row("pB", "Team B (the underdog): win prob",
                F("=1-C{@pA}", PCT1, desc="One of the two teams wins, so 100% minus Team A.")),
    sandbox_row("fB", "Team B: share of the pool that picked it",
                F("=1-C{@fA}", PCT1, desc="Everyone who didn't pick Team A picked Team B.")),
    sandbox_row("S", "Field's hit rate (step 2)",
                F("=C{@pA}*C{@fA}+C{@pB}*C{@fB}", PCT2,
                  desc="Step 2: the SUMPRODUCT of two rows, written out.")),
    sandbox_row("cost", "Points given up by picking Team B (step 4)",
                F("=C{@pts}*(C{@pB}-C{@pA})", DEC3, id="cost", desc="Step 4.")),
    sandbox_row("tg", "Pick B: chance you gain (step 5)", F("=C{@pB}*(1-C{@fB})", PCT1,
                desc="Team B wins and the rival picked Team A.")),
    sandbox_row("tl", "Pick B: chance you lose (step 5)", F("=C{@S}-C{@pB}*C{@fB}", PCT1,
                desc="Team A wins and the rival picked it.")),
    sandbox_row("ta", "Pick B: average swing (step 5)",
                F("=C{@pts}*C{@tg}-C{@pts}*C{@tl}", DEC3, desc="Step 5, column E total.")),
    sandbox_row("tv", "Pick B: variance (step 5)",
                F(variance_formula("tg", "tl", "ta").replace("{c}", "C"), DEC3, id="tv",
                  desc="Step 5, column F total in one cell.")),
    sandbox_row("fg", "Pick A: chance you gain (step 6)", F("=C{@pA}*(1-C{@fA})", PCT1,
                desc="Team A wins and the rival picked Team B.")),
    sandbox_row("fl", "Pick A: chance you lose (step 6)", F("=C{@S}-C{@pA}*C{@fA}", PCT1,
                desc="Team B wins and the rival picked it.")),
    sandbox_row("fa", "Pick A: average swing (step 6)",
                F("=C{@pts}*C{@fg}-C{@pts}*C{@fl}", DEC3, desc="Step 6, column E total.")),
    sandbox_row("fv", "Pick A: variance (step 6)",
                F(variance_formula("fg", "fl", "fa").replace("{c}", "C"), DEC3, id="fv",
                  desc="Step 6, column F total in one cell.")),
    sandbox_row("xvar", "Extra variance from picking B (step 7)",
                F("=C{@tv}-C{@fv}", DEC3, id="xvar", desc="Step 7.")),
    sandbox_row("ratio", "Brown's ratio (step 9)",
                F("=IF(C{@cost}=0,0,C{@xvar}/C{@cost})", DEC2, id="ratio",
                  desc="Step 9: extra variance ÷ points given up.")),
    sandbox_row("star", "Value star for Team B? (step 9)",
                F('=IF(OR(C{@cost}=0,C{@xvar}>=-C{@cost}),"★ Value","No star")', "@",
                  id="star", desc="Step 9 in plain English: does the extra variance pay "
                                  "for the points given up?")),
]}

TEMPLATES = {"walk": WALK, "every": EVERY, "sandbox": SANDBOX}

# --------------------------------------------------------------------------
# Context for a given team and round (mirrored by walkCtx/everyCtx in the
# page's JavaScript; the page test checks both produce identical sheets).
# --------------------------------------------------------------------------


def group_bounds(i, k):
    n = 2 ** (k + 1)
    g = (i // n) * n
    return g, n


def walk_ctx(model, i, k, every_rowmap):
    teams = model["teams"]
    g, n = group_bounds(i, k)
    p0 = max(teams[j]["prob"][k] for j in range(g, g + n))
    group = []
    for j in range(g, g + n):
        is_team, is_fav = j == i, teams[j]["prob"][k] == p0
        mark = ("◀ our pick (and the favorite)" if is_team and is_fav else
                "◀ our pick" if is_team else "◀ favorite" if is_fav else "")
        cls = " ".join(c for c, on in (("team", is_team), ("fav", is_fav)) if on)
        group.append({"prow": j + 2, "brow": j + 14, "mark": mark, "cls": cls})
    path = [{"label": ROUND_LABELS[j], "col": INPUT_COLS[j]} for j in range(k + 1)]
    return {"vars": {"team": teams[i]["longName"], "round": ROUND_LABELS[k],
                     "rcode": ROUND_CODES[k], "meaning": MEANING[k],
                     "X": INPUT_COLS[k], "pcol": POINT_COLS[k]},
            "group": group, "team_pos": i - g, "path": path,
            "rowmaps": {"ER": every_rowmap}}


def every_ctx(model, i):
    cols = []
    for k in range(6):
        g, n = group_bounds(i, k)
        cols.append({"c": INPUT_COLS[k], "pc": POINT_COLS[k], "a": g + 2, "b": g + n + 1,
                     "rlabel": ROUND_LABELS[k]})
    return {"vars": {"team": model["teams"][i]["longName"], "srow": i + 3, "prow": i + 2},
            "cols": cols}


# --------------------------------------------------------------------------
# Instantiation (mirrored by instantiate() in the page's JavaScript)
# --------------------------------------------------------------------------

_PH = re.compile(r"\{(@?[A-Za-z0-9_.:]+)\}")


def _subst(text, env, rowmap, row):
    def rep(m):
        key = m.group(1)
        if key.startswith("@"):
            key = key[1:]
            if key == "r":
                return str(row)
            if ":" in key:
                alias, name = key.split(":", 1)
                return str(env["rowmaps"][alias][name])
            return str(rowmap[key])
        val = env
        for part in key.split("."):
            val = val[part]
        return str(val)
    return _PH.sub(rep, text)


def _cell(spec, env, rowmap, row):
    out = {}
    for key, val in spec.items():
        out[key] = _subst(val, env, rowmap, row) if isinstance(val, str) and key != "fmt" else val
    return out


def instantiate(tpl, ctx):
    """Lay out a template for one context: row numbers, then cells."""
    rowmap, plan, row = {}, [], 1
    for spec in tpl["rows"]:
        rep = spec.get("repeat")
        members = ctx[rep] if rep else [None]
        start = row
        for j, member in enumerate(members):
            plan.append((spec, member, row, j == len(members) - 1))
            row += 1
        if rep == "group":
            rowmap["g0"], rowmap["g1"] = start, row - 1
            rowmap["team"] = start + ctx["team_pos"]
        elif rep == "path":
            rowmap["path0"], rowmap["path1"] = start, row - 1
        if spec.get("key"):
            rowmap[spec["key"]] = start
    rows, ids = [], {}
    base_env = dict(ctx.get("vars", {}), rowmaps=ctx.get("rowmaps", {}))
    for spec, member, r, is_last in plan:
        env = dict(base_env, m=member or {})
        cells_spec = dict(spec.get("cells", {}))
        if spec.get("repeat") == "path" and is_last:
            cells_spec.update(spec.get("current", {}))
        cells = {col: _cell(c, env, rowmap, r) for col, c in cells_spec.items()}
        if "each" in spec:
            for cvars in ctx["cols"]:
                cells[cvars["c"]] = _cell(spec["each"], dict(env, **cvars), rowmap, r)
        for col, cell in cells.items():
            if cell.get("id"):
                ids[cell["id"]] = f"{col}{r}"
        rows.append({"r": r, "kind": spec.get("kind"), "step": spec.get("step"),
                     "key": spec.get("key"),
                     "cls": _subst(spec.get("cls", ""), env, rowmap, r),
                     "cells": cells})
    return {"name": tpl["name"], "cols": tpl["cols"], "rows": rows, "ids": ids,
            "rowmap": rowmap}


def build_sheets(model, i, k):
    """The three tutorial sheets for team i in round k."""
    every = instantiate(EVERY, every_ctx(model, i))
    walk = instantiate(WALK, walk_ctx(model, i, k, every["rowmap"]))
    sandbox = instantiate(SANDBOX, {"vars": {}})
    return {"walk": walk, "every": every, "sandbox": sandbox}
