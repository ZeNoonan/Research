"""Judge the planner the way Aaron Brown would: does each part help you finish in the top 3?

*Quants go mad in March* asks for a few simple rules that don't repeat each other, and
for being different from the pool only where it costs next to nothing. This tests those
points on the league's own first half:

* ``checks``: what each of the four checks adds, and how far they say the same thing.
* ``transfers``: every team starts from its real squad and bank and a rule makes its
  moves, line-ups and captains. Real chips, in their real weeks.
* ``captains``: the real squads and elevens, with only the armband moved.
* ``late``: the same with one week of the month left, by how far behind 3rd the team was.
* ``unlike``: top-3 and bottom-3 months by how unlike the rest a team's eleven was.

Four calendar months are far too few to count top-3 finishes in, so a month here is any
four of gameweeks 6 to 18 (715 of them), always against the league's real scores. They
overlap, so "+/-" comes from leaving out one gameweek at a time. Anything using projected
points is run on two stand-ins (see ``planner_backtest.StandIn``) and averaged, and the
transfers also from two starting points: GW5's squads, and the real squads each month.

    python brown_review.py        # about two minutes on four cores

Needs the league_*.csv files. Prints totals only, never a name.
"""

from __future__ import annotations

import copy
from itertools import combinations
from multiprocessing import Pool

import numpy as np
import pandas as pd

import league as L
import planner as P
import planner_backtest as B

WEEKS = list(range(6, 19))
STARTS = {"GW5 squads": (6,), "each month's squads": (6, 10, 13)}
CHECKS = ("drop", "agg", "tick", "proj")
ORDER = {"GK": 0, "DEF": 1, "MID": 2, "FWD": 3}
SHAPES = [(d, 10 - d - f, f) for d in range(3, 6) for f in range(1, 4) if 2 <= 10 - d - f <= 5]


# ------------------------------------------------------- the planner, quickly

def eleven_points(v: np.ndarray) -> np.ndarray:
    """Best legal eleven, captain doubled. The last axis is 2 GK, 5 DEF, 5 MID, 3 FWD."""
    g, d, m, f = (np.sort(v[..., a:b], axis=-1)[..., ::-1] for a, b in ((0, 2), (2, 7), (7, 12), (12, 15)))
    d, m, f = (np.cumsum(x, axis=-1) for x in (d, m, f))
    return g[..., 0] + np.max([d[..., i - 1] + m[..., j - 1] + f[..., k - 1] for i, j, k in SHAPES], axis=0) \
        + v.max(axis=-1)


class Arrays:
    """One gameweek's ``planner.Context`` as arrays, to weigh thousands of moves at once."""

    def __init__(self, c: P.Context):
        p = c.players
        self.ids, self.at = p.index.to_numpy(), {e: i for i, e in enumerate(p.index)}
        self.pos, self.club = p["pos"].map(ORDER).to_numpy(), pd.factorize(p["club"])[0]
        self.price = (10 * p["price"]).round().astype(int).to_numpy()
        self.points = p[c.weeks].fillna(0).assign(**{c.weeks[0]: p["now"]}).to_numpy(float)
        self.rank = {k: p[k].to_numpy(float) for k in CHECKS}
        bare = copy.copy(c)
        bare.squad = {}
        self.pool = np.array([self.at[e] for e in P.candidates(bare)], int)

    def checks(self, out: int, new) -> np.ndarray:
        """``planner.checks`` for one player out and many in: a row per check."""
        rows = [~np.isnan(self.rank[k][new]) & (np.isnan(self.rank[k][out]) | (self.rank[k][new] < self.rank[k][out]))
                for k in ("drop", "agg")]
        return np.array(rows + [self.rank["tick"][new] < self.rank["tick"][out],
                                self.rank["proj"][new] > self.rank["proj"][out]])


def need(n: int):
    return lambda c: c.sum(axis=0) >= n


GATES = {"3 of 4": need(3), "2 of 4": need(2), "4 of 4": need(4), "no checks": lambda c: c[0] | True,
         "3 of 4, projections one of them": lambda c: (c.sum(axis=0) >= 3) & c[3],
         "the two board orders as one check, 2 of 3": lambda c: (c[0] & c[1]).astype(int) + c[2] + c[3] >= 2}


