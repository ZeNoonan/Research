"""Build the two GitHub Pages pages from the files in results/.

    python3 build_site.py

    template.html         -> index.html    the playing guide
    template_theory.html  -> theory.html   the papers, checked

Both get style.css and the two fonts put inside them, so each page is one
file that works offline. A {{name}} in a template becomes a number worked out
in facts() below, wrapped so that test_pipeline.py can find it on the page and
recompute it. The build stops if a template asks for a number that does not
exist, or if a number here is never used.

Nothing in this file plays games or solves anything: run the scripts in
analysis/ first if their inputs changed (see README.md).
"""

import base64
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
SLOT = "/*__DATA__*/null/*__END_DATA__*/"


def load(name):
    return json.loads((RESULTS / name).read_text())


def snowball(lead, growth, bank):
    """Two players, n = 2, in Brown's growth equation. Ann's rent starts
    `lead` dollars a roll ahead; each dollar put into houses adds `growth` a
    roll. Returns (roll at which Ben is richest, roll at which Ben is out)."""
    def ben(t):
        return bank * t - lead / (2 * growth) * (math.exp(2 * growth * t) - 1)
    peak = math.log(bank / lead) / (2 * growth)
    low, high = peak, peak * 10
    while high - low > 1e-9:
        mid = (low + high) / 2
        low, high = (mid, high) if ben(mid) > 0 else (low, mid)
    return peak, low


def facts(play, games, choices, jail, duels, paper):
    e, g, sq = play["economy"], play["groups"], play["squares"]
    table = games["tables"]
    marks = games["marks"]
    one = {(s, k, v): w / n
           for s, k, v, n, w in choices["one_against_three"]}
    duel = {}
    for a, b, ca, cb, x, y in duels["cells"]:
        duel[a, b, ca, cb] = x / duels["games"]
        duel[b, a, cb, ca] = y / duels["games"]

    def usd(x):
        return f"${x:,.0f}"

    def cents(x):
        return f"${x:,.2f}"

    def pct(x):
        return f"{100 * x:.0f}%"

    def over(key, rolls):
        t = table[key]
        return t["over_by"][marks.index(rolls)] / t["games"]

    low_cash = sum(one[1, "reserve", v] for v in (0, 50, 100)) / 3
    peak, out = snowball(5, 0.04, e["bank"])
    played = (len(duels["cells"]) * duels["games"]
              + sum(r[3] for r in choices["one_against_three"])
              + choices["buying_phase"]["games"]
              + sum(t["games"] for t in table.values())
              + sum(games["swap"].values()))
    loose = sq[16]          # St. James Place / Marlborough Street
    spread = paper["spread"]
    return {
        # the guide
        "games_played": f"{played / 1e6:.0f} million",
        "bank": usd(e["bank"]),
        "flat": usd(e["rent_unbuilt"]),
        "spare": usd(e["bank"] - e["rent_unbuilt"]),
        "three": usd(e["rent_three"]),
        "hotels": usd(e["rent_hotels"]),
        "traded_half": f"{table['printed_1']['median_rolls']:.0f}",
        "traded_goes": f"{table['printed_1']['median_rolls'] / 4:.0f}",
        "untraded_1000": pct(over("printed_0", 1000)),
        "untraded_5000": pct(over("printed_0", 5000)),
        "swap_win": pct(games["swap"]["swapper"]
                        / sum(games["swap"].values())),
        "peak": f"{peak:.0f}", "out": f"{out:.0f}",
        "gain1": cents(g["orange"]["gain_per_100"][0]),
        "gain2": cents(g["orange"]["gain_per_100"][1]),
        "gain3": cents(g["orange"]["gain_per_100"][2]),
        "orange_rolls": f"{g['orange']['rolls_to_pay_back_three']:.0f}",
        "jail_share": pct(sq[30]["chance"]),
        "orange_first": pct(jail["within"]["orange"][0]),
        "orange_third": pct(jail["within"]["orange"][2]),
        "orange_worth": usd(g["orange"]["worth_at_start"]),
        "lightblue_worth": usd(g["lightblue"]["worth_at_start"]),
        "gap": usd(g["orange"]["worth_at_start"]
                   - g["lightblue"]["worth_at_start"]),
        "rail_worth": usd(play["others"]["railroads"]["worth_at_start"]),
        "lb_green_1000": pct(duel["lightblue", "green", 1000, 1000]),
        "lb_green_2500": pct(duel["lightblue", "green", 2500, 2500]),
        "poor_orange": pct(duel["orange", "green", 300, 1000]),
        "even_orange": pct(duel["orange", "green", 1000, 1000]),
        "deeds_leave": f"{choices['buying_phase']['deeds_if_leaving']:.1f}",
        "deeds_stay": f"{choices['buying_phase']['deeds_if_staying']:.1f}",
        "jail_stay": pct(one[2, "jail", "stay"]),
        "jail_leave": pct(one[2, "jail", "leave"]),
        "reserve_low": pct(low_cash),
        "reserve_300": pct(one[1, "reserve", 300]),
        "reserve_600": pct(one[1, "reserve", 600]),
        "stop_three": pct(one[1, "max_level", 3]),
        "to_hotels": pct(one[1, "max_level", 5]),
        "finish_first": pct(one[2, "spread", False]),
        "spread_out": pct(one[2, "spread", True]),
        "loose_mortgage": usd(loose["price"] / 2),
        "loose_rent": f"{100 * loose['chance'] * loose['rents'][0]:.0f} cents",
        "loose_houses": usd(loose["price"] / 2 / 100
                            * g["orange"]["gain_per_100"][2]),
        "house_half": f"{table['house_2']['median_rolls']:.0f}",
        "printed_half": f"{table['printed_2']['median_rolls']:.0f}",
        "house_500": pct(1 - over("house_2", 500)),
        "printed_500": pct(1 - over("printed_2", 500)),
        # the papers
        "phi_uniform": cents(paper["phi"]["uniform"]),
        "phi_house": cents(paper["phi"]["house_rules"]),
        "phi_full": cents(paper["phi"]["full"]),
        "phi_narrow": cents(paper["phi"]["as_printed"]),
        "zone": cents(paper["phi"]["uniform"] / 4),
        "n_match": str(paper["counts"]["match"]),
        "n_close": str(paper["counts"]["close"]),
        "n_differ": str(paper["counts"]["differs"]),
        "n_given": str(paper["counts"]["given"]),
        "n_rows": str(len(paper["rows"])),
        "sd_random": cents(spread["random"]["sd"]),
        "sd_walked": cents(spread["walked"]["sd"]),
        "below_random": pct(spread["random"]["below"]),
        "below_walked": pct(spread["walked"]["below"]),
    }


