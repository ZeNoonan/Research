"""Checks for planner.py. Run it: it must end "All checks passed".

* The published pages: board places read back off shots.html and defcon.html,
  and the ticker's Next 6 off teams.html, must agree with the planner.
* The planner's own page: what it shows is read back and compared, and no
  player's projected points may be in it or in the saved advice.
* The arithmetic: weights, checks, line-ups and packages recomputed here in a
  different way (brute force where that is possible), on small invented data.
* The league layer: squads, months and expected totals worked out again here,
  the choice rule on invented options, and no rival's name in anything public.
  The parts needing the league files are skipped where they are missing.
* The backtest's scoring: substitutions, vice-captain and chips on a made-up team.
* The review: its quick engine must find the planner's own moves, and its top-3 counts
  are done again by sorting. The chip rule: the months, the counts behind it, and the
  replay, which must give back every real score when the chips stay where they were.
* The replay: the real GW18 and GW16 advice, reproduced from the projection
  lists. Those lists are not in the public repo, so this part is skipped where
  they are missing.
"""

from __future__ import annotations

import json
import random
import re
import tempfile
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

import brown_review as R
import chips as C
import league as L
import planner as P
import planner_backtest as B

failures = []
count = 0


def check(ok, what: str) -> None:
    global count
    count += 1
    if not ok:
        failures.append(what)
        print(f"  FAIL {what}")


def near(a, b, tol=0.006) -> bool:
    return abs(a - b) <= tol


# ----------------------------------------------------------- published pages

def page_places(page: str, view: str, defenders: bool) -> dict:
    """(name, club) -> place, read off a page's table, 5+ gameweeks only."""
    html = (P.HERE / page).read_text(encoding="utf-8")
    table = html.split(f'<table class="board" data-view="{view}"')[1].split("</table>")[0]
    rows = []
    for m in re.finditer(r'<tr data-name="([^"]*)" data-pos="(\w+)" data-team="([^"]*)" data-gws="(\d+)">(.*?)</tr>',
                         table, re.S):
        name, pos, team, gws, cells = m.groups()
        if int(gws) >= P.FLOOR and (pos == "DF" or not defenders):
            rows.append((P.norm(name), team.replace("&#x27;", "'"), float(re.findall(r'data-v="([^"]*)"', cells)[-1])))
    vals = [r[2] for r in rows]
    return {(n, t): 1 + sum(v < x for v in vals) for n, t, x in rows}


def test_pages() -> None:
    everyone, defenders, last = P.player_boards()
    html = (P.HERE / "teams.html").read_text(encoding="utf-8")
    if f"GW{last + 1} onwards" not in html:
        print("  pages are not rebuilt to the latest gameweek: page checks skipped")
        return
    who = P.latest_rows(P.load_fpl())
    for page, board, only_def in (("shots.html", everyone, False), ("defcon.html", defenders, True)):
        for view, col in (("rank", "agg"), ("drop", "drop")):
            seen = page_places(page, view, only_def)
            check(len(seen) == len(board), f"{page} {view}: {len(seen)} players v {len(board)}")
            # pages round to a few decimals, so near-ties may differ by a place or two
            off = [n for (n, t), place in seen.items()
                   for e in board.index[[P.norm(who.at[i, "full_name"]) == n for i in board.index]]
                   if who.at[e, "team"] == t and abs(board.at[e, col] - place) > 2]
            check(not off, f"{page} {view}: places differ for {off[:5]}")
    tick = P.weighted_ticker(last, P.club_ranks())
    body = html.split('id="ticker"')[1].split("<tbody>")[1].split("</tbody>")[0]
    for m in re.finditer(r'pin1" data-v="([^"]+)".*?class="num" data-v="([\d.]+)"', body, re.S):
        club = m.group(1).replace("&#x27;", "'")
        check(near(tick.at[club, "att_flat"], float(m.group(2)), 0.002), f"Next 6 for {club}")


def decimals(node, path=()):
    """(key, value) for every number with a decimal point in the saved advice."""
    if isinstance(node, dict):
        for k, v in node.items():
            yield from decimals(v, path + (k,))
    elif isinstance(node, list):
        for v in node:
            yield from decimals(v, path)
    elif isinstance(node, float):
        yield path[-1], node