def moves(a: Arrays, sell: dict[int, int], bank: int, most: int, gate) -> tuple[np.ndarray, list]:
    """``planner.packages`` for one or two moves: the squad in order, and a list of
    ((place out, player in) pairs, points gained, cost). Money is in tenths."""
    cur = np.array(sorted((a.at[e] for e in sell), key=lambda i: (a.pos[i], i)))
    pool, one = a.pool[~np.isin(a.pool, cur)], []
    for j, o in enumerate(cur):
        new = pool[a.pos[pool] == a.pos[o]]
        c = a.checks(o, new)
        ok = gate(c) if a.pos[o] or gate is GATES["no checks"] else c[2] & c[3]
        one += [(j, i, a.price[i] - sell[a.ids[o]]) for i in new[ok]]
    if not one:
        return cur, []
    one = np.array(one)
    sets = [one[one[:, 2] <= bank][:, None]]
    if most > 1:
        x, y = np.triu_indices(len(one), 1)
        ok = (one[x, 0] != one[y, 0]) & (one[x, 1] != one[y, 1]) & (one[x, 2] + one[y, 2] <= bank)
        sets.append(np.stack([one[x[ok]], one[y[ok]]], axis=1))
    held, base = np.bincount(a.club[cur], minlength=a.club.max() + 1), a.points[cur].T
    found, alone = [], {}
    for s in sets:
        rows = np.arange(len(s))
        clubs, v = np.repeat(held[None], len(s), axis=0), np.repeat(base[None], len(s), axis=0)
        for m in range(s.shape[1]):
            np.subtract.at(clubs, (rows, a.club[cur[s[:, m, 0]]]), 1)
            np.add.at(clubs, (rows, a.club[s[:, m, 1]]), 1)
            v[rows, :, s[:, m, 0]] = a.points[s[:, m, 1]]
        legal = clubs.max(axis=1) <= P.CLUB_LIMIT
        gain = (eleven_points(v[legal]) - eleven_points(base)).sum(axis=1).round(2)
        for z, g in zip(s[legal], gain):
            pairs = tuple((int(j), int(i)) for j, i, _ in z)
            if len(pairs) == 1:
                alone[pairs[0]] = g
            elif any(alone.get(x, -np.inf) >= g for x in pairs):
                continue                                  # one of the two does as well by itself
            found.append((pairs, g, int(z[:, 2].sum())))
    return cur, found


def most_points(gain, unlike):
    return int(gain.argmax())


def within(give: float):
    """The least-owned newcomers among moves within ``give`` points of the best."""
    def choose(gain, unlike):
        near = np.flatnonzero((gain >= gain.max() - give) & (gain > 0))
        return int(near[unlike[near].argmax()])
    return choose


PICKS = {"no transfers": ("3 of 4", None), "your rule, most points": ("3 of 4", most_points),
         **{f"your rule, most unlike the league within {x} points": ("3 of 4", within(x)) for x in (0.5, 1, 2)},
         "your rule, most unlike the league at any cost": ("3 of 4", within(99)),
         **{f"{g}, most points": (g, most_points) for g in GATES if g != "3 of 4"}}


# ----------------------------------------------------------------- the league

