"""Build the planner's page: this gameweek's advice and why, plus past advice.

Two steps, so the page can be rebuilt without the projection lists:

1. ``planner.py``'s answer is saved to ``planner/advice/gw<N>.json``. This
   needs the projections, which git ignores.
2. ``planner.html`` is drawn from those files and ``planner/record.csv``.

The site is public and the projections are a third party's, so no player's
projected points are saved or shown: only which checks passed, and totals. Nor
is any rival named: the league section holds counts and chances.

    python build_planner.py                          # both steps
    python build_planner.py --rest "Haaland=0.2"
    python build_planner.py --page-only              # step 2 alone
    python build_planner.py --plan-gw 19             # provisional: GW18 not on the boards yet
"""

from __future__ import annotations

import argparse
import csv
import json
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

import chips as C
import league as L
import planner as P
import teams as T
from build_shots import EXTRA_CSS
from build_site import CSS, esc
from build_teams import SHORT, _heat

ADVICE = P.PLANNER / "advice"
RECORD = P.PLANNER / "record.csv"
CHECK_NAMES = {"drop": "Board, worst weeks dropped", "agg": "Board, all weeks",
               "tick": "Fixtures, next six", "proj": "Projected points, next three"}
POS_NAMES = {"GK": "Goalkeeper", "DEF": "Defenders", "MID": "Midfielders", "FWD": "Forwards"}
SHOWN = {"pass": 6, "funded": 3}      # how many options of each kind the page lists


# --------------------------------------------------------------- the snapshot

def deadline(gw: int) -> str:
    """90 minutes before the first kick-off on the fixture list."""
    f = pd.read_csv(T.FIXTURE_LIST).dropna(subset=["Home", "Away"])
    f = f[f["Wk"].astype(int) == gw]
    first = pd.to_datetime(f["Date"] + " " + f["Time"]).min()
    return (first - timedelta(minutes=90)).isoformat(timespec="minutes")


