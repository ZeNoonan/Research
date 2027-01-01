"""Replay August to December with the weekly planner's rules.

Starts every team in the mini-league from its real GW1 squad and lets the rules
make the transfers, line-up and captain, each week knowing only what was known
at that deadline. Each team plays its real chips in its real weeks, so chips do
not blur the comparison. All the teams, not just one, because one team's season
is mostly luck.

There are no saved projections before December, so a stand-in takes their place:
a small regression fitted on 2025-26 only (price, minutes, points and xGI so far,
opponent, venue). It is weaker than the real tool, so compare the rules with each
other more than with the real managers, who also had team news.

Not modelled: points hits, injuries before they show up as missed minutes.

    python planner_backtest.py            # about 13 minutes on four cores
    python planner_backtest.py --quick    # one transfer a week, about two minutes

Needs the league_*.csv files, which are not in the repo. Prints totals only.
"""

from __future__ import annotations

import argparse
import copy
from multiprocessing import Pool

import numpy as np
import pandas as pd

import league as L
import planner as P
import teams as T

MONTHS = {"August": [1, 2], "September": [3, 4, 5], "October": [6, 7, 8, 9],
          "November": [10, 11, 12], "December": [13, 14, 15, 16, 17, 18]}
LAST = 18
RIDGE = 30.0
MAX_FREE = 5
POS = {**P.FPL_POS, "DEF": "DEF", "MID": "MID", "FWD": "FWD"}
RULES = {                                     # name -> settings of ``play``
    "no transfers": {"mode": "hold"},
    "your rule": {},
    "with the league": {"mode": "league"},
    "one a week: your rule": {"most": 1},
    "one a week: projections only": {"most": 1, "mode": "projections"},
    "one a week: 2 of 4": {"most": 1, "need": 2},
    "one a week: 4 of 4": {"most": 1, "need": 4},
    "one a week: any that pass": {"most": 1, "mode": "any"},
}
SLOW = ("your rule", "with the league")


# ------------------------------------------------------ stand-in projections

def tidy(raw: pd.DataFrame, col: str) -> pd.DataFrame:
    r = raw.assign(pos=raw[col].map(POS)).dropna(subset=["pos"]).copy()
    r["home"] = r["was_home"].astype(str).str.lower() == "true"
    r["side"] = np.where(r["home"], "h", "a")
    r["gf"] = np.where(r["home"], r["team_h_score"], r["team_a_score"])
    r["ga"] = np.where(r["home"], r["team_a_score"], r["team_h_score"])
    r["xgi"] = r["expected_goals"].astype(float) + r["expected_assists"].astype(float)
    return r


def side_clubs(r: pd.DataFrame) -> pd.Series:
    return r.groupby(["fixture", "side"])["team"].agg(lambda s: s.mode()[0])


def club_form(r: pd.DataFrame, last: int) -> tuple[dict, dict]:
    """Goals for and against to date, 1 = average, pulled in by five average games."""
    g = r[r["round"] <= last].drop_duplicates(["fixture", "side"])[["fixture", "side", "gf", "ga"]]
    g = g.join(side_clubs(r[r["round"] <= last]).rename("club"), on=["fixture", "side"])
    mean, a = g["gf"].mean(), g.groupby("club").agg(n=("gf", "size"), gf=("gf", "sum"), ga=("ga", "sum"))
    return tuple(((a[c] + 5 * mean) / (a["n"] + 5) / mean).to_dict() for c in ("gf", "ga"))


def form(r: pd.DataFrame, last: int, price: pd.Series) -> pd.DataFrame:
    h = r[r["round"] <= last]
    a = h.groupby("element").agg(n=("minutes", lambda m: (m > 0).sum()), p=("total_points", "sum"), x=("xgi", "sum"))
    f = pd.DataFrame({"price": price / 10}).join(a).fillna(0)
    for name, k in (("m1", 1), ("m3", 3), ("ms", last)):
        mins = h[h["round"] > last - k].groupby("element")["minutes"].sum()
        f[name] = mins.reindex(f.index).fillna(0) / (90 * max(min(k, last), 1))
    f["ppm"], f["xpm"] = f["p"] / (f["n"] + 4), f["x"] / (f["n"] + 4)
    return f


