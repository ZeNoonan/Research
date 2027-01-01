"""When to play the four chips of gameweeks 20 to 38, if only top-3 months count.

A chip costs nothing in expected points, only the chance to play it later, so the
question is which weeks it changes most. The rule, ``play``: one a week in the last
three weeks of a month while you are within 20 points of 3rd place, above or below;
otherwise save them; use what is left in the final month. It borrows from the hockey
paper by Cliff Asness and Aaron Brown, *Pulling the Goalie*: when only the prize counts,
gamble before it is too late. Saving a chip when third is out of reach is added here: a
goalie cannot be kept for another game.

Two checks, neither a forecast:

* ``model``: January to May played out with one team a little better than average
  against 58 rivals. Scores are drawn from the spread of this league's first half,
  and chips add what they added there.
* ``replay``: the league's real scores from September to December with each team's
  own chips moved to the weeks a plan would have chosen. The captain's points and
  the bench are that week's real ones. Needs the league_*.csv files.

    python chips.py             # both, a few seconds
"""

from __future__ import annotations

import numpy as np
import pandas as pd

WITHIN = 20               # points from 3rd place at which a chip is worth playing
FINISH = 3                # weeks of the month left, this one included
LAST_MONTH = 4            # in the final month, weeks left from which to use them up
NAMES = {"3xc": "Triple Captain", "bboost": "Bench Boost", "freehit": "Free Hit", "wildcard": "Wildcard"}
MONTHS = {"January": [19, 20, 21, 22, 23], "February": [24, 25, 26, 27], "March": [28, 29, 30],
          "April": [31, 32, 33], "May": [34, 35, 36, 37, 38]}


def play(gap: float, left: int, final: bool = False) -> bool:
    """Whether to play a chip this week. ``gap`` is points from the third-best rival,
    either side; ``left`` counts the weeks of the month still to play."""
    return left <= LAST_MONTH if final else left <= FINISH and abs(gap) <= WITHIN


# --------------------------------------------------------------------- model

SIMS, RIVALS = 3000, 58
SKILL, WEEK = 3.2, 11.5                # lasting and weekly spread between teams without chips
EDGE, UNSURE = 1.5, 2.1                # your points a week above the average team, and how sure that is:
                                       # your first half, pulled towards the average as luck requires
GAIN = {"3xc": (8.8, 7), "bboost": (12, 6), "freehit": (6, 5)}         # average and spread
WILDCARD = (2, 5)                      # points a week, and for how many weeks: a guess
DOUBLES, BLANKS = (32, 35, 36), (30, 33)      # forecast, none confirmed on 1 January 2027
WEEKS = list(range(19, 39))
# Chips the league played in each of GW1 to 19, with all those left counted in the last.
FIRST_HALF = {"3xc": [0, 1, 15, 5, 1, 1, 9, 0, 0, 1, 3, 0, 1, 0, 0, 6, 4, 1, 11],
              "bboost": [13, 2, 2, 0, 0, 0, 2, 1, 3, 0, 6, 0, 0, 2, 5, 3, 3, 4, 13],
              "freehit": [0, 0, 4, 2, 1, 0, 0, 0, 5, 0, 0, 3, 1, 6, 3, 5, 2, 6, 21],
              "wildcard": [0, 0, 11, 5, 6, 12, 3, 0, 2, 2, 1, 0, 1, 1, 1, 1, 2, 1, 10]}
LAST_CHANCE = (0.75 * 32 / 58, 9, 7)   # 32 rivals can still play a first-half chip in GW19


def gain(chip: str, week: int, doubles: bool) -> tuple[float, float]:
    mean, spread = GAIN[chip]
    if doubles and chip == "freehit" and week in DOUBLES + BLANKS:
        return 12, 7
    if doubles and chip != "freehit" and week in DOUBLES:
        return 1.6 * mean, 1.6 * spread
    return mean, spread


def when(habit: str) -> dict[str, np.ndarray]:
    """The chance a rival plays each chip in each of GW20 to 38."""
    out = {}
    for chip, n in FIRST_HALF.items():
        p = np.array(n, float) if habit == "as in GW1-19" else np.ones(19)
        if habit == "saved for doubles":
            p *= 0.35 / 19
            keep = {"wildcard": {28: 0.15, 31: 0.3, 34: 0.2}, "freehit": {30: 0.25, 33: 0.3, 36: 0.1}}
            for week, x in keep.get(chip, {32: 0.28, 35: 0.15, 36: 0.22}).items():
                p[week - 20] += x
        out[chip] = p / p.sum()
    return out


