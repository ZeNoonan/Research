"""A weekly spot check: one club drawn at random, its inputs checked by hand.

Every pick rests on numbers the code builds from scraped and typed-in data:
each club's turnover margin in its last match (LGT), its season-to-date covers
(STDC), and the power ratings. So each week one club is drawn, and you check
its three numbers against their sources, and the arithmetic of its power vote.
The card shows its opponent's turnovers and covers as well, so all five votes
of the match can be added up by hand.
Every draw, and whether you confirmed the check, is logged in
``data/spot_checks.csv`` and shown on the site.

The draw is random but reproducible. It is seeded by the season and round, and
made from the clubs playing that round that have not been drawn yet this
season, so every club comes up in turn before any comes up twice. Rerunning it
gives the same club. Only clubs whose match that round is priced are drawn.

Run::

    python spot_check.py draw --season 2026 --round 5     # draw once, print the card
    python spot_check.py confirm --season 2026 --round 5  # you checked: all agreed
    python spot_check.py confirm --season 2026 --round 5 --mismatch "what differed"
"""

from __future__ import annotations

import argparse
import random
from datetime import date

import pandas as pd

import model
import season_report

LOG_COLUMNS = ["season", "round", "team", "drawn_on", "checked_on", "result", "note"]
AGREED, MISMATCH = "agreed", "mismatch"


def log_path():
    return season_report.DATA_DIR / "spot_checks.csv"


def load_log() -> pd.DataFrame:
    path = log_path()
    if not path.exists():
        return pd.DataFrame(columns=LOG_COLUMNS)
    return pd.read_csv(path, dtype=str).fillna("")


def draw(year: int, rnd: int, today: str | None = None) -> str:
    """The club drawn for a round: drawn the first time, read back after that."""
    log = load_log()
    done = log[(log["season"] == str(year)) & (log["round"] == str(rnd))]
    if len(done):
        return done["team"].iloc[0]
    season = season_report.load_season(year)
    # Only clubs whose match this round is priced: a split round's later
    # fixtures (round 8's two in February) have no card to check yet.
    playing = season[(season["round"] == rnd) & season["line"].notna()]
    clubs = sorted(set(playing["home"]) | set(playing["away"]))
    if not clubs:
        raise ValueError(f"{season_report.season_label(year)} has no priced round {rnd} fixtures")
    drawn = set(log.loc[log["season"] == str(year), "team"])
    pool = [c for c in clubs if c not in drawn] or clubs
    team = random.Random(f"{year}-{rnd}").choice(pool)
    row = {"season": str(year), "round": str(rnd), "team": team,
           "drawn_on": today or date.today().isoformat(),
           "checked_on": "", "result": "", "note": ""}
    pd.concat([log, pd.DataFrame([row])], ignore_index=True).to_csv(log_path(), index=False)
    return team


def confirm(year: int, rnd: int, mismatch: str = "", today: str | None = None) -> None:
    """Record that you checked a round's club: all agreed, or what differed."""
    log = load_log()
    at = (log["season"] == str(year)) & (log["round"] == str(rnd))
    if not at.any():
        raise ValueError(f"no club drawn for {season_report.season_label(year)} round {rnd}")
    log.loc[at, "checked_on"] = today or date.today().isoformat()
    log.loc[at, "result"] = MISMATCH if mismatch else AGREED
    log.loc[at, "note"] = mismatch
    log.to_csv(log_path(), index=False)


def _previous_match(team: str, before: pd.Timestamp, year: int) -> pd.Series | None:
    """A club's last match before a date, from this season or the one before."""
    seasons = [season_report.load_season(y) for y in (year - 1, year)
               if (season_report.DATA_DIR / f"season_{y}.csv").exists()]
    g = pd.concat(seasons, ignore_index=True)
    mine = g[((g["home"] == team) | (g["away"] == team)) & (g["date"] < before)]
    return mine.sort_values("date").iloc[-1] if len(mine) else None


def _inputs(report: pd.DataFrame, m: pd.Series, club: str, year: int) -> dict:
    """One club's turnover and cover inputs for a match, worked out again from
    the season files, beside what the report used. Votes are from its side."""
    side = "home" if m["home"] == club else "away"
    to_club = 1 if side == "home" else -1   # turns a home-view vote into the club's

    prev = _previous_match(club, pd.Timestamp(m["date"]), year)
    last = None
    if prev is not None:
        p_side, p_other = ("home", "away") if prev["home"] == club else ("away", "home")
        own = prev[f"{p_side}_turnovers_conceded"]
        theirs = prev[f"{p_other}_turnovers_conceded"]
        counted = pd.notna(own) and pd.notna(theirs)
        last = {"date": prev["date"].strftime("%Y-%m-%d"), "round": int(prev["round"]),
                "opponent": prev[p_other], "venue": p_side,
                "score": (f"{prev[f'{p_side}_score']}–{prev[f'{p_other}_score']}"
                          if prev["played"] else ""),
                "own": int(own) if counted else None,
                "theirs": int(theirs) if counted else None,
                "lgt": int(own - theirs) if counted else None}

    covers = []
    earlier = report[(report["date"] < m["date"])
                     & ((report["home"] == club) | (report["away"] == club))]
    for r in earlier.itertuples():
        home = r.home == club
        c = model.cover(r.home_score, r.away_score, r.line) * (1 if home else -1)
        played = pd.notna(r.home_score) and pd.notna(r.away_score)
        covers.append({
            "round": int(r.round), "opponent": r.away if home else r.home,
            "venue": "home" if home else "away",
            "line": r.line if home else -r.line,
            "score": (f"{int(r.home_score if home else r.away_score)}–"
                      f"{int(r.away_score if home else r.home_score)}" if played else ""),
            "cover": c})

    lgt, stdc = m[f"{side}_lgt"], m[f"{side}_stdc"]
    turnover = (model.turnover_factor_home(lgt) if side == "home"
                else model.turnover_factor_away(lgt))
    hunger = (model.hunger_factor_home(stdc) if side == "home"
              else model.hunger_factor_away(stdc))
    return {"team": club, "venue": side, "last": last, "lgt": lgt,
            "lgt_vote": turnover * to_club, "covers": covers, "stdc": stdc,
            "stdc_calc": sum(c["cover"] for c in covers), "stdc_vote": hunger * to_club}


