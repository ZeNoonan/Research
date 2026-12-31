"""The mini-league layer: which choice gives the best chance of a monthly prize.

A monthly prize goes to the top few of the league, so the best expected score
is not quite the aim. Aaron Brown makes the point for bracket pools ("Quants go
mad in March", the Value factor): always taking the favourite beats the average
entry but seldom wins; you give up a little expected score for picks that move
you away from the pool, as long as the variance is cheap. He needs a formula
because a bracket is too big to work out. A month of FPL is not, so this plays
the rest of the month many times and counts how often you finish in the top 3.

* Every rival keeps his present squad, starts his best eleven and captains as
  he has lately. A Free Hit squad is ignored for the one behind it.
* A player's score is his projection plus the miss of a past week: his own, drawn
  club by club so team-mates rise and fall together, or his position's. The more
  he has played the more his own counts, but half a season is never all of it.
* What this leaves out (transfers, chips, hits) goes in as extra noise for every
  team, sized so the spread of weekly scores matches the league's own.

The chances are for comparing choices, not for betting on. The league files hold
other managers' names, so git ignores them and nothing here prints one.

    python league.py            # the race, and what chips would be worth
"""

from __future__ import annotations

from collections import Counter

import numpy as np
import pandas as pd

import planner as P
import teams as T

TOP = 3                   # the prize places being chased
SIMS = 20_000
SEED = 19
HABIT_WEEKS = 6           # captain choices looked back over
SPREAD_FROM = 7           # first gameweek of the league's scores used for the spread
PRIOR_GAMES = 18          # matches at which a player's own record counts for half
CLOSE = 2                 # standard errors within which two choices are level


def available() -> bool:
    return all((P.DATA / f"league_{n}.csv").exists() for n in ("teams", "gameweeks", "picks"))


def load() -> dict[str, pd.DataFrame]:
    out = {n: pd.read_csv(P.DATA / f"league_{n}.csv") for n in ("teams", "gameweeks", "picks")}
    g = out["gameweeks"]
    g["net"] = g["points"] - g["event_transfers_cost"]
    return out


def month_weeks(gw: int) -> tuple[str, list[int]]:
    """The gameweeks sharing a prize month with ``gw``: by first kick-off, as FPL does."""
    f = pd.read_csv(T.FIXTURE_LIST).dropna(subset=["Home", "Away"])
    first = pd.to_datetime(f["Date"]).groupby(f["Wk"].astype(int)).min()
    same = first[(first.dt.month == first[gw].month) & (first.dt.year == first[gw].year)]
    return f"{first[gw]:%B}", sorted(int(g) for g in same.index)


def squads(league: dict, last: int) -> dict[int, list[int]]:
    """Each team's own squad after ``last``: a Free Hit's fifteen go back."""
    chip = league["gameweeks"].set_index(["entry", "round"])["chip"].to_dict()
    picks = league["picks"].groupby(["entry", "round"])["element"].apply(list).to_dict()
    out = {}
    for e in league["teams"]["entry"]:
        g = last
        while chip.get((e, g)) == "freehit" and (e, g - 1) in picks:
            g -= 1
        if (e, g) in picks:
            out[int(e)] = picks[(e, g)]
    return out


def month_so_far(league: dict, weeks: list[int], last: int) -> pd.Series:
    g = league["gameweeks"]
    done = g[g["round"].isin([w for w in weeks if w <= last])]
    return done.groupby("entry")["net"].sum().reindex(league["teams"]["entry"]).fillna(0)


# --------------------------------------------------------------- projections

