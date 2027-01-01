"""Numbers a player can use at the table, worked out exactly from the board
and the square frequencies. Writes ../results/playing.json.

Rents are per roll by one opponent: the rent on a street times the chance that
a roll ends there. Values are Brown's formula at the start of a four-player
game, at the 1.6% a roll Brown uses for that stage.
"""

import json
from pathlib import Path

from board import (
    GROUPS, RAILROADS, RAILROAD_PRICE, RAILROAD_RENT, SQUARE_NAMES, STREETS,
    STREET_BY_SQUARE, UTILITIES, UTILITY_MULT, UTILITY_PRICE, EXPECTED_ROLL,
)
from engine import BUILD_ORDER
from markov import Chain
from valuation import FITTED_BETAS, PAPER_PHI_START, value

RESULTS = Path(__file__).resolve().parent.parent / "results"
RATE = 23.04 / 1429      # Brown's "1.6%", from the railroads' printed value

# The same board as sold in Britain and Ireland: same prices and rents.
LONDON = {
    1: "Old Kent Road", 3: "Whitechapel Road", 5: "King's Cross Station",
    6: "The Angel, Islington", 8: "Euston Road", 9: "Pentonville Road",
    11: "Pall Mall", 12: "Electric Company", 13: "Whitehall",
    14: "Northumberland Avenue", 15: "Marylebone Station", 16: "Bow Street",
    18: "Marlborough Street", 19: "Vine Street", 21: "Strand",
    23: "Fleet Street", 24: "Trafalgar Square", 25: "Fenchurch St Station",
    26: "Leicester Square", 27: "Coventry Street", 28: "Water Works",
    29: "Piccadilly", 31: "Regent Street", 32: "Oxford Street",
    34: "Bond Street", 35: "Liverpool Street Station", 37: "Park Lane",
    39: "Mayfair",
}


def main():
    chain = Chain()
    f = [float(x) for x in chain.freq]
    squares = []
    for q in range(40):
        s = STREET_BY_SQUARE.get(q)
        kind = (s.group if s else "railroads" if q in RAILROADS
                else "utilities" if q in UTILITIES else None)
        squares.append({
            "name": SQUARE_NAMES.get(q, {10: "Just Visiting",
                                         20: "Free Parking",
                                         30: "In Jail"}.get(q, "")),
            "london": LONDON.get(q), "group": kind, "chance": f[q],
            "price": (s.price if s else RAILROAD_PRICE if q in RAILROADS
                      else UTILITY_PRICE if q in UTILITIES else None),
            "rents": list(s.rents) if s else None,
            "house": s.house_cost if s else None})

    groups = {}
    for g, m in GROUPS.items():
        streets = [STREET_BY_SQUARE[q] for q in m]
        cost = sum(s.house_cost for s in streets)
        per_roll = [sum(s.rents[0] * 2 * f[s.square] for s in streets)]
        per_roll += [sum(s.rents[h] * f[s.square] for s in streets)
                     for h in range(1, 6)]
        rent = sum(s.rents[0] * f[s.square] for s in streets)
        single = [s.rents[0] * f[s.square] for s in streets]
        worth = value(per_roll[0], FITTED_BETAS[g], RATE, PAPER_PHI_START, 4)
        groups[g] = {
            "price": sum(s.price for s in streets), "streets": len(m),
            "round_cost": cost,            # one house on every street
            "chance": sum(f[q] for q in m),
            "per_roll": per_roll,          # sets with 0..5 houses each
            "gain_per_100": [100 * (b - a) / cost
                             for a, b in zip(per_roll, per_roll[1:])],
            "top_rent": [max(s.rents[h] for s in streets) for h in range(6)],
            "rolls_to_pay_back_three": 3 * cost / (per_roll[3] - per_roll[0]),
            "rolls_to_pay_back_hotels": 5 * cost / (per_roll[5] - per_roll[0]),
            "worth_at_start": worth,
            "worth_without_last": (rent - min(single)) / RATE,
            "loose_deeds": rent / RATE,
        }
    rail = [RAILROAD_RENT[k] for k in (1, 2, 3, 4)]
    rail_chance = sum(f[q] for q in RAILROADS)
    rail_four = rail[3] * (rail_chance + chain.p_rr_double_card)
    util_chance = sum(f[q] for q in UTILITIES)
    util_two = UTILITY_MULT[2] * EXPECTED_ROLL * util_chance
    others = {
        "railroads": {"price": 4 * RAILROAD_PRICE, "chance": rail_chance,
                      "per_roll": rail_four, "worth_at_start": rail_four / RATE,
                      "by_count": rail},
        "utilities": {"price": 2 * UTILITY_PRICE, "chance": util_chance,
                      "per_roll": util_two, "worth_at_start": util_two / RATE},
    }
    # What a typical roll costs the roller once every deed is sold, before and
    # after building, and the cushion the Bank's money gives four players.
    flat = (sum(s.rents[0] * f[s.square] for s in STREETS)
            + 25 * rail_chance + UTILITY_MULT[1] * EXPECTED_ROLL * util_chance)
    full = (sum(s.rents[5] * f[s.square] for s in STREETS) + rail_four
            + util_two)
    three = (sum(s.rents[3] * f[s.square] for s in STREETS) + rail_four
             + util_two)
    economy = {"bank": chain.phi(), "cushion": chain.phi() / 4,
               "rent_unbuilt": flat, "rent_three": three, "rent_hotels": full}
    best = sorted(GROUPS, key=lambda g: groups[g]["rolls_to_pay_back_three"])
    assert set(BUILD_ORDER) == set(GROUPS)
    (RESULTS / "playing.json").write_text(json.dumps({
        "rate": RATE, "squares": squares, "groups": groups, "others": others,
        "fastest_payback": best, "economy": economy,
        "houses_in_box": 32, "hotels_in_box": 12,
        "streets": len(STREETS)}, indent=1, ensure_ascii=False) + "\n")
    print(f"{'set':10} price worth  w/o last  3h cost rolls  hotel rolls  hit%")
    for g, d in groups.items():
        print(f"{g:10} {d['price']:5} {d['worth_at_start']:5.0f} "
              f"{d['worth_without_last']:8.0f} {3 * d['round_cost']:8} "
              f"{d['rolls_to_pay_back_three']:5.1f} "
              f"{d['rolls_to_pay_back_hotels']:8.1f} {100 * d['chance']:9.2f} "
              + " ".join(f"{x:4.1f}" for x in d["gain_per_100"]))
    for g, d in others.items():
        print(g, d)
    print("build order by payback", best)
    print(economy)


if __name__ == "__main__":
    main()