def features(f: pd.DataFrame, attack, defence, home) -> pd.DataFrame:
    x = f[["price", "m1", "m3", "ms", "ppm", "xpm"]].assign(one=1.0, home=home, attack=attack, defence=defence)
    for c in ("price", "ppm", "attack", "defence", "home"):      # they matter only if he plays
        x[f"{c}_on"] = x[c] * x["m3"]
    return x


def crowd(r: pd.DataFrame, gw: int, who) -> pd.DataFrame:
    """What all FPL managers had done by ``gw``'s deadline: the share owning each player,
    and the week's net transfers in as a share of his owners."""
    x = r[r["round"] == gw].groupby("element")[["selected", "transfers_in", "transfers_out"]].first().astype(float)
    return pd.DataFrame({
        "own": (15 * x["selected"] / x["selected"].sum()).clip(upper=1),
        "flow": ((x["transfers_in"] - x["transfers_out"]) / x["selected"].clip(lower=1000)).clip(-1, 1),
    }).reindex(who).fillna(0)


class StandIn:
    """Projections from last season's pattern; never sees a later gameweek.

    ``news`` adds what the crowd did that week, the nearest thing here to the team
    news the real tool has. ``brown_review.py`` tries everything both ways.
    """

    def __init__(self, news: bool = False):
        self.news = news
        files = (P.HERE / "data" / "2025-26").glob("gw*.csv")
        r = tidy(pd.concat([pd.read_csv(f) for f in files]), "position")
        clubs, rows = side_clubs(r), []
        for g in range(2, int(r["round"].max()) + 1):
            now = r[r["round"] == g].drop_duplicates(["element", "fixture"]).set_index("element")
            if now.empty:
                continue
            f = form(r, g - 1, now["value"].groupby(level=0).first()).loc[now.index]
            attack, defence = club_form(r, g - 1)
            opp = [clubs[fx, "a" if s == "h" else "h"] for fx, s in zip(now["fixture"], now["side"])]
            x = features(f, [attack.get(o, 1.0) for o in opp], [defence.get(o, 1.0) for o in opp],
                         now["home"].astype(float).to_numpy())
            x = self.with_news(x, crowd(r, g, now.index)) if news else x
            rows.append(x.assign(pos=now["pos"].to_numpy(), y=now["total_points"].to_numpy()))
        every = pd.concat(rows)
        self.fit, self.opening = {}, {}
        for pos, z in every.groupby("pos"):
            x = z.drop(columns=["pos", "y"])
            scale = x.std().replace(0, 1)
            scale["one"] = 1
            m, ridge = (x / scale).to_numpy(), np.eye(x.shape[1]) * RIDGE
            ridge[x.columns.get_loc("one"), x.columns.get_loc("one")] = 0
            self.fit[pos] = pd.Series(np.linalg.solve(m.T @ m + ridge, m.T @ z["y"].to_numpy()), x.columns) / scale
            self.opening[pos] = np.polyfit(*z.loc[z["m3"] > 0.9, ["price", "y"]].to_numpy().T, 1)

    @staticmethod
    def with_news(x: pd.DataFrame, c: pd.DataFrame) -> pd.DataFrame:
        return x.assign(**{k: c[k].to_numpy() for k in c}, **{f"{k}_on": c[k].to_numpy() * x["m3"].to_numpy() for k in c})

    def predict(self, r, last, weeks, ticker, price, pos, club) -> pd.DataFrame:
        f = form(r, last, price)
        news = crowd(r, last + 1, f.index) if self.news and last else None
        attack, defence = club_form(r, last) if last else ({}, {})
        out = pd.DataFrame(0.0, index=f.index, columns=[f"gw{w}" for w in weeks])
        for m in ticker[ticker["gw"].isin(weeks)].itertuples():
            mine = f.index[(club == m.team).to_numpy()]
            for k in set(pos[mine]):
                e = mine[(pos[mine] == k).to_numpy()]
                if last:
                    x = features(f.loc[e], attack.get(m.opponent, 1.0), defence.get(m.opponent, 1.0),
                                 float(m.venue == "H"))
                    x = self.with_news(x, news.loc[e]) if self.news else x
                    out.loc[e, f"gw{m.gw}"] += (x * self.fit[k]).sum(axis=1)
                else:                                            # GW1: price is all there is
                    out.loc[e, f"gw{m.gw}"] += np.polyval(self.opening[k], price[e] / 10)
        return out.clip(lower=0)