def projections(files, raw: pd.DataFrame, latest: pd.DataFrame, need: set[int], weeks: list[int],
                ) -> pd.DataFrame:
    """Projected points for every player anyone owns, one column per gameweek.

    Weeks past the end of the lists take the player's average over the weeks
    there are. A player on no list is judged from his points per match in the
    way listed players' projections follow theirs, kept below the bottom of the
    newest list, and scaled by his minutes over the last three gameweeks.
    """
    lists = [(f.stem, P.read_projections(f, latest)) for f in files]
    cols = [f"gw{w}" for w in weeks]
    p = P.merge_projections(lists, cols)[cols]
    p = p.apply(lambda row: row.fillna(row.mean()), axis=1).dropna()
    last = int(raw["round"].max())
    per = raw[raw["minutes"] > 0].groupby("element")["total_points"].mean()
    known = p.index.intersection(per.index)
    slope, base = np.polyfit(per[known], p.loc[known].mean(axis=1), 1)
    floor = min(lists[0][1].attrs["floor"].values(), default=3.5)
    share = raw[raw["round"] > last - 3].groupby("element")["minutes"].sum() / 270
    for e in sorted(need - set(p.index)):
        guess = np.clip(base + slope * per.get(e, 0), 0, floor) * min(1, share.get(e, 0))
        p.loc[e] = guess
    return p


# ---------------------------------------------------------------- simulation

class Month:
    """The rest of a month, played ``sims`` times. Rows are players."""

    def __init__(self, ctx: P.Context, league: dict, files, sims: int = SIMS, seed: int = SEED,
                 weeks: list[int] | None = None):
        self.rng = np.random.default_rng(seed)
        self.sims, self.last = sims, ctx.last_gw
        self.name, self.all_weeks = month_weeks(ctx.next_gw)
        self.weeks = weeks or [w for w in self.all_weeks if w >= ctx.next_gw]
        self.me = int(league["teams"].loc[league["teams"]["is_me"], "entry"].iloc[0])
        if int(league["gameweeks"]["round"].max()) != ctx.last_gw:
            raise SystemExit(f"The league files stop at GW{league['gameweeks']['round'].max()}, the boards at "
                             f"GW{ctx.last_gw}: run fpl_scraper_league.py again.")
        raw = P.load_fpl(ctx.last_gw)
        latest = P.latest_rows(raw)
        self.squads = squads(league, ctx.last_gw)
        need = {e for s in self.squads.values() for e in s} | set(ctx.squad) | set(P.candidates(ctx))
        self.proj = projections(files, raw, latest, need, self.weeks)
        self.proj = self.proj.loc[sorted(need & set(self.proj.index))]
        self.row = {e: i for i, e in enumerate(self.proj.index)}
        self.pos = latest["pos"].to_dict()
        self.start = month_so_far(league, self.all_weeks, ctx.last_gw)
        self.points = [self._week(raw, latest, w) for w in self.weeks]
        self._rivals(league)

    def _week(self, raw, latest, week: int) -> np.ndarray:
        """Players by sims. One past gameweek is drawn per club and sim."""
        rounds = np.arange(1, self.last + 1)
        if not hasattr(self, "_miss"):
            played = raw[raw["minutes"] > 0]
            pts = played.groupby(["element", "round"])["total_points"].sum().unstack().reindex(columns=rounds)
            miss = pts.sub(pts.mean(axis=1), axis=0)
            by_pos = {k: miss[miss.index.map(self.pos) == k].stack().dropna().to_numpy() for k in P.SQUAD_SHAPE}
            self._miss = {}
            for e in self.proj.index:
                own = miss.loc[e].to_numpy() if e in miss.index else np.full(len(rounds), np.nan)
                have = own[~np.isnan(own)]
                self._miss[e] = (own, by_pos[self.pos[e]], len(have) / (len(have) + PRIOR_GAMES))
        clubs = {c: self.rng.integers(0, len(rounds), self.sims) for c in sorted(latest["team"].unique())}
        out = np.empty((len(self.row), self.sims), dtype=np.float32)
        proj = self.proj[f"gw{week}"]
        for e, i in self.row.items():
            own, pool, trust = self._miss[e]
            x = own[clubs[latest.at[e, "team"]]]
            gap = np.isnan(x) | (self.rng.random(self.sims) > trust)
            x[gap] = self.rng.choice(pool, int(gap.sum()))
            # Someone hardly expected to play cannot miss by a regular's margin.
            out[i] = proj[e] + x * min(1.0, proj[e] / 3)
        return out

    def eleven(self, ids, week: int) -> list[int]:
        return P.best_xi(ids, self.proj[f"gw{week}"].to_dict(), self.pos)[1]

    def _rivals(self, league: dict) -> None:
        picks = league["picks"]
        caps = picks[picks["is_captain"] & (picks["round"] > self.last - HABIT_WEEKS)]
        habit = {e: Counter(d) for e, d in caps.groupby("entry")["element"]}
        entries = [e for e in self.squads if e != self.me]
        totals = np.zeros((len(entries), self.sims), dtype=np.float32)
        spread = []
        for k, w in enumerate(self.weeks):
            x = self.points[k]
            week = np.empty_like(totals)
            for r, e in enumerate(entries):
                xi = self.eleven(self.squads[e], w)
                week[r] = x[[self.row[i] for i in xi]].sum(axis=0)
                chosen = {c: n for c, n in habit.get(e, {}).items() if c in xi}
                if not chosen:
                    chosen = {max(xi, key=lambda i: self.proj.at[i, f"gw{w}"]): 1}
                share = np.array(list(chosen.values())) / sum(chosen.values())
                cap = self.rng.choice([self.row[c] for c in chosen], self.sims, p=share)
                week[r] += x[cap, np.arange(self.sims)]
            spread.append(week.std(axis=0).mean())
            totals += week
        g = league["gameweeks"]
        real = g[g["round"] >= SPREAD_FROM].groupby("round")["net"].std().mean()
        self.spread_real, self.spread_model = float(real), float(np.mean(spread))
        self.extra = max(0.0, real ** 2 - self.spread_model ** 2) ** 0.5
        noise = self.extra * len(self.weeks) ** 0.5
        self.rivals = totals + self.rng.normal(0, noise, totals.shape).astype(np.float32) \
            + self.start[entries].to_numpy(dtype=np.float32)[:, None]
        self.my_noise = self.rng.normal(0, noise, self.sims).astype(np.float32)
        self.field = self.rivals.mean(axis=0)
        ranked = -np.partition(-self.rivals, TOP - 1, axis=0)
        self.third, self.first = ranked[TOP - 1], self.rivals.max(axis=0)

    def mine(self, ids, captain: int | None = None) -> np.ndarray:
        """My month's total per sim. ``captain`` is for the first week only."""
        total = self.my_noise + float(self.start[self.me])
        for k, w in enumerate(self.weeks):
            xi = self.eleven(ids, w)
            cap = captain if k == 0 and captain else max(xi, key=lambda i: self.proj.at[i, f"gw{w}"])
            total = total + self.points[k][[self.row[i] for i in xi]].sum(axis=0) + self.points[k][self.row[cap]]
        return total

    def judge(self, ids, captain: int | None = None) -> dict:
        """Expected points against the field, the spread of that gap, and the chances."""
        t = self.mine(ids, captain)
        gap = t - self.field
        return {"edge": float(gap.mean()), "spread": float(gap.std()),
                "top": float((t > self.third).mean()), "win": float((t > self.first).mean()), "total": t}

    def better(self, a: dict, b: dict) -> tuple[float, float]:
        """Change in the top-3 chance from ``b`` to ``a``, and its standard error."""
        d = (a["total"] > self.third).astype(float) - (b["total"] > self.third)
        return float(d.mean()), float(d.std() / self.sims ** 0.5)