class League:
    """The season, its stand-in projections and every team's real squad, bank and transfers."""

    def __init__(self, news: bool):
        self.s = s = B.Season()
        s.model = B.StandIn(news)
        self.plan = {w: s.plan(w) for w in WEEKS}
        self.arrays = {w: Arrays(c) for w, c in self.plan.items()}
        self.teams = list(s.real.index)
        g = s.gameweeks
        self.net = g.pivot(index="entry", columns="round", values="net").loc[self.teams]
        self.bank = (10 * g.pivot(index="entry", columns="round", values="bank")).round().astype(int)
        made = g.pivot(index="entry", columns="round", values="event_transfers").fillna(0).astype(int)
        self.picks = s.picks.groupby(["entry", "round"])["element"].apply(list).to_dict()
        self.free = {}
        for e in self.teams:
            n = 1
            for w in range(2, B.LAST + 1):
                self.free[e, w] = n
                if s.chips.get((e, w)) not in ("wildcard", "freehit"):
                    n = min(B.MAX_FREE, max(0, n - made.at[e, w]) + 1)
        self.own = {}
        for w in WEEKS:
            n = pd.Series([x for e in self.teams for x in self.squad(e, w - 1)]).value_counts() / len(self.teams)
            self.own[w] = n.reindex(self.arrays[w].ids).fillna(0).to_numpy()

    def squad(self, e: int, w: int) -> list[int]:
        while self.s.chips.get((e, w)) == "freehit":
            w -= 1
        return self.picks[e, w]

    def play(self, e: int, gate, choose, starts) -> list[int]:
        """Scores for GW6 to 18. A real Wildcard brings back the real squad, and a real Free
        Hit week scores what it really did, so only the weekly decisions differ."""
        s, out = self.s, []
        for w in WEEKS:
            chip, a = s.chips.get((e, w)), self.arrays[w]
            if w in starts or chip == "wildcard":
                at = w if chip == "wildcard" else w - 1
                paid = {x: s.price(x, w) for x in self.squad(e, at)}
                bank, free = self.bank.at[e, at], self.free[e, w]
            if chip == "freehit":
                out.append(int(self.net.at[e, w]))
                continue
            made = ()
            if choose and free and chip != "wildcard":
                sell = {x: b + (s.price(x, w) - b) // 2 if s.price(x, w) > b else s.price(x, w) for x, b in paid.items()}
                cur, found = moves(a, sell, bank, min(free, 2), gate)
                gain = np.array([g for _, g, _ in found])
                if len(gain) and gain.max() > 0:
                    unlike = np.array([sum(self.own[w][cur[j]] - self.own[w][i] for j, i in p) for p, _, _ in found])
                    made, _, cost = found[choose(gain, unlike)]
                    bank -= cost
                    for j, _ in made:
                        del paid[a.ids[cur[j]]]
                    for _, i in made:
                        paid[a.ids[i]] = int(a.price[i])
            out.append(B.score(P.line_up(self.plan[w], list(paid)), w, s.points, s.minutes, s.pos, chip))
            if chip != "wildcard":
                free = min(B.MAX_FREE, free - len(made) + 1)
        return out


class Months:
    """Top-3 and bottom-3 rates over every four of the thirteen gameweeks."""

    def __init__(self, net: np.ndarray, size: int = 4):
        c = np.array(list(combinations(range(net.shape[1]), size)))
        self.z = np.zeros((len(c), net.shape[1]))
        self.z[np.arange(len(c))[:, None], c] = 1
        self.real = net @ self.z.T

    def count(self, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """For each team playing ``x`` against the others' real scores: in the top 3, the bottom 3."""
        mine, top, bottom = x @ self.z.T, [], []
        for i, t in enumerate(mine):
            o = np.delete(self.real, i, axis=0)
            hi, lo = -np.partition(-o, 2, axis=0)[2], np.partition(o, 2, axis=0)[2]
            top.append((t > hi) + 0.5 * (t == hi))
            bottom.append((t < lo) + 0.5 * (t == lo))
        return np.array(top), np.array(bottom)

    def without(self, hits: np.ndarray) -> np.ndarray:
        """The rate with each gameweek left out in turn."""
        return np.array([hits[..., self.z[:, w] == 0].mean() for w in range(self.z.shape[1])])


def spread(d: np.ndarray) -> float:
    return float(((len(d) - 1) / len(d) * ((d - d.mean()) ** 2).sum()) ** 0.5)


def table(runs: dict[str, list[np.ndarray]], net: np.ndarray, against: str) -> pd.DataFrame:
    """``runs`` holds (teams, weeks) scores, one array for each version of the test."""
    m = Months(net)
    hits = {n: [m.count(x) for x in xs] for n, xs in runs.items()}
    left = {n: np.mean([m.without(t) for t, _ in h], axis=0) for n, h in hits.items()}
    rows = {}
    for n, h in hits.items():
        top, base = np.mean([t.mean() for t, _ in h]), np.mean([t.mean() for t, _ in hits[against]])
        rows[n] = {"points a week": np.mean([(x - net).mean() for x in runs[n]]), "top 3 %": 100 * top,
                   "bottom 3 %": 100 * np.mean([b.mean() for _, b in h]), f"top 3 v {against}": 100 * (top - base),
                   "+/-": 100 * spread(left[n] - left[against])}
    return pd.DataFrame(rows).T


# ------------------------------------------------------------------ the tests

def checks(lg: League) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    """Every like-for-like swap someone could have made, weighted by how many owned the
    player out: what he and the newcomer scored over the next three gameweeks."""
    s, rows = lg.s, []
    for w in [w for w in WEEKS if w + 2 <= B.LAST]:
        a, own = lg.arrays[w], lg.own[w] * len(lg.teams)
        got = np.array([sum(s.points.get((e, k), 0) for k in range(w, w + 3)) for e in a.ids])
        for o in np.flatnonzero((own > 2.5) & (a.pos > 0)):
            new = a.pool[(a.pos[a.pool] == a.pos[o]) & (a.pool != o)]
            new = new[(a.price[new] - a.price[o] >= -20) & (a.price[new] - a.price[o] <= 5)]
            c = a.checks(o, new)
            rows.append(pd.DataFrame({**dict(zip(CHECKS, c.astype(int))), "won": got[new] - got[o], "w": own[o], "gw": w}))
    d = pd.concat(rows, ignore_index=True)
    d["passed"] = d[list(CHECKS)].sum(axis=1)

    def effect(x):          # all four at once, so each is credited only with what it adds
        m = np.c_[np.ones(len(x)), x[list(CHECKS)]]
        return np.linalg.solve((m.T * x["w"].to_numpy()) @ m, (m.T * x["w"].to_numpy()) @ x["won"])[1:]

    def mean(x):
        return float(np.average(x["won"], weights=x["w"])) if len(x) else np.nan

    def jack(f):
        v = np.array([f(d[d["gw"] != g]) for g in sorted(d["gw"].unique())])
        return f(d), [spread(x) for x in np.atleast_2d(v.T)]

    value, error = jack(effect)
    alone = [mean(d[d[k] == 1]) - mean(d[d[k] == 0]) for k in CHECKS]
    each = pd.DataFrame({"alone": alone, "added to the others": value, "+/-": error,
                         "3 of 4 passed, this one missing": [mean(d[(d["passed"] == 3) & (d[k] == 0)]) for k in CHECKS]},
                        index=list(CHECKS))
    c = np.cov(d[list(CHECKS)].T, aweights=d["w"])
    each.attrs["boards agree"] = float(np.average(d["drop"] == d["agg"], weights=d["w"]))
    same = pd.DataFrame(c / np.sqrt(np.outer(np.diag(c), np.diag(c))), list(CHECKS), list(CHECKS))
    return each, same, pd.Series({n: mean(d[d["passed"] == n]) for n in range(5)})


def captains(lg: League) -> dict[str, np.ndarray]:
    """The league's scores had every armband gone by one rule. ``share`` is how often the
    league captained a player over the six weeks before."""
    s, net = lg.s, lg.net[WEEKS].to_numpy(float)
    picks = {k: t for k, t in s.picks[s.picks["round"].isin(WEEKS)].groupby(["entry", "round"])}
    caps = s.picks[s.picks["is_captain"]]
    share = {w: caps[caps["round"].between(w - 6, w - 1)]["element"].value_counts(normalize=True).to_dict() for w in WEEKS}

    def near(give):
        return lambda order, q, w: min((i for i in order if q.get(i, 0) >= q.get(order[0], 0) - give),
                                       key=lambda i: (share[w].get(i, 0), -q.get(i, 0)))

    rules = {"best projection": lambda order, q, w: order[0], "second best": lambda order, q, w: order[1],
             **{f"least captained within {x} points": near(x) for x in (0.25, 0.5, 1, 1.5, 3)}}
    out = {n: net.copy() for n in rules}
    for j, w in enumerate(WEEKS):
        q = lg.plan[w].players["now"].to_dict()
        for i, e in enumerate(lg.teams):
            t, times = picks[e, w], 2 if s.chips.get((e, w)) == "3xc" else 1
            old = s.points.get((t["element"][t["multiplier"] >= 2].iloc[0], w), 0) if (t["multiplier"] >= 2).any() else 0
            order = sorted((x for x in t["element"][(t["multiplier"] >= 1) | t["is_captain"]] if s.pos[x] != "GK"),
                           key=lambda x: -q.get(x, 0))
            for n, rule in rules.items():
                c = rule(order, q, w)
                if not s.minutes.get((c, w), 0):       # the vice takes over
                    c = next((x for x in order if x != c and s.minutes.get((x, w), 0)), c)
                out[n][i, j] += times * (s.points.get((c, w), 0) - old)
    return out


GAPS = {"ahead by 10 or more": (-999, -10), "ahead by less than 10": (-10, 0), "0 to 10 behind": (0, 10),
        "10 to 20 behind": (10, 20), "20 to 30 behind": (20, 30), "over 30 behind": (30, 999)}


def late(net: np.ndarray, runs: dict[str, list[np.ndarray]], name: str, against: str) -> pd.DataFrame:
    """Top-3 rates when only the month's last week is played as in ``runs``, by points behind
    3rd before it. Every four of the gameweeks is a month, and each of its four can be the last."""
    def third(x):                                          # the third best of the others
        s = -np.sort(-x, axis=0)
        return np.where(x >= s[2], s[3], s[2])

    month, last = np.nonzero(Months(net).z)
    z = Months(net).z[month]
    full = net @ z.T
    before, bar = full - net[:, last], third(full)
    gap = third(before) - before
    hit = {n: np.mean([(before + x[:, last] > bar) + 0.5 * (before + x[:, last] == bar) for x in xs], axis=0)
           for n, xs in runs.items()}
    rows = {}
    for label, (lo, hi) in GAPS.items():
        g = (gap >= lo) & (gap < hi)
        ahead = np.array([(hit[name] - hit[against])[g & (z[:, w] == 0)].mean() for w in range(net.shape[1])])
        rows[label] = {"cases %": 100 * g.mean(), against: 100 * hit[against][g].mean(), name: 100 * hit[name][g].mean(),
                       "+/-": 100 * spread(ahead)}
    return pd.DataFrame(rows).T


def unlike(lg: League, draws: int = 2000) -> pd.DataFrame:
    """Teams' months in four equal groups by how many of the eleven the average rival lacked."""
    s, net = lg.s, lg.net[WEEKS].to_numpy(float)
    pk = s.picks[s.picks["round"].isin(WEEKS)]
    own = pk.groupby(["round", "element"])["entry"].nunique() / len(lg.teams)
    pk = pk[pk["multiplier"] > 0]
    gone = (1 - own.reindex(pd.MultiIndex.from_frame(pk[["round", "element"]])).to_numpy())
    u = pd.Series(gone, index=pk.index).groupby([pk["entry"], pk["round"]]).sum().unstack().loc[lg.teams, WEEKS].to_numpy()
    m = Months(net)
    t, size = m.real, m.z.sum(axis=1)
    top, bottom = t >= -np.partition(-t, 2, axis=0)[2], t <= np.partition(t, 2, axis=0)[2]
    u = (u @ m.z.T) / size
    group = np.digitize(u, np.quantile(u, [0.25, 0.5, 0.75]))
    rng, rows = np.random.default_rng(0), []
    for k in range(4):
        g = group == k
        n, hit = g.sum(axis=1), (top & g).sum(axis=1)
        again = [hit[i].sum() / n[i].sum() for i in rng.integers(0, len(n), (draws, len(n)))]
        rows.append({"players unlike the rest": u[g].mean(), "from": u[g].min(), "to": u[g].max(),
                     "points a week": ((t - t.mean(axis=0)) / size)[g].mean(),
                     "top 3 %": 100 * top[g].mean(), "+/-": 100 * np.std(again), "bottom 3 %": 100 * bottom[g].mean()})
    return pd.DataFrame(rows, index=["most like the rest", "second", "third", "least like the rest"])


LEAGUES: dict[bool, League] = {}


def _share(leagues):        # Windows starts each worker empty
    LEAGUES.update(leagues)


def _make(news):
    return news, League(news)


def _run(job):
    name, news, start = job
    gate, choose = PICKS[name]
    lg = LEAGUES[news]
    return job, np.array([lg.play(e, GATES[gate], choose, STARTS[start]) for e in lg.teams], float)


def run() -> dict[str, pd.DataFrame]:
    with Pool(2) as pool:
        LEAGUES.update(pool.map(_make, (False, True)))
    jobs = [(n, news, start) for n in PICKS for news in LEAGUES for start in STARTS]
    with Pool(4, _share, (LEAGUES,)) as pool:
        played = dict(pool.imap_unordered(_run, jobs))
    lg = LEAGUES[True]
    net = lg.net[WEEKS].to_numpy(float)
    each, same, passed = checks(LEAGUES[False])
    both = [captains(x) for x in LEAGUES.values()]
    real = {"the real managers": [net]}
    caps = {n: [b[n] for b in both] for n in both[0]}
    return {"checks": each, "overlap": same, "passed": passed,
            "transfers": table({**real, **{n: [played[n, news, start] for news in LEAGUES for start in STARTS] for n in PICKS}},
                               net, "your rule, most points"),
            "captains": table({**real, **caps}, net, "best projection"),
            "late": late(net, caps, "least captained within 3 points", "best projection"),
            "unlike": unlike(lg)}


def main() -> None:
    if not L.available():
        raise SystemExit("The league_*.csv files are not here: run fpl_scraper_league.py first.")
    r = run()
    print("1. The checks: points the newcomer won by over the next three gameweeks\n")
    print(r["checks"].round(2).to_string(), "\n\nHow far they agree (1 = always the same)\n\n",
          r["overlap"].round(2).to_string(), sep="")
    print(f"\nThe two board orders give the same answer {r['checks'].attrs['boards agree']:.0%} of the time")
    print("By checks passed: " + ", ".join(f"{n}: {v:+.1f}" for n, v in r["passed"].items()))
    titles = {"transfers": "Transfers", "captains": "Captains", "late": "Top 3 %, with one week of the month left",
              "unlike": "Unlike the rest of the league"}
    for key, title in titles.items():
        print(f"\n{title}\n\n{r[key].round(1).to_string()}")


if __name__ == "__main__":
    main()