# ------------------------------------------------------------------ the data

class Season:
    def __init__(self):
        self.raw = P.load_fpl(LAST)
        self.rows, self.model = tidy(self.raw, "Position"), StandIn()
        by = self.raw.groupby(["element", "round"])
        self.points, self.minutes = by["total_points"].sum().to_dict(), by["minutes"].sum().to_dict()
        self.value = by["value"].first().to_dict()
        self.pos = P.latest_rows(self.raw)["pos"].to_dict()
        # fixture_list.csv starts at GW6; the first five come from the results.
        first = side_clubs(self.rows[self.rows["round"] <= 5]).unstack().join(
            self.rows.groupby("fixture")["round"].first())
        self.ticker = pd.concat([
            pd.DataFrame({"gw": first["round"], "team": first[a], "opponent": first[b], "venue": v})
            for a, b, v in (("h", "a", "H"), ("a", "h", "A"))] + [T.ticker(5)[["gw", "team", "opponent", "venue"]]])
        g = pd.read_csv(P.DATA / "league_gameweeks.csv")
        g = g[g["round"] <= LAST].assign(net=lambda d: d["points"] - d["event_transfers_cost"])
        self.gameweeks = g
        self.picks = pd.read_csv(P.DATA / "league_picks.csv").query(f"round <= {LAST}")
        self.teams = pd.read_csv(P.DATA / "league_teams.csv")
        self.chips = g.dropna(subset=["chip"]).set_index(["entry", "round"])["chip"].to_dict()
        self.first = self.picks[self.picks["round"] == 1].groupby("entry")["element"].apply(list).to_dict()
        net = g.pivot(index="entry", columns="round", values="net")
        self.real = pd.DataFrame({m: net[w].sum(axis=1) for m, w in MONTHS.items()})
        self.me = int(g.loc[g["is_me"], "entry"].iloc[0])
        self.plans = {}

    def price(self, e: int, gw: int) -> int:
        """In tenths, at that gameweek's deadline."""
        return next(int(self.value[e, g]) for g in range(gw, 0, -1) if (e, g) in self.value)

    def project(self, gw: int, weeks: list[int]) -> pd.DataFrame:
        now = P.latest_rows(self.raw[self.raw["round"] <= max(gw - 1, 1)])
        cost = pd.Series({e: self.price(e, gw) for e in now.index})
        return self.model.predict(self.rows, gw - 1, weeks, self.ticker, cost, now["pos"], now["team"])

    def plan(self, gw: int) -> P.Context:
        """The planner's view before gameweek ``gw``, with no squad in it yet."""
        if gw in self.plans:
            return self.plans[gw]
        last, weeks = gw - 1, [gw, gw + 1, gw + 2]
        seen = self.raw[self.raw["round"] <= max(last, 1)]
        now = P.latest_rows(seen)
        p = pd.DataFrame({"name": now["full_name"], "club": now["team"], "pos": now["pos"],
                          "price": [self.price(e, gw) / 10 for e in now.index]}, index=now.index)
        p = p.join(self.project(gw, weeks)).assign(source="stand-in", drop=np.nan, agg=np.nan, tick=0)
        cols = [f"gw{w}" for w in weeks]
        ranks = tick = pd.DataFrame()
        if last >= P.FLOOR:
            everyone, defenders, _ = P.player_boards(last)
            ranks = P.club_ranks(last)
            tick = P.weighted_ticker(last, ranks)
            for c in ("drop", "agg"):
                p[c] = defenders[c].reindex(p.index).where(p["pos"] == "DEF", everyone[c].reindex(p.index))
                p.loc[p["pos"] == "GK", c] = np.nan
            p["tick"] = p["club"].map(tick["def_pos"]).where(p["pos"].isin(["GK", "DEF"]),
                                                             p["club"].map(tick["att_pos"]))
        p["proj"] = p[cols].mean(axis=1)
        p["mins3"] = seen[seen["round"] > last - 3].groupby("element")["minutes"].sum().reindex(p.index).fillna(0) \
            if last else 270
        p["banned"] = P.bans(seen, last)[0].reindex(p.index).fillna(False).astype(bool) if last else False
        p["chance"] = np.where(p["banned"], 0.0, 1.0)
        p["now"] = np.where(p["banned"], 0.0, p[cols[0]])
        self.plans[gw] = P.Context(p, cols, tick, ranks, last, plan_gw=gw)
        return self.plans[gw]