def test_planner_page() -> None:
    page = (P.HERE / "planner.html").read_text(encoding="utf-8")
    saved = {int(f.stem[2:]): json.loads(f.read_text(encoding="utf-8"))
             for f in (P.PLANNER / "advice").glob("gw*.json")}
    allowed = {"gain", "bank", "total", "total_unchanged", "rest_break_even", "change", "differs"}
    for gw, s in saved.items():
        odd = {k for k, _ in decimals(s)} - allowed
        check(not odd, f"GW{gw} advice holds figures that may be projections: {odd}")
        check(f"Gameweek {gw}: the transfer" in page, f"GW{gw} is on the page")
    record = pd.read_csv(P.PLANNER / "record.csv")
    for r in record.itertuples():
        check(f"<b>GW{r.gw}</b>" in page, f"GW{r.gw} is on the record")
    s = saved[max(saved)]
    everyone, defenders, last = P.player_boards()
    if last != s["boards_to"]:
        print("  boards have moved past the saved advice: its places not rechecked")
        return
    ranks, who = P.club_ranks(), P.latest_rows(P.load_fpl())
    tick = P.weighted_ticker(s["gameweek"] - 1, ranks)
    check(("Provisional." in page.split("Earlier plans")[0]) == (s["gameweek"] > last + 1), "provisional label")
    latest = page.split("the transfer</h2>", 1)[1].split("Earlier plans")[0]
    rows = re.findall(r'<tr data-element="(\d+)">(.*?)</tr>', latest, re.S)
    team = json.loads((P.PLANNER / "my_team.json").read_text(encoding="utf-8"))
    if team["gameweek"] == s["gameweek"]:
        check(sorted(int(e) for e, _ in rows) == sorted(m["element"] for m in team["players"]), "page squad")
    for e, cells in rows:
        e = int(e)
        got = re.findall(r'<td class="num">([^<]*)</td>', cells)
        pos, club = who.at[e, "pos"], who.at[e, "team"]
        b = defenders if pos == "DEF" else everyone
        want = ["&ndash;" if pos == "GK" or e not in b.index else str(b.at[e, c]) for c in ("drop", "agg")]
        want.append(str(tick.at[club, "def_pos" if pos in ("GK", "DEF") else "att_pos"]))
        check(got == want, f"page places for {who.at[e, 'full_name']}: {got} v {want}")
    clubs = re.findall(r'<tr data-club="([^"]*)">.*?<td class="num">(\d+)</td><td class="num">(\d+)</td>', latest)
    check(len(clubs) == 20, "page has 20 clubs")
    for club, att, dfn in clubs:
        club = club.replace("&#x27;", "'")
        check((int(att), int(dfn)) == (tick.at[club, "att_pos"], tick.at[club, "def_pos"]), f"page ticker for {club}")
    passing = [o for o in s["options"] if o["status"] == "pass" and "too_costly" in o]
    if passing:
        most = max(o["gain"] for o in passing)
        check(not any(o["too_costly"] for o in s["options"] if o["status"] != "pass"), "judgement calls are judged apart")
        check(all(o["too_costly"] == (o["gain"] <= 0 or o["gain"] < most - 0.5) for o in passing
                  if abs(o["gain"] - most + 0.5) > 0.11), "moves giving up too many points are marked")
        check(latest.count(">too costly</span>") == sum(o["too_costly"] for o in passing), "and marked on the page")
        check(not s["best"] or not s["best"]["too_costly"], "the pick is not one of them")
    if s["best"]:
        n = {m["in"]["name"]: sum(m["checks"].values()) for m in s["best"]["moves"]}
        check(all(v >= 2 for v in n.values()), f"best transfer passes its checks: {n}")
        check(latest.count("&#10003;") == sum(n.values()), "ticks on the page")
        for m in s["best"]["moves"]:
            for col in ("drop", "agg", "tick"):
                a, b = m["out"][col], m["in"][col]
                if col in m["checks"] and None not in (a, b):
                    check(m["checks"][col] == (b < a), f"{col} check on {m['in']['name']}")


# ---------------------------------------------------------------- arithmetic

def invented(seed: int, n: int = 90):
    """A made-up context: no real player or projection in it."""
    rnd = random.Random(seed)
    clubs = list(P.CLUBS.values())
    rows = []
    for i in range(n):
        pos = ["GK", "DEF", "DEF", "DEF", "MID", "MID", "MID", "FWD", "FWD"][i % 9]
        rows.append({"name": f"P{i}", "club": rnd.choice(clubs), "pos": pos,
                     "price": round(rnd.uniform(4, 9), 1), "source": "x",
                     "gw2": round(rnd.uniform(1, 7), 2), "gw3": round(rnd.uniform(1, 7), 2),
                     "drop": float("nan") if pos == "GK" else rnd.randint(1, 60),
                     "agg": float("nan") if pos == "GK" else rnd.randint(1, 60),
                     "tick": rnd.randint(1, 20), "mins3": 270, "banned": False, "chance": 1.0})
    p = pd.DataFrame(rows, index=range(100, 100 + n))
    p["proj"] = p[["gw2", "gw3"]].mean(axis=1)
    p["now"] = p["gw2"]
    squad, held = {}, {}
    for pos, k in P.SQUAD_SHAPE.items():
        for e in p.index[p["pos"] == pos]:
            c = p.at[e, "club"]
            if sum(p.at[s, "pos"] == pos for s in squad) < k and held.get(c, 0) < 3:
                squad[e] = p.at[e, "price"]
                held[c] = held.get(c, 0) + 1
    return P.Context(p, ["gw2", "gw3"], None, None, 1, squad, 0.6, 2)


