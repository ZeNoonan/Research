"""Games played by the real rules, to answer practical questions.

    python3 experiments.py duels     which group beats which, at which cash
    python3 experiments.py choices   cash reserve, how far to build, jail
    python3 experiments.py games     how long a four-player game lasts
    python3 experiments.py board     where tokens land, and after jail
    python3 experiments.py           all four

Each part writes its own file in ../results/, so they can run side by side.
Seeds are fixed: the same command gives the same numbers.
"""

import json
import random
import statistics
import sys
from multiprocessing import Pool
from pathlib import Path

from board import (
    GROUPS, RAILROADS, STREET_BY_SQUARE, UTILITIES, UTILITY_MULT,
)
from engine import PRICE, Game, Policy, Rules, duel
from markov import JAIL_STATES, N_STATES, outcomes

RESULTS = Path(__file__).resolve().parent.parent / "results"
COLOURS = list(GROUPS)


def save(name, data):
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / name).write_text(json.dumps(data, indent=1) + "\n")
    print("wrote", name, flush=True)


# ------------------------------------------------------------------- duels
DUEL_CASH = (300, 600, 1000, 1500, 2500)
DUEL_GAMES = 1000


def duel_cell(job):
    a, b, ca, cb, seed = job
    rng = random.Random(seed)
    wins = [0, 0]
    for _ in range(DUEL_GAMES):
        w = duel(rng, [[a], [b]], [ca, cb])
        if w is not None:
            wins[w] += 1
    return [a, b, ca, cb, wins[0], wins[1]]


def duels():
    jobs = []
    for i, a in enumerate(COLOURS):
        for b in COLOURS[i + 1:]:
            for ca in DUEL_CASH:
                for cb in DUEL_CASH:
                    jobs.append((a, b, ca, cb, 1000 + len(jobs)))
    with Pool() as pool:
        cells = pool.map(duel_cell, jobs, chunksize=4)
    save("duels.json", {"games": DUEL_GAMES, "cash": DUEL_CASH,
                        "cells": cells})


# ------------------------------------------------- a four-player table
# $1,000 each once the board is sold: about 40 rolls apiece at roughly $28 of
# Bank money a roll, on top of $1,500, less a quarter of the $5,690 of deeds.
TABLE_CASH = 1000
MAX_ROLLS = 5000
SETTINGS = {
    "printed": Rules(),
    "house": Rules(go_landing_bonus=100, parking_seed=500, parking_pot=True),
}


def dealt_table(rng, sets, policies=None, rules=None):
    """The board once trading is done: everyone holds `sets` complete colour
    groups, and every other deed is scattered so that nobody has a third."""
    g = Game(4, rng, [TABLE_CASH] * 4, policies, rules)
    groups = COLOURS[:]
    rng.shuffle(groups)
    for i, c in enumerate(groups):
        if i < 4 * sets:
            g.give(i % 4, GROUPS[c])
        else:
            for q, p in zip(GROUPS[c], rng.sample(range(4), len(GROUPS[c]))):
                g.give(p, [q])
    for q in (*RAILROADS, *UTILITIES):
        g.give(rng.randrange(4), [q])
    for p in range(4):
        g.develop(p)
    return g


def swap(job):
    """Two players have swapped their way to a set each; the other two have
    none. Returns how often one of the two swappers wins."""
    games, seed = job
    rng = random.Random(seed)
    wins = [0, 0, 0]                # a swapper, someone else, still going
    for _ in range(games):
        g = Game(4, rng, [TABLE_CASH] * 4)
        seats = rng.sample(range(4), 2)
        groups = rng.sample(COLOURS, 8)
        for i, c in enumerate(groups):
            if i < 2:
                g.give(seats[i], GROUPS[c])
            else:
                for q, p in zip(GROUPS[c],
                                rng.sample(range(4), len(GROUPS[c]))):
                    g.give(p, [q])
        for q in (*RAILROADS, *UTILITIES):
            g.give(rng.randrange(4), [q])
        for p in range(4):
            g.develop(p)
        w = g.play(MAX_ROLLS)
        wins[2 if w is None else 0 if w in seats else 1] += 1
    return wins


# One player does this; the other three play the baseline.
BASELINE = dict(reserve=150, max_level=5, jail="stay", spread=True)
CHOICES = [("reserve", v) for v in (0, 50, 100, 150, 200, 300, 400, 600)] + [
    ("max_level", 3), ("max_level", 4), ("max_level", 5),
    ("jail", "leave"), ("jail", "stay"), ("spread", False), ("spread", True)]


def one_choice(job):
    sets, name, value, games, seed = job
    rng = random.Random(seed)
    wins = 0
    for _ in range(games):
        seat = rng.randrange(4)
        pol = [Policy(**{**BASELINE, **({name: value} if i == seat else {})})
               for i in range(4)]
        wins += dealt_table(rng, sets, pol).play(MAX_ROLLS) == seat
    return [sets, name, value, games, wins]