# ------------------------------------------------------------------- playing

def score(line: dict, gw: int, points: dict, minutes: dict, pos: dict, chip: str | None = None) -> int:
    """FPL points for a line-up, with automatic substitutions and the vice-captain."""
    xi, bench = list(line["xi"]), list(line["bench"])

    def on(e):
        return minutes.get((e, gw), 0) > 0

    if chip == "bboost":
        xi += bench
    else:
        for out in [e for e in line["xi"] if not on(e)]:
            for b in [b for b in bench if on(b) and (pos[b] == "GK") == (pos[out] == "GK")]:
                new = [b if e == out else e for e in xi]
                if all(lo <= sum(pos[e] == k for e in new) <= hi for k, (lo, hi) in P.XI_RANGE.items()):
                    xi = new
                    bench.remove(b)
                    break
    captain = line["captain"] if on(line["captain"]) else line["vice"]
    return sum(points.get((e, gw), 0) for e in xi) + points.get((captain, gw), 0) * (2 if chip == "3xc" else 1)


def league_choice(s: Season, c: P.Context, pk: pd.DataFrame, entry: int, so_far: dict):
    """``league.py``'s choice, with the league as it stood that week."""
    if pk.empty:
        return ()
    gw = c.next_gw
    then = {"teams": s.teams.assign(is_me=s.teams["entry"] == entry),
            "gameweeks": s.gameweeks[s.gameweeks["round"] < gw], "picks": s.picks[s.picks["round"] < gw]}
    L.month_weeks = lambda g: next((m, w) for m, w in MONTHS.items() if g in w)
    L.projections = lambda files, raw, latest, need, weeks: s.project(gw, weeks)
    m = L.Month(c, then, None, sims=4000, seed=gw)
    m.start[entry] = sum(so_far.get(w, 0) for w in m.all_weeks)
    base, options = m.judge(list(c.squad)), []
    for r in pk.head(150).itertuples():
        j = m.judge(P.after_moves(c, r.pairs))
        change, error = m.better(j, base)
        options.append({"pairs": r.pairs, "k": r.k, "change": change, "error": error, "gain": r.gain,
                        "checks": sum(sum(P.checks(c, o, i).values()) for o, i in r.pairs)})
    best = L.choose(options)
    return best["pairs"] if best else ()