def brute_xi(ids, pts, pos) -> float:
    best = -1
    for xi in combinations(ids, 11):
        n = {k: sum(pos[e] == k for e in xi) for k in P.SQUAD_SHAPE}
        if n["GK"] == 1 and 3 <= n["DEF"] <= 5 and 2 <= n["MID"] <= 5 and 1 <= n["FWD"] <= 3:
            best = max(best, sum(pts[e] for e in xi) + max(pts[e] for e in xi))
    return best


def test_choices() -> None:
    ctx = invented(1)
    p, pos = ctx.players, ctx.players["pos"].to_dict()
    for w in ctx.weeks:
        check(near(P.best_xi(ctx.squad, p[w].to_dict(), pos)[0], brute_xi(list(ctx.squad), p[w].to_dict(), pos)),
              f"best eleven {w}")
    for seed in range(2, 6):
        ctx = invented(seed)
        p, pos = ctx.players, ctx.players["pos"].to_dict()
        pk = P.packages(ctx)
        check(len(pk) > 0, f"seed {seed}: some package found")
        base = [brute_xi(list(ctx.squad), p[w].to_dict(), pos) for w in ctx.weeks]
        for r in pk.head(4).itertuples():
            ids = P.after_moves(ctx, r.pairs)
            check(p.loc[ids, "club"].value_counts().max() <= 3, f"seed {seed}: club limit")
            check(p.loc[ids, "pos"].value_counts().to_dict() == P.SQUAD_SHAPE, f"seed {seed}: squad shape")
            left = ctx.bank + sum(ctx.squad[o] - p.at[i, "price"] for o, i in r.pairs)
            check(left > -1e-6 and near(left, r.bank, 0.051), f"seed {seed}: bank")
            gain = sum(brute_xi(ids, p[w].to_dict(), pos) - b for w, b in zip(ctx.weeks, base))
            check(near(gain, r.gain, 0.011), f"seed {seed}: gain {gain:.2f} v {r.gain}")
        for r in pk.itertuples():
            short = 0
            for o, i in r.pairs:
                a, b = p.loc[o], p.loc[i]
                cols = ["tick"] if a["pos"] == "GK" else ["tick", "drop", "agg"]
                n = sum(b[c] < a[c] for c in cols) + (b["proj"] > a["proj"])
                short += max(0, (2 if a["pos"] == "GK" else 3) - n)
            check((r.status == "pass") == (short == 0) and short <= 1, f"seed {seed}: status of {r.moves}")
        plain = P.free_hit(ctx, 100, bench_weight=0, board_check=False)
        ids = plain["xi"] + plain["bench"]
        check(plain["spend"] <= 100 and len(set(ids)) == 15, f"seed {seed}: Free Hit squad")
        check(p.loc[ids, "pos"].value_counts().to_dict() == P.SQUAD_SHAPE, f"seed {seed}: Free Hit shape")
        check(p.loc[ids, "club"].value_counts().max() <= 3, f"seed {seed}: Free Hit clubs")
        if sum(ctx.squad.values()) <= 100:
            check(plain["total"] >= base[0] - 0.02, f"seed {seed}: Free Hit no worse than own team")
        strict = P.free_hit(ctx, 100, bench_weight=0)
        check(all(p.at[e, "pos"] == "GK" or min(p.at[e, "drop"], p.at[e, "agg"]) <= 30 for e in strict["xi"]),
              f"seed {seed}: Free Hit board check")


def test_captain() -> None:
    ctx = invented(7)
    p = ctx.players
    order = sorted((e for e in ctx.squad if p.at[e, "pos"] != "GK"), key=lambda e: -p.at[e, "gw2"])
    a, b, c = order[:3]
    p.loc[[a, b, c], ["gw2", "now"]] = [[6.5, 6.5], [6.4, 6.4], [6.0, 6.0]]
    lu = P.line_up(ctx, list(ctx.squad))
    check((lu["captain"], lu["vice"]) == (a, b), "captain is the best projection")
    p.at[a, "chance"] = 0.8
    p.at[a, "now"] = P.value_now(6.5, 0.8)
    check(near(p.at[a, "now"], 0.8 * 6.5 + 0.2 * 0.7 * 1.3), "value of a possible rest")
    lu = P.line_up(ctx, list(ctx.squad))
    check((lu["captain"], lu["vice"]) == (b, c), "a possible rest costs him the armband, and the vice's")
    x = P.break_even_rest(6.47, 5.49)
    check(near((1 - x) * 6.47 + x * (0.7 * 1.3 + 0.3 * 5.49), 5.49, 1e-9), "break-even rest chance")
    check(P.value_now(5, 0) == 0 and P.value_now(5, 1) == 5, "certain to miss, certain to start")


