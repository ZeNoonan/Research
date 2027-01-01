"""A Monopoly engine that plays by the rules, used for the playing advice.

Covered: doubles and the three-doubles rule, jail with both choices (pay or
stay), both card decks with their real cards, even building and even selling,
the Bank's stock of 32 houses and 12 hotels, mortgages with the 10% fee, and
bankruptcy to a player or to the Bank.

Left out on purpose: haggling. Experiments that need a traded board start from
one (each player is handed complete groups), so what they measure is how the
properties and the playing choices do, not who is the better negotiator. Two
small things are simplified: a bankrupt player's mortgaged deeds pass over
without the 10% charge, and deeds that go back to the Bank are sold to the
richest player for half price instead of being auctioned.
"""

import random

from board import (
    CHANCE_CARDS, CHANCE_SQUARES, CHEST_CARDS, CHEST_SQUARES, GROUPS,
    INCOME_TAX, INCOME_TAX_AMOUNT, JAIL_FINE, LUXURY_TAX, LUXURY_TAX_AMOUNT,
    NEAREST_RR, NEAREST_UTIL, RAILROADS, RAILROAD_PRICE, RAILROAD_RENT,
    REPAIRS, STREET_BY_SQUARE, UTILITIES, UTILITY_MULT, UTILITY_PRICE,
)

PRICE = {q: s.price for q, s in STREET_BY_SQUARE.items()}
PRICE.update({q: RAILROAD_PRICE for q in RAILROADS})
PRICE.update({q: UTILITY_PRICE for q in UTILITIES})
RENTS = {q: s.rents for q, s in STREET_BY_SQUARE.items()}
HOUSE_COST = {q: s.house_cost for q, s in STREET_BY_SQUARE.items()}
GROUP_OF = {q: g for g, m in GROUPS.items() for q in m}

# Which group a player builds on first: orange, then mostly the ones that pay
# back quickly or cost little. Brown is last. Houses are sold in the reverse
# order.
BUILD_ORDER = ("orange", "lightblue", "darkblue", "red", "yellow", "pink",
               "green", "brown")


class Policy:
    """One player's choices.

    reserve     cash never spent on houses
    max_level   3 = stop at three houses each, 4 = four houses, 5 = hotels
    jail        'stay', 'leave', or 'auto' (leave while there is something
                left to buy, stay once everything is owned)
    spread      with two or more sets: True = three houses on every set
                before a fourth on any, False = finish one set first
    """

    def __init__(self, reserve=150, max_level=5, jail="auto", spread=True):
        self.reserve = reserve
        self.max_level = max_level
        self.jail = jail
        self.spread = spread


class Rules:
    """House rules. The default is the printed rules."""

    def __init__(self, go_landing_bonus=0, parking_seed=0, parking_pot=False):
        self.go_landing_bonus = go_landing_bonus
        self.parking_seed = parking_seed
        self.parking_pot = parking_pot