def play(s: Season, entry: int, mode: str = "rule", need: int = P.NEED, most: int = 3) -> list[dict]:
    """One team's season. No hits: only free transfers are used."""
    rng = np.random.default_rng(entry)
    paid = {e: s.price(e, 1) for e in s.first[entry]}
    bank, free, log = 1000 - sum(paid.values()), 1, []
    for gw in range(1, LAST + 1):
        c, chip = copy.copy(s.plan(gw)), s.chips.get((entry, gw))
        # A rise is only half yours when you sell; a fall is all yours.
        sell = {e: b + (s.price(e, gw) - b) // 2 if s.price(e, gw) > b else s.price(e, gw) for e, b in paid.items()}
        c.squad, c.bank, c.free_transfers = {e: v / 10 for e, v in sell.items()}, bank / 10, free
        moves, line, budget = (), None, round((sum(sell.values()) + bank) / 10, 1)
        if mode != "hold" and chip == "freehit":
            line = P.free_hit(c, budget, board_check=gw > P.FLOOR)
        elif mode != "hold" and chip == "wildcard":
            d, p = copy.copy(c), c.players
            d.players = p.assign(now=(p["now"] + p[c.weeks[1:]].sum(axis=1)) / len(c.weeks))
            got = P.free_hit(d, budget, board_check=gw > P.FLOOR)
            new = got["xi"] + got["bench"]
            moves = tuple(zip([e for e in paid if e not in new], [e for e in new if e not in paid]))
        elif mode != "hold" and gw > P.FLOOR:
            keep = P.NEED, P.checks
            P.NEED = need
            if mode == "projections":
                P.checks = lambda *_: dict.fromkeys("abcd", True)
            pk = P.packages(c, most)
            P.NEED, P.checks = keep
            pk = pk[pk["status"] == "pass"]
            if mode == "league":
                moves = league_choice(s, c, pk, entry, {x["gw"]: x["points"] for x in log})
            elif mode == "any":
                moves = pk["pairs"].iloc[rng.integers(len(pk))] if len(pk) else ()
            elif len(pk) and pk["gain"].iloc[0] > 0:
                moves = pk["pairs"].iloc[0]
        for o, _ in moves:
            bank += sell[o]
            del paid[o]
        for _, i in moves:
            paid[i] = s.price(i, gw)
            bank -= paid[i]
        assert bank >= 0 and len(paid) == 15
        line = line or P.line_up(c, list(paid))
        log.append({"gw": gw, "points": score(line, gw, s.points, s.minutes, s.pos, chip), "moves": moves,
                    "chip": chip, "captain": s.points.get((line["captain"], gw), 0)})
        if chip not in ("wildcard", "freehit") and gw > 1:
            free = min(MAX_FREE, free - len(moves) + 1)
    return log


# -------------------------------------------------------------------- report

def place(real: pd.Series, entry: int, points: float) -> int:
    """Where ``points`` would have come, against everyone else's real month."""
    return int((real.drop(entry) > points).sum() + 1)


SEASON: Season | None = None


def _job(job):
    name, entry = job
    return name, entry, play(SEASON, entry, **RULES[name])


def _share(season) -> None:                     # Windows starts each worker empty
    global SEASON
    SEASON = season


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--quick", action="store_true", help="leave out the slow rules")
    a = ap.parse_args()
    if not L.available():
        raise SystemExit("The league_*.csv files are not here: run fpl_scraper_league.py first.")
    s = Season()
    for gw in range(1, LAST + 1):
        s.plan(gw)
    names = [n for n in RULES if not (a.quick and n in SLOW)]
    with Pool(4, _share, (s,)) as pool:
        logs = {(n, e): log for n, e, log in
                pool.imap_unordered(_job, [(n, e) for n in names for e in s.real.index], chunksize=2)}
    month = {n: pd.DataFrame({e: {m: sum(x["points"] for x in logs[n, e] if x["gw"] in w)
                                  for m, w in MONTHS.items()} for e in s.real.index}).T for n in names}
    print(f"All {len(s.real)} teams from their own GW1 squads. Real average: {s.real.sum(axis=1).mean():.0f}\n")
    rows = {}
    for n, d in month.items():
        top = np.mean([place(s.real[m], e, d.at[e, m]) <= L.TOP for e in d.index for m in d])
        rows[n] = {"total": d.sum(axis=1).mean(), **(d - s.real).mean().to_dict(), "top 3 %": 100 * top,
                   "captain": np.mean([x["captain"] for e in d.index for x in logs[n, e]])}
    print(pd.DataFrame(rows).T.round(1).to_string())
    print("Months are the difference from the real managers.\n\nYour own GW1 team: points (place)")
    mine = {"real": s.real.loc[s.me], **{n: d.loc[s.me] for n, d in month.items()}}
    print(pd.DataFrame({n: [f"{x[m]:.0f} ({place(s.real[m], s.me, x[m])})" for m in MONTHS]
                        for n, x in mine.items()}, index=list(MONTHS)).T.to_string())
    print("\nReal teams, by chips played in the month")
    chips = pd.DataFrame([{"chips": sum((e, g) in s.chips for g in w), "against average": s.real.at[e, m] - s.real[m].mean(),
                           "top 3 %": 100.0 * (place(s.real[m], e, s.real.at[e, m]) <= L.TOP)}
                          for m, w in MONTHS.items() for e in s.real.index])
    print(chips.groupby("chips").agg(teams=("top 3 %", "size"), **{c: (c, "mean") for c in chips.columns[1:]})
          .round(1).to_string())


if __name__ == "__main__":
    main()