# -------------------------------------------------------------------- advice

def choose(options: list[dict]) -> dict | None:
    """The move to make: the best top-3 chance, and among those as good as level
    with it the one passing most checks, then the one with most expected points.
    ``None`` when nothing clearly beats keeping the team.
    """
    real = [o for o in options if o["change"] > CLOSE * o["error"]]
    if not real:
        return None
    top = max(real, key=lambda o: o["change"])
    level = [o for o in real if top["change"] - o["change"] <= CLOSE * max(top["error"], o["error"])]
    return max(level, key=lambda o: (o["checks"] / o["k"], o["edge"]))


def advise(ctx: P.Context, league: dict, files, pk: pd.DataFrame, sims: int = SIMS) -> dict:
    """Everything the page needs. Counts and chances only: no manager is named."""
    m = Month(ctx, league, files, sims)
    base = m.judge(list(ctx.squad))
    options = []
    for r in pk.itertuples():
        j = m.judge(P.after_moves(ctx, r.pairs))
        change, error = m.better(j, base)
        n = sum(sum(P.checks(ctx, o, i).values()) for o, i in r.pairs)
        options.append({"pairs": r.pairs, "k": r.k, "status": r.status, "change": change, "error": error,
                        "checks": n, "edge": j["edge"] - base["edge"], "chance": j["top"], "win": j["win"]})
    pick = choose([o for o in options if o["status"] == "pass"])
    ids = P.after_moves(ctx, pick["pairs"]) if pick else list(ctx.squad)

    # The projections' captain, unless someone clearly gives a better chance.
    now = ctx.players["now"]
    xi = sorted(P.line_up(ctx, ids)["xi"], key=lambda e: -now[e])
    first = P.line_up(ctx, ids)["captain"]
    held = m.judge(ids, first)
    captains = [{"element": int(first), "change": 0.0, "error": 0.0}]
    for e in [e for e in xi if e != first][:4]:
        change, error = m.better(m.judge(ids, e), held)
        captains.append({"element": int(e), "change": change, "error": error})
    best = max(captains, key=lambda c: c["change"])
    captain = best["element"] if best["change"] > CLOSE * best["error"] else int(first)

    owned = Counter(e for t, s in m.squads.items() if t != m.me for e in s)
    race = m.start.sort_values(ascending=False)
    third = float(race.drop(m.me).iloc[TOP - 1])
    picks = league["picks"]
    lately = picks[(picks["round"] == ctx.last_gw) & picks["is_captain"] & ~picks["is_me"]]["element"].value_counts()
    return {"month": m.name, "weeks": m.all_weeks, "left": m.weeks, "teams": len(m.squads),
            "points": int(m.start[m.me]), "place": int((m.start > m.start[m.me]).sum() + 1),
            "gap_to_third": int(third - m.start[m.me]),
            "even": TOP / len(m.squads), "base": base, "options": options, "pick": pick,
            "captain": captain, "captains": captains, "captained": lately.to_dict(), "owned": owned, "ids": ids,
            "extra": {x: float((held["total"] + x > m.third).mean()) for x in (0, 10, 20, 30, 40)},
            "model": m}