def buying_phase(job):
    """Four players on an empty board, one of whom sits in jail instead of
    paying to leave. Counts deeds bought until the board is sold or 400 rolls
    have gone. Nobody builds: this is about the race to buy."""
    games, seed = job
    rng = random.Random(seed)
    stay = leave = 0
    for _ in range(games):
        seat = rng.randrange(4)
        pol = [Policy(jail="stay" if i == seat else "leave", reserve=10 ** 9)
               for i in range(4)]
        g = Game(4, rng, [1500] * 4, pol)
        while g.rolls < 400 and len(g.owner) < 28:
            for p in range(4):
                if g.alive[p]:
                    g.turn(p)
        n = [g.count(p, PRICE) for p in range(4)]
        stay += n[seat]
        leave += (sum(n) - n[seat]) / 3
    return [stay, leave, games]


def choices():
    jobs = [(sets, name, value, 1250, 50_000 + 1000 * k + part)
            for sets in (1, 2) for k, (name, value) in enumerate(CHOICES)
            for part in range(8)]
    with Pool() as pool:
        raw = pool.map(one_choice, jobs, chunksize=2)
        buy = pool.map(buying_phase, [(750, 90_000 + i) for i in range(8)])
    merged = {}
    for sets, name, value, games, wins in raw:
        m = merged.setdefault((sets, name, value), [0, 0])
        m[0] += games
        m[1] += wins
    n = sum(b[2] for b in buy)
    save("choices.json", {
        "one_against_three": [[*k, *v] for k, v in merged.items()],
        "buying_phase": {"games": n,
                         "deeds_if_staying": sum(b[0] for b in buy) / n,
                         "deeds_if_leaving": sum(b[1] for b in buy) / n},
    })


# ------------------------------------------------------------- game length
def length(job):
    """Rolls until one player is left, or None. sets=0 is a game from the
    first roll in which everyone buys what they land on and nobody trades."""
    setting, sets, games, seed = job
    rng = random.Random(seed)
    out = []
    for _ in range(games):
        rules = SETTINGS[setting]
        g = (dealt_table(rng, sets, rules=rules) if sets
             else Game(4, rng, [1500] * 4, rules=rules))
        out.append(g.rolls if g.play(MAX_ROLLS) is not None else None)
    return setting, sets, out


def games():
    jobs = [(s, n, 100, 200_000 + 10_000 * k + 1000 * n + i)
            for k, s in enumerate(SETTINGS) for n in (0, 1, 2)
            for i in range(20)]
    with Pool() as pool:
        raw = pool.map(length, jobs, chunksize=1)
        swaps = pool.map(swap, [(250, 300_000 + i) for i in range(8)])
    lengths = {}
    for s, n, out in raw:
        lengths.setdefault(f"{s}_{n}", []).extend(out)
    marks = (100, 200, 300, 500, 1000, 2000, MAX_ROLLS)
    summary = {}
    for key, out in lengths.items():
        whole = [x if x is not None else float("inf") for x in out]
        mid = statistics.median(whole)
        summary[key] = {
            "games": len(out),
            "median_rolls": None if mid == float("inf") else mid,
            "over_by": [sum(x <= m for x in whole) for m in marks]}
    save("games.json", {
        "marks": marks, "tables": summary,
        "swap": dict(zip(("swapper", "other", "undecided"),
                         map(sum, zip(*swaps))))})


# ------------------------------------------------------------------- board
def board():
    """Exact results from the 120-state chain: no random numbers here."""
    table = [[(o.prob, o.state) for o in outcomes(s)] for s in range(N_STATES)]

    def reach(targets, rolls):
        """Chance of ending a roll on any of `targets` within the next
        `rolls` rolls, starting as you leave jail (on Just Visiting)."""
        live = {10: 1.0}
        hit = 0.0
        steps = []
        for _ in range(rolls):
            nxt = {}
            for s, w in live.items():
                for p, t in table[s]:
                    if t not in JAIL_STATES and t % 40 in targets:
                        hit += w * p
                    else:
                        nxt[t] = nxt.get(t, 0.0) + w * p
            live = nxt
            steps.append(hit)
        return steps

    first = [0.0] * 40
    for p, t in table[10]:
        first[30 if t in JAIL_STATES else t % 40] += p
    sets = {**GROUPS, "railroads": RAILROADS, "utilities": UTILITIES}
    # Worst single roll for an opponent facing the orange group.
    orange = set(GROUPS["orange"])
    worst = max((sum(p for p, t in table[s]
                     if t not in JAIL_STATES and t % 40 in orange), s)
                for s in range(40))
    save("after_jail.json", {
        "first_roll": first,
        "within": {g: reach(set(m), 3) for g, m in sets.items()},
        "orange_best_roll": {"from": worst[1], "chance": worst[0]},
    })


if __name__ == "__main__":
    parts = {"duels": duels, "choices": choices, "games": games,
             "board": board}
    for name in sys.argv[1:] or parts:
        parts[name]()