def snapshot(ctx: P.Context, listed: str, race: dict | None = None) -> dict:
    """The advice as plain data. Never a player's projection: see the top.

    With ``race`` (``league.advise``) the transfer and captain are the ones that
    give the best chance of a monthly prize, among those passing the rule that
    cost next to nothing in projected points.
    """
    p = ctx.players
    fx = T.ticker(ctx.next_gw - 1)
    fx = fx[fx["gw"] < ctx.next_gw + P.TICKER_WEEKS]

    def run(club: str, side: str) -> list:
        return [[int(r.gw), r.opponent, r.venue, int(ctx.ranks.at[r.opponent, side])]
                for r in fx[fx["team"] == club].itertuples()]

    def place(e: int, col: str):
        return None if pd.isna(p.at[e, col]) else int(p.at[e, col])

    def person(e: int) -> dict:
        behind = p.at[e, "pos"] in ("GK", "DEF")
        return {"element": int(e), "name": p.at[e, "name"], "club": p.at[e, "club"], "pos": p.at[e, "pos"],
                "drop": place(e, "drop"), "agg": place(e, "agg"), "tick": place(e, "tick"),
                "banned": bool(p.at[e, "banned"]), "booking_risk": bool(p.at[e, "booking_risk"]),
                "run": run(p.at[e, "club"], "attack" if behind else "defence")}

    chance = {o["pairs"]: o for o in race["options"]} if race else {}

    def option(r) -> dict:
        return {**({"change": round(100 * chance[r.pairs]["change"], 1), "too_costly": not r.near} if race else {}),
                "status": r.status, "gain": round(float(r.gain), 1), "bank": float(r.bank),
                "moves": [{"out": person(o), "in": person(i), "checks": P.checks(ctx, o, i)}
                          for o, i in r.pairs]}

    pk = P.packages(ctx)
    if race:
        most = race["on_points"]["gain"] if race["on_points"] else 0
        pk = pk.assign(order=[chance[x]["change"] for x in pk["pairs"]],
                       near=(pk["status"] != "pass") | ((pk["gain"] > 0) & (pk["gain"] >= most - L.GIVE - 1e-9)))
        pk = pk.sort_values(["near", "order"], ascending=False)
    options, seen = [], set()
    for status, n in SHOWN.items():
        for r in pk[(pk["status"] == status) & ((pk["gain"] > 0) | (race is not None))].itertuples():
            key = (frozenset(o for o, _ in r.pairs), frozenset(i for _, i in r.pairs))
            if n and key not in seen:       # the same players paired the other way round
                seen.add(key)
                options.append(option(r))
                n -= 1
    good = pk[(pk["status"] == "pass") & (pk["gain"] > 0) & (pk["k"] == 1)]
    # A provisional plan makes no call: it lists the options and keeps the team.
    best = None if ctx.provisional else next(good.itertuples(), None)
    if race and not ctx.provisional:
        best = next((r for r in pk.itertuples() if race["pick"] and r.pairs == race["pick"]["pairs"]), None)
    captain = race["captain"] if race and not ctx.provisional else None
    lu = P.line_up(ctx, P.after_moves(ctx, best.pairs) if best else list(ctx.squad), captain=captain)
    nxt = ctx.weeks[0]
    pair = [e for e, _ in lu["armband"][:2]]
    lead, rival = sorted(pair, key=lambda e: -p.at[e, nxt])
    return {
        "gameweek": ctx.next_gw, "boards_to": ctx.last_gw, "provisional": ctx.provisional, "deadline": deadline(ctx.next_gw),
        "projections_dated": listed, "free_transfers": ctx.free_transfers, "bank": ctx.bank,
        **({"league": league_part(ctx, race, lu)} if race and not ctx.provisional else {}),
        "best": option(best) if best else None, "options": options,
        "line_up": {
            "xi": [int(e) for e in lu["xi"]], "bench": [int(e) for e in lu["bench"]],
            "captain": int(lu["captain"]), "vice": int(lu["vice"]), "total": round(float(lu["total"]), 1),
            "total_unchanged": round(float(P.line_up(ctx, list(ctx.squad))["total"]), 1),
            "lead": p.at[lead, "name"], "rival": p.at[rival, "name"],
            "rest_break_even": round(float(P.break_even_rest(p.at[lead, nxt], p.at[rival, nxt])), 2)},
        "squad": [person(e) for e in ctx.squad],
        "ticker": [{"club": c, "att_pos": int(r["att_pos"]), "def_pos": int(r["def_pos"]),
                    "run": run(c, "defence")} for c, r in ctx.ticker.sort_values("att_pos").iterrows()]}


def league_part(ctx: P.Context, race: dict, lu: dict) -> dict:
    """The race for the month in counts and rounded chances: no team or manager is named."""
    names, owned = ctx.players["name"], race["owned"]
    raw = P.latest_rows(P.load_fpl(ctx.last_gw))

    def pct(x: float) -> int:
        return round(100 * x)

    mine = set(lu["xi"]) | set(lu["bench"])
    missing = [(e, n) for e, n in owned.most_common() if e not in mine][:6]
    alone = race["on_points"]
    return {
        "month": race["month"], "weeks": race["weeks"], "left": len(race["left"]), "teams": race["teams"],
        "points": race["points"], "place": race["place"], "gap_to_third": race["gap_to_third"],
        "even": pct(race["even"]), "chance": pct(race["base"]["top"]),
        "chance_after": pct(race["extra"][0]), "extra": {str(x): pct(v) for x, v in race["extra"].items() if x},
        "chips": race["chips"]["mine"], "play_chip": race["chips"]["play"], "expiring": race["chips"]["expiring"],
        "differs": round(race["differs"], 1),
        "points_pick": None if alone is race["pick"] or alone is None else [[names[o], names[i]] for o, i in alone["pairs"]],
        "captains": [{"name": names[c["element"]], "change": round(100 * c["change"], 1),
                      "captained": int(race["captained"].get(c["element"], 0))} for c in race["captains"]],
        "yours": sorted(({"name": names[e], "owned": int(owned.get(e, 0))} for e in lu["xi"]),
                        key=lambda x: x["owned"]),
        "theirs": [{"name": names[e] if e in names.index else raw.at[e, "full_name"].replace("_", " ").title(),
                    "owned": int(n)} for e, n in missing]}