def test_ticker_weights() -> None:
    last = P.player_boards()[2]
    ranks = P.club_ranks()
    tick = P.weighted_ticker(last, ranks)
    f = pd.read_csv(P.T.FIXTURE_LIST).dropna(subset=["Home", "Away"])
    f["Wk"] = f["Wk"].astype(int)
    for club in ranks.index:
        num = den = 0
        for r in f[(f["Wk"] > last) & (f["Wk"] <= last + 6)].itertuples():
            home, away = P.T._club(r.Home), P.T._club(r.Away)
            if club in (home, away):
                w = last + 7 - r.Wk
                num += w * ranks.at[away if club == home else home, "defence"]
                den += w
        if den:
            check(near(tick.at[club, "att"], num / den, 1e-9), f"weighted ticker for {club}")


def test_reading() -> None:
    latest = pd.DataFrame({
        "full_name": ["bruno_borges fernandes", "pascal_groß", "martin_ødegaard", "jo_smith", "jordan_smith",
                      "al_twin", "bo_twin"],
        "team": ["Man Utd", "Brighton", "Arsenal", "Everton", "Everton", "Fulham", "Fulham"],
        "pos": ["MID", "MID", "MID", "DEF", "DEF", "GK", "GK"],
        "season_minutes": [90, 90, 90, 90, 90, 0, 900]}, index=range(1, 8))
    for args, want in ((("B.Fernandes", "MUN", "MID"), 1), (("Bruno G.", "MUN", "MID"), 1),
                       (("Groß", "BHA", "MID"), 2), (("Ødegaard", "ARS", "MID"), 3),
                       (("Fernan...", "MUN", "MID"), 1), (("Twin", "FUL", "GK"), 7)):
        check(P.find_player(*args, latest) == want, f"name {args[0]}")
    try:
        P.find_player("Smith", "EVE", "DEF", latest)
        check(False, "an ambiguous name must stop")
    except ValueError as err:
        check("jo_smith" in str(err) and "jordan_smith" in str(err), "ambiguous name lists both")
    head = "name,club,pos,price,avg,"
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "2026-01-01.csv"
        f.write_text(head + "gw2,gw3,gw4\nGroß,BHA,MID,5,4,5,4,3\n", encoding="utf-8")
        p = P.read_projections(f, latest)
        check(near(p.at[2, "gw5"], 4.0) and near(p.at[2, "gw6"], 4.0), "weeks behind the average")
        f.write_text(head + "gw2,gw3,gw4,gw5,gw6\nGroß,BHA,MID,5,4,5,4,3,4,9\n", encoding="utf-8")
        try:
            P.read_projections(f, latest)
            check(False, "a typing slip must stop")
        except ValueError as err:
            check("Groß" in str(err), "typing slip named")
    new = pd.DataFrame({"name": ["a"], "club": ["ARS"], "pos": ["MID"], "price": [5.0], "gw2": [3.5]}, index=[1])
    new.attrs["floor"] = {"gw2": 3.5}
    old = pd.DataFrame({"name": ["a", "b"], "club": ["ARS"] * 2, "pos": ["MID"] * 2, "price": [4.9, 6.0],
                        "gw2": [9.0, 9.0], "gw3": [2.0, 4.0]}, index=[1, 2])
    old.attrs["floor"] = {}
    m = P.merge_projections([("new", new), ("old", old)], ["gw2", "gw3"])
    check((m.at[1, "gw2"], m.at[1, "gw3"], m.at[1, "price"]) == (3.5, 2.0, 5.0), "newest figure and price win")
    check((m.at[2, "gw2"], m.at[2, "gw3"]) == (3.49, 4.0), "off the bottom of a sorted list means below it")


def test_bans() -> None:
    rows = [(1, r, int(r <= 5), 0) for r in range(1, 6)] + [(2, r, int(r <= 4), 0) for r in range(1, 6)] \
        + [(3, r, 0, int(r == 5)) for r in range(1, 6)] + [(4, r, int(r <= 3), 0) for r in range(1, 6)]
    raw = pd.DataFrame(rows, columns=["element", "round", "yellow_cards", "red_cards"])
    out, risk = P.bans(raw, 5)
    check(list(out) == [True, False, True, False], "fifth booking and red card are bans")
    check(list(risk) == [False, True, False, False], "four bookings is a risk")


# -------------------------------------------------------------------- league

