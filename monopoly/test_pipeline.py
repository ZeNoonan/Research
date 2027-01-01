"""Independent check of every figure on the two Monopoly pages.

    python3 test_pipeline.py               must end "All checks passed"
    python3 test_pipeline.py --self-test   must catch every planted fault

Standard library only, and it NEVER imports anything from analysis/ or
build_site.py. Keep it that way. The board, the cards, the odds and a complete
second game engine are written out again below, so a mistake in the pipeline
cannot hide by being in the check as well.

What it covers
    exact figures   odds of each square, Bank money, rents, returns on houses,
                    values, jail odds, the Ann and Ben example
    the articles    every row of the scoreboard, its grade and the counts
    computer games  the arithmetic from the raw counts, and the counts
                    themselves: a sample is replayed here with this file's
                    own engine and must agree within sampling error
    the pages       numbers in the text and in the data block, links, and
                    nothing loaded from another site
"""

import json
import math
import random
import re
import sys
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ------------------------------------------------------------- the board again
# square: set, price, house cost, rents with 0-4 houses and a hotel
STREET = {
    1: ("brown", 60, 50, (2, 10, 30, 90, 160, 250)),
    3: ("brown", 60, 50, (4, 20, 60, 180, 320, 450)),
    6: ("lightblue", 100, 50, (6, 30, 90, 270, 400, 550)),
    8: ("lightblue", 100, 50, (6, 30, 90, 270, 400, 550)),
    9: ("lightblue", 120, 50, (8, 40, 100, 300, 450, 600)),
    11: ("pink", 140, 100, (10, 50, 150, 450, 625, 750)),
    13: ("pink", 140, 100, (10, 50, 150, 450, 625, 750)),
    14: ("pink", 160, 100, (12, 60, 180, 500, 700, 900)),
    16: ("orange", 180, 100, (14, 70, 200, 550, 750, 950)),
    18: ("orange", 180, 100, (14, 70, 200, 550, 750, 950)),
    19: ("orange", 200, 100, (16, 80, 220, 600, 800, 1000)),
    21: ("red", 220, 150, (18, 90, 250, 700, 875, 1050)),
    23: ("red", 220, 150, (18, 90, 250, 700, 875, 1050)),
    24: ("red", 240, 150, (20, 100, 300, 750, 925, 1100)),
    26: ("yellow", 260, 150, (22, 110, 330, 800, 975, 1150)),
    27: ("yellow", 260, 150, (22, 110, 330, 800, 975, 1150)),
    29: ("yellow", 280, 150, (24, 120, 360, 850, 1025, 1200)),
    31: ("green", 300, 200, (26, 130, 390, 900, 1100, 1275)),
    32: ("green", 300, 200, (26, 130, 390, 900, 1100, 1275)),
    34: ("green", 320, 200, (28, 150, 450, 1000, 1200, 1400)),
    37: ("darkblue", 350, 200, (35, 175, 500, 1100, 1300, 1500)),
    39: ("darkblue", 400, 200, (50, 200, 600, 1400, 1700, 2000)),
}
STATION, UTILITY = (5, 15, 25, 35), (12, 28)
SETS = {}
for _q, _s in STREET.items():
    SETS.setdefault(_s[0], []).append(_q)
COLOURS = list(SETS)
PRICE = {**{q: s[1] for q, s in STREET.items()},
         **dict.fromkeys(STATION, 200), **dict.fromkeys(UTILITY, 150)}
# Cards: a number is money from the Bank, ("go", square) a move, and so on.
CHANCE = [("go", 0), ("go", 24), ("go", 11), ("next", UTILITY),
          ("next", STATION), ("next", STATION), 50, "free", "back", "jail",
          ("fix", 25, 100), -15, ("go", 5), ("go", 39), ("each", -50), 150]
CHEST = [("go", 0), 200, -50, 45, "free", "jail", ("each", 50), 100, 20, 100,
         -100, -150, 25, ("fix", 40, 115), 10, 100]
CARD_AT = {7: CHANCE, 22: CHANCE, 36: CHANCE, 2: CHEST, 17: CHEST, 33: CHEST}
TAX = {4: 200, 38: 75}
BUILD = ("orange", "lightblue", "darkblue", "red", "yellow", "pink", "green",
         "brown")                                # the order players build in
BETA = {"brown": .0333, "lightblue": .0765, "pink": .0436, "orange": .1189,
        "red": .0289, "yellow": .0341, "green": .0077, "darkblue": .0644,
        "stations": 0., "utilities": 0.}         # Brown's, page 14
# Page 14 again: rent and value early, rent and value late, highest value.
PRINTED = {
    "brown": (.24, 435, 14.20, 235, 1002),
    "lightblue": (.87, 510, 36.81, 610, 1263),
    "pink": (1.53, 529, 57.34, 950, 1164),
    "orange": (2.44, 618, 80.35, 1332, 1592),
    "red": (3.06, 601, 87.36, 1448, 1575),
    "yellow": (3.40, 632, 87.45, 1450, 1619),
    "green": (3.92, 530, 96.78, 1604, 1662),
    "darkblue": (3.93, 694, 80.65, 1337, 2606),
    "stations": (23.04, 1429, 23.04, 382, 1429),
    "utilities": (3.69, 229, 3.69, 61, 229)}
ODDS = [2.92, 2.01, 1.78, 2.04, 2.20, 2.80, 2.13, .82, 2.19, 2.17, 2.14, 2.56,
        2.62, 2.18, 2.43, 2.64, 2.68, 2.30, 2.82, 2.81, 2.82, 2.61, 1.04, 2.57,
        3.00, 2.89, 2.54, 2.52, 2.65, 2.44, 9.39, 2.52, 2.48, 2.23, 2.36, 2.29,
        .82, 2.06, 2.06, 2.49]                   # page 13