class Game:
    def __init__(self, n, rng, cash, policies=None, rules=None, active=None):
        self.n = n
        self.rng = rng
        self.cash = list(cash)
        self.pol = policies or [Policy() for _ in range(n)]
        self.rules = rules or Rules()
        self.pos = [0] * n
        self.jail = [0] * n            # 0 = free, else which jail turn is next
        self.cards = [[] for _ in range(n)]   # get-out-of-jail cards held
        self.alive = [True] * n
        self.owner = {}
        self.houses = {q: 0 for q in STREET_BY_SQUARE}
        self.mortgaged = set()
        self.active = set(PRICE) if active is None else set(active)
        self.bank_houses, self.bank_hotels = 32, 12
        self.decks = {"chance": list(range(16)), "chest": list(range(16))}
        for d in self.decks.values():
            rng.shuffle(d)
        self.rolls = 0
        self.pot = 0
        self.bank_flow = 0
        self.buy = True

    # -- who owns what ------------------------------------------------------
    def give(self, p, squares):
        for q in squares:
            self.owner[q] = p

    def has_group(self, p, g):
        return all(self.owner.get(q) == p for q in GROUPS[g])

    def count(self, p, squares):
        return sum(self.owner.get(q) == p for q in squares)

    # -- money --------------------------------------------------------------
    def from_bank(self, p, amount):
        self.cash[p] += amount
        self.bank_flow += amount

    def to_bank(self, p, amount, pot=True):
        if amount <= 0:
            return
        self.raise_cash(p, amount)
        paid = min(amount, self.cash[p])
        self.bank_flow -= paid
        if self.rules.parking_pot and pot:
            self.pot += paid
            self.bank_flow += paid
        if self.cash[p] < amount:
            self.cash[p] = 0
            self.bankrupt(p, None)
        else:
            self.cash[p] -= amount

    def to_player(self, p, o, amount):
        self.raise_cash(p, amount)
        if self.cash[p] < amount:
            self.cash[o] += self.cash[p]
            self.cash[p] = 0
            self.bankrupt(p, o)
        else:
            self.cash[p] -= amount
            self.cash[o] += amount

    def raise_cash(self, p, need):
        """Find `need` dollars: mortgage loose deeds first, then whole groups
        without houses, and only then sell houses (evenly, at half price)."""
        while self.cash[p] < need:
            loose, grouped = [], []
            for q, o in self.owner.items():
                if o != p or q in self.mortgaged:
                    continue
                g = GROUP_OF.get(q)
                if g is None or not self.has_group(p, g):
                    loose.append(q)
                elif all(self.houses[m] == 0 for m in GROUPS[g]):
                    grouped.append(q)
            pick = loose or grouped
            if pick:
                q = min(pick, key=lambda x: (self.base_rent(x), x))
                self.mortgaged.add(q)
                self.from_bank(p, PRICE[q] // 2)
                continue
            built = [q for q in RENTS if self.owner.get(q) == p
                     and self.houses[q]]
            if not built:
                return
            # Cheapest group first, tallest street within it (even selling).
            g = min({GROUP_OF[q] for q in built},
                    key=lambda x: BUILD_ORDER.index(x) * -1)
            q = max((m for m in GROUPS[g] if self.houses[m]),
                    key=lambda m: (self.houses[m], -RENTS[m][5]))
            self.sell_one(p, q)

    def sell_one(self, p, q):
        h = self.houses[q]
        if h == 5:
            keep = min(4, self.bank_houses)   # may have to drop further
            self.bank_hotels += 1
            self.bank_houses -= keep
            self.houses[q] = keep
            self.from_bank(p, (5 - keep) * HOUSE_COST[q] // 2)
        else:
            self.bank_houses += 1
            self.houses[q] = h - 1
            self.from_bank(p, HOUSE_COST[q] // 2)

    def base_rent(self, q):
        if q in RENTS:
            return RENTS[q][0]
        return 25 if q in RAILROADS else 28

    def bankrupt(self, p, creditor):
        self.alive[p] = False
        mine = [q for q, o in self.owner.items() if o == p]
        for q in mine:
            if creditor is not None:
                self.owner[q] = creditor
            else:
                # Auctioned by the Bank: the richest survivor takes it at
                # half the list price, or whatever cash they have.
                self.mortgaged.discard(q)
                rich = max((i for i in range(self.n) if self.alive[i]),
                           key=lambda i: self.cash[i], default=None)
                if rich is None:
                    del self.owner[q]
                else:
                    bid = min(self.cash[rich], PRICE[q] // 2)
                    self.cash[rich] -= bid
                    self.bank_flow -= bid
                    self.owner[q] = rich
        if creditor is not None:
            self.cards[creditor] += self.cards[p]
        else:
            for d in self.cards[p]:
                self.return_card(d)
        self.cards[p] = []

    # -- building -----------------------------------------------------------
    def develop(self, p):
        pol = self.pol[p]
        if pol.spread and pol.max_level > 3:
            self.build_to(p, 3)
        self.build_to(p, pol.max_level)
        self.lift_mortgages(p)

    def build_to(self, p, top):
        reserve = self.pol[p].reserve
        cash = self.cash
        for g in BUILD_ORDER:
            m = GROUPS[g]
            if not self.has_group(p, g):
                continue
            owed = [q for q in m if q in self.mortgaged]
            for q in owed:
                fee = PRICE[q] // 2 + PRICE[q] // 20
                if cash[p] - fee < reserve:
                    break
                cash[p] -= fee
                self.bank_flow -= fee
                self.mortgaged.discard(q)
            if any(q in self.mortgaged for q in m):
                continue
            cost = HOUSE_COST[m[0]]
            while cash[p] - cost >= reserve:
                q = min(m, key=lambda x: (self.houses[x], -RENTS[x][5]))
                h = self.houses[q]
                if h >= top:
                    break
                if h == 4:
                    if not self.bank_hotels:
                        break
                    self.bank_hotels -= 1
                    self.bank_houses += 4
                else:
                    if not self.bank_houses:
                        break
                    self.bank_houses -= 1
                self.houses[q] = h + 1
                cash[p] -= cost
                self.bank_flow -= cost

    def lift_mortgages(self, p):
        """Stations and utilities, once the houses are paid for."""
        for q in (*RAILROADS, *UTILITIES):
            if self.owner.get(q) == p and q in self.mortgaged:
                fee = PRICE[q] // 2 + PRICE[q] // 20
                if self.cash[p] - fee >= self.pol[p].reserve:
                    self.cash[p] -= fee
                    self.bank_flow -= fee
                    self.mortgaged.discard(q)

    # -- moving -------------------------------------------------------------
    def dice(self):
        r = self.rng.random
        return int(r() * 6) + 1, int(r() * 6) + 1

    def send_to_jail(self, p):
        self.pos[p] = 10
        self.jail[p] = 1

    def return_card(self, deck):
        idx = 7 if deck == "chance" else 4
        self.decks[deck].append(idx)

    def draw(self, p, deck, roll):
        cards = CHANCE_CARDS if deck == "chance" else CHEST_CARDS
        pile = self.decks[deck]
        idx = pile.pop(0)
        _, move, money, special = cards[idx]
        if special == "gojf":
            self.cards[p].append(deck)
            return
        pile.append(idx)
        if money > 0:
            self.from_bank(p, money)
        elif money < 0:
            self.to_bank(p, -money)
        elif special in REPAIRS:
            per_house, per_hotel = REPAIRS[special]
            bill = 0
            for q, h in self.houses.items():
                if h and self.owner.get(q) == p:
                    bill += per_hotel if h == 5 else per_house * h
            self.to_bank(p, bill)
        elif special == "per_player_pay":
            for o in range(self.n):
                if o != p and self.alive[o] and self.alive[p]:
                    self.to_player(p, o, 50)
        elif special == "per_player_collect":
            for o in range(self.n):
                if o != p and self.alive[o]:
                    self.to_player(o, p, 50)
        elif move == "jail":
            self.send_to_jail(p)
        elif move == "back3":
            self.pos[p] -= 3
            self.land(p, roll)
        elif move is not None:
            here = self.pos[p]
            there = (NEAREST_RR[here] if move == "nearest_rr" else
                     NEAREST_UTIL[here] if move == "nearest_util" else move)
            if there <= here:
                self.from_bank(p, 200)
            self.pos[p] = there
            self.land(p, roll, special)

    def land(self, p, roll, special=None):
        q = self.pos[p]
        if q == 30:
            self.send_to_jail(p)
        elif q == INCOME_TAX:
            self.to_bank(p, INCOME_TAX_AMOUNT)
        elif q == LUXURY_TAX:
            self.to_bank(p, LUXURY_TAX_AMOUNT)
        elif q in CHANCE_SQUARES:
            self.draw(p, "chance", roll)
        elif q in CHEST_SQUARES:
            self.draw(p, "chest", roll)
        elif q == 0:
            if self.rules.go_landing_bonus:
                self.from_bank(p, self.rules.go_landing_bonus)
        elif q == 20:
            if self.rules.parking_pot or self.rules.parking_seed:
                self.from_bank(p, self.rules.parking_seed)
                self.cash[p] += self.pot
                self.pot = 0
        elif q in self.active:
            o = self.owner.get(q)
            if o is None:
                if self.buy and self.cash[p] >= PRICE[q]:
                    self.cash[p] -= PRICE[q]
                    self.bank_flow -= PRICE[q]
                    self.owner[q] = p
            elif o != p and q not in self.mortgaged:
                self.to_player(p, o, self.rent(q, o, roll, special))

    def rent(self, q, o, roll, special=None):
        if q in RENTS:
            h = self.houses[q]
            if h:
                return RENTS[q][h]
            return RENTS[q][0] * (2 if self.has_group(o, GROUP_OF[q]) else 1)
        if q in RAILROADS:
            r = RAILROAD_RENT[self.count(o, RAILROADS)]
            return 2 * r if special == "rr_double" else r
        if special == "util_10x":
            return 10 * sum(self.dice())
        return UTILITY_MULT[self.count(o, UTILITIES)] * roll

    def wants_out(self, p):
        j = self.pol[p].jail
        if j == "auto":
            return any(q not in self.owner for q in self.active)
        return j == "leave"

    def turn(self, p):
        doubles = 0
        while True:
            if self.jail[p] and self.wants_out(p):
                if self.cards[p]:
                    self.return_card(self.cards[p].pop())
                    self.jail[p] = 0
                elif self.cash[p] >= JAIL_FINE:
                    self.to_bank(p, JAIL_FINE)
                    self.jail[p] = 0
            a, b = self.dice()
            roll = a + b
            self.rolls += 1
            if self.jail[p]:
                if a != b and self.jail[p] < 3:
                    self.jail[p] += 1
                    break
                if a != b:
                    self.to_bank(p, JAIL_FINE)
                    if not self.alive[p]:
                        return
                self.jail[p] = 0
                self.pos[p] = 10 + roll
                self.land(p, roll)
                break
            if a == b:
                doubles += 1
                if doubles == 3:
                    self.send_to_jail(p)
                    break
            new = self.pos[p] + roll
            if new >= 40:
                self.from_bank(p, 200)
                new -= 40
            self.pos[p] = new
            self.land(p, roll)
            if a != b or self.jail[p] or not self.alive[p]:
                break
        if self.alive[p]:
            self.develop(p)

    def play(self, max_rolls):
        """Play until one player is left. Returns the winner, or None if the
        game is still going after max_rolls."""
        while self.rolls < max_rolls:
            for p in range(self.n):
                if self.alive[p]:
                    self.turn(p)
                    if sum(self.alive) == 1:
                        return self.alive.index(True)
        return None


def holding(name):
    return {"railroads": RAILROADS, "utilities": UTILITIES}.get(
        name) or GROUPS[name]


def duel(rng, holdings, cash, policies=None, max_rolls=3000):
    """Two players, each holding complete sets, and nobody else on the board.
    Returns 0 or 1 for the winner, None if undecided. The player who rolls
    first is drawn at random."""
    flip = rng.random() < 0.5
    order = (1, 0) if flip else (0, 1)
    sets = [[q for name in holdings[i] for q in holding(name)] for i in order]
    g = Game(2, rng, [cash[i] for i in order],
             [(policies or [Policy(), Policy()])[i] for i in order],
             active=sets[0] + sets[1])
    g.give(0, sets[0])
    g.give(1, sets[1])
    for p in (0, 1):
        g.develop(p)
    w = g.play(max_rolls)
    return None if w is None else order[w]