def test_league_rules() -> None:
    def o(name, change, checks, k, gain):
        return {"name": name, "change": change, "error": 0.002, "checks": checks, "k": k, "gain": gain}
    check(L.choose([]) is None and L.choose([o("a", 0.03, 4, 1, -0.1)]) is None, "no move unless one gains points")
    check(L.choose([o("a", -0.01, 4, 1, 2.0)]) is None, "no move when it clearly lowers the chance")
    got = L.choose([o("a", 0.014, 6, 2, 1.9), o("b", 0.013, 7, 2, 1.6), o("c", 0.006, 8, 2, 2.0)])
    check(got["name"] == "b", "level on chance: most checks wins, and a clearly worse chance does not")
    got = L.choose([o("a", 0.014, 3, 1, 1.0), o("b", 0.013, 6, 2, 1.3)])
    check(got["name"] == "b", "level on chance and checks: most points wins")
    got = L.choose([o("a", 0.030, 4, 1, 1.4), o("b", 0.010, 3, 1, 2.0)])
    check(got["name"] == "b", "a better chance is not worth more than half a point")
    got = L.choose([o("a", 0.030, 3, 1, 1.5), o("b", 0.010, 4, 1, 2.0)])
    check(got["name"] == "a", "a better chance is worth exactly half a point")
    late = [L.captain_limit(*x) for x in ((11, 1, False), (10, 1, False), (11, 2, False), (11, 1, True), (-30, 1, False))]
    check(late == [np.inf, 0.25, 0.25, 0.25, 0.25], "no captain limit when well behind in the last week with no chip")
    check(L.month_weeks(19) == ("January", [19, 20, 21, 22, 23]), "January's gameweeks")
    check(L.month_weeks(29)[1] == [28, 29, 30] and L.month_weeks(38)[1] == [34, 35, 36, 37, 38], "March and May")
    teams = pd.DataFrame({"entry": [1, 2]})
    gws = pd.DataFrame({"entry": [1, 1, 2, 2], "round": [1, 2, 1, 2], "chip": [None, "freehit", None, "wildcard"],
                        "net": [50, 60, 40, 30]})
    picks = pd.DataFrame({"entry": [1, 1, 2, 2], "round": [1, 2, 1, 2], "element": [11, 12, 21, 22]})
    league = {"teams": teams, "gameweeks": gws, "picks": picks}
    check(L.squads(league, 2) == {1: [11], 2: [22]}, "a Free Hit squad goes back, a Wildcard stays")
    check(list(L.month_so_far(league, [2, 3], 2)) == [60, 30], "month so far counts its own weeks")
    every = {"3xc", "bboost", "freehit", "wildcard"}
    check(L.chips_left(league, 3) == {1: every - {"freehit"}, 2: every - {"wildcard"}}, "chips left in the first half")
    check(L.chips_left(league, 20) == {1: every, 2: every}, "a fresh set of chips from gameweek 20")


def test_chips() -> bool:
    for w in range(19, 39):
        name, weeks = L.month_weeks(w)
        check(C.MONTHS[name] == weeks, f"GW{w}: month in the chip model")
    check([C.play(g, n) for g, n in ((20, 3), (-20, 1), (21, 3), (-21, 1), (0, 4))] == [True, True, False, False, False],
          "within 20 points of 3rd, last three weeks")
    check([C.play(99, n, True) for n in (5, 4, 1)] == [False, True, True], "the final month uses them up")
    check(all(len(n) == 19 and sum(n) == 59 for n in C.FIRST_HALF.values()), "59 teams, one of each chip")
    w = C.world("spread evenly", seed=3, sims=200)
    top = C.follow(C.PLANS["no chips"], w, edge=2)
    for m, (name, weeks) in enumerate(C.MONTHS.items()):       # no chips: luck plus the edge
        mine = [sum(2 + w["luck"][i][g - 19] for g in weeks) for i in range(200)]
        check(all(bool(top[i, m]) == (mine[i] > w["third"][name][i, -1]) for i in range(200)), f"{name} without chips")
    check(C.follow(C.PLANS["the rule"], w).sum() > C.follow(C.PLANS["no chips"], w).sum(), "chips help")
    ctx = invented(3)
    now, pos = ctx.players["now"].to_dict(), ctx.players["pos"].to_dict()
    lu, worth = P.line_up(ctx, list(ctx.squad)), L.chip_worth(ctx, list(ctx.squad))
    check(near(worth["3xc"], max(now[e] for e in lu["xi"] if pos[e] != "GK")), "a Triple Captain adds the captain again")
    check(near(worth["bboost"], sum(now[e] for e in ctx.squad) - sum(now[e] for e in lu["xi"])), "a Bench Boost adds the bench")
    check(worth["freehit"] > -0.02 or sum(ctx.squad.values()) + ctx.bank > 100, "a Free Hit is never worse than the team")
    if not L.available():
        return False
    league = L.load()
    g = league["gameweeks"]
    for chip, want in C.FIRST_HALF.items():
        got = g[(g["chip"] == chip) & (g["round"] <= 18)]["round"].value_counts().reindex(range(1, 19)).fillna(0)
        check(list(got.astype(int)) == want[:18], f"weeks the league played its {chip}")
    points = P.load_fpl().groupby(["element", "round"])["total_points"].sum()
    r = C.Replay(league, points)
    for i, held in enumerate(r.chips):
        y = r.bare[i].copy()
        for c, j in held.items():
            y[j] += r.worth[c][i, j]
        check(list(y) == list(r.net[i]), "chips put back where they were give the real scores")
    i = next(i for i, held in enumerate(r.chips) if "bboost" in held)
    e, gw = r.real.index[i], r.weeks[r.chips[i]["bboost"]]
    pk = league["picks"][(league["picks"]["entry"] == e) & (league["picks"]["round"] == gw)]
    bench = sum(points.get((x.element, gw), 0) for x in pk.itertuples() if x.slot > 11)
    check(r.worth["bboost"][i, r.chips[i]["bboost"]] == bench, "a Bench Boost is worth its bench")
    return True