# ------------------------------------------------------------------ exact odds
def after_landing(q, trips=0, by_card=0):
    """Where a piece ends up after landing on q: (chance, square or 'jail',
    Bank money from cards, Go trips made by card, double station rents)."""
    if q == 30:
        return [(1.0, "jail", 0, by_card, 0)]
    if q not in CARD_AT:
        return [(1.0, q, 0, by_card, 0)]
    out = []
    for card in CARD_AT[q]:
        p = 1 / 16
        if card == "jail":
            out.append((p, "jail", 0, by_card, 0))
        elif card == "back":
            out += [(p * a, b, c, d, e)
                    for a, b, c, d, e in after_landing(q - 3, 0, by_card)]
        elif isinstance(card, tuple) and card[0] in ("go", "next"):
            to = (card[1] if card[0] == "go" else
                  min(card[1], key=lambda x: (x - q) % 40))
            out.append((p, to, 0, by_card + (to <= q),
                        int(card == ("next", STATION))))
        else:
            out.append((p, q, card if isinstance(card, int) else 0, by_card,
                        0))
    return out


def step(state):
    """One roll. States: (square, doubles so far) or ('jail', turn).
    Yields (chance, next state, Bank money, Go trips by card, double rents,
    whether it passed Go twice)."""
    place, k = state
    for a in range(1, 7):
        for b in range(1, 7):
            p, money, twin = 1 / 36, 0, a == b
            if place == "jail":
                if not twin and k < 3:
                    yield p, ("jail", k + 1), 0, 0, 0, 0
                    continue
                if not twin:
                    money -= 50
                to, nxt, lap = 10 + a + b, 0, False
            else:
                if twin and k == 2:
                    yield p, ("jail", 1), 0, 0, 0, 0
                    continue
                to, nxt = place + a + b, k + 1 if twin else 0
                lap = to >= 40
                to %= 40
                money += 200 * lap
            for c, end, cash, trips, double in after_landing(to):
                m = money + cash + 200 * trips - TAX.get(end, 0)
                # Past Go by dice onto Chance, then past Go again to Reading.
                both = int(trips > 0 and lap and to == 7 and end == 5)
                yield (p * c, ("jail", 1) if end == "jail" else (end, nxt), m,
                       trips, double, both)


def long_run():
    graph, todo = {}, [(0, 0)]
    while todo:
        s = todo.pop()
        if s not in graph:
            graph[s] = list(step(s))
            todo += [t[1] for t in graph[s]]
    w = {s: 1 / len(graph) for s in graph}
    for _ in range(400):
        new = dict.fromkeys(graph, 0.0)
        for s, x in w.items():
            for t in graph[s]:
                new[t[1]] += x * t[0]
        w = new
    odds = [0.0] * 40
    for (place, _), x in w.items():
        odds[30 if place == "jail" else place] += x

    def mean(i):
        return sum(x * t[0] * t[i] for s, x in w.items() for t in graph[s])
    return graph, odds, {"bank": mean(2), "card_trips": mean(3),
                         "double_rent": mean(4), "both": mean(5)}, w


def card_visits(graph, w):
    """How often each kind of card square is landed on, repairs included:
    dice landings on Chance and Chest, plus Chance's 'go back 3' from 36."""
    hit = dict.fromkeys(CARD_AT, 0.0)
    for (place, k), x in w.items():
        for a in range(1, 7):
            for b in range(1, 7):
                if place == "jail":
                    if a != b and k < 3:
                        continue
                    to = 10 + a + b
                elif a == b and k == 2:
                    continue
                else:
                    to = (place + a + b) % 40
                if to in hit:
                    hit[to] += x / 36
    hit[33] += hit[36] / 16
    chance = hit[7] + hit[22] + hit[36]
    chest = hit[2] + hit[17] + hit[33]
    return ((chance * 25 + chest * 40) / 16, (chance * 100 + chest * 115) / 16)


def exact():
    graph, odds, flow, w = long_run()
    house, hotel = card_visits(graph, w)
    x = {"odds": odds, "bank": flow["bank"], "house": house, "hotel": hotel,
         "narrow": flow["bank"] - 200 * flow["card_trips"]
         + 200 * flow["both"]}
    station = sum(odds[q] for q in STATION)
    utility = sum(odds[q] for q in UTILITY)
    x["station_rent"] = 200 * (station + flow["double_rent"])
    x["utility_rent"] = 70 * utility
    x["flat"] = (sum(s[3][0] * odds[q] for q, s in STREET.items())
                 + 25 * station + 28 * utility)
    for name, h in (("three", 3), ("hotels", 5)):
        x[name] = (sum(s[3][h] * odds[q] for q, s in STREET.items())
                   + x["station_rent"] + x["utility_rent"])
    x["sets"] = {}
    # The rate that turns the stations' printed $23.04 into $1,429 and $382.
    early, late = 23.04 / 1429, 23.04 / 382
    for g, qs in SETS.items():
        rent = [sum(STREET[q][3][h] * odds[q] * (1 if h else 2) for q in qs)
                for h in range(6)]
        one = sum(STREET[q][2] for q in qs)
        gain = [100 * (b - a) / one for a, b in zip(rent, rent[1:])]
        x["sets"][g] = {
            "price": sum(STREET[q][1] for q in qs), "one": one, "rent": rent,
            "gain": gain, "payback": 3 * one / (rent[3] - rent[0]),
            "chance": sum(odds[q] for q in qs)}
    for g, rent, ch, price in (
            ("stations", x["station_rent"], station, 800),
            ("utilities", x["utility_rent"], utility, 300)):
        x["sets"][g] = {"price": price, "rent": [rent] * 6, "chance": ch}
    for g, d in x["sets"].items():
        b = BETA[g]
        d["early"] = (d["rent"][0] + b * 23.62 / (3 * b + early)) / early
        d["late"] = d["rent"][5] / late

    # Leaving jail: odds of the first roll, and of reaching a set in n rolls.
    x["first"] = [0.0] * 40
    for t in graph[10, 0]:
        x["first"][30 if t[1][0] == "jail" else t[1][0]] += t[0]
    live, hit, x["orange"] = {(10, 0): 1.0}, 0.0, []
    for _ in range(3):
        new = {}
        for s, v in live.items():
            for t in graph[s]:
                if t[1][0] in SETS["orange"]:
                    hit += v * t[0]
                else:
                    new[t[1]] = new.get(t[1], 0) + v * t[0]
        live = new
        x["orange"].append(hit)
    x["orange_best"] = max(sum(t[0] for t in graph[q, 0]
                               if t[1][0] in SETS["orange"])
                           for q in range(40) if (q, 0) in graph)
    return x