def world(habit: str, seed: int = 11, sims: int = SIMS) -> dict:
    """Third place among the rivals after each week of each month, and your own luck,
    which includes not knowing exactly how good your team is."""
    rng, doubles = np.random.default_rng(seed), habit == "saved for doubles"
    x = rng.normal(0, SKILL, (sims, RIVALS, 1)) + rng.normal(0, WEEK, (sims, RIVALS, len(WEEKS)))
    a, b = np.indices((sims, RIVALS))
    taken = np.zeros(x.shape, bool)
    for chip, p in when(habit).items():
        k = 1 + rng.choice(19, (sims, RIVALS), p=p)
        k = np.where(taken[a, b, k], np.minimum(k + 1, 19), k)           # one chip a week
        taken[a, b, k] = True
        if chip == "wildcard":
            for later in range(WILDCARD[1]):
                ok = k + later < len(WEEKS)
                np.add.at(x, (a[ok], b[ok], k[ok] + later), WILDCARD[0])
        else:
            mean, spread = np.array([gain(chip, w, doubles) for w in WEEKS]).T
            x[a, b, k] += mean[k] + spread[k] * rng.standard_normal(k.shape)
    share, mean, spread = LAST_CHANCE
    x[:, :, 0] += (rng.random((sims, RIVALS)) < share) * rng.normal(mean, spread, (sims, RIVALS))
    third = {m: -np.partition(-np.cumsum(x[:, :, [w - 19 for w in ws]], axis=2), 2, axis=1)[:, 2]
             for m, ws in MONTHS.items()}
    return {"third": third, "doubles": doubles,
            "luck": rng.normal(0, WEEK, (sims, len(WEEKS))) + rng.normal(0, UNSURE, (sims, 1)),
            "chip": rng.standard_normal((sims, len(WEEKS)))}


def follow(plan, w: dict, edge: float = EDGE) -> np.ndarray:
    """Months you finish in the top 3, per sim and month, playing chips by ``plan``:
    a function of (gap, weeks left, month, gameweek) saying where to play one."""
    sims = len(w["luck"])
    left = {c: np.ones(sims, bool) for c in NAMES}
    boost, top = np.zeros((sims, len(WEEKS) + WILDCARD[1])), np.zeros((sims, len(MONTHS)))
    for m, (month, weeks) in enumerate(MONTHS.items()):
        total = np.zeros(sims)
        for i, gw in enumerate(weeks):
            k, n = gw - 19, len(weeks) - i
            gap = (w["third"][month][:, i - 1] if i else 0) - total
            go = np.broadcast_to(plan(gap, n, month, gw), sims) & (gw > 19)
            # A Wildcard while there are weeks to enjoy it, a Free Hit first in a blank.
            order = sorted(NAMES, key=lambda c: (not (w["doubles"] and c == "freehit" and gw in BLANKS),
                                                 (c == "wildcard") == (n < 3)))
            for c in order:
                now = go & left[c]
                left[c], go = left[c] & ~now, go & ~now
                if c == "wildcard":
                    boost[now, k:k + WILDCARD[1]] += WILDCARD[0]
                else:
                    mean, spread = gain(c, gw, w["doubles"])
                    total[now] += mean + spread * w["chip"][now, k]
            total += edge + w["luck"][:, k] + boost[:, k]
        top[:, m] = total > w["third"][month][:, -1]
    return top


def rule(within: float = WITHIN, finish: int = FINISH):
    return lambda gap, n, month, gw: n <= LAST_MONTH if month == "May" else (n <= finish) & (abs(gap) <= within)


PLANS = {
    "no chips": lambda gap, n, month, gw: False,
    "one a month, February to May": lambda gap, n, month, gw: gw in (27, 30, 33, 38),
    "all in February": lambda gap, n, month, gw: month == "February",
    "all for March": lambda gap, n, month, gw: gw in (27, 28, 29, 30),
    "all in May": lambda gap, n, month, gw: month == "May" and n <= 4,
    "the rule": rule(),
}


def model() -> pd.DataFrame:
    worlds = {h: world(h) for h in ("spread evenly", "as in GW1-19", "saved for doubles")}
    rows = {name: {h: follow(plan, w).mean(axis=0).sum() for h, w in worlds.items()} for name, plan in PLANS.items()}
    for edge in (0, 3):
        for name in ("one a month, February to May", "the rule"):
            rows[f"{name}; you {edge:+} a week"] = {h: follow(PLANS[name], w, edge).mean(axis=0).sum()
                                                    for h, w in worlds.items()}
    for within, finish in ((10, 3), (15, 3), (25, 3), (30, 3), (20, 2), (20, 4)):
        rows[f"within {within}, last {finish} weeks"] = {
            h: follow(rule(within, finish), w).mean(axis=0).sum() for h, w in worlds.items()}
    return pd.DataFrame(rows).T


# -------------------------------------------------------------------- replay

PAST = [[3, 4, 5], [6, 7, 8, 9], [10, 11, 12], [13, 14, 15, 16, 17, 18]]