def test_review() -> None:
    """The quick engine against the planner itself, on invented squads."""
    for seed in range(2, 8):
        ctx = invented(seed)
        a, sell = R.Arrays(ctx), {e: round(10 * v) for e, v in ctx.squad.items()}
        cur, found = R.moves(a, sell, round(10 * ctx.bank), 2, R.GATES["3 of 4"])
        mine = {frozenset((int(a.ids[cur[j]]), int(a.ids[i])) for j, i in pairs): (g, c) for pairs, g, c in found}
        pk = P.packages(ctx)
        his = {frozenset(r.pairs): (r.gain, r.bank) for r in pk[pk["status"] == "pass"].itertuples()}
        check(set(mine) == set(his), f"seed {seed}: the review finds the planner's moves ({len(mine)} v {len(his)})")
        check(all(near(mine[k][0], his[k][0], 0.011) and near(ctx.bank - mine[k][1] / 10, his[k][1], 0.051)
                  for k in set(mine) & set(his)), f"seed {seed}: and their points and cost")
        o = cur[5]
        for i in a.pool[a.pos[a.pool] == a.pos[o]][:10]:
            want = P.checks(ctx, int(a.ids[o]), int(a.ids[i]))
            check({k: bool(v) for k, v in zip(R.CHECKS, a.checks(o, np.array([i]))[:, 0])} == want, "checks agree")
    gain, unlike = np.array([2.0, 1.6, 1.0, -1.0]), np.array([0.0, 0.5, 0.9, 2.0])
    check([R.most_points(gain, unlike)] + [R.within(x)(gain, unlike) for x in (0.3, 0.5, 1, 99)] == [0, 0, 1, 2, 2],
          "how far each choice goes to be different")
    rng = np.random.default_rng(5)
    net, x = rng.integers(20, 90, (8, 6)).astype(float), rng.integers(20, 90, (8, 6)).astype(float)
    top, bottom = R.Months(net, 2).count(x)
    for i in range(8):
        for c, (a, b) in enumerate(combinations(range(6), 2)):
            others = sorted((net[k, a] + net[k, b] for k in range(8) if k != i), reverse=True)
            t = x[i, a] + x[i, b]
            check(top[i, c] == (t > others[2]) + 0.5 * (t == others[2])
                  and bottom[i, c] == (t < others[-3]) + 0.5 * (t == others[-3]), "top and bottom three by sorting")
    got, want = R.late(net, {"a": [x], "b": [net]}, "a", "b"), {k: [] for k in R.GAPS}
    for c in combinations(range(6), 4):
        for last in c:
            early = [w for w in c if w != last]
            for i in range(8):
                rest = [k for k in range(8) if k != i]
                mine, gap = net[i, early].sum(), sorted(net[rest][:, early].sum(axis=1))[-3] - net[i, early].sum()
                bar = sorted(net[rest][:, list(c)].sum(axis=1))[-3]
                group = next(k for k, (lo, hi) in R.GAPS.items() if lo <= gap < hi)
                want[group].append([(t > bar) + 0.5 * (t == bar) for t in (mine + x[i, last], mine + net[i, last])])
    for k, v in want.items():
        check(near(got.at[k, "cases %"], 100 * len(v) / (15 * 4 * 8), 1e-6) and
              (not v or np.allclose(got.loc[k, ["a", "b"]].astype(float), 100 * np.mean(v, axis=0))), f"last weeks {k}")