# ------------------------------------------------------------------- the page

PAGE_CSS = """
.call { font-size: 20px; font-weight: 700; margin: 0 0 4px; }
.call .arrow { color: var(--muted); font-weight: 400; }
.facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(135px, 1fr));
  gap: 10px; margin: 14px 0 4px; }
.facts div { border: 1px solid var(--border); border-radius: 8px; padding: 9px 11px; }
.facts span { display: block; color: var(--muted); font-size: 12px; }
.facts b { font-size: 16px; }
.pitch { background: #14733f; border-radius: 10px; padding: 14px 6px; margin: 10px 0; }
.line { display: flex; justify-content: center; gap: 6px; margin: 0 0 10px; }
.line:last-child { margin-bottom: 0; }
.shirt { flex: 0 1 112px; min-width: 0; background: #fff; color: #1c2733;
  border-radius: 7px; padding: 6px 3px; text-align: center; font-size: 12px; }
.shirt b { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.shirt small { color: #5f6b76; }
.shirt.arm { background: #38003c; color: #fff; }
.shirt.arm small { color: #00ff85; }
.shirt.new { box-shadow: 0 0 0 3px #00ff85; }
td.fx { text-align: center; font-size: 12px; font-weight: 600; }
td.wrapcell { white-space: normal; }
@media (max-width: 600px) { th, td { padding: 6px 5px; } table { font-size: 13px; }
  th { font-size: 11px; letter-spacing: 0; } }
.flag { color: #b3372f; font-size: 12px; font-weight: 600; }
.banner a { color: var(--accent2); }
@media (prefers-color-scheme: dark) { .flag { color: #ef7a72; } }
"""


def move_text(o: dict) -> str:
    return " + ".join(f'{esc(m["out"]["name"])} <span class="arrow">&rarr;</span> {esc(m["in"]["name"])}'
                      for m in o["moves"])


def place_text(v) -> str:
    return "&ndash;" if v is None else str(v)