class Replay:
    """The league's real scores, with the Triple Captains, Bench Boosts and Free Hits
    lifted out so that they can be put back in other weeks. Wildcards stay put."""

    def __init__(self, league: dict, points: pd.Series):
        self.weeks = [w for m in PAST for w in m]
        g, pk = league["gameweeks"], league["picks"]
        pk = pk.assign(p=[points.get(k, 0) for k in zip(pk["element"], pk["round"])])
        chip = g.dropna(subset=["chip"]).set_index(["entry", "round"])["chip"].to_dict()
        self.real = g.pivot(index="entry", columns="round", values="net")[self.weeks]
        boosted = np.array([chip.get(k) == "bboost" for k in zip(pk["entry"], pk["round"])])

        def table(rows):
            t = rows.pivot_table(index="entry", columns="round", values="p", aggfunc="sum")
            return t.reindex(index=self.real.index, columns=self.weeks).fillna(0).to_numpy(float)

        # A chip's worth in any week: the captain once more, the bench, or 6 for a Free Hit.
        self.worth = {"3xc": table(pk[pk["multiplier"] >= 2]),
                      "bboost": table(pk[(pk["multiplier"] == 0) | (boosted & (pk["slot"] >= 12))])}
        self.worth["freehit"] = np.full_like(self.worth["3xc"], GAIN["freehit"][0])
        at = {w: i for i, w in enumerate(self.weeks)}
        self.months = [[at[w] for w in m] for m in PAST]
        self.chips = [{c: at[w] for (e, w), c in chip.items() if e == t and w in at and c in self.worth}
                      for t in self.real.index]
        self.busy = [{at[w] for (e, w), c in chip.items() if e == t and w in at and c == "wildcard"}
                     for t in self.real.index]
        self.net = self.real.to_numpy(float)
        self.bare = self.net.copy()
        for i, held in enumerate(self.chips):
            for c, j in held.items():
                self.bare[i, j] -= self.worth[c][i, j]

    def third(self, i: int, weeks: list[int]) -> float:
        return np.sort(np.delete(self.net[:, weeks].sum(axis=1), i))[::-1][2]

    def months_won(self, i: int, plan) -> float:
        """Top-3 months for team ``i``; ``plan`` takes (gap, weeks left, month number)."""
        left, y, won = [c for c in self.worth if c in self.chips[i]], self.bare[i].copy(), 0.0
        for m, weeks in enumerate(self.months):
            for k, j in enumerate(weeks):
                gap = self.third(i, weeks[:k]) - y[weeks[:k]].sum() if k else 0
                if left and j not in self.busy[i] and plan(gap, len(weeks) - k, m):
                    y[j] += self.worth[left.pop(0)][i, j]
            won += self.finish(i, y[weeks].sum(), weeks)
        return won

    def finish(self, i: int, total: float, weeks: list[int]) -> float:
        bar = self.third(i, weeks)
        return float(total > bar) + 0.5 * float(total == bar)

    def at_random(self, i: int, draws: int = 200) -> float:
        rng, won = np.random.default_rng(i), 0.0
        free = [j for j in range(len(self.weeks)) if j not in self.busy[i]]
        for _ in range(draws):
            y = self.bare[i].copy()
            for c, j in zip(self.chips[i], rng.choice(free, len(self.chips[i]), replace=False)):
                y[j] += self.worth[c][i, j]
            won += sum(self.finish(i, y[w].sum(), w) for w in self.months)
        return won / draws


def replay() -> pd.DataFrame:
    import league as L
    import planner as P
    r = Replay(L.load(), P.load_fpl().groupby(["element", "round"])["total_points"].sum())
    teams = [i for i, c in enumerate(r.chips) if c]

    def by_rule(within, finish):
        return lambda gap, n, m: n <= LAST_MONTH if m == 3 else n <= finish and abs(gap) <= within

    plans = {"no chips": lambda *_: False, "one a month, the last week": lambda gap, n, m: n == 1,
             "the rule": by_rule(WITHIN, FINISH)}
    plans |= {f"within {w}, last {f} weeks": by_rule(w, f) for w, f in ((10, 3), (15, 3), (25, 3), (30, 3), (20, 2), (20, 4))}
    won = {"as they played them": [sum(r.finish(i, r.net[i, w].sum(), w) for w in r.months) for i in teams],
           "random weeks": [r.at_random(i) for i in teams],
           **{n: [r.months_won(i, p) for i in teams] for n, p in plans.items()}}
    d = pd.DataFrame(won, index=teams)
    out = pd.DataFrame({"top-3 months a team": d.mean()})
    for name, base in (("random weeks", "random weeks"), ("their own timing", "as they played them")):
        ahead = d.sub(d[base], axis=0)
        out[f"against {name}"], out[f"+/- {name}"] = ahead.mean(), ahead.std() / len(d) ** 0.5
    out.attrs["teams"], out.attrs["chips"] = len(teams), sum(len(c) for c in r.chips)
    return out


def main() -> None:
    import league as L
    print("January to May in the model: months in the top 3, by how rivals use their chips\n")
    print(model().round(2).to_string())
    if not L.available():
        print("\nThe league_*.csv files are not here, so the real scores are not replayed.")
        return
    t = replay()
    print(f"\nSeptember to December on real scores: {t.attrs['chips']} chips, {t.attrs['teams']} teams, moved to other weeks\n")
    print(t.round(3).to_string())


if __name__ == "__main__":
    main()
