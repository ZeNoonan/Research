"""Every figure in Brown's two articles that can be recomputed, recomputed.

Writes ../results/paper_checks.json and ../results/validation_report.md.

A figure counts as a "match" only when it agrees to the last printed digit,
give or take one in that digit. "Close" means within 1.5%. Anything else is
"differs", and says so. The bar is the same for every row: do not widen it to
turn a row green.

What is not reproduced at all: the eight fitted betas and the ten "maximum"
values in the Part II table. They came out of Brown's own simulations, which
were never published, so this project takes them as given.
"""

import json
import math
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import valuation
from board import (
    CHANCE_CARDS, CHEST_CARDS, EXPECTED_ROLL, GROUPS, GROUP_LABELS, RAILROADS,
    RAILROAD_RENT, SQUARE_NAMES, STREETS, STREET_BY_SQUARE, UTILITIES,
    UTILITY_MULT, card_bank_total, group_base_rent, group_hotel_cost,
    group_hotel_rent,
)
from engine import PRICE, Game, Policy
from markov import Chain, JAIL_STATES, outcomes

import random

RESULTS = Path(__file__).resolve().parent.parent / "results"

PAPER_FREQ = (
    2.92, 2.01, 1.78, 2.04, 2.20, 2.80, 2.13, 0.82, 2.19, 2.17,
    2.14, 2.56, 2.62, 2.18, 2.43, 2.64, 2.68, 2.30, 2.82, 2.81,
    2.82, 2.61, 1.04, 2.57, 3.00, 2.89, 2.54, 2.52, 2.65, 2.44,
    9.39, 2.52, 2.48, 2.23, 2.36, 2.29, 0.82, 2.06, 2.06, 2.49)


# ------------------------------------------------- Part I, equal-odds board
def uniform_phi():
    """Page 21: (1/40)[-200 - 75 + 7*200 + 6*485/32]."""
    return (-200 - 75 + 7 * 200 + 6 * card_bank_total() / 32) / 40


def house_rules_phi():
    """Page 21: (1/40)[7*200 + 6*800/32 + 100 + 500]. $300 for landing on Go
    is $100 on top of the usual $200; taxes and fines go to the Free Parking
    pot instead of the Bank, which adds $500 of its own."""
    good_cards = sum(c[2] for c in (*CHANCE_CARDS, *CHEST_CARDS) if c[2] > 0)
    return (7 * 200 + 6 * good_cards / 32 + 100 + 500) / 40


def total_rent(developed):
    if developed:
        return (sum(group_hotel_rent(g) for g in GROUPS)
                + 4 * RAILROAD_RENT[4] + 2 * UTILITY_MULT[2] * EXPECTED_ROLL)
    return (sum(s.rents[0] for s in STREETS) + 4 * RAILROAD_RENT[1]
            + 2 * UTILITY_MULT[1] * EXPECTED_ROLL)


def simple_betas():
    """Extra rent per roll for each dollar spent taking a group to hotels."""
    return {g: (group_hotel_rent(g) - group_base_rent(g, doubled=True))
            / group_hotel_cost(g) / 40 for g in GROUPS}


def rent_roll(owned):
    """Equal-odds rent roll, with complete groups built up to hotels."""
    owned = set(owned)
    total = 0
    for members in GROUPS.values():
        level = 5 if set(members) <= owned else 0
        total += sum(STREET_BY_SQUARE[q].rents[level]
                     for q in members if q in owned)
    k = len(owned & set(RAILROADS))
    total += k * RAILROAD_RENT.get(k, 0)
    u = len(owned & set(UTILITIES))
    total += u * UTILITY_MULT.get(u, 0) * EXPECTED_ROLL
    return total / 40


def _walked_board(job):
    """Four players go round buying everything they land on."""
    games, seed = job
    rng = random.Random(seed)
    rows = []
    for _ in range(games):
        g = Game(4, rng, [10 ** 9] * 4,
                 [Policy(reserve=10 ** 12, jail="leave")] * 4)
        while len(g.owner) < 28:
            for p in range(4):
                g.turn(p)
        rolls = [rent_roll([q for q, o in g.owner.items() if o == p])
                 for p in range(4)]
        rows.append([r - sum(rolls) / 4 for r in rolls])
    return rows