def checks_table(m: dict) -> str:
    a, b = m["out"], m["in"]
    rows = []
    for k, label in CHECK_NAMES.items():
        if k not in m["checks"]:
            continue
        ok = m["checks"][k]
        if k == "proj":
            vals = "<td>&ndash;</td><td>" + ("higher" if ok else "not higher") + "</td>"
        else:
            vals = f"<td>{place_text(a[k])}</td><td>{place_text(b[k])}</td>"
        rows.append(f'<tr data-check="{k}"><td class="wrapcell">{label}</td>{vals}<td class="{"yes" if ok else "no"}">'
                    f'{"&#10003;" if ok else "&#10007;"}</td></tr>')
    return (f'<div class="tablewrap"><table><thead><tr><th>Check</th><th>{esc(a["name"])}</th>'
            f'<th>{esc(b["name"])}</th><th>For?</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def fixture_cells(run: list, weeks: range) -> str:
    out = []
    for g in weeks:
        games = [r for r in run if r[0] == g]
        if not games:
            out.append('<td class="fx">&mdash;</td>')
            continue
        text = "<br>".join(f"{SHORT[o]} {v}" for _, o, v, _ in games)
        out.append(f'<td class="fx" style="{_heat(sum(r[3] for r in games) / len(games))}">{text}</td>')
    return "".join(out)


def pitch(s: dict, who: dict, new: set) -> str:
    lu, gw = s["line_up"], s["gameweek"]

    def shirt(e: int) -> str:
        m = who[e]
        tag = " (C)" if e == lu["captain"] else " (V)" if e == lu["vice"] else ""
        opp = ", ".join(f"{SHORT[o]} {v}" for g, o, v, _ in m["run"] if g == gw) or "no match"
        cls = "shirt" + (" arm" if tag else "") + (" new" if e in new else "")
        return f'<div class="{cls}"><b title="{esc(m["name"])}">{esc(m["name"])}</b><small>{opp}{tag}</small></div>'

    lines = "".join('<div class="line">' + "".join(shirt(e) for e in lu["xi"] if who[e]["pos"] == k) + "</div>"
                    for k in POS_NAMES)
    bench = ", ".join(esc(who[e]["name"]) for e in lu["bench"])
    return f'<div class="pitch">{lines}</div><p class="note"><b>Bench, in order:</b> {bench}</p>'


def league_html(g: dict) -> str:
    """The monthly race: where you stand, what moves the chance, who the others own."""
    rivals = g["teams"] - 1
    if g["left"] == len(g["weeks"]):
        now = f'{g["month"]} is gameweeks {g["weeks"][0]} to {g["weeks"][-1]}, and all {g["teams"]} teams start level'
        now += (f', though {g["expiring"]} of your rivals still hold a chip that they must play in gameweek '
                f'{g["weeks"][0]} or lose.' if g.get("expiring") else ".")
    else:
        gap = f'{g["gap_to_third"]} points behind 3rd' if g["gap_to_third"] > 0 else "in the top 3"
        now = (f'{g["month"]}: you have {g["points"]} points and are {g["place"]} of {g["teams"]}, {gap}, '
               f'with {g["left"]} gameweek{"s" if g["left"] > 1 else ""} to play.')
    facts = [("Even share of a top 3", f'{g["even"]}%'), ("If you change nothing", f'about {g["chance"]}%'),
             ("After this plan", f'about {g["chance_after"]}%')]
    extra = "".join(f'<tr><td>+{x} points</td><td class="num">about {v}%</td></tr>' for x, v in g["extra"].items())
    caps = "".join(f'<tr><td>{esc(c["name"])}</td><td class="num">{c["captained"]}</td><td class="num">'
                   f'{"&ndash;" if i == 0 else format(c["change"], "+.1f")}</td></tr>' for i, c in enumerate(g["captains"]))

    def who(items):
        return ", ".join(f'{esc(x["name"])} ({x["owned"]})' for x in items)

    if g["chips"]:
        held = ", ".join(C.NAMES[c] for c in g["chips"])
        chips = f'You have: {held}. {"<b>The rule says play one this week.</b>" if g["play_chip"] else "The rule says save them this week."}'
    else:
        chips = "You have none left" + (f' until the new set of four arrives in gameweek {L.HALVES[0] + 1}.'
                                        if g["weeks"][0] <= L.HALVES[0] else ".")
    alone = (" Choosing on projected points alone would give " +
             ("the same move." if not g["points_pick"] else
              " + ".join(f"{esc(a)} &rarr; {esc(b)}" for a, b in g["points_pick"]) + "."))

    return f"""
<section id="race"><h2>The race for {g["month"]}'s prizes</h2>
<p class="note">{now} The aim is the <b>top 3</b>. These chances come from playing the month out 20,000 times against
the {rivals} other squads as they stand, with the chips they have left and none of yours. Use them to compare choices,
not as a forecast.{alone}</p>
<div class="facts">{"".join(f"<div><span>{a}</span><b>{b}</b></div>" for a, b in facts)}</div>
<p class="note"><b>Chips.</b> {chips} The rule: play one a week in the <b>last {C.FINISH} weeks of a month</b> while you are
<b>within {C.WITHIN} points of 3rd</b>, above or below. Otherwise save them. In May, use what is left.</p>
<p class="note"><b>Captain.</b> How many of the {rivals} rivals captained him last week, and what giving him the
armband would do to your top-3 chance, in percentage points.</p>
<div class="tablewrap"><table><thead><tr><th>Captain</th><th class="num">Rivals</th><th class="num">Chance</th></tr></thead>
<tbody>{caps}</tbody></table></div>
<p class="note"><b>Where you differ.</b> Your eleven has {g["differs"]:.1f} players the average rival lacks. So far this season
teams at about 6.5 have made the top 3 most often. Rivals owning each of your eleven, fewest first: {who(g["yours"])}.</p>
<p class="note"><b>What can hurt you.</b> The most-owned players you don't have: {who(g["theirs"])}.</p>
<details><summary>What a chip month could do</summary>
<p class="note">Your top-3 chance if you found this many extra points in the month, for instance from chips.
Each extra ten is worth more than the last, which is the case for playing several chips in one month.</p>
<div class="tablewrap"><table><thead><tr><th>Extra points</th><th class="num">Top 3</th></tr></thead><tbody>{extra}</tbody>
</table></div></details></section>"""


def advice_html(s: dict, advised: str) -> str:
    best, lu, gw = s["best"], s["line_up"], s["gameweek"]
    who = {m["element"]: m for m in s["squad"]}
    new = set()
    if best:
        for m in best["moves"]:
            who[m["in"]["element"]] = m["in"]
            new.add(m["in"]["element"])
    weeks = range(gw, gw + P.TICKER_WEEKS)
    heads = "".join(f'<th>GW{g}</th>' for g in weeks)
    due = pd.Timestamp(s["deadline"])

    provisional = (f'<p class="note"><span class="flag">Provisional.</span> Gameweek {gw - 1} is not on the '
                   f'boards yet, so its form, new injuries and new bans are missing. This plan will be replaced.</p>'
                   if s.get("provisional") else "")
    if best:
        why = ("The best chance of a top 3, among the moves that pass your rule and cost no more than half a projected point."
               if s.get("league") else "The best single transfer that passes your rule.")
        call = (f'<p class="call">{move_text(best)}</p><p class="note">{why}</p>' + "".join(checks_table(m) for m in best["moves"]) +
                '<p class="note">The first three rows are places, so lower is better.</p>')
    elif s.get("provisional"):
        call = (f'<p class="call">No transfer yet</p><p class="note">The call waits for the GW{gw - 1} data. '
                'The options so far are listed below.</p>')
    else:
        call = '<p class="call">No transfer</p><p class="note">Nothing affordable passes your rule, gains points and keeps up your chance.</p>'
    captain = esc(who[lu["captain"]]["name"])
    by = "projections" if not s.get("league") or captain == esc(s["league"]["captains"][0]["name"]) else "top-3 chance"
    facts = [(f"Captain, on {by}", captain), ("Vice-captain", esc(who[lu["vice"]]["name"])),
             ("Gain over three weeks", f'{best["gain"]:+.1f} pts' if best else "&ndash;"),
             ("Team's projected total", f'{lu["total"]:.1f} pts'),
             ("Free transfers", s["free_transfers"]), ("Bank before", f'£{s["bank"]:.1f}m')]
    fact_html = "".join(f"<div><span>{a}</span><b>{b}</b></div>" for a, b in facts)
    armband = (f'<p class="note"><b>The armband:</b> on projections alone {esc(lu["lead"])} leads '
               f'{esc(lu["rival"])}. {esc(lu["rival"])} is the better captain if the chance of '
               f'{esc(lu["lead"])} being rested is more than <b>{lu["rest_break_even"]:.0%}</b>.</p>')
    if advised:
        armband += f'<p class="note"><b>The advice given:</b> {esc(advised)}.</p>'

    unchanged = f', against {lu["total_unchanged"]:.1f} with no transfer' if best else ""

    def chance_cell(o: dict) -> str:
        return f'<td class="num">{o["change"]:+.1f}</td>' if s.get("league") else ""

    rows = "".join(
        f'<tr data-status="{o["status"]}"><td class="wrapcell">{move_text(o)}'
        f'{"" if o["status"] == "pass" else "<br><span class=sub2>judgement call</span>"}'
        f'{"<br><span class=sub2>too costly</span>" if o.get("too_costly") else ""}</td>'
        f'<td>{" + ".join(str(sum(m["checks"].values())) + "/" + str(len(m["checks"])) for m in o["moves"])}</td>'
        f'{chance_cell(o)}<td class="num">{o["gain"]:+.1f}</td><td class="num">£{o["bank"]:.1f}m</td>'
        f'</tr>' for o in s["options"])
    options = (f'<div class="tablewrap"><table><thead><tr><th>Transfers</th><th>Checks</th>'
               f'{"<th class=num>Top 3</th>" if s.get("league") else ""}<th class="num">Gain</th>'
               f'<th class="num">Bank</th></tr></thead><tbody>{rows}</tbody></table></div>'
               if rows else '<p class="note">None affordable.</p>')

    squad = []
    for k in POS_NAMES:
        for m in (x for x in s["squad"] if x["pos"] == k):
            flag = "banned" if m["banned"] else "one booking from a ban" if m["booking_risk"] else ""
            squad.append(f'<tr data-element="{m["element"]}"><td><b>{esc(m["name"])}</b> <span class="sub2">{k}</span>'
                         f'{f"<br><span class=flag>{flag}</span>" if flag else ""}</td>'
                         f'<td class="num">{place_text(m["drop"])}</td><td class="num">{place_text(m["agg"])}</td>'
                         f'<td class="num">{m["tick"]}</td>{fixture_cells(m["run"], weeks)}</tr>')
    clubs = "".join(f'<tr data-club="{esc(t["club"])}"><td><b>{esc(t["club"])}</b></td><td class="num">{t["att_pos"]}</td>'
                    f'<td class="num">{t["def_pos"]}</td>{fixture_cells(t["run"], weeks)}</tr>' for t in s["ticker"])
    return f"""
<section><h2>Gameweek {gw}: the transfer</h2>
<p class="note">Deadline {due:%A} {due.day} {due:%B, %H:%M} by the fixture list. Boards to GW{s["boards_to"]};
projections dated {esc(s["projections_dated"])}.</p>
{provisional}{call}<div class="facts">{fact_html}</div></section>
<section><h2>Gameweek {gw}: the team</h2>
{pitch(s, who, new)}{'<p class="note">The green outline is the new player.</p>' if new else ''}{armband}
<p class="note">Projected total {lu["total"]:.1f} with the captain doubled{unchanged}.</p></section>
{league_html(s["league"]) if s.get("league") else ""}
<section><h2>Gameweek {gw}: the other options</h2>
<p class="note">{"<b>Top 3</b> is the change in your chance, in percentage points. A move marked <b>too costly</b> gives up more than half a projected point for it. " if s.get("league") else ""}Gain is
in points over the next three gameweeks. A <b>judgement call</b> has one move a check short, which
helps pay for the others.</p>{options}</section>
<section><h2>Gameweek {gw}: your squad{" before the transfer" if best else ""}</h2>
<p class="note"><b>Drop</b> and <b>All</b> are places on the player boards, with the worst weeks dropped and with
all weeks counted. Defenders are placed among defenders, the rest among everyone. <b>Fixtures</b> is the club's place on the
weighted ticker, 1 for the kindest run. Green is an easier opponent, red a harder one.</p>
<div class="tablewrap"><table><thead><tr><th>Player</th><th class="num">Drop</th><th class="num">All</th>
<th class="num">Fixtures</th>{heads}</tr></thead><tbody>{"".join(squad)}</tbody></table></div>
<details><summary>All 20 clubs' fixtures</summary><p class="note">Places for attackers and for defenders;
the colours are for attackers.</p><div class="tablewrap"><table><thead><tr><th>Club</th><th class="num">Att</th>
<th class="num">Def</th>{heads}</tr></thead><tbody>{clubs}</tbody></table></div></details></section>"""


def build(out: Path) -> None:
    shots = sorted((json.loads(f.read_text(encoding="utf-8")) for f in ADVICE.glob("gw*.json")),
                   key=lambda s: -s["gameweek"])
    if not shots:
        raise SystemExit(f"No advice saved in {ADVICE}: run without --page-only first.")
    with open(RECORD, encoding="utf-8", newline="") as f:
        record = sorted(csv.DictReader(f), key=lambda r: -int(r["gw"]))
    latest, older = shots[0], shots[1:]
    def beside(r: dict) -> str:         # what points alone would have picked, to compare by May
        return f'<br><span class="sub2">Transfer on points alone: {esc(r["on_points"])}</span>' if r["on_points"] else ""

    rec = "".join(f'<tr><td><b>GW{r["gw"]}</b></td><td class="wrapcell">{esc(r["advice"])}{beside(r)}</td>'
                  f'<td class="wrapcell">{esc(r["result"])}</td></tr>' for r in record)
    advised = {int(r["gw"]): r["advice"] for r in record}
    past = "".join(f'<details><summary>Gameweek {s["gameweek"]} in full</summary>{advice_html(s, advised.get(s["gameweek"], ""))}</details>'
                   for s in older)
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>FPL — the weekly planner</title>
<style>{CSS}{EXTRA_CSS}{PAGE_CSS}</style></head><body><div class="wrap">
<header><h1>The weekly planner</h1>
<p class="sub">Which transfer to make, who to captain and who to start, and why.</p></header>
<div class="banner">Latest plan: <b>gameweek {latest["gameweek"]}{" (provisional)" if latest.get("provisional") else ""}</b>.
<a href="shots.html">Player board &rarr;</a> <a href="defcon.html">Defcon board &rarr;</a>
<a href="teams.html">Team board &rarr;</a> <a href="brown_review.html">The Aaron Brown review &rarr;</a></div>
<section id="record"><h2>The advice, week by week</h2>
<div class="tablewrap"><table><thead><tr><th>Week</th><th>Advice</th><th>Result</th></tr></thead>
<tbody>{rec}</tbody></table></div></section>
{advice_html(latest, advised.get(latest["gameweek"], ""))}
{f'<section><h2>Earlier plans</h2>{past}</section>' if past else ''}
<section><h2>How it decides</h2><ul>
<li>A transfer needs <b>3 of 4 checks</b>: the player board two ways, the fixtures and the projected points.
A goalkeeper needs both the fixtures and the projection. A tie does not count.</li>
<li>A new player must be in the top {P.BOARD_TOP} of a board (goalkeepers aside), have played {P.MIN_RECENT_MINUTES}+ of the last 270 minutes
and not be banned.</li>
<li>Fixtures cover the next six gameweeks, the nearest counting most (6, 5, 4, 3, 2, 1).</li>
<li>The league decides between moves that pass: the one with the best chance of a <b>top 3 this month</b>, so long as it
gives up no more than {L.GIVE} projected points over three weeks. If several are level, the one passing most checks.</li>
<li>Captain and line-up are for one week, so there the projections lead. Another captain needs a clearly better top-3
chance and a projection within {L.CAPTAIN_GIVE} of the best. That limit comes off in a month's last week if you are more
than {L.BEHIND} points behind 3rd with no chip to play, when there is nothing to lose.</li>
<li><b>Chips</b> wait for the last {C.FINISH} weeks of a month in which you are within {C.WITHIN} points of 3rd.</li>
<li>Injuries and likely rests are not in here: check the news before the deadline.</li></ul>
<p class="note">Projected points come from an outside tool, so its player figures are not shown.</p></section>
<footer>Built {date.today().isoformat()}</footer>
</div></body></html>
"""
    out.write_text(page, encoding="utf-8")
    print(f"wrote {out}: GW{latest['gameweek']} in full, {len(record)} weeks on the record")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--page-only", action="store_true", help="redraw the page from the saved advice")
    ap.add_argument("--rest", action="append", default=[], metavar="NAME=CHANCE", help="as in planner.py")
    ap.add_argument("--plan-gw", type=int, help="as in planner.py")
    ap.add_argument("--out", type=Path, default=P.HERE / "planner.html")
    a = ap.parse_args()
    if not a.page_only:
        team = json.loads((P.PLANNER / "my_team.json").read_text(encoding="utf-8"))
        P.apply_rests(team, a.rest)
        files = P.projection_files()
        ctx = P.build_context(files, team, plan_gw=a.plan_gw)
        if team.get("gameweek") != ctx.next_gw:
            raise SystemExit(f"my_team.json is for GW{team.get('gameweek')}, the boards are ready for "
                             f"GW{ctx.next_gw}: update one of them first.")
        race = L.advise(ctx, L.load(), files, P.packages(ctx)) if L.available() and not ctx.provisional else None
        if race is None:
            print("no league files: the advice leaves the monthly race out")
        ADVICE.mkdir(exist_ok=True)
        path = ADVICE / f"gw{ctx.next_gw}.json"
        path.write_text(json.dumps(snapshot(ctx, files[0].stem, race), ensure_ascii=False) + "\n",
                        encoding="utf-8")
        print(f"wrote {path}")
    build(a.out)


if __name__ == "__main__":
    main()
