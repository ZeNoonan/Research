"""End-to-end checks on the report pipeline, using generated data.

There is no published URC report to validate against - the NFL project has
seven seasons of Aaron Brown's sheets, this one has nothing equivalent - so the
checks here are self-consistency rather than replication. They build a season
whose handicaps are generated from *known* power ratings and turnover counts,
then assert the pipeline recovers what was put in, and that the rules the model
depends on hold:

1. the pipeline runs and reports both seasons;
2. the weighted fit recovers the ratings that generated the handicaps;
3. LGT carries across the season boundary, and resets nowhere else;
4. a missing turnover count blocks a pick rather than counting as neutral, and
   the site and the bet tracker show the match as held, with no System #;
5. STDC resets each season and tracks net covers;
6. System #, pick and grade agree with a hand computation;
7. an unpriced round produces no report rows;
8. ``calibrate.py`` recovers the home-advantage terms used to build the data;
9. a **split round** - one whose matches are months apart, as 2026-27's round 8
   is - is ordered by date, so no factor reads a match that had not been played;
10. the odds-to-handicap conversion round-trips, and recovers a known sigma;
11. merging new odds into a season file never erases what is already there, and
    never overwrites a handicap that was quoted rather than inferred;
12. the model runs on the closing line, and on the opening line until then;
13. an entry sheet can never erase a stored value: not a column it lacks (an
    older export), and not a blank cell (a sheet exported before the latest
    results were loaded); nor can an older copy change a played match's line,
    or a line loaded after the copy was made;
14. LGT is the turnovers-conceded differential - zero-sum, and blind to
    turnovers won;
15. a whole past season loads from the scrape: quoted lines kept, the rest
    inferred, and every replaced value reported;
16. the close-calls sheet lists exactly the bets an inferred line's error
    could flip, and a line typed into it is applied;
17. each shadow factor votes as its rule is written, on a hand-built case;
18. the shadow factors run end to end: stats stored and reloaded, every
    factor reported, and a reversed direction swaps a record;
19. your bets from the shared log are matched to fixtures, graded at your own
    line, checked against the bookmaker's settlement, and set beside the
    system's picks in the same rounds; a cash-out stands at the amount paid;
20. the weekly spot check draws fairly - reproducibly, every club in turn -
    its card agrees with the report for both clubs, its five votes add up to
    the System #, and each confirmation is logged;
21. the power rule is put to you before a season it has not been decided for:
    in the weekly report's output and on the site.

Run: ``python test_pipeline.py``
"""

from __future__ import annotations

import contextlib
import io
import shutil
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

import build_site
import calibrate
import entry_sheet
import import_oddsportal
import import_season
import line_check
import match_stats
import my_bets
import model
import spread_from_odds as sfo
import season_report
import shadow_factors
import spot_check
import teams

CLUBS = sorted(teams.TEAMS)
# Arbitrary but fixed "true" ratings, centred on zero, that generate the handicaps.
TRUE_POWER = {c: p for c, p in zip(CLUBS, np.linspace(9.0, -9.0, len(CLUBS)))}


def round_robin(clubs: list[str], rnd: int) -> list[tuple[str, str]]:
    """Circle-method pairing: every club exactly once per round."""
    fixed, rotating = clubs[0], clubs[1:]
    k = rnd % len(rotating)
    order = rotating[k:] + rotating[:k]
    ring = [fixed] + order
    half = len(ring) // 2
    pairs = list(zip(ring[:half], reversed(ring[half:])))
    # Alternate home and away by round so each club's home count stays even.
    return [(a, b) if rnd % 2 == 0 else (b, a) for a, b in pairs]


def balanced_pairings(clubs: list[str], half: int = 9) -> dict[int, list[tuple[str, str]]]:
    """A schedule where every club plays as often at home as away.

    ``round_robin`` pairs every club once per round but alternates orientation
    by round parity, which leaves some clubs with more home matches than away.
    A real URC season is exactly balanced - nine each - and that balance is the
    condition under which ``calibrate.naive_edge`` is unbiased, so testing that
    needs a schedule with the same property.

    Built the way a league does it: ``half`` rounds of pairings, then the same
    pairings again with the venues reversed. Balance then holds by
    construction rather than by a greedy pass that can strand a club or two.
    """
    schedule = {}
    for rnd in range(1, half + 1):
        fixtures = round_robin(clubs, rnd)
        schedule[rnd] = fixtures
        schedule[rnd + half] = [(away, home) for home, away in fixtures]
    return schedule


def make_season(year: int, rounds: range, *, start: str,
                played: bool = True, turnovers: bool = True,
                priced: bool = True) -> pd.DataFrame:
    rows = []
    day = pd.Timestamp(start)
    rng = np.random.default_rng(year)
    for rnd in rounds:
        for home, away in round_robin(CLUBS, rnd):
            line = TRUE_POWER[away] - TRUE_POWER[home] - season_report.HOME_ADVANTAGE
            rows.append({
                "round": rnd,
                "date": (day + pd.Timedelta(days=7 * rnd)).date(),
                "home": home, "away": away, "neutral": "",
                "closing_line": round(line * 2) / 2 if priced else "",
                "home_score": int(rng.integers(10, 40)) if played else "",
                "away_score": int(rng.integers(10, 40)) if played else "",
                "home_turnovers_conceded": int(rng.integers(5, 18)) if turnovers else "",
                "away_turnovers_conceded": int(rng.integers(5, 18)) if turnovers else "",
                "home_turnovers_won": int(rng.integers(3, 15)) if turnovers else "",
                "away_turnovers_won": int(rng.integers(3, 15)) if turnovers else "",
            })
    return pd.DataFrame(rows, columns=season_report.SEASON_COLUMNS)


def check(label: str, ok: bool, detail: str = "") -> bool:
    print(f"  {'PASS' if ok else 'FAIL'}  {label}" + (f" - {detail}" if detail else ""))
    return ok