def main() -> None:
    import json
    files = P.projection_files()
    ctx = P.build_context(files, json.loads((P.PLANNER / "my_team.json").read_text(encoding="utf-8")))
    a = advise(ctx, load(), files, P.packages(ctx))
    names = ctx.players["name"]
    print(f"{a['month']}: GW{a['weeks'][0]}-{a['weeks'][-1]}, {len(a['left'])} to play. You have {a['points']}, "
          f"place {a['place']} of {a['teams']}, {a['gap_to_third']} behind 3rd"
          if len(a["left"]) < len(a["weeks"]) else f"{a['month']}: everyone starts level")
    print(f"Weekly spread between teams: {a['model'].spread_model:.1f} in the model, "
          f"{a['model'].spread_real:.1f} in the league")
    print(f"Top {TOP} if you change nothing: {a['base']['top']:.1%} (an even share is {a['even']:.1%}); "
          f"1st {a['base']['win']:.1%}\n")
    for status in ("pass", "funded"):
        print(status)
        rows = sorted((o for o in a["options"] if o["status"] == status), key=lambda o: -o["change"])[:8]
        for o in rows:
            text = " + ".join(f"{names[x]} > {names[y]}" for x, y in o["pairs"])
            print(f"  {100 * o['change']:+.1f} (+/- {100 * o['error']:.1f})  points {o['edge']:+.1f}  {text}"
                  + ("   <- pick" if o is a["pick"] else ""))
    print("captain: " + ", ".join(f"{names[c['element']]} {100 * c['change']:+.1f}" for c in a["captains"]))
    print("extra points, as from chips: " + ", ".join(f"+{x} {v:.0%}" for x, v in a["extra"].items()))
    print("the same in a three-week month: ", end="")
    m = Month(ctx, load(), files, weeks=a["left"][:3])
    t = m.mine(a["ids"], a["captain"])
    print(", ".join(f"+{x} {float((t + x > m.third).mean()):.0%}" for x in a["extra"]))


if __name__ == "__main__":
    main()