def test_league() -> bool:
    if not L.available() or not P.projection_files():
        print("  league files or projections not here: league checks skipped")
        return False
    league = L.load()
    g = league["gameweeks"]
    totals = g.groupby("entry")["net"].sum()
    check((league["teams"].set_index("entry")["total"].sort_index() == totals.sort_index()).all(), "net scores add up to the league table")
    public = [P.HERE / "planner.html", *(P.PLANNER / "advice").glob("gw*.json")]
    text = "\n".join(f.read_text(encoding="utf-8") for f in public)
    rivals = league["teams"][~league["teams"]["is_me"]]
    named = [n for c in ("team_name", "manager") for n in rivals[c] if n in text]
    check(not named, f"{len(named)} rival names are in the public files")
    last = int(g["round"].max())
    team = json.loads((P.PLANNER / "my_team.json").read_text(encoding="utf-8"))
    if team["gameweek"] != last + 1 or P.player_boards()[2] != last:
        print("  the league files are for another gameweek: simulation not rechecked")
        return False
    files = P.projection_files()
    ctx = P.build_context(files, team)
    m = L.Month(ctx, league, files)
    ids = list(ctx.squad)
    want = float(m.start[m.me])
    for w in m.weeks:
        pts = m.proj[f"gw{w}"].to_dict()
        want += brute_xi(ids, pts, m.pos)
    got = m.mine(ids).mean()
    check(abs(got - want) < 1.5, f"my simulated month averages {got:.1f}, by hand {want:.1f}")
    rival = m.rivals.mean()
    check(abs(m.spread_model ** 2 + m.extra ** 2 - m.spread_real ** 2) < 0.01, "spread matches the league's")
    by_hand = [P.best_xi(s, m.proj[f"gw{w}"].to_dict(), m.pos)[0] for e, s in m.squads.items() if e != m.me
               for w in m.weeks]
    # rivals captain by habit, not always the best projection, so they fall a little short
    used = g.dropna(subset=["chip"])
    expected, worth = 0.0, {"3xc": 8, "bboost": 10, "freehit": 6, "wildcard": 0}
    for e in (e for e in m.squads if e != m.me):
        for w in m.weeks:
            first, end = (1, 19) if w <= 19 else (20, 38)
            now = max(last + 1, first)
            have = [v for c, v in worth.items()
                    if not ((used["entry"] == e) & (used["chip"] == c) & used["round"].between(first, last)).any()]
            if have:
                expected += min(0.75, len(have) / (end - now + 1)) * sum(have) / len(have)
    short = rival - (sum(by_hand) + expected) / (len(m.squads) - 1)
    check(-12 < short < 1, f"rivals' simulated average, chips included, is {short:.1f} from the best they could do")
    check(near((m.rivals >= m.third).sum(axis=0).mean(), 3, 0.01), "third place is third")
    f = P.PLANNER / "advice" / f"gw{last + 1}.json"
    s = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    if "league" in s:
        own = league["picks"][(league["picks"]["round"] == last) & league["picks"]["is_captain"]
                              & ~league["picks"]["is_me"]]["element"].value_counts()
        first = s["league"]["captains"][0]
        who = next(m for m in s["squad"] + [x["in"] for x in s["best"]["moves"]] if m["name"] == first["name"])
        check(first["captained"] == own.get(who["element"], 0), "captain count on the page")
        check(abs(s["league"]["differs"] - sum(1 - sum(e in q for t, q in m.squads.items() if t != m.me) / (len(m.squads) - 1)
                                               for e in s["line_up"]["xi"])) < 0.051, "how unlike the rest the eleven is")
        # another seed must agree that the plan improves the chance
        n = L.Month(ctx, league, files, seed=L.SEED + 1)
        pairs = [(x["out"]["element"], x["in"]["element"]) for x in s["best"]["moves"]]
        change, error = n.better(n.judge(P.after_moves(ctx, pairs)), n.judge(ids))
        check(change > 2 * error, f"the plan still helps on another draw: {change:.2%} +/- {error:.2%}")
    return True


# ------------------------------------------------------------------ backtest

def test_backtest_scoring() -> None:
    pos = {**dict.fromkeys((1, 2), "GK"), **dict.fromkeys(range(3, 8), "DEF"),
           **dict.fromkeys(range(8, 13), "MID"), **dict.fromkeys(range(13, 16), "FWD")}
    line = {"xi": [1, 3, 4, 5, 8, 9, 10, 11, 13, 14, 15], "bench": [2, 12, 6, 7], "captain": 15, "vice": 14}

    def got(absent=(), chip=None):          # everyone who plays scores his own number
        on = {(e, 1): 0 if e in absent else 90 for e in pos}
        return B.score(line, 1, {(e, 1): e if m else 0 for (e, _), m in on.items()}, on, pos, chip)
    check(got() == 93 + 15, "captain doubled")
    check(got({15}) == 93 - 15 + 12 + 14, "captain absent: vice doubled, first substitute on")
    check(got({5}) == 93 - 5 + 6 + 15, "a third defender can only be replaced by a defender")
    check(got({1, 2}) == 93 - 1 + 15, "no keeper left: nobody replaces him")
    check(got(chip="3xc") == 93 + 30 and got(chip="bboost") == 93 + 27 + 15, "Triple Captain and Bench Boost")


# -------------------------------------------------------------------- replay