def guide_data(play, games, jail, duels):
    def r(x, n=4):
        return round(x, n)
    groups = {k: {"price": v["price"], "cost3": 3 * v["round_cost"],
                  "house": v["round_cost"] // v["streets"],
                  "streets": v["streets"], "chance": r(v["chance"]),
                  "top": v["top_rent"],
                  "gain": [r(x, 2) for x in v["gain_per_100"]],
                  "payback": r(v["rolls_to_pay_back_three"], 1),
                  "worth": r(v["worth_at_start"], 0)}
              for k, v in play["groups"].items()}
    others = {k: {"price": v["price"], "chance": r(v["chance"]),
                  "worth": r(v["worth_at_start"], 0)}
              for k, v in play["others"].items()}
    return {
        "squares": [[s["name"], s["london"], s["group"], r(s["chance"]),
                     s["price"], s["rents"], s["house"]]
                    for s in play["squares"]],
        "groups": groups, "others": others,
        "economy": {k: r(v, 2) for k, v in play["economy"].items()},
        "first_roll": [r(x) for x in jail["first_roll"]],
        "length": {"rolls": games["marks"],
                   "traded": [r(x / games["tables"]["printed_1"]["games"], 3)
                              for x in games["tables"]["printed_1"]["over_by"]],
                   "untraded": [
                       r(x / games["tables"]["printed_0"]["games"], 3)
                       for x in games["tables"]["printed_0"]["over_by"]]},
        "duel_cash": duels["cash"],
        "duels": {f"{a}|{b}|{ca}|{cb}": [round(100 * x / duels["games"]),
                                         round(100 * y / duels["games"])]
                  for a, b, ca, cb, x, y in duels["cells"]},
    }


def theory_data(paper):
    return {
        "rows": [[r["part"], r["item"], r["printed"], r["ours"], r["status"],
                  r["note"]] for r in paper["rows"]],
        "table": [[r["group"], r["label"], r["beta_i"],
                   round(r["rent_start"], 5), r["paper"]["value_start"],
                   round(r["value_start"]), round(r["rent_end"], 4),
                   r["paper"]["value_end"], round(r["value_end"]),
                   r["paper_max"]] for r in paper["table"]],
    }


def font_css():
    css = []
    for family, file in (("Jost", "jost"), ("Libre Franklin",
                                            "libre-franklin")):
        data = base64.b64encode(
            (HERE / "fonts" / f"{file}.woff2").read_bytes()).decode()
        css.append(f'@font-face{{font-family:"{family}";font-weight:100 900;'
                   "font-display:swap;src:url(data:font/woff2;base64,"
                   f'{data}) format("woff2")}}')
    return "\n".join(css)


def render(template, page, values, data, css, used):
    html = (HERE / template).read_text()

    def put(match):
        used.add(match[1])
        return f'<span data-f="{match[1]}">{values[match[1]]}</span>'
    html = re.sub(r"\{\{(\w+)\}\}", put, html)
    assert html.count(SLOT) == 1, f"{template}: the data slot is missing"
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    html = html.replace(SLOT, blob.replace("</", "<\\/"))
    html = html.replace("/*__STYLE__*/", css)
    (HERE / page).write_text(html)
    print(f"wrote {page} ({len(html) / 1024:.0f} KB)")


def main():
    play, games = load("playing.json"), load("games.json")
    choices, jail = load("choices.json"), load("after_jail.json")
    duels, paper = load("duels.json"), load("paper_checks.json")
    values = facts(play, games, choices, jail, duels, paper)
    css = font_css() + "\n" + (HERE / "style.css").read_text()
    used = set()
    render("template.html", "index.html", values,
           guide_data(play, games, jail, duels), css, used)
    render("template_theory.html", "theory.html", values,
           theory_data(paper), css, used)
    unused = set(values) - used
    assert not unused, f"numbers worked out but never shown: {sorted(unused)}"


if __name__ == "__main__":
    main()