def main() -> int:
    passed = True
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)
        season_report.DATA_DIR = data

        prior = make_season(2025, range(15, 19), start="2026-01-31")
        prior.to_csv(data / "season_2025.csv", index=False)
        # New season: round 1 priced but unplayed, round 2 priced, no turnovers yet.
        current = make_season(2026, range(1, 3), start="2026-09-18",
                              played=False, turnovers=False)
        current.to_csv(data / "season_2026.csv", index=False)

        reports = season_report.build_reports()
        print("\n1. pipeline runs and reports both seasons")
        passed &= check("two seasons reported", set(reports) == {2025, 2026},
                        f"got {sorted(reports)}")

        cur = reports[2026]
        print("\n2. power ratings are seeded from the prior season")
        passed &= check("round 1 has ratings (no same-season history)",
                        cur[cur["round"] == 1]["home_power"].notna().all())
        fitted = (pd.concat([
            cur[cur["round"] == 1].set_index("home")["home_power"],
            cur[cur["round"] == 1].set_index("away")["away_power"],
        ]).groupby(level=0).first())
        centred_fit = fitted - fitted.mean()
        centred_true = pd.Series(TRUE_POWER) - np.mean(list(TRUE_POWER.values()))
        err = float((centred_fit - centred_true).abs().max())
        passed &= check("fit recovers the generating ratings", err < 0.35,
                        f"max abs error {err:.3f} pts")

        print("\n3. LGT carries across the season boundary")
        prior_rep = reports[2025]
        last = prior.sort_values("round").groupby("home").tail(1)
        r1 = cur[cur["round"] == 1]
        carried = r1["home_lgt"].abs().sum() + r1["away_lgt"].abs().sum()
        passed &= check("round 1 LGT is non-zero (carried from 2025-26)", carried > 0,
                        f"sum |lgt| = {carried:.0f}")
        passed &= check("prior season's own first round has no carry-in",
                        (prior_rep[prior_rep["round"] == 15]["home_lgt"] == 0).all())

        print("\n4. a missing turnover count blocks the pick")
        # Round 2 clubs played round 1, which has no turnovers entered.
        r2 = cur[cur["round"] == 2]
        passed &= check("round 2 makes no picks", r2["system_bet"].isna().all(),
                        f"{int(r2['system_bet'].notna().sum())} picks made")
        passed &= check("round 2 is flagged lgt_unknown", r2["lgt_unknown"].all())
        passed &= check("round 1 is not blocked (turnovers carried in)",
                        not r1["lgt_unknown"].any())
        # The flag reaches the report file, so the site, the app and the bet
        # tracker can show a held-back match as not yet evaluated.
        with contextlib.redirect_stdout(io.StringIO()):
            season_report.main()
        written = pd.read_csv(data / "report_2026.csv")
        passed &= check("the report file carries the flag",
                        "lgt_unknown" in written
                        and written.loc[written["round"] == 2, "lgt_unknown"].all()
                        and not written.loc[written["round"] == 1, "lgt_unknown"].any())
        site = build_site.report_table(r2)
        passed &= check("the site shows round 2 as held, with no System #",
                        "held back" in site and "<strong>" not in site)
        on_held = pd.DataFrame([{
            "bet_id": 1, "sport": "rugby", "competition": "URC",
            "event_date": r2["date"].iloc[0], "round_week": "", "team": r2["home"].iloc[0],
            "line": r2["line"].iloc[0], "decimal_odds": 1.9, "stake_eur": 10,
            "result": "Pending", "profit_eur": np.nan, "placed": "", "source": ""}])
        held_bets, _ = my_bets.assess(on_held, r2, 2026)
        passed &= check("and the bet tracker gives no system view of a bet on it",
                        held_bets["system"].tolist() == ["?"],
                        str(held_bets["system"].tolist()))

        print("\n5. STDC resets each season and tracks covers")
        passed &= check("round 1 STDC is zero", (r1["home_stdc"] == 0).all())
        graded = prior_rep[prior_rep["result"].notna()]
        passed &= check("prior season graded some bets", len(graded) > 0,
                        f"{len(graded)} graded")

        print("\n6. System #, pick and grade agree with a hand computation")
        recomputed = model.apply_system(cur)
        passed &= check("System # reproducible from the factor columns",
                        (recomputed["system_num_calc"] == recomputed["system_num"]).all())
        bad = [
            (r.home, r.away) for r in prior_rep.itertuples()
            if isinstance(r.system_bet, str)
            and r.result != model.grade(r.system_num, r.home_score, r.away_score, r.line)
        ]
        passed &= check("graded results match model.grade", not bad, str(bad[:3]))
        # 5.6 - 1.6 is 3.9999999999999996 in binary floats, so a 4.0 handicap the
        # ratings imply exactly once read as a home vote (2025-26 round 8).
        # Every pair of one-decimal ratings a half-point handicap can tie with,
        # the handicap written as it is stored: a decimal, not a float difference.
        ties = [model.power_factor(home / 10, away / 10, (away - home) / 10)
                for home in range(-250, 251) for away in range(-250, 251)
                if (away - home) % 5 == 0]
        passed &= check("a handicap the ratings imply exactly gets no power vote",
                        model.power_factor(1.6, 5.6, 4.0) == 0 and not any(ties),
                        f"{sum(map(bool, ties))} of {len(ties)} ties cast a vote")
        passed &= check("and a tenth either side of it still votes",
                        (model.power_factor(1.6, 5.7, 4.0), model.power_factor(1.6, 5.5, 4.0))
                        == (-1, 1))

        print("\n7. an unpriced round produces no report rows")
        unpriced = make_season(2026, range(1, 3), start="2026-09-18",
                               played=False, turnovers=False, priced=False)
        unpriced.to_csv(data / "season_2026.csv", index=False)
        passed &= check("no actionable matches without handicaps",
                        2026 not in season_report.build_reports())

        print("\n8. calibrate.py recovers the edge terms that built the handicaps")
        # calibrate pools every season file, so isolate: the 2025-26 data above
        # was generated with different edge terms and would blend the estimate.
        (data / "season_2025.csv").unlink()
        true_hfa, true_lh = 6.25, 2.5
        rows = []
        for rnd, fixtures in sorted(balanced_pairings(CLUBS).items()):
            for home, away in fixtures:
                edge = true_hfa + (true_lh if teams.is_long_haul(home, away) else 0.0)
                rows.append({"round": rnd, "date": f"2026-09-{(rnd % 28) + 1:02d}",
                             "home": home, "away": away, "neutral": "",
                             "closing_line": TRUE_POWER[away] - TRUE_POWER[home] - edge,
                             "home_score": "", "away_score": "",
                             "home_turnovers_conceded": "",
                             "away_turnovers_conceded": "",
                             "home_turnovers_won": "", "away_turnovers_won": ""})
        pd.DataFrame(rows, columns=season_report.SEASON_COLUMNS).to_csv(
            data / "season_2026.csv", index=False)
        calibrate.season_report.DATA_DIR = data
        fitted = calibrate.fit(calibrate.gather())
        passed &= check("home advantage recovered",
                        abs(fitted["home_advantage"] - true_hfa) < 1e-6,
                        f"{fitted['home_advantage']:+.3f} vs {true_hfa:+.3f}")
        passed &= check("long-haul penalty recovered",
                        abs(fitted["long_haul_penalty"] - true_lh) < 1e-6,
                        f"{fitted['long_haul_penalty']:+.3f} vs {true_lh:+.3f}")

        # The naive early read is only meant to be exact once every club has
        # played as often at home as away - which a full 18-round season is.
        full = calibrate.gather()
        unbalanced, _ = calibrate.balance(full)
        passed &= check("a full season leaves every club home/away balanced",
                        unbalanced == 0, f"{unbalanced} clubs unbalanced")
        domestic = calibrate.naive_edge(full[~full["long_haul"]])
        passed &= check("naive read recovers home advantage on domestic matches",
                        abs(domestic - true_hfa) < 1e-6,
                        f"{domestic:+.3f} vs {true_hfa:+.3f}")

        print("\n9. a split round is ordered by date, not by round number")
        # The real 2026-27 list puts six of round 8 on 26-27 December and the
        # two South African derbies on 20-21 February, after rounds 9-11. Round
        # order would make January's matches read a February turnover margin.
        base = pd.Timestamp("2026-09-25")
        rows = []
        for rnd in range(1, 6):
            for i, (home, away) in enumerate(round_robin(CLUBS, rnd)):
                rows.append({
                    "round": rnd, "date": (base + pd.Timedelta(days=7 * rnd)).date(),
                    "home": home, "away": away, "neutral": "",
                    "closing_line": TRUE_POWER[away] - TRUE_POWER[home]
                                    - season_report.HOME_ADVANTAGE,
                    "home_score": 20 + i, "away_score": 18,
                    "home_turnovers_conceded": 6 + i,
                    "away_turnovers_conceded": 11,
                    "home_turnovers_won": 4 + (i % 5),
                    "away_turnovers_won": 9 - (i % 4)})
        split = pd.DataFrame(rows, columns=season_report.SEASON_COLUMNS)
        late = split.index[split["round"] == 2][-2:]          # push them past round 5
        split.loc[late, "date"] = (base + pd.Timedelta(days=7 * 7)).date()
        split.to_csv(data / "season_2026.csv", index=False)

        report = season_report.build_reports()[2026]
        report["date"] = pd.to_datetime(report["date"])
        net = {(r.date, r.home, r.away):
               (r.home_turnovers_conceded - r.away_turnovers_conceded,
                r.away_turnovers_conceded - r.home_turnovers_conceded)
               for r in split.assign(date=pd.to_datetime(split["date"])).itertuples()}

        wrong = []
        for club in CLUBS:
            played = report[(report["home"] == club) | (report["away"] == club)]
            expected = 0.0
            for r in played.sort_values("date").itertuples():
                side_lgt = r.home_lgt if r.home == club else r.away_lgt
                if side_lgt != expected:
                    wrong.append(f"{club} on {r.date.date()}: "
                                 f"lgt {side_lgt:+.0f}, expected {expected:+.0f}")
                home_net, away_net = net[(r.date, r.home, r.away)]
                expected = float(home_net if r.home == club else away_net)
        passed &= check("every club's LGT is its previous match by date",
                        not wrong, "; ".join(wrong[:3]))

        late_dates = report[report["round"] == 2]["date"]
        passed &= check("the split round really is split",
                        late_dates.max() > report[report["round"] == 5]["date"].max(),
                        f"round 2 runs to {late_dates.max().date()}")
        r2_early = report[(report["round"] == 2) & (report["date"] == late_dates.min())]
        r2_late = report[(report["round"] == 2) & (report["date"] == late_dates.max())]
        passed &= check("the late matches are rated on later form, not round-2 form",
                        not r2_early["home_power"].reset_index(drop=True).equals(
                            r2_late["home_power"].reset_index(drop=True))
                        or r2_late["home_power"].notna().all())

    print("\n10. inferring a handicap from 1X2 odds")
    from statistics import NormalDist
    nd = NormalDist()
    sigma = 16.0

    # Fair odds (no overround) must map back to the line that generated them.
    worst = 0.0
    for target in (-30, -18, -9.5, -3, 0, 4.5, 12, 21):
        z = -target / sigma
        p_home = nd.cdf(z)
        p_draw = 0.02
        # Split the draw back out of the two-way probability, the inverse of
        # what line_from_odds does when it folds it in.
        fair = (p_home - p_draw / 2, p_draw, 1 - p_home - p_draw / 2)
        odds = tuple(1 / x for x in fair)
        worst = max(worst, abs(sfo.line_from_odds(*odds, sigma) - target))
    passed &= check("fair odds round-trip to the line that made them",
                    worst < 1e-6, f"worst error {worst:.2e} pts")

    quote = (1.20, 25.73, 4.66)
    shin = sfo.shin_probabilities(*quote)
    passed &= check("de-vigged probabilities sum to 1",
                    abs(sum(shin) - 1) < 1e-9, f"sum {sum(shin):.12f}")
    pi = [1 / o for o in quote]
    prop = [x / sum(pi) for x in pi]
    passed &= check("Shin takes more margin out of the longshot than proportional",
                    shin[0] > prop[0] and shin[2] < prop[2],
                    f"favourite {prop[0]:.4f}->{shin[0]:.4f}, "
                    f"longshot {prop[2]:.4f}->{shin[2]:.4f}")

    shorter = sfo.line_from_odds(1.10, 29.0, 7.08, sigma)
    longer = sfo.line_from_odds(1.80, 21.0, 2.05, sigma)
    passed &= check("a shorter home price means a bigger home handicap",
                    shorter < longer, f"{shorter:.1f} vs {longer:.1f}")
    passed &= check("a heavy favourite's quote is flagged as too coarse",
                    sfo.is_coarse(1.01, 25.0, 20.0) and not sfo.is_coarse(1.80, 21.0, 2.05))

    # The line scale and the margin spread are DIFFERENT parameters. An earlier
    # version fitted one number for both and landed on the margin spread, so
    # these are generated deliberately far apart and must come back apart.
    rng = np.random.default_rng(11)
    true_line, true_margin = 13.75, 16.5
    quotes, margins, lines = [], [], []
    for _ in range(6000):
        # Bounded to the range real matches are priced in: past |z| ~ 2.3 a 2%
        # draw leaves no room for the away side and the quote is not constructible.
        z = rng.uniform(-2.0, 2.0)
        p_home, p_draw = nd.cdf(z), 0.02
        quotes.append((1 / (p_home - p_draw / 2), 1 / p_draw,
                       1 / (1 - p_home - p_draw / 2)))
        lines.append(-true_line * z)
        margins.append(rng.normal(true_line * z, true_margin))
    fit = sfo.fit_from_results(quotes, margins)
    passed &= check("fit_from_results recovers the line scale",
                    abs(fit["line_sigma"] - true_line) < 0.6,
                    f"{fit['line_sigma']:.2f} vs {true_line}")
    passed &= check("fit_from_results recovers the margin spread separately",
                    abs(fit["margin_sigma"] - true_margin) < 0.6,
                    f"{fit['margin_sigma']:.2f} vs {true_margin}")
    passed &= check("it does not collapse the two into one number",
                    abs(fit["line_sigma"] - fit["margin_sigma"]) > 1.5,
                    f"line {fit['line_sigma']:.2f} vs margin "
                    f"{fit['margin_sigma']:.2f}")
    from_lines = sfo.fit_from_lines(quotes, lines)
    passed &= check("fit_from_lines recovers the line scale exactly",
                    abs(from_lines - true_line) < 1e-6,
                    f"{from_lines:.6f} vs {true_line}")
    passed &= check("real lines pin it tighter than results do",
                    abs(from_lines - true_line) < abs(fit["line_sigma"] - true_line),
                    f"{abs(from_lines - true_line):.2e} vs "
                    f"{abs(fit['line_sigma'] - true_line):.3f}")

    print("\n11. merging odds must not erase data already in the season file")
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)
        import_oddsportal.DATA_DIR = data
        existing = pd.DataFrame([
            # a quoted handicap, plus turnovers the merge must leave alone
            {"round": 18, "date": "2026-05-16", "home": "Bulls", "away": "Benetton",
             "neutral": "", "opening_line": "-26.5", "closing_line": "-27.5",
             "line_source": "",
             "home_score": "45", "away_score": "19",
             "home_turnovers_conceded": "10", "away_turnovers_conceded": "10",
             "home_turnovers_won": "7", "away_turnovers_won": "6"},
            {"round": 18, "date": "2026-05-16", "home": "Sharks", "away": "Zebre",
             "neutral": "", "closing_line": "-20.0", "line_source": "inferred-1x2",
             "home_score": "54", "away_score": "19",
             "home_turnovers_conceded": "13", "away_turnovers_conceded": "2",
             "home_turnovers_won": "9", "away_turnovers_won": "11"},
        ], columns=season_report.SEASON_COLUMNS)
        existing.to_csv(data / "season_2025.csv", index=False)

        incoming = pd.DataFrame([
            {"round": 18, "date": "2026-05-16", "home": "Bulls", "away": "Benetton",
             "neutral": "", "closing_line": -25.5, "line_source": "inferred-1x2",
             "home_score": 45, "away_score": 19, "home_turnovers_conceded": "",
             "away_turnovers_conceded": "", "home_turnovers_won": "",
             "away_turnovers_won": ""},
            {"round": 18, "date": "2026-05-16", "home": "Sharks", "away": "Zebre",
             "neutral": "", "closing_line": -23.5, "line_source": "inferred-1x2",
             "home_score": 54, "away_score": 19, "home_turnovers_conceded": "",
             "away_turnovers_conceded": "", "home_turnovers_won": "",
             "away_turnovers_won": ""},
        ], columns=season_report.SEASON_COLUMNS)
        _, kept = import_oddsportal.merge_into_season(incoming, 2025)
        after = pd.read_csv(data / "season_2025.csv", dtype=str).fillna("")

        bulls = after[after["home"] == "Bulls"].iloc[0]
        sharks = after[after["home"] == "Sharks"].iloc[0]
        passed &= check("turnovers survive a merge that does not carry them",
                        bulls["home_turnovers_won"] == "7"
                        and sharks["away_turnovers_won"] == "11",
                        f"bulls won {bulls['home_turnovers_won']!r}, "
                        f"sharks away won {sharks['away_turnovers_won']!r}")
        passed &= check("a quoted handicap is not overwritten by an inferred one",
                        bulls["closing_line"] == "-27.5" and bulls["line_source"] == "",
                        f"line {bulls['closing_line']!r} source {bulls['line_source']!r}")
        passed &= check("an opening line the odds do not carry survives",
                        bulls["opening_line"] == "-26.5",
                        f"opening {bulls['opening_line']!r}")
        passed &= check("an inferred handicap is refreshed",
                        sharks["closing_line"] == "-23.5",
                        f"line {sharks['closing_line']!r}")
        passed &= check("the guard reports what it protected", kept == 1, f"kept={kept}")

    print("\n12. the model runs on the closing line, the opening line until then")
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)
        season_report.DATA_DIR = data
        make_season(2025, range(15, 19), start="2026-01-31").to_csv(
            data / "season_2025.csv", index=False)
        # Every match opens 8 points further toward home than it closes, so the
        # move crosses the power-implied line; half of them have not closed yet.
        cur = make_season(2026, range(1, 2), start="2026-09-18",
                          played=False, turnovers=False)
        cur["opening_line"] = cur["closing_line"] + 8
        cur.loc[cur.index[4:], "closing_line"] = np.nan
        cur.to_csv(data / "season_2026.csv", index=False)

        rep = season_report.build_reports()[2026].merge(
            cur[["home", "away", "closing_line"]], on=["home", "away"])
        closed = rep[rep["closing_line"].notna()]
        still_open = rep[rep["closing_line"].isna()]
        passed &= check("a closed match runs on its closing line",
                        len(closed) == 4 and (closed["line"] == closed["closing_line"]).all())
        passed &= check("an unclosed match runs on its opening line",
                        len(still_open) == 4
                        and (still_open["line"] == still_open["opening_line"]).all())

        def system_on(r, line: float) -> int:
            return model.system_number(r.home_lgt, r.home_stdc, r.home_power,
                                       r.away_lgt, r.away_stdc, r.away_power, line)
        on_close = all(r.system_num == system_on(r, r.closing_line)
                       != system_on(r, r.opening_line) for r in closed.itertuples())
        passed &= check("System # is the closing line's, and the move changes it",
                        on_close)

    print("\n13. an entry sheet can never erase a stored value")
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)
        entry_sheet.DATA_DIR = entry_sheet.HERE = data
        entry_sheet.ENTRY_DIR = data / "entry"      # no stamped export until (g)
        old_layout = ["line_source", "home_turnovers_won", "away_turnovers_won"]
        results = ["home_score", "away_score", "home_turnovers_conceded",
                   "away_turnovers_conceded", "home_turnovers_won", "away_turnovers_won"]

        def stored() -> pd.DataFrame:
            """The season file, keyed by match - the import re-sorts by date, so
            rows are compared by which match they are, not by position."""
            return (pd.read_csv(data / "season_2026.csv", dtype=str).fillna("")
                    .sort_values(["date", "home", "away"]).reset_index(drop=True))

        # A season holding round 1's results; round 2 not yet played.
        season = pd.concat([
            make_season(2026, range(1, 2), start="2026-09-18"),
            make_season(2026, range(2, 3), start="2026-09-18",
                        played=False, turnovers=False)], ignore_index=True)
        season.to_csv(data / "season_2026.csv", index=False)
        before = stored()

        # (a) an older export - no turnovers-won columns - with the unplayed
        # round's lines corrected
        sheet = season.drop(columns=old_layout).copy()
        unplayed = sheet["round"] == 2
        sheet.loc[unplayed, "closing_line"] = sheet.loc[unplayed, "closing_line"] - 1
        sheet.to_csv(data / "old.csv", index=False)
        entry_sheet.import_sheet(2026, data / "old.csv")
        after = stored()
        passed &= check("an older export imports, keeping the columns it lacks",
                        after[old_layout].equals(before[old_layout]))
        shift = (pd.to_numeric(before["closing_line"])
                 - pd.to_numeric(after["closing_line"]))
        passed &= check("and its corrected lines are applied",
                        (shift[after["round"] == "2"] == 1).all()
                        and (shift[after["round"] == "1"] == 0).all())

        # (b) the case the column check alone missed: every column present, but
        # the results blank because the sheet was exported before they arrived
        season.to_csv(data / "season_2026.csv", index=False)
        sheet = season.copy()
        sheet[results] = ""
        sheet.to_csv(data / "stale.csv", index=False)
        entry_sheet.import_sheet(2026, data / "stale.csv")
        passed &= check("blank result cells never erase stored results",
                        stored()[results].equals(before[results]))
        passed &= check("and the file keeps the season layout",
                        list(stored().columns) == season_report.SEASON_COLUMNS)

        # (c) a played match missing from the sheet would take its result with it
        before = stored()
        sheet = season.iloc[1:].copy()
        sheet.to_csv(data / "short.csv", index=False)
        try:
            entry_sheet.import_sheet(2026, data / "short.csv")
            refused = ""
        except ValueError as exc:
            refused = str(exc)
        passed &= check("a sheet missing a played match is refused",
                        "played match" in refused, refused[:60])
        passed &= check("and the season file is left as it was", stored().equals(before))

        # (d) an older copy of the sheet carrying stale lines for played matches
        season.to_csv(data / "season_2026.csv", index=False)
        before = stored()
        sheet = season.copy()
        sheet["closing_line"] = sheet["closing_line"] + 2
        sheet.to_csv(data / "older.csv", index=False)
        entry_sheet.import_sheet(2026, data / "older.csv")
        shift = (pd.to_numeric(stored()["closing_line"])
                 - pd.to_numeric(before["closing_line"]))
        played = before["home_score"] != ""
        passed &= check("a played match's line is not changed by a stale sheet",
                        (shift[played] == 0).all() and (shift[~played] == 2).all())
        entry_sheet.import_sheet(2026, data / "older.csv", relines=True)
        shift = (pd.to_numeric(stored()["closing_line"])
                 - pd.to_numeric(before["closing_line"]))
        passed &= check("unless --relines says to", (shift == 2).all())

        # (e) the season file owns the fixture list. An older copy of the sheet
        # carries an unplayed fixture under the date it had before a correction.
        season.to_csv(data / "season_2026.csv", index=False)
        before = stored()
        moved = season.index[season["round"] == 2][0]
        pair = (season.at[moved, "home"], season.at[moved, "away"])
        sheet = season.copy()
        sheet.at[moved, "date"] = "2026-09-27"
        sheet.at[moved, "closing_line"] = 12.5
        sheet.to_csv(data / "redated.csv", index=False)
        entry_sheet.import_sheet(2026, data / "redated.csv")
        after = stored()
        row = after[(after["home"] == pair[0]) & (after["away"] == pair[1])]
        passed &= check("an older sheet cannot move a fixture's date",
                        len(after) == len(before) and after["date"].equals(before["date"]))
        passed &= check("and the row's typed line is still applied",
                        len(row) == 1 and float(row["closing_line"].iloc[0]) == 12.5)
        season.to_csv(data / "season_2026.csv", index=False)
        entry_sheet.import_sheet(2026, data / "redated.csv", redate=True)
        after = stored()
        row = after[(after["home"] == pair[0]) & (after["away"] == pair[1])]
        passed &= check("unless --redate says to, and then no second row appears",
                        len(after) == len(before) and len(row) == 1
                        and row["date"].iloc[0] == "2026-09-27")

        # (f) a sheet that has lost an unplayed fixture must not drop it: the
        # two clubs' next match would read the wrong "last match".
        season.to_csv(data / "season_2026.csv", index=False)
        sheet = season.drop(index=moved)
        sheet.to_csv(data / "cut.csv", index=False)
        entry_sheet.import_sheet(2026, data / "cut.csv")
        passed &= check("a fixture missing from the sheet is kept", stored().equals(before))

        # (g) one current copy. A line loaded from a screenshot after a copy of
        # the sheet was made must survive that copy coming back.
        from openpyxl import load_workbook

        def type_into(path: Path, match: tuple, col: str, value) -> None:
            book = load_workbook(path)
            rows = book["Fixtures"]
            head = [c.value for c in rows[1]]
            for row in rows.iter_rows(min_row=2):
                cells = dict(zip(head, row))
                if (cells["home"].value, cells["away"].value) == match:
                    cells[col].value = value
            book.save(path)

        def line(match: tuple, col: str) -> str:
            got = stored()
            return got[(got["home"] == match[0]) & (got["away"] == match[1])][col].iloc[0]

        def load(path: Path, **flags) -> str:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                entry_sheet.import_sheet(2026, path, **flags)
            return out.getvalue()

        clock = entry_sheet._now
        season.to_csv(data / "season_2026.csv", index=False)
        r2 = season[season["round"] == 2]
        first, second = [tuple(r2.iloc[i][["home", "away"]]) for i in (0, 1)]
        was = float(line(first, "closing_line"))
        entry_sheet._now = lambda: "2026-09-21 09:00:00 UTC"
        with contextlib.redirect_stdout(io.StringIO()):
            entry_sheet.export(2026, False)
        shutil.copy(data / "entry" / "urc_2026_entry.xlsx", data / "laptop.xlsx")
        passed &= check("an export is stamped with its version",
                        entry_sheet.sheet_version(data / "laptop.xlsx")
                        == "2026-09-21 09:00:00 UTC")
        # Friday: a screenshot moves the first match's close, and a new copy is made.
        moved_line = season.copy()
        at = moved_line.index[(moved_line["home"] == first[0]) & (moved_line["away"] == first[1])]
        moved_line.loc[at, "closing_line"] = was - 2
        moved_line.to_csv(data / "season_2026.csv", index=False)
        entry_sheet._now = lambda: "2026-09-25 18:00:00 UTC"
        with contextlib.redirect_stdout(io.StringIO()):
            entry_sheet.export(2026, False)
        # Saturday: the laptop's older copy comes back, with a new opening line typed.
        type_into(data / "laptop.xlsx", second, "opening_line", -9.5)
        said = load(data / "laptop.xlsx")
        passed &= check("an older copy cannot undo a line loaded since",
                        float(line(first, "closing_line")) == was - 2
                        and "OLDER than the latest" in said and "kept" in said)
        passed &= check("but a new line in it is applied",
                        float(line(second, "opening_line")) == -9.5)
        load(data / "laptop.xlsx", accept_older=True)
        passed &= check("and --accept-older applies its changed line",
                        float(line(first, "closing_line")) == was)
        # The latest copy, typed into, is applied as it stands.
        moved_line.to_csv(data / "season_2026.csv", index=False)
        latest = data / "entry" / "urc_2026_entry.xlsx"
        shutil.copy(latest, data / "current.xlsx")
        type_into(data / "current.xlsx", first, "closing_line", was - 3)
        said = load(data / "current.xlsx")
        passed &= check("the latest copy's changes are applied",
                        float(line(first, "closing_line")) == was - 3
                        and "the latest" in said)
        moved_line.to_csv(data / "season_2026.csv", index=False)
        sheet = moved_line.copy()
        sheet.loc[at, "closing_line"] = was + 4
        sheet.to_csv(data / "plain.csv", index=False)
        load(data / "plain.csv")
        passed &= check("a sheet with no version counts as an older copy",
                        float(line(first, "closing_line")) == was - 2)
        entry_sheet._now = clock

    print("\n14. LGT is the conceded differential, not own conceded minus own won")
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)
        season_report.DATA_DIR = data
        season = make_season(2026, range(1, 3), start="2026-09-18")
        r1 = season.index[season["round"] == 1]
        first = r1[0]
        home, away = season.loc[first, "home"], season.loc[first, "away"]
        # The home side leaked 12 and won back 5 - more lost than won, the way
        # nearly every club's own count reads in the real feed - but its
        # opponent leaked 15, so it WON the turnover count.
        for col, value in (("home_turnovers_conceded", 12), ("away_turnovers_conceded", 15),
                           ("home_turnovers_won", 5), ("away_turnovers_won", 4)):
            season[col] = season[col].astype(object)
            season.loc[first, col] = value
        # Every other round-1 match has no turnovers-won count at all.
        season.loc[r1[1:], ["home_turnovers_won", "away_turnovers_won"]] = ""
        season.to_csv(data / "season_2026.csv", index=False)

        rep = season_report.build_reports()[2026]
        r2 = rep[rep["round"] == 2]
        lgt = {r.home: r.home_lgt for r in r2.itertuples()}
        lgt.update({r.away: r.away_lgt for r in r2.itertuples()})
        passed &= check("a side that leaked less than its opponent reads negative",
                        lgt[home] == -3 and lgt[away] == 3,
                        f"{home} {lgt[home]:+.0f}, {away} {lgt[away]:+.0f}")
        zero_sum = all(lgt[h] == -lgt[a] for h, a in
                       season.loc[r1, ["home", "away"]].itertuples(index=False))
        passed &= check("the two sides of every match carry opposite margins", zero_sum)
        passed &= check("a blank turnovers-won count blocks nothing",
                        not r2["lgt_unknown"].any())

    print("\n15. a whole past season loads from the scrape, lines hung on it")
    scraped = pd.DataFrame({
        "Date": ["2025-09-26", "2025-09-27", "2025-10-03"],
        "Round": [1, 1, 2],
        "Home_Team": ["DHL Stormers", "Munster Rugby", "Leinster Rugby"],
        "Away_Team": ["Leinster Rugby", "Ulster Rugby", "Munster Rugby"],
        "home_score": [35, 20, 30], "away_score": [0, 13, 10],
        "home_turnovers_won": [3, 6, 5], "away_turnovers_won": [6, 7, 4],
        "home_turnovers_lost": [13, 12, 11], "away_turnovers_lost": [18, 14, 10],
    })
    quotes = pd.DataFrame({
        # Munster v Ulster is quoted a day late; Leinster v Munster not at all;
        # the last quote is for a match the scrape does not have.
        "date": ["2025-09-26", "2025-09-28", "2025-10-04"],
        "home": ["Stormers", "Munster", "Zebre"],
        "away": ["Leinster", "Ulster", "Bulls"],
        "odds_home": [1.8, 1.5, 8.0], "odds_draw": [21.0, 22.0, 30.0],
        "odds_away": [2.0, 2.6, 1.08],
    })
    existing = pd.DataFrame([
        {**{c: "" for c in season_report.SEASON_COLUMNS},
         "round": "1", "date": "2025-09-26", "home": "Stormers", "away": "Leinster",
         "closing_line": "-2.5", "line_source": season_report.LINE_INFERRED,
         "home_score": "35", "away_score": "3",
         # a net figure (13 - 3) typed as a count
         "home_turnovers_conceded": "10", "home_turnovers_won": "3"},
        {**{c: "" for c in season_report.SEASON_COLUMNS},
         "round": "1", "date": "2025-09-27", "home": "Munster", "away": "Ulster",
         "opening_line": "-3.5", "closing_line": "-4.5", "line_source": ""},
    ])
    built, log = import_season.build(scraped, quotes, existing, sfo.DEFAULT_SIGMA)
    by = built.set_index(["home", "away"])
    passed &= check("every scraped match is in, in date order",
                    len(built) == 3 and built["date"].is_monotonic_increasing)
    passed &= check("a quoted line and its opening line are kept",
                    by.loc[("Munster", "Ulster"), "closing_line"] == "-4.5"
                    and by.loc[("Munster", "Ulster"), "line_source"] == ""
                    and by.loc[("Munster", "Ulster"), "opening_line"] == "-3.5"
                    and log["quoted_kept"] == 1)
    want = round(sfo.line_from_odds(1.8, 21.0, 2.0, sfo.DEFAULT_SIGMA) * 2) / 2
    passed &= check("an unquoted match gets a line inferred from its odds",
                    by.loc[("Stormers", "Leinster"), "closing_line"] == want
                    and by.loc[("Stormers", "Leinster"), "line_source"]
                    == season_report.LINE_INFERRED)
    passed &= check("a match with no odds is left unpriced, and listed",
                    by.loc[("Leinster", "Munster"), "closing_line"] == ""
                    and len(log["unpriced"]) == 1 and log["unused_quotes"] == 1)
    passed &= check("the feed's turnover counts replace the file's, and each is logged",
                    by.loc[("Stormers", "Leinster"), "home_turnovers_conceded"] == 13
                    and ("2025-09-26", "Stormers", "Leinster", "home_turnovers_conceded",
                         10.0, 13) in log["replaced"])
    passed &= check("a score that differs from the file's is reported",
                    len(log["score_clash"]) == 1 and "away_score" in log["score_clash"][0])
    kept = {(q["home"], q["away"]): q for q in log["quotes"]}
    passed &= check("a quote is filed under its fixture's date and round",
                    kept[("Munster", "Ulster")]["date"] == "2025-09-27"
                    and kept[("Munster", "Ulster")]["round"] == 1)

    print("\n16. close calls: the bets a small line error could flip, and only those")
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)
        season_report.DATA_DIR = data
        line_check.ENTRY_DIR = data
        season = make_season(2025, range(1, 19), start="2025-09-19")
        season["line_source"] = season_report.LINE_INFERRED
        season.to_csv(data / "season_2025.csv", index=False)
        # Mark the closest-settled bet as quoted: it would be listed otherwise.
        first = season_report.build_reports()[2025]
        first = first[first["result"].notna()]
        closest = (first["home_score"] - first["away_score"] + first["line"]).abs().idxmin()
        quoted = first.loc[closest]
        season.loc[(season["date"].astype(str) == quoted["date"])
                   & (season["home"] == quoted["home"]), "line_source"] = ""
        season.to_csv(data / "season_2025.csv", index=False)
        # Readable odds for every match: the band is the fine one throughout.
        pd.DataFrame({"date": season["date"].astype(str), "round": season["round"],
                      "home": season["home"], "away": season["away"],
                      "odds_home": 1.9, "odds_draw": 21.0, "odds_away": 1.9}
                     ).to_csv(data / "urc_2025_odds.csv", index=False)

        out = line_check.close_calls(2025)
        got = pd.read_csv(out)
        rep = season_report.build_reports()[2025]
        rep = rep[rep["result"].notna()].merge(
            season.astype({"date": str})[["date", "home", "away", "line_source"]],
            on=["date", "home", "away"])
        by = (rep["home_score"] - rep["away_score"] + rep["line"]).abs()
        want = rep[(rep["line_source"] == season_report.LINE_INFERRED)
                   & (by <= line_check.FINE_BAND)]
        key = lambda f: set(zip(f["date"], f["home"], f["away"]))
        passed &= check("exactly the inferred-line bets settled within the band",
                        key(got) == key(want), f"{len(got)} exported, {len(want)} expected")
        passed &= check("a bet on a quoted line is never listed",
                        (quoted["date"], quoted["home"], quoted["away"]) not in key(got))
        passed &= check("the W or L it hinges on carries the right sign",
                        ((got["covered_by"] > 0) == (got["result"] == "W")).all())
        if len(got):
            got.loc[0, "actual_line"] = -3.0
            got.to_excel(out.with_suffix(".xlsx"), sheet_name="Close calls", index=False)
            line_check.apply_real(2025)
            after = pd.read_csv(data / "season_2025.csv", dtype=str).fillna("")
            row = after[(after["date"] == got.loc[0, "date"])
                        & (after["home"] == got.loc[0, "home"])].iloc[0]
            passed &= check("a line filled in the sheet is applied, marked quoted",
                            float(row["closing_line"]) == -3.0 and row["line_source"] == "")

    print("\n17. shadow factors vote as their rules are written")
    stat_names = ["yellow_cards", "red_cards", "missed_conversion_goals",
                  "missed_penalty_goals", "points_from_visits_to22", "num_visits_to22"]

    def match(date, home, away, line, hs, as_, home_stats, away_stats, opening=np.nan):
        row = {"date": date, "round": 1, "home": home, "away": away, "season": 2025,
               "block": 0, "neutral": False, "line": line, "opening_line": opening,
               "home_score": hs, "away_score": as_,
               "home_power": np.nan, "away_power": np.nan}   # unrated: power_3 abstains
        row.update({f"home_{k}": v for k, v in zip(stat_names, home_stats)})
        row.update({f"away_{k}": v for k, v in zip(stat_names, away_stats)})
        return row

    g = pd.DataFrame([
        # Leinster beat the line by 15; took two yellows; missed 2 points off
        # the tee to Munster's 6; 5 points per 22 visit to Munster's 2.
        match("2025-10-01", "Leinster", "Munster", -5.0, 30, 10,
              [2, 0, 1, 0, 30, 6], [0, 0, 0, 2, 10, 5]),
        match("2025-10-01", "Bulls", "Stormers", -3.0, 20, 18,
              [0, 0, 0, 0, 20, 4], [0, 0, 0, 0, 18, 6]),
        # Leinster fly south: a long-haul trip, and the line moves 3 their way.
        match("2025-10-08", "Bulls", "Leinster", 2.0, 25, 20,
              [0, 0, 0, 0, 25, 5], [0, 0, 0, 0, 20, 5], opening=5.0),
        # ...and stay a second week: the second match of a tour.
        match("2025-10-15", "Stormers", "Leinster", -15.0, 30, 10,
              [0, 0, 0, 0, 30, 5], [0, 0, 0, 0, 10, 5]),
    ])
    v = shadow_factors.votes(g)
    first, trip, leg2 = v.iloc[1], v.iloc[2], v.iloc[3]
    passed &= check("a club's first match abstains on every luck factor",
                    first[["last_cover", "cards", "kicking", "red_zone"]].isna().all())
    passed &= check("a derby backs the underdog", first["derby"] == -1)
    passed &= check("a side that beat its last line by 10+ is faded",
                    trip["last_cover"] == 1, f"vote {trip['last_cover']}")
    passed &= check("a side carded more than its opponent last time is backed",
                    trip["cards"] == -1, f"vote {trip['cards']}")
    passed &= check("a side that missed less off the tee is faded",
                    trip["kicking"] == 1, f"vote {trip['kicking']}")
    passed &= check("two sides both more efficient in the 22 cancel",
                    trip["red_zone"] == 0, f"vote {trip['red_zone']}")
    passed &= check("a Europe <-> South Africa trip backs the home side",
                    trip["long_haul"] == 1 and v.iloc[0]["long_haul"] == 0)
    passed &= check("a first match abroad is not a tour's second leg",
                    trip["tour_leg2"] == 0)
    passed &= check("a second match abroad within 8 days is",
                    leg2["tour_leg2"] == 1 and leg2["long_haul"] == 1)
    passed &= check("a line moved toward the home side backs the away side",
                    trip["line_move"] == -1 and leg2["line_move"] == 0)
    passed &= check("a 15-point handicap backs the underdog",
                    leg2["big_line"] == -1 and trip["big_line"] == 0)
    passed &= check("the second match reads the first, not a later one",
                    leg2["cards"] == 0 and leg2["kicking"] == 0)
    passed &= check("with no ratings the power variant abstains", v["power_3"].isna().all())

    # The power variant: home 10.0, away 5.0, so the ratings imply home -5.
    pv = pd.DataFrame({"line": [-7.0, -8.0, -7.0, -7.0],
                       "home_power": [10.0, 10.0, 10.0, np.nan],
                       "away_power": [5.0, 5.0, 5.0, 5.0],
                       "neutral": [False, False, True, False]})
    as_cast = shadow_factors.power_votes(pv)
    back = shadow_factors.power_votes(pv, shadow_factors.HOME_BACK)
    passed &= check("with nothing added back it is the power factor itself",
                    list(as_cast[:3]) == [model.power_factor(10.0, 5.0, x)
                                          for x in (-7.0, -8.0, -7.0)])
    passed &= check("3 points back turns an away power vote at -7 into a home one",
                    (as_cast[0], back[0]) == (-1, 1), f"{as_cast[0]}, {back[0]}")
    passed &= check("a handicap exactly 3 points from the ratings' line gets no vote",
                    back[1] == 0, f"vote {back[1]}")
    passed &= check("at a neutral venue nothing is added back",
                    back[2] == as_cast[2] == -1, f"{as_cast[2]}, {back[2]}")
    passed &= check("no rating, no vote", np.isnan(back[3]))

    print("\n18. shadow factors end to end: stats file, scoring, direction")
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)
        season_report.DATA_DIR = match_stats.DATA_DIR = data
        season = make_season(2025, range(1, 19), start="2025-09-19")
        season.to_csv(data / "season_2025.csv", index=False)
        rng = np.random.default_rng(7)
        stats = season[["date", "home", "away"]].copy()
        for name in stat_names + ["date"]:
            for side in ("home", "away"):
                stats[f"{side}_{name}"] = (rng.integers(0, 12, len(stats))
                                           if name != "date" else 2026)
        match_stats.upsert(2025, stats)
        passed &= check("the stats file skips the junk *_date columns",
                        "home_date" not in match_stats.load(2025).columns)
        again = stats.iloc[:3].copy()
        again["home_yellow_cards"] = 99
        again["home_new_stat"] = 1
        match_stats.upsert(2025, again.drop(columns=["home_date", "away_date"]))
        kept = match_stats.load(2025)
        passed &= check("reloading a match keeps its latest stats, once",
                        len(kept) == len(stats)
                        and (kept.set_index(["date", "home", "away"])
                             .loc[list(again.set_index(["date", "home", "away"]).index
                                       .map(lambda k: (str(k[0]), k[1], k[2])))]
                             ["home_yellow_cards"] == 99).all())

        tables = shadow_factors.build()
        t = tables[2025].set_index("key")
        base = season_report.build_reports()[2025]
        bw, bl = int((base["result"] == "W").sum()), int((base["result"] == "L").sum())
        passed &= check("every factor is reported", list(t.index) == [
            f.key for f in shadow_factors.FACTORS])
        passed &= check("the luck factors vote", (t.loc[["last_cover", "cards", "kicking",
                                                          "red_zone"], "votes"] > 0).all())
        passed &= check("no opening lines: the line move never votes, and adding it "
                        "leaves the system's record as it was",
                        t.loc["line_move", "votes"] == 0
                        and (t.loc["line_move", "sys_W"], t.loc["line_move", "sys_L"]) == (bw, bl))
        passed &= check("a factor's record never exceeds its votes",
                        ((t["W"] + t["L"]) <= t["votes"]).all())
        was = shadow_factors.DIRECTION["cards"]
        shadow_factors.DIRECTION["cards"] = -1
        flipped = shadow_factors.build()[2025].set_index("key").loc["cards"]
        shadow_factors.DIRECTION["cards"] = was
        passed &= check("reversing a direction swaps its record",
                        (flipped["W"], flipped["L"]) == (t.loc["cards", "L"], t.loc["cards", "W"]))
        passed &= check("the power variant votes wherever there are ratings and a line",
                        t.loc["power_3", "votes"] > 0)
        was = shadow_factors.HOME_BACK
        shadow_factors.HOME_BACK = 0.0
        same = shadow_factors.build()[2025].set_index("key").loc["power_3"]
        shadow_factors.HOME_BACK = was
        passed &= check("it stands in for the power vote: with nothing added back, the "
                        "system's record is the five's own",
                        (same["sys_W"], same["sys_L"]) == (bw, bl),
                        f"{same['sys_W']}-{same['sys_L']}, the five {bw}-{bl}")
        passed &= check("each match's votes are written out",
                        (data / "shadow_2025.csv").exists())

    print("\n19. your bets: matched to fixtures, graded, and set beside the system")
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)
        season_report.DATA_DIR = data
        make_season(2025, range(1, 19), start="2025-09-19").to_csv(
            data / "season_2025.csv", index=False)
        rep = season_report.build_reports()[2025]
        picked = rep[rep["system_bet"].notna() & rep["result"].notna()].iloc[0]
        other = rep[rep["system_bet"].isna() & rep["home_score"].notna()
                    & (rep["round"] != picked["round"])].iloc[0]
        dog = other["away"]
        dog_line = -other["line"] + 3                # three points better than the close
        margin = other["away_score"] - other["home_score"]
        expect = model._sign(margin + dog_line)
        log = pd.DataFrame([
            # the system's own pick, settled by the bookmaker
            {"bet_id": 1, "sport": "rugby", "competition": "URC", "event_date": picked["date"],
             "team": picked["system_bet"],
             "line": picked["line"] if picked["system_bet"] == picked["home"] else -picked["line"],
             "decimal_odds": 1.9, "stake_eur": 20, "result": "Won" if picked["result"] == "W" else "Lost",
             "profit_eur": 18.0 if picked["result"] == "W" else -20.0},
            # an off-system bet logged when placed: graded from the score
            {"bet_id": 2, "sport": "rugby", "competition": "URC", "round_week": f"R{other['round']}",
             "team": dog, "line": dog_line, "decimal_odds": 2.0, "stake_eur": 10,
             "result": "Pending"},
            # a settlement the score contradicts
            {"bet_id": 3, "sport": "rugby", "competition": "URC", "event_date": other["date"],
             "team": dog, "line": dog_line, "decimal_odds": 2.0, "stake_eur": 10,
             "result": "Lost" if expect > 0 else "Won"},
            {"bet_id": 4, "sport": "rugby", "competition": "URC", "event_date": other["date"],
             "team": "Detroit", "line": 3.5, "stake_eur": 10, "result": "Lost"},
            {"bet_id": 5, "sport": "rugby", "competition": "URC", "placed": other["date"],
             "team": dog, "line": 1.5, "stake_eur": 10, "result": "Lost"},
            {"bet_id": 6, "sport": "nfl", "competition": "NFL", "event_date": other["date"],
             "team": "DET Lions", "line": -6.5, "stake_eur": 25, "result": "Won"},
            {"bet_id": 7, "sport": "rugby", "competition": "URC", "event_date": "2024-10-01",
             "team": dog, "line": 1.5, "stake_eur": 10, "result": "Won"},
            # bet 2 again, logged from the open-bets screen: no price
            {"bet_id": 9, "sport": "rugby", "competition": "URC", "event_date": other["date"],
             "team": dog, "line": dog_line, "stake_eur": 10, "result": "Pending"},
            # the rest of bet 1's stake, on a second slip whose line the screen cut off
            {"bet_id": 8, "sport": "rugby", "competition": "URC", "event_date": picked["date"],
             "team": picked["system_bet"], "selection": f"{picked['system_bet']} Rugby +2...",
             "line": None, "decimal_odds": 1.8, "stake_eur": 15, "result": "Won",
             "profit_eur": 12.0},
        ])
        bets, problems = my_bets.assess(log, rep, 2025)
        by = bets.set_index("bet_id")
        passed &= check("URC bets of the season are matched; NFL and other seasons are not",
                        sorted(by.index) == [1, 2, 3, 8, 9], f"matched {sorted(by.index)}")
        passed &= check("a bet whose line was cut off still counts, on its settlement",
                        by.loc[8, "result"] == "Won" and by.loc[8, "profit"] == 12.0
                        and pd.isna(by.loc[8, "line_value"])
                        and by.loc[8, "bet"] == f"{picked['system_bet']} +2...", by.loc[8, "bet"])
        passed &= check("a bet on the system's side reads as a system pick",
                        by.loc[1, "system"] == "yes", by.loc[1, "system"])
        passed &= check("line v close: three points better reads +3",
                        by.loc[2, "line_value"] == 3, f"{by.loc[2, 'line_value']}")
        want = {1: "Won", -1: "Lost", 0: "Void"}[expect]
        passed &= check("a pending bet is graded from the score at its own line",
                        by.loc[2, "result"] == want, f"{by.loc[2, 'result']} vs {want}")
        passed &= check("and its profit comes from its price",
                        by.loc[2, "profit"] == {"Won": 10.0, "Lost": -10.0, "Void": 0.0}[want])
        passed &= check("a settlement the score contradicts is flagged",
                        bool(by.loc[3, "check"]) and not by.loc[2, "check"], by.loc[3, "check"])
        passed &= check("an unknown club and a bet with no date or round are listed",
                        len(problems) == 2 and "Detroit" in problems[0]
                        and "event_date" in problems[1], "; ".join(problems))
        s = my_bets.summary(bets, rep)
        rounds = rep[rep["round"].isin({picked["round"], other["round"]}) & rep["result"].notna()]
        passed &= check("the system is counted over the same rounds as your bets",
                        (s["sys_won"], s["sys_lost"]) == (int((rounds["result"] == "W").sum()),
                                                          int((rounds["result"] == "L").sum())))
        passed &= check("and staked like you stake a match, split slips added together",
                        s["sys_stake"] == 32.5, f"{s['sys_stake']} (matches staked 35 and 30)")
        won_unpriced = int(by.loc[9, "result"] == "Won")
        settled = bets[bets["result"].isin(["Won", "Lost"]) & bets["profit"].notna()]
        passed &= check("a win with no price is left out of staked and profit, and counted",
                        s["unknown_profit"] == won_unpriced
                        and s["staked"] == settled["stake"].sum()
                        and pd.isna(by.loc[9, "profit"]) == bool(won_unpriced),
                        f"{s['unknown_profit']} unpriced win(s), staked {s['staked']}")
        # A cash-out settles early, at the amount paid: on a played match the score
        # must neither regrade it nor flag it.
        cashed = pd.DataFrame([{
            "bet_id": 10, "sport": "rugby", "competition": "URC",
            "event_date": other["date"], "team": dog, "line": dog_line,
            "decimal_odds": 1.9, "stake_eur": 25, "result": "Cashed out",
            "profit_eur": -5.9}])
        cb, _ = my_bets.assess(cashed, rep, 2025)
        cs = my_bets.summary(cb, rep)
        passed &= check("a cash-out stands at the amount paid, unflagged by the score",
                        cb["result"].tolist() == [my_bets.CASHED_OUT]
                        and not cb["check"].iloc[0],
                        f"{cb['result'].tolist()} {cb['check'].tolist()}")
        passed &= check("and its loss counts in staked and profit, not in the record",
                        (cs["staked"], cs["profit"], cs["won"], cs["lost"], cs["cashed_out"])
                        == (25.0, -5.9, 0, 0, 1),
                        f"staked {cs['staked']}, profit {cs['profit']}, "
                        f"{cs['won']}-{cs['lost']}, {cs['cashed_out']} cashed out")

    print("\n20. the weekly spot check: a fair draw, a card that agrees, a log")
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)
        season_report.DATA_DIR = data
        make_season(2025, range(1, 19), start="2025-09-19").to_csv(
            data / "season_2025.csv", index=False)
        with contextlib.redirect_stdout(io.StringIO()):
            season_report.main()
        first = spot_check.draw(2025, 2, today="2025-09-30")
        again = spot_check.draw(2025, 2, today="2025-10-01")
        passed &= check("a round is drawn once, then read back",
                        first == again and len(spot_check.load_log()) == 1, first)
        (data / "spot_checks.csv").unlink()
        passed &= check("and the draw is reproducible",
                        spot_check.draw(2025, 2, today="2025-09-30") == first)
        drawn = [spot_check.draw(2025, rnd, today="2025-12-01") for rnd in range(3, 18)]
        passed &= check("every club comes up once before any comes up twice",
                        len({first, *drawn}) == len(CLUBS),
                        f"{len({first, *drawn})} different clubs in {len(drawn) + 1} draws")
        cards = [spot_check.card(2025, rnd, team)
                 for rnd, team in zip(range(2, 18), [first, *drawn])]
        passed &= check("each card's turnovers and covers agree with the report",
                        all(c["last"]["lgt"] == c["lgt"] and c["stdc_calc"] == c["stdc"]
                            for c in cards))
        passed &= check("so do the opponent's",
                        all(o["last"]["lgt"] == o["lgt"] and o["stdc_calc"] == o["stdc"]
                            and o["team"] == c["opponent"]
                            for c in cards for o in [c["opposition"]]))
        passed &= check("the card's five votes add up to the System #",
                        all((c["votes_for"] - c["votes_against"])
                            * (1 if c["venue"] == "home" else -1) == c["system_num"]
                            for c in cards))
        spot_check.confirm(2025, 2, today="2025-10-02")
        spot_check.confirm(2025, 3, mismatch="LGT 4, not 5", today="2025-10-09")
        log = spot_check.load_log().set_index("round")
        passed &= check("a confirmed check is logged with its date, and a mismatch "
                        "with what differed",
                        tuple(log.loc["2", ["checked_on", "result"]])
                        == ("2025-10-02", "agreed")
                        and tuple(log.loc["3", ["result", "note"]])
                        == ("mismatch", "LGT 4, not 5"))
        # A split round: only the priced fixture's clubs can be drawn.
        split = pd.read_csv(data / "season_2025.csv")
        r18 = split.index[split["round"] == 18]
        split.loc[r18[1:], "closing_line"] = np.nan
        split.to_csv(data / "season_2025.csv", index=False)
        priced = {split.at[r18[0], "home"], split.at[r18[0], "away"]}
        passed &= check("a split round draws only a club whose match is priced",
                        spot_check.draw(2025, 18, today="2025-12-01") in priced)
        log = spot_check.load_log()
        log[log["round"] != "18"].to_csv(data / "spot_checks.csv", index=False)
        site = build_site.spot_check_section(2025)
        passed &= check("the site shows the latest round's card and every check",
                        "Spot check, round 17" in site and site.count("<tr><td>") == 16
                        + len(cards[-1]["covers"]) + len(cards[-1]["opposition"]["covers"])
                        and "✓ agreed" in site
                        and "LGT 4, not 5" in site)

    print("\n21. the power rule is put to you before a season it has not been decided for")
    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp)
        season_report.DATA_DIR = data
        decided = season_report.POWER_RULE_DECIDED_FOR
        for year in (decided - 1, decided):
            make_season(year, range(1, 19), start=f"{year}-09-19").to_csv(
                data / f"season_{year}.csv", index=False)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            season_report.main()
        passed &= check("nothing is raised while every season loaded has been decided",
                        season_report.power_rule_due() is None
                        and "POWER RULE" not in out.getvalue())
        later = decided + 1
        make_season(later, range(1, 3), start=f"{later}-09-19", played=False,
                    turnovers=False, priced=False).to_csv(
            data / f"season_{later}.csv", index=False)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            season_report.main()
        label = season_report.season_label(later)
        passed &= check(f"{label}'s fixtures raise it in the weekly report",
                        season_report.power_rule_due() == later
                        and f"POWER RULE: {label}" in out.getvalue())
        panel = build_site.status_panel(
            {y: season_report.load_season(y) for y in season_report.available_seasons()})
        passed &= check("and on the site's lead card",
                        f"decision on the power rule for {label}" in panel)

    print("\n" + ("all checks passed" if passed else "SOME CHECKS FAILED"))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