def card(year: int, rnd: int, team: str) -> dict:
    """Everything needed to check a club's inputs for one round, from its side.

    Each number is worked out again here from the season files - the turnover
    counts, and the scores against the lines - and set beside what the report
    used, so a disagreement between the two shows up on the card as well. The
    opponent's turnovers and covers are under ``opposition``, from its side.
    """
    report = pd.read_csv(season_report.DATA_DIR / f"report_{year}.csv")
    rows = report[(report["round"] == rnd)
                  & ((report["home"] == team) | (report["away"] == team))]
    if rows.empty:
        raise ValueError(f"{team} has no priced round {rnd} match in the report yet")
    m = rows.iloc[0]
    side, other = ("home", "away") if m["home"] == team else ("away", "home")
    to_team = 1 if side == "home" else -1
    mine = _inputs(report, m, team, year)
    theirs = _inputs(report, m, m[other], year)
    power = model.power_factor(m["home_power"], m["away_power"], m["line"]) * to_team
    # All five votes from the drawn club's side: + for it, - for its opponent.
    five = [mine["lgt_vote"], mine["stdc_vote"], power,
            -theirs["lgt_vote"], -theirs["stdc_vote"]]
    return {
        **mine, "season": year, "round": rnd, "opponent": m[other],
        "date": m["date"], "line": m["line"] * to_team, "home_line": m["line"],
        "home": m["home"], "away": m["away"], "opposition": theirs,
        "home_power": m["home_power"], "away_power": m["away_power"],
        "implied": round(m["away_power"] - m["home_power"], 1),
        "power_vote": power,
        "votes_for": sum(v > 0 for v in five), "votes_against": sum(v < 0 for v in five),
        "system_num": m["system_num"], "system_bet": m["system_bet"],
        "held": bool(m.get("lgt_unknown", False)),
    }


def _vote(v: int, team: str) -> str:
    return f"for {team}" if v > 0 else f"against {team}" if v < 0 else "no vote"


def _turnover_text(k: dict) -> str:
    t, last = k["team"], k["last"]
    if last is None:
        return f"{t}: no previous match, so LGT is 0 by definition"
    if last["lgt"] is None:
        return (f"{t}: round {last['round']} v {last['opponent']} has no turnover "
                f"counts yet - the pick is held back")
    return (f"{t}, round {last['round']} {last['venue']} v {last['opponent']} "
            f"({last['score']}): conceded {t} {last['own']}, {last['opponent']} "
            f"{last['theirs']} -> LGT {last['lgt']:+d} (report {k['lgt']:+.0f}): "
            f"{_vote(k['lgt_vote'], t)}")


def _covers_text(k: dict) -> list[str]:
    t = k["team"]
    out = [f"{t}: STDC {k['stdc_calc']:+d} (report {k['stdc']:+.0f}): "
           f"{_vote(k['stdc_vote'], t)}"]
    for r in k["covers"]:
        out.append(f"     R{r['round']} {r['venue']} v {r['opponent']}: {t} "
                   f"{r['line']:+g}, {r['score'] or 'not played'} -> {r['cover']:+d}")
    return out


def text(c: dict) -> str:
    """The card as plain text, for the terminal."""
    t, opp = c["team"], c["opposition"]
    out = [f"{season_report.season_label(c['season'])} round {c['round']}: {t} "
           f"({c['venue']} v {c['opponent']}, {c['date']}), line {t} {c['line']:+g}", "",
           "1. Turnovers in the last match",
           f"   {_turnover_text(c)}", f"   {_turnover_text(opp)}",
           "2. Covers so far"]
    out += [f"   {line}" for line in _covers_text(c) + _covers_text(opp)]
    out.append(f"3. Power: {c['home']} {c['home_power']:.1f}, {c['away']} "
               f"{c['away_power']:.1f}; away - home = {c['implied']:+.1f}; line "
               f"{c['home_line']:+g}: {_vote(c['power_vote'], t)}")
    out.append(f"\n{c['votes_for']} vote(s) for {t}, {c['votes_against']} for "
               f"{c['opponent']}: System # {c['system_num']:+.0f}"
               + (f", bet {c['system_bet']}" if isinstance(c["system_bet"], str) else ""))
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=("draw", "confirm"))
    ap.add_argument("--season", type=int, required=True, help="season start year")
    ap.add_argument("--round", type=int, required=True)
    ap.add_argument("--mismatch", default="", help="confirm: what differed, if anything")
    args = ap.parse_args()
    if args.action == "draw":
        team = draw(args.season, args.round)
        print(text(card(args.season, args.round, team)))
    else:
        confirm(args.season, args.round, args.mismatch)
        print(f"round {args.round}: {MISMATCH if args.mismatch else AGREED}")


if __name__ == "__main__":
    main()