def no_trading_spread(games=40_000):
    """Page 22's 'difference between a player's rent roll and the average'
    under two readings of 'buy at the first opportunity'."""
    rng = np.random.default_rng(7)
    squares = list(PRICE)
    random_owner = []
    for owners in rng.integers(0, 4, (games, 28)):
        rolls = [rent_roll([q for q, o in zip(squares, owners) if o == p])
                 for p in range(4)]
        random_owner.append([r - sum(rolls) / 4 for r in rolls])
    with Pool() as pool:
        walked = sum(pool.map(_walked_board,
                              [(games // 16, i) for i in range(16)]), [])
    out = {}
    for name, x in (("random", np.array(random_owner)),
                    ("walked", np.array(walked))):
        out[name] = {"sd": float(x.std()), "below": float((x < -7.6).mean())}
    return out


# ------------------------------------------------ the growth equation, p. 22
def check_growth_equation(trials=500, seed=42):
    """Brown's equation (1), his solution as printed, the solution with two
    signs put right, and his survival rule. Returns how each one fares."""
    rng = np.random.default_rng(seed)
    printed_bad = fixed_bad = rule_right = counted = 0
    for _ in range(trials):
        n = int(rng.integers(2, 7))
        a1, a = rng.uniform(1, 40), rng.uniform(1, 40) * (n - 1)
        b1, b = rng.uniform(0.005, 0.09, 2)
        phi = rng.uniform(5, 35)
        w1, w = rng.uniform(0, 1500, 2)
        k = (n - 1) * b1 + b
        r0 = a + b * w
        r1 = a1 + b1 * w1

        def slope(t, x):
            return (phi + (n - 1) * (a1 + b1 * x)
                    - (a + b * (n * phi * t + w1 + w - x)))

        def steady(t, sign, wealth):
            return (b * n * phi * (t + sign / k) - phi - (n - 1) * a1
                    + sign * b * wealth + r0) / k
        c = w1 - steady(0, 1, w1)

        def fixed(t):
            return c * math.exp(k * t) + steady(t, 1, w1)
        h = 1e-4
        for t in (0.0, 3.0, 9.0):
            d = (fixed(t + h) - fixed(t - h)) / (2 * h)
            fixed_bad += abs(d - slope(t, fixed(t))) > 1e-3 * (1 + abs(d))
        # As printed, W1(t) is on both sides; solve for it and test the slope.
        c2 = w1 - steady(0, -1, w1)

        def as_printed(t):
            base = (b * n * phi * (t - 1 / k) - phi - (n - 1) * a1 + r0) / k
            return (c2 * math.exp(k * t) + base) / (1 + b / k)
        d = (as_printed(3 + h) - as_printed(3 - h)) / (2 * h)
        printed_bad += abs(d - slope(3, as_printed(3))) > 1e-3 * (1 + abs(d))
        left = r1 + b1 * phi / k
        right = r0 / (n - 1) + b * phi / k
        if abs(left - right) > 1e-6:
            counted += 1
            rule_right += (left > right) == (c > 0)
    return {"trials": trials, "fixed_solution_fails": int(fixed_bad),
            "printed_solution_fails": int(printed_bad),
            "rule_tested": counted, "rule_right": int(rule_right)}


# ---------------------------------------------------------------- the ledger
def grade(printed, ours, step):
    if abs(ours - printed) <= 1.5 * step + 1e-9:
        return "match"
    return "close" if abs(ours - printed) <= 0.015 * abs(printed) else "differs"


def main():
    rows = []

    def row(part, item, printed, ours, step, note="", fmt=None, status=None):
        fmt = fmt or ("{:,.2f}" if step < 1 else "{:,.0f}")
        rows.append({
            "part": part, "item": item, "printed": fmt.format(printed),
            "ours": fmt.format(ours),
            "status": status or grade(printed, ours, step), "note": note})

    # Part I
    row("I", "Bank money per roll, equal-odds board ($)", 30.40,
        uniform_phi(), 0.01)
    row("I", "The same under popular house rules ($)", 53.75,
        house_rules_phi(), 0.01)
    row("I", "Cards, net from the Bank ($)", 485, card_bank_total(), 1)
    row("I", "Rent on all 28 properties, no sets ($)", 547,
        total_rent(False), 1)
    row("I", "… per roll ($)", 13.68, total_rent(False) / 40, 0.01)
    row("I", "… per player, four players ($)", 3.42, total_rent(False) / 160,
        0.01)
    row("I", "Safe zone, four players ($)", 7.60, uniform_phi() / 4, 0.01)
    row("I", "Rent on a fully built board ($)", 22790, total_rent(True), 1)
    row("I", "… per roll ($)", 570, total_rent(True) / 40, 1)
    row("I", "… per player, four players ($)", 144, total_rent(True) / 160, 1,
        "570 / 4 is 142.5, so the printed 144 looks like a slip")
    spread = no_trading_spread()
    row("I", "Spread of rent rolls with no trading, std. dev. ($)", 28.63,
        spread["random"]["sd"], 0.01,
        "Random owners. If players walk the board and the first to land buys, "
        f"{spread['walked']['sd']:.1f}. Brown's method isn't described",
        status="differs")
    row("I", "Players left below the safe zone with no trading (%)", 40,
        100 * spread["random"]["below"], 1,
        "“About 40%”. Random owners. Walking the board gives "
        f"{100 * spread['walked']['below']:.0f}%")
    betas = simple_betas()
    row("I", "Return on houses, green (%)", 3.2, 100 * betas["green"], 0.1,
        fmt="{:.1f}")
    row("I", "Return on houses, light blue (%)", 5.5,
        100 * betas["lightblue"], 0.1, fmt="{:.1f}")
    row("I", "Return on houses, average (%)", 4,
        100 * sum(betas.values()) / 8, 1, "“About 4%”")
    row("I", "Hotel rents, green ($)", 3950, group_hotel_rent("green"), 1)
    row("I", "Hotel rents, light blue ($)", 1700,
        group_hotel_rent("lightblue"), 1)
    row("I", "Value of a deed that can't be built on (× rent)", 0.625,
        1 / 40 / 0.04, 0.001, fmt="{:.3f}")
    rolls = 40 * (math.log(28.5) - math.log(0.5))
    row("I", "Rolls until every property is sold", 161, rolls, 1,
        f"The exact average is {40 * sum(1 / k for k in range(1, 29)):.0f}; "
        "Brown uses a close approximation")
    row("I", "$10,000 that many rolls away, at 4% a roll ($)", 18,
        10_000 / 1.04 ** 161, 1)
    growth = check_growth_equation()
    share = 100 * growth["rule_right"] / growth["rule_tested"]
    rows.append({
        "part": "I", "item": "Survival rule, page 23", "printed": "exact",
        "ours": f"right in {growth['rule_right']} of {growth['rule_tested']}",
        "status": "match" if share == 100 else "differs",
        "note": "Random cases with two to six players"})
    rows.append({
        "part": "I", "item": "Solution of the growth equation, page 22",
        "printed": "two signs", "ours": "both flipped", "status": "differs",
        "note": "As printed it doesn't satisfy equation (1); with “t + 1/k” "
                "and “+ βW₁(0)” it does. The survival rule is unaffected"})

    # Part II
    chain = Chain()
    freq = chain.freq
    worst = max(abs(100 * f - p) for f, p in zip(freq, PAPER_FREQ))
    hits = sum(round(100 * f, 2) == p for f, p in zip(freq, PAPER_FREQ))
    near = sum(abs(100 * f - p) < 0.0101 for f, p in zip(freq, PAPER_FREQ))
    rows.append({
        "part": "II", "item": "How often each of the 40 squares is hit",
        "printed": "40 figures", "ours": f"{near} of 40",
        "status": "match" if near == 40 else "differs",
        "note": f"{hits} agree to the printed digit; largest gap "
                f"{worst:.3f} of a percentage point"})
    row("II", "Oranges hit, per roll (%)", 8.31,
        100 * sum(freq[q] for q in GROUPS["orange"]), 0.01)
    orange = set(GROUPS["orange"])
    top = max(sum(o.prob for o in outcomes(s)
                  if o.state not in JAIL_STATES and o.state % 40 in orange)
              for s in range(40))
    row("II", "Oranges hit from the worst square to be on (%)", 42,
        100 * top, 1, "From St. Charles Place")
    row("II", "Bank money per roll, true odds ($)", 23.62, chain.phi(), 0.01,
        "Counting every trip past Go. Counting dice moves and the one card "
        f"case Part II describes gives {chain.phi_as_printed():.2f}")
    row("II", "… fully built, two players ($)", 13.17, chain.phi(32, 12, 2),
        0.01, f"On the narrower count, {chain.phi_as_printed(32, 12, 2):.2f}")
    row("II", "Cost of repair cards, per house ($)", 0.29, -chain.house_coef,
        0.01)
    row("II", "Cost of repair cards, per hotel ($)", 0.96, -chain.hotel_coef,
        0.01)
    row("II", "Chance of jail for a third double", 1 / 16, 1 / 6, 0.001,
        "Printed as 1/16. Six doubles in 36 make 1/6, and the printed "
        "frequencies only come out with 1/6", fmt="{:.4f}", status="differs")
    table = valuation.part2_table(freq, chain.p_rr_double_card)
    start_rate, end_rate = 23.04 / 1429, 23.04 / 382
    for r in table:
        g = r["group"]
        p = valuation.PAPER_TABLE[g]
        name = GROUP_LABELS[g]
        r["value_start"] = valuation.value(
            r["rent_start"], r["beta_i"], start_rate,
            valuation.PAPER_PHI_START, 4)
        r["value_end"] = r["rent_end"] / end_rate
        setter = g == "railroads"
        for key, label, step in (
                ("rent_start", "rent per roll, no houses", 0.01),
                ("value_start", "value at the start", 1),
                ("rent_end", "rent per roll, hotels", 0.01),
                ("value_end", "value at the end", 1)):
            row("II", f"{name}: {label} ($)", p[key], r[key], step,
                "Used to pin down the interest rate, so it must agree"
                if setter and "value" in key else "",
                status="given" if setter and "value" in key else None)

    counts = {s: sum(r["status"] == s for r in rows)
              for s in ("match", "close", "differs", "given")}
    data = {
        "rows": rows, "counts": counts, "spread": spread, "growth": growth,
        "phi": {"uniform": uniform_phi(), "house_rules": house_rules_phi(),
                "full": chain.phi(), "as_printed": chain.phi_as_printed(),
                "full_end": chain.phi(32, 12, 2),
                "as_printed_end": chain.phi_as_printed(32, 12, 2)},
        "frequencies": [float(f) for f in freq],
        "paper_frequencies": PAPER_FREQ,
        "square_names": [SQUARE_NAMES.get(q, "") for q in range(40)],
        "rates": {"start": start_rate, "end": end_rate},
        "simple_betas": betas,
        "table": [{**r, "paper": valuation.PAPER_TABLE[r["group"]],
                   "paper_max": valuation.PAPER_MAX_VALUES[r["group"]]}
                  for r in table],
    }
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "paper_checks.json").write_text(
        json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    write_report(rows, counts)
    print(counts)


def write_report(rows, counts):
    total = len(rows)
    lines = [
        "# Brown's figures, recomputed",
        "",
        "Written by `analysis/papers.py`. \"Match\" means agreement to the last "
        "printed digit, give or take one in that digit. \"Close\" means within "
        "1.5%. \"Given\" marks two figures used to work out the interest rate, "
        "so they agree by construction.",
        "",
        f"**{total} rows: {counts['match']} match, {counts['close']} close, "
        f"{counts['differs']} differ, {counts['given']} given.** The square "
        "frequencies are one row covering 40 figures.",
        "",
        "Not reproduced: the eight fitted betas and the ten \"maximum\" values "
        "in the Part II table. They come from Brown's own unpublished "
        "simulations, and the values built on those betas take them as given.",
        "",
        "| Part | Figure | Printed | Recomputed | Result | Note |",
        "|---|---|---:|---:|---|---|",
    ]
    for r in rows:
        lines.append(f"| {r['part']} | {r['item']} | {r['printed']} | "
                     f"{r['ours']} | {r['status']} | {r['note']} |")
    (RESULTS / "validation_report.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