def ann_and_ben(bank, lead=5.0, growth=0.04):
    """Small steps through the two-player growth equation."""
    a = b = t = best = 0.0
    peak, h = 0.0, 1e-4
    while b >= 0:
        gap = lead + growth * (a - b)
        a, b, t = a + h * (bank + gap), b + h * (bank - gap), t + h
        if b > best:
            best, peak = b, t
    return peak, t


# ------------------------------------------------------- a second game engine
class Table:
    """Plays by the rules in README.md, 'How the computer players behave'."""

    def __init__(self, rng, cash, how=None, house_rules=False, idle=False):
        n = self.n = len(cash)
        self.r, self.cash, self.house_rules = rng, list(cash), house_rules
        self.how = how or [{} for _ in range(n)]
        self.at, self.jail = [0] * n, [0] * n
        self.free = [[] for _ in range(n)]
        self.inn = list(range(n))
        self.own, self.h, self.mort = {}, dict.fromkeys(STREET, 0), set()
        self.idle = idle              # True: unowned squares do nothing
        self.left, self.hot = 32, 12
        self.deck = {0: CHANCE[:], 1: CHEST[:]}
        for d in self.deck.values():
            rng.shuffle(d)
        self.rolls = self.pot = 0

    def whole(self, p, g):
        return all(self.own.get(q) == p for q in SETS[g])

    def find(self, p, need):
        """Mortgage loose cards, then unbuilt sets; then sell houses."""
        while self.cash[p] < need:
            loose, whole = [], []
            for q, o in self.own.items():
                if o == p and q not in self.mort:
                    g = STREET[q][0] if q in STREET else None
                    if g is None or not self.whole(p, g):
                        loose.append(q)
                    elif not any(self.h[m] for m in SETS[g]):
                        whole.append(q)
            if loose or whole:
                q = min(loose or whole, key=lambda m: (
                    STREET[m][3][0] if m in STREET else
                    25 if m in STATION else 28, m))
                self.mort.add(q)
                self.cash[p] += PRICE[q] // 2
                continue
            for g in reversed(BUILD):
                up = [q for q in SETS[g] if self.own.get(q) == p and self.h[q]]
                if up:
                    break
            else:
                return
            q = max(up, key=lambda m: (self.h[m], -STREET[m][3][5]))
            was = self.h[q]
            if was == 5:
                self.h[q] = min(4, self.left)
                self.left -= self.h[q]
                self.hot += 1
            else:
                self.h[q] -= 1
                self.left += 1
            self.cash[p] += (was - self.h[q]) * STREET[q][2] // 2

    def pay(self, p, amount, to=None, pot=True):
        if amount <= 0 or p not in self.inn:
            return
        self.find(p, amount)
        given = min(amount, self.cash[p])
        self.cash[p] -= given
        if to is not None:
            self.cash[to] += given
        elif self.house_rules and pot:
            self.pot += given
        if given < amount:
            self.broke(p, to)

    def broke(self, p, to):
        self.inn.remove(p)
        for q in [q for q, o in self.own.items() if o == p]:
            if to is not None:
                self.own[q] = to
            elif self.inn:
                self.mort.discard(q)
                rich = max(self.inn, key=lambda i: self.cash[i])
                self.cash[rich] -= min(self.cash[rich], PRICE[q] // 2)
                self.own[q] = rich
        if to is not None:
            self.free[to] += self.free[p]
        else:
            for d in self.free[p]:
                self.deck[d].append("free")
        self.free[p] = []

    def build(self, p):
        how = self.how[p]
        keep, top = how.get("keep", 150), how.get("top", 5)
        levels = [3, top] if how.get("level", True) and top > 3 else [top]
        for cap in levels:
            for g in BUILD:
                qs = SETS[g]
                if not self.whole(p, g):
                    continue
                for q in qs:
                    fee = PRICE[q] // 2 + PRICE[q] // 20
                    if q in self.mort:
                        if self.cash[p] - fee < keep:
                            break
                        self.cash[p] -= fee
                        self.mort.remove(q)
                if self.mort & set(qs):
                    continue
                cost = STREET[qs[0]][2]
                while self.cash[p] - cost >= keep:
                    q = min(qs, key=lambda m: (self.h[m], -STREET[m][3][5]))
                    if self.h[q] >= cap:
                        break
                    if self.h[q] == 4:
                        if self.hot == 0:
                            break
                        self.hot, self.left = self.hot - 1, self.left + 4
                    elif self.left == 0:
                        break
                    else:
                        self.left -= 1
                    self.h[q] += 1
                    self.cash[p] -= cost
        for q in (*STATION, *UTILITY):
            fee = PRICE[q] // 2 + PRICE[q] // 20
            if (self.own.get(q) == p and q in self.mort
                    and self.cash[p] - fee >= keep):
                self.cash[p] -= fee
                self.mort.remove(q)

    def lock(self, p):
        self.at[p], self.jail[p] = 10, 1

    def land(self, p, roll, special=False):
        q = self.at[p]
        if q == 30:
            self.lock(p)
        elif q in TAX:
            self.pay(p, TAX[q])
        elif q in CARD_AT:
            self.card(p, 0 if CARD_AT[q] is CHANCE else 1, roll)
        elif q == 0:
            self.cash[p] += 100 if self.house_rules else 0
        elif q == 20:
            if self.house_rules:
                self.cash[p] += 500 + self.pot
                self.pot = 0
        elif q in PRICE and q in self.own:
            o = self.own[q]
            if o != p and q not in self.mort:
                self.pay(p, self.rent(q, o, roll, special), o)
        elif q in PRICE and not self.idle and self.cash[p] >= PRICE[q]:
            self.cash[p] -= PRICE[q]
            self.own[q] = p

    def rent(self, q, o, roll, special):
        if q in STREET:
            g, _, _, rents = STREET[q]
            bare = 2 if not self.h[q] and self.whole(o, g) else 1
            return rents[self.h[q]] * bare
        kin = STATION if q in STATION else UTILITY
        k = sum(self.own.get(m) == o for m in kin)
        if kin is STATION:
            return 25 * 2 ** (k - 1) * (2 if special else 1)
        if special:
            return 10 * (self.r.randint(1, 6) + self.r.randint(1, 6))
        return (4 if k == 1 else 10) * roll

    def card(self, p, d, roll):
        c = self.deck[d].pop(0)
        if c == "free":
            self.free[p].append(d)
            return
        self.deck[d].append(c)
        if isinstance(c, int):
            if c > 0:
                self.cash[p] += c
            else:
                self.pay(p, -c)
        elif c == "jail":
            self.lock(p)
        elif c == "back":
            self.at[p] -= 3
            self.land(p, roll)
        elif c[0] == "fix":
            self.pay(p, sum(c[2] if h == 5 else c[1] * h
                            for q, h in self.h.items()
                            if h and self.own.get(q) == p))
        elif c[0] == "each":
            for o in list(self.inn):
                if o != p and p in self.inn:
                    if c[1] < 0:
                        self.pay(p, 50, o)
                    else:
                        self.pay(o, 50, p)
        else:
            here = self.at[p]
            to = (c[1] if c[0] == "go" else
                  min(c[1], key=lambda x: (x - here) % 40))
            self.cash[p] += 200 if to <= here else 0
            self.at[p] = to
            self.land(p, roll, c[0] == "next")

    def go(self, p):
        twins = 0
        while True:
            leave = self.how[p].get("jail", "auto")
            if leave == "auto":
                leave = ("leave" if not self.idle and len(self.own) < 28
                         else "stay")
            if self.jail[p] and leave == "leave":
                if self.free[p]:
                    self.deck[self.free[p].pop()].append("free")
                    self.jail[p] = 0
                elif self.cash[p] >= 50:
                    self.pay(p, 50)
                    self.jail[p] = 0
            a, b = self.r.randint(1, 6), self.r.randint(1, 6)
            self.rolls += 1
            if self.jail[p]:
                if a != b and self.jail[p] < 3:
                    self.jail[p] += 1
                    break
                if a != b:
                    self.pay(p, 50)
                    if p not in self.inn:
                        return
                self.jail[p], self.at[p] = 0, 10 + a + b
                self.land(p, a + b)
                break
            twins += a == b
            if twins == 3:
                self.lock(p)
                break
            self.at[p] += a + b
            if self.at[p] >= 40:
                self.at[p] -= 40
                self.cash[p] += 200
            self.land(p, a + b)
            if a != b or self.jail[p] or p not in self.inn:
                break
        if p in self.inn:
            self.build(p)

    def play(self, limit):
        while self.rolls < limit:
            for p in range(self.n):
                if p in self.inn:
                    self.go(p)
                    if len(self.inn) == 1:
                        return self.inn[0]
        return None


def deal(rng, holders, how=None, house_rules=False):
    """Four players with $1,000. `holders` lists who gets each of the first
    sets in a shuffled order; every other card is scattered."""
    t = Table(rng, [1000] * 4, how, house_rules)
    sets = rng.sample(COLOURS, 8)
    for i, g in enumerate(sets):
        if i < len(holders):
            owners = [holders[i]] * 3
        else:
            owners = rng.sample(range(4), 4)
        for q, p in zip(SETS[g], owners):
            t.own[q] = p
    for q in (*STATION, *UTILITY):
        t.own[q] = rng.randrange(4)
    for p in range(4):
        t.build(p)
    return t


def replay(job):
    """One batch of games. Returns (name, successes, games)."""
    name, n, seed = job
    rng = random.Random(f"{name}{seed}")
    kind, *arg = name
    good = 0
    for _ in range(n):
        if kind == "duel":
            a, b, ca, cb = arg
            swap = rng.random() < .5
            x, y, cx, cy = (b, a, cb, ca) if swap else (a, b, ca, cb)
            t = Table(rng, [cx, cy], idle=True)
            t.own = {q: p for p, g in enumerate((x, y)) for q in SETS[g]}
            t.build(0)
            t.build(1)
            w = t.play(3000)
            good += w is not None and (w == 1) == swap
        elif kind == "choice":
            sets, key, value = arg
            seat = rng.randrange(4)
            base = {"keep": 150, "top": 5, "jail": "stay", "level": True}
            how = [dict(base) for _ in range(4)]
            how[seat][key] = value
            good += deal(rng, [0, 1, 2, 3] * sets, how).play(5000) == seat
        elif kind == "length":
            sets, house_rules, by = arg
            t = (deal(rng, [0, 1, 2, 3] * sets, None, house_rules) if sets
                 else Table(rng, [1500] * 4, None, house_rules))
            good += t.play(by) is not None and t.rolls <= by
        elif kind == "swap":
            pair = rng.sample(range(4), 2)
            good += deal(rng, pair).play(5000) in pair
        elif kind == "buying":
            seat = rng.randrange(4)
            how = [{"keep": 1e9, "jail": "stay" if p == seat else "leave"}
                   for p in range(4)]
            t = Table(rng, [1500] * 4, how)
            while t.rolls < 400 and len(t.own) < 28:
                for p in list(t.inn):
                    if p in t.inn:
                        t.go(p)
            mine = sum(o == seat for o in t.own.values())
            good += mine if arg[0] == "stay" else (len(t.own) - mine) / 3
    return name, good, n


KEY = {"reserve": "keep", "max_level": "top", "jail": "jail",
       "spread": "level"}


def batches(duels):
    jobs = []
    cells = [c for c in duels["cells"]
             if tuple(c[:4]) in {("lightblue", "green", 1000, 1000),
                                 ("lightblue", "green", 2500, 2500),
                                 ("orange", "green", 300, 1000),
                                 ("orange", "green", 1000, 1000)}]
    cells += random.Random(11).sample(duels["cells"], 12)
    for c in cells:
        jobs.append((("duel", *c[:4]), 500))
    for sets, k, v, n in ((1, "reserve", 0, 1600), (1, "reserve", 300, 1600),
                          (1, "reserve", 600, 1600), (1, "max_level", 3, 1600),
                          (1, "max_level", 5, 1600), (2, "jail", "stay", 1600),
                          (2, "jail", "leave", 1600),
                          (2, "spread", False, 1600)):
        jobs += [(("choice", sets, KEY[k], v), n // 4)] * 4
    for sets, house, by, n in ((1, False, 100, 600), (2, False, 500, 600),
                               (2, True, 500, 600), (0, False, 1000, 300)):
        jobs += [(("length", sets, house, by), n // 2)] * 2
    jobs += [(("swap",), 300), (("buying", "stay"), 1000),
             (("buying", "leave"), 1000)]
    return [(name, n, i) for i, (name, n) in enumerate(jobs)]


# ------------------------------------------------- Part I and its odd figures
def growth_cases(n=200):
    """Steps through equation (1) and compares who pulls ahead with what the
    printed survival rule says. Also tests the printed solution."""
    rng = random.Random(3)
    agree = printed_ok = 0
    for _ in range(n):
        k = rng.randint(2, 6)
        a1, a = rng.uniform(1, 40), rng.uniform(1, 40) * (k - 1)
        b1, b = rng.uniform(.005, .09), rng.uniform(.005, .09)
        phi, w1, w = rng.uniform(5, 35), rng.uniform(0, 1500), \
            rng.uniform(0, 1500)
        m = (k - 1) * b1 + b
        r0, total = a + b * w, w1 + w

        def slope(t, x):
            return phi + (k - 1) * (a1 + b1 * x) - a - b * (
                k * phi * t + total - x)
        # The second derivative has the sign of C and never changes sign.
        bend = m * slope(0, w1) - b * k * phi
        rule = (a1 + b1 * w1 + b1 * phi / m) - (r0 / (k - 1) + b * phi / m)
        agree += (bend > 0) == (rule > 0)
        # As printed: W1(t) on both sides of the equation.
        base = [(b * k * phi * (t - 1 / m) - phi - (k - 1) * a1 + r0) / m
                for t in (0, 1, 1 + 1e-5)]
        c = w1 * (1 + b / m) - base[0]
        x1, x2 = ((c * math.exp(m * t) + y) / (1 + b / m)
                  for t, y in ((1, base[1]), (1 + 1e-5, base[2])))
        printed_ok += abs((x2 - x1) / 1e-5 - slope(1, x1)) < 1e-2
    return agree / n, printed_ok


def rent_roll(cards):
    cards = set(cards)
    full = {g for g, qs in SETS.items() if set(qs) <= cards}
    t = sum(STREET[q][3][5 if STREET[q][0] in full else 0]
            for q in cards if q in STREET)
    k, u = len(cards & set(STATION)), len(cards & set(UTILITY))
    return (t + k * 25 * 2 ** (k - 1) * (k > 0)
            + u * 7 * (4 if u == 1 else 10)) / 40


def spread(job):
    """No trading: rent rolls against the average, two ways of dealing."""
    walk, n, seed = job
    rng = random.Random(seed)
    gaps = []
    for _ in range(n):
        if walk:
            t = Table(rng, [1e9] * 4, [{"keep": 1e12, "jail": "leave"}] * 4)
            while len(t.own) < 28:
                for p in range(4):
                    t.go(p)
            own = t.own
        else:
            own = {q: rng.randrange(4) for q in PRICE}
        r = [rent_roll(q for q, o in own.items() if o == p) for p in range(4)]
        gaps += [x - sum(r) / 4 for x in r]
    return walk, gaps


# ------------------------------------------------------------------ the checks
def usd(x):
    return f"${x:,.0f}"


def cents(x):
    return f"${x:,.2f}"


def pct(x):
    return f"{100 * x:.0f}%"


def expected_rows(x):
    """What each scoreboard row should say: printed value, ours, step."""
    flat = sum(s[3][0] for s in STREET.values()) + 100 + 56
    full = sum(s[3][5] for s in STREET.values()) + 800 + 140
    cards = sum(c for c in CHANCE + CHEST if isinstance(c, int))
    good = sum(c for c in CHANCE + CHEST
               if isinstance(c, int) and c > 0)
    phi = (-275 + 1400 + 6 * cards / 32) / 40
    beta = {g: sum(STREET[q][3][5] - 2 * STREET[q][3][0] for q in qs)
            / (5 * sum(STREET[q][2] for q in qs)) / 40
            for g, qs in SETS.items()}
    hotel = {g: sum(STREET[q][3][5] for q in qs) for g, qs in SETS.items()}
    rows = [
        (30.40, phi, .01), (53.75, (1400 + 6 * good / 32 + 600) / 40, .01),
        (485, cards, 1), (547, flat, 1), (13.68, flat / 40, .01),
        (3.42, flat / 160, .01), (7.60, phi / 4, .01), (22790, full, 1),
        (570, full / 40, 1), (144, full / 160, 1), "sd", "below",
        (3.2, 100 * beta["green"], .1), (5.5, 100 * beta["lightblue"], .1),
        (4, 100 * sum(beta.values()) / 8, 1), (3950, hotel["green"], 1),
        (1700, hotel["lightblue"], 1), (.625, 1 / 1.6, .001),
        (161, 40 * (math.log(28.5) - math.log(.5)), 1),
        (18, 10000 / 1.04 ** 161, 1), "rule", "solution", "odds",
        (8.31, 100 * x["sets"]["orange"]["chance"], .01),
        (42, 100 * x["orange_best"], 1), (23.62, x["bank"], .01),
        (13.17, x["bank"] - (32 * x["house"] + 12 * x["hotel"]) / 2, .01),
        (.29, x["house"], .01), (.96, x["hotel"], .01), (1 / 16, 1 / 6, .001)]
    for g, (r0, v0, r5, v5, _) in PRINTED.items():
        d = x["sets"][g]
        rows += [(r0, d["rent"][0], .01), (v0, d["early"], 1),
                 (r5, d["rent"][5], .01), (v5, d["late"], 1)]
    return rows


def number(text):
    return float(re.sub(r"[^0-9.\-]", "", text))


def run_checks(pages, res, x, replays, spreads, growth):
    bad = []

    def ok(test, message):
        if not test:
            bad.append(message)

    shown = {}
    for name, html in pages.items():
        for key, value in re.findall(r'<span data-f="(\w+)">([^<]*)</span>',
                                     html):
            ok(shown.setdefault(key, value) == value,
               f"{name}: {key} is shown as two different values")
        ok("{{" not in html, f"{name}: a {{{{slot}}}} was left unfilled")
        ok(not re.search(r'(?:src|href)="https?://(?!github\.com/ZeNoonan/)',
                         html) and "@import" not in html
           and "url(http" not in html, f"{name}: loads or links elsewhere")
        ids = set(re.findall(r'\bid="([\w-]+)"', html))
        for link in re.findall(r'href="([^"]+)"', html):
            if link.startswith("#"):
                ok(link[1:] in ids | {"h", "ho"}, f"{name}: dead link {link}")
            elif not link.startswith("http"):
                ok(link in pages, f"{name}: link to missing page {link}")
    data = {}
    for name, html in pages.items():
        raw = re.search(r"const D=(\{.*?\});?\n", html)
        ok(raw, f"{name}: no data block")
        data[name] = json.loads(raw[1]) if raw else {}

    # Raw counts, worked through to percentages.
    table, marks = res["games"]["tables"], res["games"]["marks"]
    one = {(s, k, v): w / n for s, k, v, n, w
           in res["choices"]["one_against_three"]}
    duel = {}
    for a, b, ca, cb, u, v in res["duels"]["cells"]:
        duel[a, b, ca, cb] = u / res["duels"]["games"]
        duel[b, a, cb, ca] = v / res["duels"]["games"]

    def by(key, rolls):
        return table[key]["over_by"][marks.index(rolls)] / table[key]["games"]
    s = x["sets"]
    peak, out = ann_and_ben(x["bank"])
    buy = res["choices"]["buying_phase"]
    swap = res["games"]["swap"]
    played = (len(res["duels"]["cells"]) * res["duels"]["games"] + buy["games"]
              + sum(r[3] for r in res["choices"]["one_against_three"])
              + sum(t["games"] for t in table.values()) + sum(swap.values()))
    half = {k: t["median_rolls"] for k, t in table.items()}
    counts = {}
    for r in data["theory.html"].get("rows", []):
        counts[r[4]] = counts.get(r[4], 0) + 1
    want = {
        "games_played": f"{played / 1e6:.0f} million",
        "bank": usd(x["bank"]), "flat": usd(x["flat"]),
        "spare": usd(x["bank"] - x["flat"]), "three": usd(x["three"]),
        "hotels": usd(x["hotels"]),
        "traded_half": f"{half['printed_1']:.0f}",
        "traded_goes": f"{half['printed_1'] / 4:.0f}",
        "untraded_1000": pct(by("printed_0", 1000)),
        "untraded_5000": pct(by("printed_0", 5000)),
        "swap_win": pct(swap["swapper"] / sum(swap.values())),
        "peak": f"{peak:.0f}", "out": f"{out:.0f}",
        "gain1": cents(s["orange"]["gain"][0]),
        "gain2": cents(s["orange"]["gain"][1]),
        "gain3": cents(s["orange"]["gain"][2]),
        "orange_rolls": f"{s['orange']['payback']:.0f}",
        "jail_share": pct(x["odds"][30]),
        "orange_first": pct(x["orange"][0]),
        "orange_third": pct(x["orange"][2]),
        "orange_worth": usd(s["orange"]["early"]),
        "lightblue_worth": usd(s["lightblue"]["early"]),
        "gap": usd(s["orange"]["early"] - s["lightblue"]["early"]),
        "rail_worth": usd(s["stations"]["early"]),
        "lb_green_1000": pct(duel["lightblue", "green", 1000, 1000]),
        "lb_green_2500": pct(duel["lightblue", "green", 2500, 2500]),
        "poor_orange": pct(duel["orange", "green", 300, 1000]),
        "even_orange": pct(duel["orange", "green", 1000, 1000]),
        "deeds_leave": f"{buy['deeds_if_leaving']:.1f}",
        "deeds_stay": f"{buy['deeds_if_staying']:.1f}",
        "jail_stay": pct(one[2, "jail", "stay"]),
        "jail_leave": pct(one[2, "jail", "leave"]),
        "reserve_low": pct(sum(one[1, "reserve", v]
                               for v in (0, 50, 100)) / 3),
        "reserve_300": pct(one[1, "reserve", 300]),
        "reserve_600": pct(one[1, "reserve", 600]),
        "stop_three": pct(one[1, "max_level", 3]),
        "to_hotels": pct(one[1, "max_level", 5]),
        "finish_first": pct(one[2, "spread", False]),
        "spread_out": pct(one[2, "spread", True]),
        "loose_mortgage": "$90",
        "loose_rent": f"{100 * 14 * x['odds'][16]:.0f} cents",
        "loose_houses": usd(.9 * s["orange"]["gain"][2]),
        "house_half": f"{half['house_2']:.0f}",
        "printed_half": f"{half['printed_2']:.0f}",
        "house_500": pct(1 - by("house_2", 500)),
        "printed_500": pct(1 - by("printed_2", 500)),
        "phi_uniform": "$30.40", "phi_house": "$53.75",
        "phi_full": cents(x["bank"]), "phi_narrow": cents(x["narrow"]),
        "zone": "$7.60", "n_match": str(counts.get("match", 0)),
        "n_close": str(counts.get("close", 0)),
        "n_differ": str(counts.get("differs", 0)),
        "n_given": str(counts.get("given", 0)),
        "n_rows": str(len(data["theory.html"].get("rows", []))),
    }
    noisy = {"sd_random", "sd_walked", "below_random", "below_walked"}
    ok(set(shown) == set(want) | noisy,
       f"numbers on the pages without a check, or missing: "
       f"{sorted(set(shown) ^ (set(want) | noisy))}")
    for key, value in want.items():
        ok(shown.get(key) == value,
           f"{key}: the page says {shown.get(key)}, expected {value}")

    # Statements in the text that rest on the numbers.
    low = (300, 600, 1000, 1500, 2500)
    ok(all(duel["orange", g, c, c] > .5 for g in COLOURS for c in low
           if g not in ("orange", "lightblue")),
       "orange no longer beats every set but light blue")
    ok(all(duel["lightblue", "orange", c, c] > .5 for c in low[:3]),
       "light blue no longer leads orange when cash is short")
    ok(all(duel["brown", g, c, c] < .5 for g in COLOURS for c in low
           if g != "brown"), "brown as the only set now wins somewhere")
    ok(all((s[g]["gain"].index(max(s[g]["gain"])) == 2) == (g != "brown")
           for g in COLOURS), "the third house is not best on seven sets")
    dear = {g for g in COLOURS if s[g]["early"] < s[g]["price"]}
    ok(dear == {"red", "yellow", "green", "darkblue"},
       "the sets worth less than their price have changed")
    ok(x["odds"][30] / max(x["odds"][q] for q in STREET) > 3,
       "jail is no longer three times the busiest street")
    first3 = {g: sum(s[g]["gain"][:3]) / 3 for g in COLOURS}
    ok(all(min(s[g]["gain"][3:]) > max(v for k, v in first3.items()
                                       if k != g)
           for g in ("lightblue", "orange")),
       "hotels on orange or light blue no longer beat a new set")
    ok(all(max(s[g]["gain"][3:]) < min(v for k, v in first3.items()
                                       if k not in ("brown", g))
           for g in ("red", "yellow", "green", "darkblue")),
       "from red up, a new set no longer beats a fourth house")

    # The guide's data block.
    d = data["index.html"]
    for q, row in enumerate(d.get("squares", [])):
        st = STREET.get(q)
        g = (st[0] if st else "railroads" if q in STATION else
             "utilities" if q in UTILITY else None)
        ok(row[2] == g and abs(row[3] - x["odds"][q]) < 6e-5
           and row[4] == PRICE.get(q)
           and (row[5], row[6]) == ((list(st[3]), st[2]) if st
                                    else (None, None)),
           f"board square {q} is wrong: {row}")
    for g in COLOURS:
        m, c = d["groups"][g], s[g]
        ok(m["price"] == c["price"] and m["cost3"] == 3 * c["one"]
           and m["house"] == STREET[SETS[g][0]][2]
           and abs(m["chance"] - c["chance"]) < 6e-5
           and m["top"] == [max(STREET[q][3][h] for q in SETS[g])
                            for h in range(6)]
           and all(abs(a - b) < .006 for a, b in zip(m["gain"], c["gain"]))
           and abs(m["payback"] - c["payback"]) < .06
           and abs(m["worth"] - c["early"]) < .6, f"set {g} is wrong: {m}")
    for g, mine in (("railroads", "stations"), ("utilities", "utilities")):
        m, c = d["others"][g], s[mine]
        ok(m["price"] == c["price"] and abs(m["worth"] - c["early"]) < .6
           and abs(m["chance"] - c["chance"]) < 6e-5, f"{g} is wrong: {m}")
    e = d["economy"]
    for key, v in (("bank", x["bank"]), ("rent_unbuilt", x["flat"]),
                   ("rent_three", x["three"]), ("rent_hotels", x["hotels"])):
        ok(abs(e[key] - v) < .006, f"economy {key}: {e[key]} against {v}")
    ok(all(abs(a - b) < 6e-5 for a, b in zip(d["first_roll"], x["first"])),
       "the first roll out of jail is wrong")
    for key, name in (("traded", "printed_1"), ("untraded", "printed_0")):
        ok(d["length"]["rolls"] == marks and all(
            abs(v - by(name, m)) < 6e-4
            for v, m in zip(d["length"][key], marks)),
           f"games finished ({key}) don't follow from the counts")
    ok(len(d["duels"]) == 28 * 25 and all(
        [round(100 * u / 1000), round(100 * v / 1000)]
        == d["duels"].get(f"{a}|{b}|{ca}|{cb}")
        for a, b, ca, cb, u, v in res["duels"]["cells"]),
       "the trade tool doesn't follow from the counts")

    # The maths page: every row, its grade, and the value table.
    t = data["theory.html"]
    rows, exp = t["rows"], expected_rows(x)
    ok(len(rows) == len(exp), f"{len(rows)} rows, expected {len(exp)}")
    sd, below = spreads[False]
    for r, w in zip(rows, exp):
        if w == "sd":
            good = (r[2] == "28.63" and abs(number(r[3]) - sd) < .03 * sd
                    and r[4] == "differs")
        elif w == "below":
            good = (r[2] == "40" and abs(number(r[3]) - 100 * below) < 2
                    and r[4] == "differs")
        elif w == "rule":
            good = growth[0] == 1 and r[3] == "right in 500 of 500"
        elif w == "solution":
            good = growth[1] == 0 and r[4] == "differs"
        elif w == "odds":
            near = sum(abs(100 * a - b) < .0101
                       for a, b in zip(x["odds"], ODDS))
            good = near == 40 and r[3] == "40 of 40" and r[4] == "match"
        else:
            printed, mine, unit = w
            shown_step = 10 ** -len(r[3].partition(".")[2])
            grade = ("match" if abs(mine - printed) <= 1.5 * unit + 1e-9 else
                     "close" if abs(mine - printed) <= .015 * printed
                     else "differs")
            if "pin down" in r[5]:
                grade = "given"
            good = (abs(number(r[2]) - printed) < .51 * shown_step
                    and abs(number(r[3]) - mine) < .51 * shown_step + 1e-9
                    and r[4] == grade)
        ok(good, f"scoreboard row is wrong: {r[:5]}, expected {w}")
    for r in t["table"]:
        g = "stations" if r[0] == "railroads" else r[0]
        p, c = PRINTED[g], s[g]
        ok(r[2] == BETA[g] and (r[4], r[7], r[9]) == (p[1], p[3], p[4])
           and abs(r[3] - c["rent"][0]) < .006
           and abs(r[5] - c["early"]) < .6 and abs(r[6] - c["rent"][5]) < .006
           and abs(r[8] - c["late"]) < .6, f"value table: {r}")
    for walk, a, b in ((False, "sd_random", "below_random"),
                       (True, "sd_walked", "below_walked")):
        sd, below = spreads[walk]
        ok(abs(number(shown.get(a, "0")) - sd) < .03 * sd
           and abs(number(shown.get(b, "0")) - 100 * below) < 2.5,
           f"{a}/{b}: page {shown.get(a)}, {shown.get(b)}; "
           f"here {sd:.2f}, {100 * below:.1f}%")

    # The games, played again by the engine in this file.
    for name, (wins, n) in replays.items():
        kind, *arg = name
        if kind == "buying":
            v = buy["deeds_if_staying" if arg[0] == "stay"
                    else "deeds_if_leaving"]
            ok(abs(wins / n - v) < .3, f"{name}: {wins / n:.2f} here, {v:.2f}")
            continue
        if kind == "duel":
            p, m = duel[tuple(arg)], res["duels"]["games"]
        elif kind == "choice":
            key = {v: k for k, v in KEY.items()}[arg[1]]
            p, m = one[arg[0], key, arg[2]], 10000
        elif kind == "length":
            key = f"{'house' if arg[1] else 'printed'}_{arg[0]}"
            p, m = by(key, arg[2]), table[key]["games"]
        else:
            p, m = swap["swapper"] / sum(swap.values()), sum(swap.values())
        mix = (p * m + wins) / (m + n)
        room = 4 * math.sqrt(max(mix * (1 - mix), 1e-4) * (1 / m + 1 / n))
        ok(abs(wins / n - p) <= room,
           f"{name}: {wins / n:.3f} here against {p:.3f}, allowed {room:.3f}")
    return bad


def planted_faults(pages, res):
    """(what was broken, pages, results) for each fault."""
    def page(name, old, new):
        assert pages[name].count(old) >= 1, f"can't plant {old!r}"
        return {**pages, name: pages[name].replace(old, new, 1)}, res

    def result(name, change):
        copy = json.loads(json.dumps(res))
        change(copy[name])
        return pages, copy

    def tilt(c):
        for r in c["one_against_three"]:
            if r[:3] == [1, "reserve", 300]:
                r[4] = 2700
    theory = pages["theory.html"]
    row = re.search(r'\["I","Rent on all 28[^\]]*\]', theory)[0]
    return [
        ("a figure in the text", *page("index.html", ">$377<", ">$387<")),
        ("a percentage in the text", *page(
            "index.html", 'data-f="swap_win">98%', 'data-f="swap_win">89%')),
        ("a street's rent", *page("index.html", "[14,70,200,", "[14,70,210,")),
        ("the odds of a square", *page("index.html", '"red",0.03,',
                                       '"red",0.031,')),
        ("a duel result", *page("index.html", '"lightblue|green|1000|1000":[7',
                                '"lightblue|green|1000|1000":[8')),
        ("the value of a set", *page("index.html", '"worth":618', '"worth":681')),
        ("a grade on the scoreboard", *page(
            "theory.html", '"differs"', '"match"')),
        ("one of our figures on the scoreboard", *page(
            "theory.html", row, row.replace('"547","547"', '"547","574"'))),
        ("a script from another site", *page(
            "index.html", "</body>",
            '<script src="https://example.com/x.js"></script></body>')),
        ("a dead link", *page("theory.html", 'href="#table"', 'href="#tab"')),
        ("a choice's win count", *result("choices", tilt)),
        ("the swap count", *result(
            "games", lambda g: g["swap"].update(swapper=1700, other=260))),
    ]


def main():
    pages = {n: (HERE / n).read_text() for n in ("index.html", "theory.html")}
    res = {n: json.loads((HERE / "results" / f"{n}.json").read_text())
           for n in ("duels", "choices", "games")}
    x = exact()
    growth = growth_cases()
    with Pool() as pool:
        played = pool.map_async(replay, batches(res["duels"]), chunksize=1)
        dealt = pool.map(spread, [(w, 1000 if w else 4000, i)
                                  for i, w in enumerate([False, True] * 4)])
        played = played.get()
    replays = {}
    for name, good, n in played:
        a, b = replays.get(name, (0, 0))
        replays[name] = (a + good, b + n)
    spreads = {}
    for walk in (False, True):
        gaps = [g for w, gs in dealt if w == walk for g in gs]
        spreads[walk] = (math.sqrt(sum(g * g for g in gaps) / len(gaps)),
                         sum(g < -7.6 for g in gaps) / len(gaps))
    bad = run_checks(pages, res, x, replays, spreads, growth)
    for message in bad:
        print("FAIL", message)
    print(f"{sum(n for _, n in replays.values()):,} games replayed in "
          f"{len(replays)} settings")
    if "--self-test" in sys.argv:
        missed = 0
        for what, p, r in planted_faults(pages, res):
            found = run_checks(p, r, x, replays, spreads, growth)
            new = [m for m in found if m not in bad]
            print("caught" if new else "MISSED", "-", what)
            missed += not new
        print("Every planted fault was caught" if not missed
              else f"{missed} planted faults were missed")
        sys.exit(bool(missed or bad))
    if bad:
        sys.exit(f"{len(bad)} checks failed")
    print("All checks passed")


if __name__ == "__main__":
    main()