GW18_TEAM = {"gameweek": 18, "bank": 0.5, "free_transfers": 2, "players": [
    {"name": n, "element": e, "sell": s} for n, e, s in (
        ("Raya", 1, 6.1), ("Kinsky", 496, 4.4), ("Maatsen", 36, 4.4), ("Van Hecke", 112, 5.0),
        ("De Cuyper", 115, 5.8), ("Thomas", 173, 3.9), ("Murillo", 472, 5.5), ("Rogers", 40, 8.0),
        ("Gomez", 127, 5.1), ("B.Fernandes", 426, 11.6), ("Barnes", 453, 6.5), ("Enciso", 591, 5.5),
        ("N.Jackson", 166, 6.8), ("Barry", 249, 5.6), ("Haaland", 411, 15.7))]}


def test_replay() -> bool:
    files = P.projection_files(until="2026-12-28")
    if [f.stem for f in files[:3]] != ["2026-12-28", "2026-12-22", "2026-12-18"]:
        print("  projection lists for December 2026 not here: replay skipped")
        return False
    ctx = P.build_context(files, json.loads(json.dumps(GW18_TEAM)), as_of=17)
    p = ctx.players
    named = p.reset_index().set_index("name")["index"]
    for name, want in (("Bogle", (2, 6, 7)), ("Maatsen", (9, 5, 20)), ("Haaland", (8, 4, 17)),
                       ("B.Fernandes", (1, 1, 15)), ("Rogers", (17, 5, 1)), ("Murillo", (1, 1, 6))):
        got = tuple(int(x) for x in p.loc[named[name], ["drop", "agg", "tick"]])
        check(got == want, f"GW18 {name}: {got} v {want}")
    pk = P.packages(ctx)
    top = pk[(pk["k"] == 1) & (pk["status"] == "pass")].iloc[0]
    check(top["moves"] == "Maatsen > Bogle (3)" and near(top["gain"], 2.89) and top["bank"] == 0,
          f"GW18 transfer: {top['moves']} {top['gain']}")
    advice = P.PLANNER / "advice" / "gw18.json"
    if advice.exists():
        s = json.loads(advice.read_text(encoding="utf-8"))
        got = [(m["out"]["name"], m["in"]["name"]) for m in s["best"]["moves"]]
        check(got == [("Maatsen", "Bogle")] and near(s["best"]["gain"], top["gain"], 0.051), "GW18 saved transfer")
        shown = [o for o in s["options"] if o["status"] == "pass"]
        check([o["gain"] for o in shown] == sorted((o["gain"] for o in shown), reverse=True)
              and near(shown[0]["gain"], pk.loc[pk["status"] == "pass", "gain"].max(), 0.051), "GW18 saved options")
    lu = P.line_up(ctx, P.after_moves(ctx, top["pairs"]))
    check(near(lu["total"], 59.46), f"GW18 line-up total {lu['total']:.2f}")
    late = P.build_context(files, json.loads(json.dumps(GW18_TEAM)), as_of=17, plan_gw=19)
    check(late.provisional and late.next_gw == 19 and late.weeks[0] == "gw19", "provisional plan starts at GW19")
    check(not late.players["banned"].any(), "provisional plan carries no ban over the missing gameweek")
    check(late.ticker.at["Arsenal", "run"].split(", ")[:5] == ctx.ticker.at["Arsenal", "run"].split(", ")[1:],
          "provisional ticker drops the missing gameweek")
    try:
        P.build_context(files, None, as_of=17, plan_gw=20)
        check(False, "two missing gameweeks must stop")
    except SystemExit:
        check(True, "two missing gameweeks stop")
    ctx = P.build_context(P.projection_files(until="2026-12-18"), None, as_of=15)
    # The real run also had the day before's list, with cheaper bench players;
    # the extra budget stands in for them. The eleven is the one advised.
    fh = P.free_hit(ctx, 101.7, bench_weight=0)
    eleven = set(ctx.players.loc[fh["xi"], "name"])
    check(eleven == {"Trafford", "De Cuyper", "Hill", "Vuskovic", "Tavernier", "Groß", "Ødegaard",
                     "Gibbs-White", "Haaland", "Evanilson", "Thiago"}, f"GW16 Free Hit eleven {sorted(eleven)}")
    check(near(fh["total"], 70.31, 0.011) and ctx.players.at[fh["captain"], "name"] == "Haaland",
          f"GW16 Free Hit total {fh['total']:.2f}")
    return True


if __name__ == "__main__":
    for test in (test_reading, test_bans, test_captain, test_choices, test_ticker_weights, test_pages,
                 test_planner_page, test_league_rules, test_league, test_chips, test_review,
                 test_backtest_scoring, test_replay):
        print(test.__name__)
        test()
    if failures:
        raise SystemExit(f"{len(failures)} of {count} checks FAILED")
    print(f"All checks passed ({count})")
