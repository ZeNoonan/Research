# URC Report — the five-factor system, ported to rugby

A port of [`nfl_report`](../nfl_report/) to the **United Rugby Championship**,
running live on the **2026-27 season**. Same engine, same five binary factors,
same betting rule; the inputs are rugby's.

The NFL project exists to *replicate* Aaron Brown's published sheets, and it
does — seven seasons, 98.8% of his System # values, every figure in his
published factor table. **This project cannot do that**, because there is no
published rugby report to replicate. What it inherits is the machinery and the
discipline; whether the system's three intuitions survive the move to rugby is
an open question, and this season is the test. Nothing here should be read as
a finding yet.

**Live site: <https://zenoonan.github.io/Research/rugby_urc/>** — this week's
picks, the system's record and the shadow factors, with your own bet tracker in
a separate section at the foot of the page, rebuilt every round. This README explains how it all works and records
the one-off findings; the running numbers live on the site.

---

## Each week

Each round needs five things from you. The scraper runs on your machine: the
cloud environment this is built in cannot reach the match centre or oddsportal.

| when | what to send | what it does |
|---|---|---|
| early in the week | the round's **opening lines**: a screenshot of the bookmaker's *Handicap 2-Way* page, or typed into `opening_line` in the latest entry sheet | provisional picks |
| once the teams are named | the **closing lines**, the same way (`closing_line`) | the picks of record: the model runs on the close |
| when you bet | the **bet slips**, open or settled | added to the bet log; see *Your bets* |
| during the week | a check of the **spot-check club** at the top of the site, and a word that you did | logged; see *Weekly spot check* |
| after the round | **`urc_202601_roundNN.csv`** from `streamlit run urc_scraper.py` (pick the round, press *Fetch*) | scores and turnovers in, bets graded, the next round pickable |

**The scrape is the blocker.** Two of the five factors read each club's
turnover margin from its last match, so until a round's turnover counts are in,
the next round cannot be picked at all.

What runs, in order:

```bash
python import_turnovers.py entry/scraped/urc_202601_roundNN.csv --season 2026  # scores, turnovers, every stat
python entry_sheet.py import --season 2026 --file urc_2026_entry.xlsx         # lines
python season_report.py                                                       # picks and grades
python spot_check.py draw --season 2026 --round NN                            # the week's spot-check club
python build_site.py                                                          # the site
python entry_sheet.py export --season 2026                                    # a fresh sheet to type into
python test_independent.py                                                    # every published number, recomputed
```

The last line is the weekly audit: it works the report, the site and the bet
tracker out again from the season files without the pipeline's code, and must
end "all checks passed". See *Tests*.

### Lines from the phone or the laptop: one current copy

Lines can come from anywhere, so the sheet on your laptop can fall behind: a
screenshot sent from your phone on Friday is not in the copy you typed into on
Tuesday. So there is **one current copy, and it comes from me**:

- **On your phone**, send a screenshot of the bookmaker's *Handicap 2-Way*
  page. I load the lines and send back the updated sheet.
- **On your laptop**, either send a screenshot the same way, or download the
  **latest sheet I sent** in our chat, type into that, and send it back. Not a
  copy saved earlier in the week.
- **After every update**, whatever it came from, I send the fresh
  `entry/urc_2026_entry.xlsx` back to you.

Each copy is stamped with the time it was made (*Sheet version*, on the *How
to fill this in* tab). If an older copy comes back anyway, it is still safe:

- A line it adds where none was stored is applied.
- A line it changes, for a match not yet played, is **not** applied if a
  different line has been stored since: the stored one is kept, the
  difference listed, and I ask you which is newer (`--accept-older` applies
  the sheet's).
- A played match's lines are frozen whatever the copy (`--relines` overrides,
  for a genuine correction). Round 2's matchday lines were nearly overwritten
  with Thursday's that way.
- A blank cell never erases, and it cannot move or drop a fixture: the season
  file owns the fixture list.

## Open items

1. **Before 2027-28: keep the power rule, or switch to the 3-point version?**
   The power factor votes away nine times in ten. After round 5 you chose to
   keep it for the rest of 2026-27 and to track the version with 3 points of
   home advantage added back, as shadow factor 10. The question comes back to
   you before 2027-28's first picks: once next season's fixtures are loaded,
   `season_report.py`, `import_fixtures.py` and the site's lead card all raise
   it. See *The power factor leans away*.
2. **Ten close-call lines from 2025-26** (optional) would firm up the backtest.
   See *Ten close calls*.
3. **Your local `urc_scraper.py` and `urc_season_scraper.py`** are older
   copies. Replace them with the repo's: the old feed no longer answers, and
   these read the URC site's own API instead (see *The scrapers*).

Settled after round 5: home advantage stays at 5.0 (*Home advantage*), and past
picks are not frozen, because your bets are the frozen record (*Your bets*).

## How it did on 2025-26

The whole season, run through the system exactly as 2026-27 is:

| | bets | record | win rate | units at −110 |
|---|---|---|---|---|
| **2025-26** | 46 (one push) | **22–23** | **48.9%** | **−3.3** |

Break-even at −110 is 52.4%, so on this season the system **lost a little**.
Round 1 made no picks, because there is no 2024-25 file to seed its ratings;
nor did the playoffs, where no match reached ±3.

**Read it as one season, not a verdict.** 45 bets carry a standard error of
about 7.5 points on the win rate. This record sits as comfortably with a
system that wins 55% of the time as with one that wins 45%. Nor is it being
flattered by the settings: no value of `sigma` or home advantage tried did
better.

| what was varied | values | best | worst |
|---|---|---|---|
| `sigma` for the inferred lines | 12, 13, 13.75, 14.5, 16 | 22–23 (13–13.75) | 20–25, −7.5u (14.5) |
| `HOME_ADVANTAGE` | 3, 4, 5, 5.3, 6, 7 | 22–23 (5.0) | 20–24, −6.4u (3, 4) |
| long-haul term 3.3, home 5.3 | — | — | 20–26, −8.6u |

The run-in did no better than the start: rounds 1–9 went 13–13, rounds 10–18
went 9–10. Away picks went 17–17 and home picks 5–6. The picks lean heavily
away, 34 of 46, which is the lean the power factor's construction predicts
(see *Power factor detail*).

**Each factor on its own** (`factor_analysis.py`), as a win rate when it votes:

| factor | votes | right | rate |
|---|---|---|---|
| Power / over-reaction | 140 | 73 | 52.1% |
| Turnover — home | 133 | 70 | 52.6% |
| Turnover — away | 135 | 59 | 43.7% |
| Hunger — home | 122 | 63 | 51.6% |
| Hunger — away | 118 | 54 | 45.8% |

All five are within two standard errors of 50%, so none of them is
established either way. The away turnover factor at 43.7% is the weakest, and
the thing to watch this season, not a reason to flip it: choosing factors by
how they did on the season they are then tested on is exactly the
curve-fitting the NFL project was careful to avoid.

**How good are the inferred lines?** A fair line should see the home side
cover about half the time, and across the 151 matches it covered 77, failed 71
and pushed 3. The inference is not leaning either way. What it cannot do is
settle a bet decided by a point, hence the ten close calls below.

**The turnover definition, varied.** For the record, since it changed on this
data (see *A turnover is not a giveaway*), the season under each candidate. None was chosen for its
number, because with 45 bets a gap of 6 wins is noise.

| turnover margin | record | units |
|---|---|---|
| **conceded − opponent's conceded** (in use; the NFL computation) | 22–23 | −3.3 |
| opponent's won − own won | 25–20 | +3.0 |
| own net − opponent's net (both counts) | 19–27 | −10.7 |
| own conceded − own won (the definition replaced) | 18–14 | +2.6 |

The last row has the best win rate, but its two turnover factors cancelled
each other on 81% of matches, so it is really a three-factor system.

### Ten close calls

Of the 45 graded 2025-26 bets, **10 covered or missed their inferred line by
less than that line is good for**: about a point and a half, or three for a
heavy favourite quoted near 1.01. On those ten the W or L rests on the estimate
rather than the result, and seven of them are wins, so they are worth checking.

| date | match | inferred | bet | result | by |
|---|---|---|---|---|---|
| 2025-10-03 | Dragons v Sharks | +1.0 | Dragons | W | 1.0 |
| 2025-10-05 | Zebre v Lions | −2.5 | Lions | W | 0.5 |
| 2025-10-17 | Connacht v Bulls | 0.0 | Bulls | W | 1.0 |
| 2025-10-17 | Dragons v Cardiff | +8.0 | Dragons | W | 1.0 |
| 2025-10-24 | Glasgow v Bulls | −9.5 | Bulls | W | 0.5 |
| 2025-10-25 | Leinster v Zebre | −22.5 | Leinster | W | 1.5 |
| 2025-12-27 | Munster v Leinster | +5.5 | Munster | W | 0.5 |
| 2026-01-24 | Cardiff v Benetton | −7.5 | Benetton | L | −1.5 |
| 2026-03-28 | Stormers v Edinburgh | −17.5 | Edinburgh | L | −1.5 |
| 2026-05-16 | Bulls v Benetton | −25.5 | Benetton | L | −0.5 |

They are in **`entry/urc_2025_close_calls.xlsx`**. The number wanted is the
home handicap from oddsportal's handicap tab, negative when the home side is
favoured, typed into `actual_line`. Then:

```bash
python line_check.py apply --season 2025 && python season_report.py && python build_site.py
```

They land marked as quoted, so no later import overwrites them. None of this
touches the 2026-27 picks: it only says how far to trust the backtest. The four
other heavy-favourite lines asked for earlier
(`entry/urc_2025_coarse_lines.xlsx`) are lower priority still; `apply` reads
both sheets.

## Your bets

Your actual bets are in [`../bets/bet_log.csv`](../bets/): every sport, one row
per bet, transcribed from the bet-slip screenshots you send (`bets/README.md`
lists the columns). `my_bets.py` takes the URC rows of a season and matches each
to its fixture by the club backed and the match date, or the round.

**The bet tracker is kept apart from the system.** The season tabs, and the top
of the app, are the system: its own picks, graded at the closing line and a
standard 1.91. Your bets are a different record (your stakes, your prices,
your timing), so they get their own **Your bet tracker** section at the foot of
the site and of the app, below everything about the system, with a link to it
from the top of the page. Closely related, so the tracker sets the two side by
side; separate, so neither is read as the other. It shows:

- **Line v close.** Your handicap minus the closing one, from your side: +14
  means you got 14 points more than the close offered. Over a season this is
  the best single test of whether bets are being placed well, because it does
  not wait for results to even out.
- **System.** Whether the System # backed your side at the line you took, and
  at the close where that differs. Round 1's Lions +6.5 reads *yes, no at
  close*: a pick at your number, dropped once the line moved on team news.
- **Result and profit.** The bookmaker's settlement where the log has one.
  Otherwise the bet is graded from the score at your own line, so a bet logged
  as `Pending` settles itself once the round is scraped; a settlement the score
  contradicts is flagged. A cash-out (`Cashed out`) stands at the amount paid:
  it counts in staked and profit, though not as a win or a loss.
- **The system, same rounds.** The system's picks in the rounds you bet, staked
  as you stake a match (your median total per match, since a pick is sometimes
  split across two slips) at the standard 1.91, so the two profits compare like
  with like.

**Your bets are the frozen record; the system's picks are not.** Every run
works out the system's picks afresh from the season files, and nothing stores a
pick as it stood at kick-off. So a change to a rule or a constant rewrites the
system's record behind it. That has happened twice, both disclosed: round 1's
Friday pick (*The line the model runs on*) and one 2025-26 System # (*Tests*).
After round 5 you chose not to freeze picks: storing every pick as it stood
would be more machinery than it is worth, and the bet log already freezes what
matters, the bets placed, at the line and price taken. So the system's record
is always the current rules applied to every match, and any change to a rule is
recorded in this README with what it moved.

Two gaps the screenshots leave, and how they are handled:

- **Prices.** The open-bets screen shows the cash-out value, not the price, and
  a settled losing slip shows none either. A win graded from the score has no
  profit until its settled slip arrives, so until then it is left out of staked
  and profit alike, and the site says so. The settled slip then updates the
  same row rather than adding a new one.
- **Cut-off lines.** A line the screen cut off (`Zebre Parma +2...`) is logged
  blank: the bet counts on its settlement, without a line comparison.

**The repository is public**, so the log, stakes and returns included, can be
read on GitHub, and the site shows the URC bets. The NFL report does not read
this file: it keeps its own private ledger (`nfl_report/ledger.html`), which
copies its bets into `nfl_report/data/my_bets_2026.csv`.

Run `python my_bets.py` for the table in the terminal.

## Weekly spot check

Every pick rests on numbers the code builds: each club's turnover margin last
time out, its season-to-date covers, and the power ratings. So once a round's
picks are in, one club is drawn at random and you check its three inputs by
hand. The site shows the club at the top of the page, with everything needed:

1. **Turnovers in its last match.** The turnovers conceded by the club and by
   its opponent, to check against the match centre's stats tab. LGT is the first
   minus the second.
2. **Covers so far.** Each earlier match's score against the closing line, +1
   covered and −1 not. STDC is the sum.
3. **Power.** The two clubs' ratings, as the *Every match* table shows them, and
   the arithmetic: away − home, set against the line.

Its opponent this round gets the same first two items, its own turnovers and
covers, so the card holds all five votes of the match. It ends with them
added up, "4 votes for Ospreys and 1 for Leinster. System # +3", for a check
of the pick itself.

Tell me once you have, and `python spot_check.py confirm --season 2026 --round
NN` records it in `data/spot_checks.csv` (`--mismatch "..."` records what
differed instead). The site lists every check: the club drawn, and when you
confirmed it.

The draw is random but reproducible. It is seeded by the season and round
(`random.Random("2026-5")`), and made from the clubs playing that round that
have not been drawn yet this season, so every club comes up once before any
comes up twice. Rerunning it gives the same club. The card also works each
number out again from the season files and sets it beside what the report
used, so a disagreement between the two shows on the card before you check.

## Shadow factors: ten candidates, tracked but not bet

Ten candidate factors run alongside the five in `shadow_factors.py`. Each
casts the same kind of vote (+1 home, −1 away, 0 neither), but **none counts
towards the System # or the picks**. They are there to be tested.

### The protocol

Testing ten things on one season is the easiest way there is to find an edge
that is not there. A factor that votes about 100 times has a 95% band of
roughly 40–60% with no edge at all, so on ten factors one or two will look
good by chance. So:

1. **The rules below were fixed and committed before any of them was run on
   real data**, and are not tuned afterwards. The commit history shows the
   order. The one exception is number 10, added after round 5 of 2026-27
   with its record to then already seen; only the matches after that test it.
2. **2025-26 is the first look; 2026-27 is the test.** Only a factor that
   holds up on a season it was not chosen on is a candidate for the system.
3. **Every factor is reported**, not only the ones that look good.

"Last match" means a club's previous match by date, carried across the season
boundary like the turnover factor. A factor **abstains** when it cannot be
computed: a club's first match (so all of round 1 of 2025-26), or a previous
match with no stats or no line.

### The rules

**Luck** (the turnover factor's logic: something swung a club's last result
that does not repeat, so the next line over-reacts). Each compares the club
with its own opponent in its last match, and the vote backs the side the
comparison favours; if both sides score the same, no vote. The direction comes
from the theory and is fixed.

| # | factor | a club is backed (+) or faded (−) when, last match… |
|---|---|---|
| 1 | **Last result v the line** | + it missed the handicap by 10 or more; − it beat it by 10 or more |
| 2 | **Cards** | + it had more cards than its opponent (yellow 1, red 2); − fewer |
| 3 | **Goal-kicking** | + it left more points on the tee than its opponent (2 per missed conversion, 3 per missed penalty); − fewer |
| 4 | **Scoring from the 22** | + it scored fewer points per visit to the opponent's 22 than its opponent did; − more |

**Situational.** The theory does not say which way these should go, so each
is written in one direction by convention. 2025-26 decides the direction, once,
and 2026-27 tests it.

| # | factor | votes | as written |
|---|---|---|---|
| 5 | **Long-haul trip** | the away side crosses between Europe and South Africa (not at a neutral venue) | backs home |
| 6 | **Second match of a tour** | the away side's previous match was also abroad, 8 days or fewer earlier | backs home |
| 7 | **Derby** | both clubs are from the same country | backs the underdog |
| 8 | **Big handicap** | the handicap is 14 points or more | backs the underdog |

**Market** (needs opening lines, which only 2026-27 has, so 2026-27 is its
first look).

| # | factor | votes | as written |
|---|---|---|---|
| 9 | **Line move** | the close is 2 or more points from the open | backs the side the line moved against: fades the move, the over-reaction reading the power factor already takes |

**Variant** (one of the five with a single change, tracked in case the system
switches to it: see *The power factor leans away*).

| # | factor | votes | as written |
|---|---|---|---|
| 10 | **Power, 3-point home edge** | the line and both ratings are known | the power factor with 3 points of home advantage added back (none at a neutral venue). Its *With it* puts it **in place of** the power vote, not beside it |

### First look: 2025-26

Run once the rules above were committed, then the four situational directions
were set from it (so their rates here are flattered by construction, marked †):

| factor | votes | W–L | rate | ±95% | system with it as a 6th vote |
|---|---|---|---|---|---|
| Last result v the line | 92 | 45–46 | 49.5% | 10% | 26–27, −3.7u |
| Cards | 106 | 50–53 | 48.5% | 10% | 19–19, −1.9u |
| **Goal-kicking** | 100 | **55–43** | **56.1%** | 10% | **22–17, +3.3u** |
| Scoring from the 22 | 77 | 40–36 | 52.6% | 11% | 24–23, −1.3u |
| Long-haul trip † (backs home) | 54 | 30–23 | 56.6% | 13% | 20–22, −4.2u |
| Second match of a tour † (backs home) | 24 | 13–10 | 56.5% | 20% | 19–21, −4.1u |
| **Derby †** (backs the underdog) | 40 | **24–14** | **63.2%** | 16% | 23–21, −0.1u |
| Big handicap † (reversed: backs the favourite) | 46 | 24–22 | 52.2% | 14% | 21–18, +1.2u |
| Line move | — | no opening lines in 2025-26 | | | |
| *the five alone* | | | | | *22–23, −3.3u* |

**Nothing here is clear of chance.** Every rate sits inside its own 95% band
around 50%. The best, the derby factor, is about 1.6 standard errors out; with
eight factors tested, the odds that at least one gets that far on luck alone
are better than even.

What is worth watching in 2026-27, and why:

- **Goal-kicking** is the one to watch most. It is a luck factor, so its
  direction came from the theory, not the data. It was the best of the four on
  its own (56%), and as a sixth vote it turned the system from 22–23, −3.3u
  into 22–17, +3.3u, the biggest improvement of any factor. Kicking is partly
  skill, which cuts against it: a side with a poor kicker keeps missing.
- **Derby** — rivalries closer than the line — had the highest rate, but on 40
  votes and in a direction chosen on this season.
- **Long-haul and second leg of a tour** both backed the home side at about
  57%, although the lines already charge a long-haul trip about 3.3 points
  (`calibrate.py`). The two overlap, since every second leg is also a long-haul
  trip. And both made the system *worse* as a sixth vote. The five lean away,
  so a home vote removes more bets than it adds: long-haul removed six that
  had split 3–3 and added three that went 1–2.
- **Last result v the line** and **cards**, the two purest over-reaction
  ideas, showed nothing at all.

**What would count in 2026-27.** A factor voting ~100 times a season needs to
stay above ~55% for the two seasons together (≈200 votes, a band of about ±7%)
before it is a candidate for the system. The situational ones vote 25–55 times,
so one more season is unlikely to settle them either way; for those the test
is whether they stay on the same side of 50%. The site shows every factor's
running record, season by season, under each season's tab.

### What is reported

For each factor and season: how often it voted, its record on the matches it
voted on (pushes excluded), a 95% band, and **the system's record with it
added as a sixth vote**. That is the five-factor System # plus this vote,
betting at the same ±3, and only where the system itself could bet. Number 10
is the exception, marked ‡: it replaces the power vote, so its record is the
system as it would be after a switch. The
current season's table also gives each factor's rate over all of last season,
to set the rate to date against.

The stats come from `data/stats_<year>.csv`, which holds every stat the
scrapers fetch (about 100 per match). `import_season.py` writes it for a whole
season and `import_turnovers.py` adds to it each round, so the weekly routine
does not change.

---

## The model

Five **binary factors** each cast one vote: **+1** favours the home side, **−1**
the away side, **0** neither. Their sum is the **System #**. The system **bets
home at System # ≥ +3** and **away at ≤ −3**, and passes otherwise.

| # | Factor | Votes home (+1) when… | Votes away (−1) when… |
|---|---|---|---|
| 1 | **Power / over-reaction** | the handicap makes home a bigger underdog / smaller favourite than the power ratings imply | the reverse |
| 2 | **Turnover — home** | `home_lgt > 0` (home lost the turnover count last match) | `home_lgt < 0` |
| 3 | **Turnover — away** | `away_lgt < 0` (away won the turnover count last match) | `away_lgt > 0` |
| 4 | **Hunger — home** | `home_stdc < 0` (home is "hungry": failing to cover) | `home_stdc > 0` |
| 5 | **Hunger — away** | `away_stdc > 0` (away is "fat": covering too much) | `away_stdc < 0` |

The intuitions, unchanged from the source:

- **Over-reaction** — line moves overshoot, so back the side the line moved
  against relative to a slow-moving power rating.
- **Turnovers** — turnovers are largely random, so a side that coughed up the
  ball last time out is better than its result looked, and the line
  over-corrects.
- **Hunger** — bookmakers like every side to cover about half the time, so back
  the one that has been failing to cover and fade the one that has been
  covering.

### Sign conventions

- **`line`** — the home handicap. **Negative = home favoured** (−7.5 means home
  must win by 8 to cover); positive = home receiving points. It is entered
  twice, as `opening_line` and `closing_line`. `line` is the close, or the open
  until the close is in.
- **`lgt`** — the side's turnover margin in its previous match: **its
  turnovers conceded − its opponent's**. Positive = lost the turnover count.
  Zero-sum within a match, as in the NFL; see *A turnover is not a giveaway*.
- **`stdc`** — covers − non-covers this season. Negative = hungry.
- **`power`** — rating in points; the power-implied handicap is
  `away_power − home_power`.

> **Power factor detail.** Home advantage lives *inside the rating fit* (the
> ratings are neutral-venue) and is **not** re-added when the factor compares
> the handicap to the raw rating difference. That is the construction validated
> against Brown's published reports, so it carries over unchanged — but it means
> the factor leans away by roughly whatever `HOME_ADVANTAGE` is set to, which
> for the URC is still a guess. This is the single biggest reason to run
> `calibrate.py` early.

### The line the model runs on

Each match carries two handicaps. `opening_line` is taken when the round is
first priced. `closing_line` is taken after the teams are named, as late as
practical before kick-off. **The model runs on the close.** It picks on it,
fits the power ratings to it, and counts covers and grades bets against it. The
opening line stands in only until the close is entered, and after that it is a
record of how the market moved. This is `nfl_report`'s rule, whose model is
defined on the closing line, and the reason carries over: the close knows
things the open does not. In the URC that mostly means the team sheets.

**A three-way handicap can stand in for the opening line.** Early in the week
the bookmaker may price only a three-way handicap: home, away, and a tie at a
whole-number handicap. With both sides at the same price, that number is the
bookmaker's 50/50 point for the margin, so it is the two-way line itself:
Connacht +3 v Leinster, both sides at 1.90 and the tie at 17.00, is a line of
+3. The whole number is used as it is. Round 5 was first read this way, on the
Monday. When the two-way market opened, seven of its eight lines were within
half a point of those readings, with the favourite giving the extra half.
Round 9 was looser: four of the eight were within half a point, and the other
four opened a point and a half further towards the favourite. No pick changed.

Round 1 shows how much that matters. Four of the eight lines moved on team news:

| match | open | close | System # |
|---|---|---|---|
| Lions v Leinster | +7.5 | −7.5 | +3 → +1: **Lions no longer a bet** |
| Munster v Glasgow | −2.5 | +3.5 | +1 → +3: **Munster +3.5 now a bet** |
| Connacht v Stormers | −1.5 | −6.5 | −2, unchanged |
| Sharks v Ospreys | −12.5 | −10.5 | −1, unchanged |

The Dragons (+9.5 at Benetton) and the Bulls (−11.5 at Zebre) did not move, so
the round has three bets: **Dragons, Munster, Bulls**. Until the turnover fix
it was Edinburgh (+11.5 at Ulster) in place of the Dragons. Both covered on
Friday, but Edinburgh's pick rested on the mislabelled seed and the replaced
definition, so the Dragons are the pick of record.

**Worth watching.** The power factor cannot tell a line that has overshot from
one that moved on team news. It compares the line with ratings fitted to
earlier lines. So when a club names a weakened side, the factor treats the
move as the market over-reacting and backs that club. On the round-1 closes it
now votes for Leinster and for Munster, the two sides those moves went against.
The NFL system meets the same thing when a quarterback is injured, but in the
URC rotation is routine: internationals are rested, and the South African
sides travel with reduced squads. More of each move is likely to be real
information. The close also feeds the rating fit for the weeks that follow, so
a rotated side's price drags its rating down, hardest in the next week. This
season will show whether the factor still pays under those conditions.
Keeping both lines is what makes that testable, because the factor can be
scored against the open as well as the close.

### A round is not a date: the split round 8

The URC numbers its rounds for scheduling, not chronology, and 2026-27 proves
it. **Round 8 runs from 26 December to 21 February**: six matches over the
Christmas weekend, then Lions v Sharks and Bulls v Stormers on 20-21 February,
*after* rounds 9, 10 and 11 have been played.

The NFL system takes week order and date order to be the same thing, and they
are there. Carrying that assumption across would have been wrong three ways,
all of them silent:

- **Look-ahead in the turnover factor.** In round order, the Lions' round-8
  match sorts before their round-9 match — so January's pick would have read a
  turnover margin from a match played seven weeks later. That is not a stale
  number, it is a number that did not exist.
- **Season-to-date cover** would have counted a February cover in January.
- **Power ratings** keyed on round number would have rated those two February
  matches on October form.

So ordering is **by date**, and the rating window is the last four **match-weeks**
(ISO calendar weeks) rather than the last four round numbers. Weeks split a
split round correctly and make the season boundary fall out for free — the
previous season's last weeks are just the previous weeks, with no special case.
`test_pipeline.py` check 9 pins this down: it builds a season with a deliberately
displaced round and asserts every club's LGT is its previous match **by date**.

### Home advantage

`HOME_ADVANTAGE` is a **provisional 5.0**. The NFL system uses a well-established
3-point home field; the URC has no settled equivalent and its handicaps are
wider. `python calibrate.py` reports two things, and the difference between them
matters:

- **The fitted estimate** — a least-squares fit of the home term and the
  Europe ↔ South Africa travel term alongside club ratings. This is the number
  to adopt, and it is **withheld below 40 priced matches**, because with less
  than that the home term and the club ratings are not separable.
- **An early read**, printed from the first handicap onwards — the mean of
  `-line`, split into domestic and long-haul trips. This measures venue *only
  once club strengths cancel*, which happens when every club has played as often
  at home as away. It prints how far from that the sample is, so it reads as a
  direction of travel rather than a measurement.

With 2025-26 and the first rounds of 2026-27 loaded, `calibrate.py` pools 175
priced matches. It fits **+5.4** for home advantage, close to the provisional
5.0, and **+3.2** for a long-haul trip, a term currently switched off. The early
read is +5.7 over 113 domestic matches and +8.3 over 62 long-haul ones.

**Revisited after round 5, and left at 5.0.** With five rounds of quoted lines
in, `calibrate.py` pools 191 priced matches and fits +5.5 for home advantage
and +2.9 for a long-haul trip. But the constant turns out to matter very
little. Both seasons were recomputed with it at 3, 4, 6 and 7: **none of
2026-27's fourteen picks changes**. (At 0 one pick is added; at 8 one is lost.)
The reason is in what the constant does. It sits inside the rating fit only,
where it stops a run of home matches passing for strength, and over four weeks
each club's home and away matches are close to balance, so the fitted rating
differences barely move with it. Adopting a fitted value also did not help the
2025-26 backtest, and the long-haul term did clearly worse.

### The power factor leans away

The factor compares the handicap with the difference between two neutral-venue
ratings, and adds no home advantage back. That is the NFL system's rule. There
it reproduces the published reports, which lean away too: 195 away votes to 72
home in 2016, or 73%.

In the URC the lean is much stronger:

| power votes | away | home | none |
|---|---|---|---|
| 2025-26 | 126 (88%) | 16 | 1 |
| 2026-27, rounds 1–5 | 36 (90%) | 4 | 0 |

On average the handicap sits about 7 points below what the ratings imply (−6.8
in 2025-26, −7.4 in 2026-27). That is the home advantage in the handicaps
themselves, and it is there whatever `HOME_ADVANTAGE` is set to: the average
runs from −7.7 with the constant at 0 to −6.3 with it at 8. The NFL's residual
is about 2 points, on narrower lines.

So in rugby the factor is close to a standing vote for the away side. The
system then needs only two of the other four votes to bet an away side, but
with the power vote against it needs all four to bet a home side. Eleven of
2026-27's fourteen picks are away sides, and 34 of 2025-26's 46.

This is the rule as ported, not a fault, and it is **left as it is**: the rule
was fixed before the season, and changing it on fourteen bets would be tuning.
For reference, adding points back before the comparison gives:

| points added back | away votes, 2025-26 | 2026-27 | system, 2025-26 | 2026-27 |
|---|---|---|---|---|
| 0 (the rule) | 88% | 90% | 22–23 | 8–6 |
| 3 | 69% | 78% | 23–25 | 8–6 |
| 5 | 57% | 70% | 23–22 | 8–6 |
| 7 | 47% | 55% | 25–21 | 6–5 |

Three points back gives roughly the NFL's own split. The records do not
separate the options.

**Decided after round 5: keep the rule for 2026-27, and track the 3-point
version.** The power vote with 3 points added back (none at a neutral venue) is
shadow factor 10, *Power, 3-point home edge*, on the site every week. Its *With
it* record is the system with it in place of the power vote: to round 5, the
23–25 and 8–6 of the table above. Both were seen before it was added, so the
fair test is 2026-27 from round 6 on: the system as it is against the system
with the switch, over the same matches.

**The question comes back to you before 2027-28.** `POWER_RULE_DECIDED_FOR` in
`season_report.py` is the last season the rule was decided for (2026). Once a
later season's fixtures are loaded, `season_report.py`, `import_fixtures.py`
and the site's lead card all raise it, until it has been put to you and the
constant is moved on. A switch would apply from 2027-28 on, leaving 2025-26 and
2026-27 as they were run.

## A turnover is not a giveaway

The NFL system's turnover factor reads `giveaways − takeaways`: how much ball a
team lost, net of how much it won back. The NFL implementation computes that as
a **differential between the two sides**, `home_giveaways − away_giveaways`,
which is exact there because a giveaway by one team is by definition a
takeaway by the other.

**In use here: the same differential, on turnovers conceded.** A club's margin
is its turnovers conceded minus its opponent's: the NFL line with the match
centre's "turnovers conceded" in place of giveaways. Zero-sum, like the
original, so in every match one side lost the count and the other won it.

**The detour, and why it was wrong.** This project started with exactly that
differential. It then switched to reading the NFL definition literally, as
**own conceded − own won**, on the evidence of the first 15 matches of
match-centre data, in which one side's "conceded" never matched the other's
"won". That evidence was mislabelled: the sheet's "lost" column was already
net of turnovers won (Cardiff's −1 against the Stormers is 7 − 8), and was
loaded as a raw count; the feed's own counts have since replaced it. The point
itself survives on the feed's counts, though: they match in only 4 of 302
club-matches. What the switch missed is the thing a full season makes
obvious:

| per club per match, 2025-26 | mean | range |
|---|---|---|
| turnovers conceded | 13.4 | 4–25 |
| turnovers won | 6.1 | 1–15 |

The two counts are different sizes: "conceded" is every way of losing the ball,
handling errors included, while "won" is only ball taken off the opponent. A
club's own conceded minus its own won was therefore **positive in 281 of 302
club-matches**. Nearly everyone "lost the count" nearly every week, so the home
turnover factor backed the home side and the away factor the away side, and on
**81% of matches the two cancelled out**. As a vote it measured nothing.

The differential does not have that problem, because it compares like with
like: two clubs' turnovers conceded, in the same match, counted the same way.
Turnovers won is still scraped and stored; the model does not read it, so a
blank never blocks a pick. `test_pipeline.py` check 14 pins the definition down.

**A note on negative turnover counts.** A count cannot be negative, so a
negative value means a column holds something else, most likely a net figure.
That is how the one seen so far arose: the −1 in 2025-26's Cardiff v Stormers
came from a sheet whose "lost" column was conceded minus won (7 − 8).
`import_turnovers.py` flags such a value on every run, and `--strict` refuses
it.

## Inferring a handicap from win odds

oddsportal publishes 1X2 decimal odds, not a spread. The two describe the same
distribution of margins from different angles — the win odds say how often the
home side finishes ahead, the handicap says by how much it is expected to — so
either gives the other once you assume a shape for the margin.

Take the margin as normal with standard deviation `sigma`. Then

```
P(margin > 0) = p        ->        line = -sigma * Phi^-1(p)
```

with `p = p_home + p_draw / 2`, a draw being the mass sitting exactly on zero.

Two things have to be right, and both were checked rather than assumed.

**Removing the bookmaker's margin.** The quotes sum to about 8.3% over
certainty. Dividing through by that — the obvious fix — systematically
overstates short prices. Shin's method, which models the book as protecting
itself against better-informed traders, takes proportionally more out of the
longshots. The test is whether the resulting lines behave like lines:

| de-vig | home cover rate vs its own inferred line: first 50 matches | all 151 |
|---|---|---|
| proportional | 54.0% | 54.7% |
| additive | 48.0% | 51.0% |
| **Shin** | **48.0%** | **52.0%** |

A fair line should produce about 50%. Proportional leans home in both samples,
while Shin and additive stay within two points of 50%. On this many matches none of
those gaps is conclusive (the standard error on 148 is about 4 points), so
Shin is used because it is built for exactly this bias, with the data
agreeing rather than proving it.

**The value of `sigma`.** **13.75**, measured against 12 real quoted handicaps.

It was 16.0, fitted from results, and the reasoning that produced it was wrong.
That is recorded here rather than quietly corrected, because the mistake is
instructive: the model `M ~ Normal(sigma * z, sigma)` makes **one** number do
**two** jobs — set where the line sits, and set how far results scatter around
it. Those are different quantities. The scatter term carries n observations'
worth of information while the mean term is noisy, so the likelihood was
dominated by the scatter. The "two independent estimates agreeing" (slope 15.9,
residual spread 16.0) was not confirmation: it was both estimates measuring the
same thing, margin spread, and neither measuring the line.

Checked against real lines, the two separate cleanly:

| source | line scale | precision |
|---|---|---|
| 50 results (`fit_from_results`) | 15.94 | ±2.27 → 95% interval **11.4–20.5** |
| 12 quoted lines (`fit_from_lines`) | **13.74** | essentially exact |

No contradiction — 13.74 sits comfortably inside that interval. Just precision:
a result is a noisy draw around the line, a quoted line *is* the line. Realised
margins do scatter by about 16; that is `margin_sigma`, and it is now returned
as a separate number.

The fit is flat across the readable range — per-match estimates run 13.2 to
14.6 from |z| = 0.13 to 1.26, with no drift — so one `sigma` genuinely serves
the whole middle.

### Where it fails, and why no model can fix it

Decimal odds move in steps of 0.01, and near the short end one step is worth a
lot of handicap:

| shortest price | matches | points of line per 0.01 tick |
|---|---|---|
| 1.01–1.05 | 8 | **1.78** |
| 1.05–1.15 | 13 | 0.67 |
| 1.15–1.50 | 14 | 0.33 |
| 1.50–3.00 | 15 | 0.15 |

So a line inferred from a 1.01 shot is uncertain by a couple of points *before*
any modelling error, and the three de-vig methods duly disagree by up to 3.8
points on exactly those matches (against a median of 0.85 across all 50).

**The line check proved this, rather than leaving it as an argument.** Both
checked matches quoted at **1.01** came back with real handicaps of **−30.5**
and **−33.5** — three points apart, from identical odds. No model can separate
those, because the input does not. The same rows want `sigma` ≈ 17.3 where the
readable range wants 13.75, which is not a fitting problem to be tuned away: it
is the tail of the quote losing resolution.

Note what this did to the headline error. Overall bias across the 14 checked
matches was **−0.04 points**, which looks like near-perfect calibration and is
nothing of the sort — it is a −0.46 bias on the readable quotes cancelling a
+2.50 bias on the coarse ones. `line_check.py` therefore reports the two
groups separately and never quotes the combined figure on its own.
`tick_sensitivity` reports it per match, `is_coarse` flags it, and
`import_oddsportal.py --skip-coarse` will leave those rows unpriced rather than
fill them with a number that cannot bear the weight.

Every derived line is written with `line_source = inferred-1x2`, so it is never
mistaken later for a handicap that was actually quoted.

## What is different from the NFL project, and why

| | `nfl_report` | here |
|---|---|---|
| **Raw inputs** | two machine-generated exports (pro-football-reference, nflverse), joined on team pair ± 1 day | **lines typed in** (inferred from 1X2 odds for 2025-26) and **results scraped** from the match-centre feed, kept in **one file per season** |
| **Turnovers** | `home_giveaways − away_giveaways` | **the same differential, on turnovers conceded** |
| **Home edge** | 3.0 points, well established | **5.0, provisional**, plus an optional long-haul term |
| **Heatmap scale** | red-yellow-green | **blue ↔ grey ↔ red** |
| **Validation** | 7 published seasons | none — generated-data tests only |

**One file per season.** Lines are typed in early in the week and results are
scraped after it, so the two arrive at different times from different places.
Keeping both in one row per match, in `data/season_<year>.csv`, means nothing
has to be joined later (a join on two separately keyed tables turns every
misspelt club into a silently dropped match), and `entry_sheet.py` keeps the
typing in a spreadsheet rather than in the CSV.

**Turnovers: the conceded differential.** The NFL computation with turnovers
conceded in place of giveaways. It went to own conceded − own won and back; see
*A turnover is not a giveaway* above.

**Blue ↔ red heatmaps.** A red-yellow-green ramp puts a hue at the midpoint,
where it reads as a third category rather than as zero, and red/green is the
least colour-vision-safe pair available. The diverging pair used here was
checked with a validator in both light and dark mode.

## Files

```
rugby_urc/
├── README.md
├── requirements.txt
├── teams.py              # the 16 clubs + every sponsor spelling the sources use
├── model.py              # the five-factor engine
├── season_report.py      # season files -> data/report_<year>.csv
├── entry_sheet.py        # export a sheet to type lines into, and read it back
├── urc_scraper.py        # Streamlit: a round's scores, turnovers and every stat
├── import_turnovers.py   # a scraped round -> season file + stats file
├── urc_season_scraper.py # Streamlit: a whole past season, for backtesting
├── import_season.py      # a whole scraped season + its odds -> season file
├── import_fixtures.py    # pasted fixture text -> data/season_<year>.csv
├── import_oddsportal.py  # pasted results + odds -> season file, lines inferred
├── spread_from_odds.py   # 1X2 decimal odds -> a handicap (Shin de-vig + normal)
├── line_check.py         # inferred lines against real ones; the close calls
├── match_stats.py        # every scraped stat per match -> data/stats_<year>.csv
├── shadow_factors.py     # ten candidate factors, tracked but not bet
├── my_bets.py            # your bets from ../bets/bet_log.csv, beside the system
├── spot_check.py         # the weekly spot check: a club drawn, its inputs to check
├── calibrate.py          # fit HOME_ADVANTAGE from the handicaps
├── factor_analysis.py    # marginal contribution + standalone success
├── heatmaps.py           # club x round diverging heatmaps
├── build_site.py         # data -> index.html
├── app.py                # Streamlit viewer
├── test_independent.py   # every published number recomputed, sharing no code
├── test_pipeline.py      # end-to-end checks on generated data
├── test_scraper.py       # scraper checks, incl. the app run headless
├── test_season_scraper.py # season-scraper checks: playoff rounds, retries, reruns
├── test_data/            # real replies from the site's API, for test_scraper.py
├── data/
│   ├── season_2026.csv   # 2026-27: all 144 fixtures, lines and results as they come
│   ├── season_2025.csv   # 2025-26 in full: 151 matches, priced at the close
│   ├── stats_<year>.csv  # every scraped stat, one row per match
│   ├── report_<year>.csv # generated: factors, System #, picks, results
│   ├── spot_checks.csv   # every spot check: the club drawn, and when you confirmed it
│   └── shadow_<year>.csv # generated: each match's shadow-factor votes
└── entry/
    ├── urc_2026_entry.{xlsx,csv}   # the sheet to type lines into
    ├── scraped/                    # the scraper's CSVs: one per round, 2025-26 whole
    └── urc_2025_*                  # 2025-26: odds, line checks, close calls
../bets/bet_log.csv                 # your actual bets, every sport
```

## How the pieces gate each other

The system **declines to pick rather than guessing**, in three distinct cases,
and the report says which:

1. **No handicap** — nothing to bet against.
2. **No power ratings** — fewer than one prior round of handicaps exists.
3. **`lgt_unknown`** — a side's previous match is on the schedule but has no
   turnover count, because it has not been played or not yet scraped.
   Two of the five factors read that number, so treating it as neutral would be
   a bet on dead inputs. Having *no* previous match is different, and is
   legitimately 0. The site and the app show such a match as **held**, with no
   System #: the number the factors would give rests on placeholder votes of 0.
   Round 5 of 2026-27 was the first time it came up, with its lines in before
   round 4's scrape.

This is inherited from the NFL project, where it was not hypothetical: a week
priced before the turnovers arrived produced four picks resting on two dead
factors, and one held-back match came back at +5 rather than the +3 it would
have shown.

### Data-entry safeguards

The numbers arrive in pieces, from more than one place, so every import is
written to refuse silent damage rather than trust its input:

- **A blank cell never erases.** A sheet exported before the latest results
  were loaded keeps them, cell by cell.
- **A played match's lines are frozen.** An older copy of the sheet cannot
  change them; `--relines` overrides, for a genuine correction.
- **An older copy cannot undo a newer line.** Every sheet is stamped with
  its version. One older than the latest export can add lines, but where it
  differs from a line stored since, for a match not yet played, the stored
  line is kept and the difference listed; `--accept-older` overrides. See
  *Lines from the phone or the laptop*.
- **A sheet missing a played match is refused**, since dropping the row would
  drop its result.
- **The season file owns the fixture list.** A sheet row for a stored fixture
  under another date takes the stored date, and is listed (`--redate` moves
  the fixture instead, for a match that really has moved). An unplayed fixture
  the sheet lacks is kept. Before, an older sheet silently undid a date
  correction, and a missing row silently dropped the fixture, which would have
  given two clubs the wrong "last match".
- **Odd turnover counts are flagged**, such as a negative one (most likely a
  net figure); `--strict` refuses them.
- **Each scraped round is reconciled before it is loaded**: every side's points
  against its tries, conversions and kicks.
- **A bookmaker settlement the score contradicts is flagged** in *Your bets*.

## Tests

There is no replication, and there cannot be — no published rugby reports
exist. What there is instead comes in two halves.

**`test_independent.py` checks the real numbers.** It takes the season files
and works every published figure out again from the written rules, then
compares: the source data and every scraped file; the report row by row (line,
turnover margins, covers, ratings, System #, pick, grade); every shadow-factor
vote, from the scraped files; and the site itself, read back as data — tiles,
*Every match*, the profit curve, both heatmaps, the shadow table, the spot-check card and the bet
tracker. It imports nothing from the project: its own club list, parsing and
grading, and a rating fit in exact fractions where the pipeline uses
floating-point least squares. `--self-test` plants 20 faults in copies of the
files and confirms each is caught. **Run it after every build**; a page left
stale fails it.

On its first run it found a fault the other tests could not: a handicap the
ratings imply exactly should get no power vote, and binary floats gave it one
(5.6 − 1.6 is 3.9999999999999996). It had happened once, in 2025-26's round 8,
and changed no pick.

**`test_pipeline.py` checks the plumbing.** It generates handicaps from
**known** power ratings and turnover counts and asserts the pipeline recovers
them, with `test_scraper.py` and `test_season_scraper.py` for the scrapers:

| Check | result |
|---|---|
| Weighted fit recovers the generating ratings | max error **0.20 pts** |
| LGT carries across the season boundary, and nowhere else | pass |
| A missing turnover count blocks the pick, and the site and tracker show it as held | pass |
| STDC resets each season | pass |
| System #, pick and grade reproducible from the stored columns | pass |
| `calibrate.py` recovers the edge terms that built the handicaps | **exact** |
| A split round is ordered by date, so no factor reads a future match | pass |
| The early home-advantage read is exact on a balanced season | **exact** |
| Fair odds round-trip to the handicap that generated them | **exact** |
| `fit_from_results` recovers line scale and margin spread *separately* | 13.72 / 16.56 vs 13.75 / 16.5 |
| `fit_from_lines` recovers the line scale from quoted lines | **exact** |
| The model runs on the closing line, and on the opening line until then | pass |
| An entry sheet from an older export cannot erase a column it lacks | pass |
| LGT is the conceded differential: zero-sum, blind to turnovers won | pass |
| A scraped season loads with quoted lines kept and replaced values reported | pass |
| The close-calls sheet lists exactly the bets a line error could flip | pass |
| Each shadow factor votes as its rule is written, on a hand-built case | pass |
| Shadow factors end to end: stats stored and reloaded, a reversed direction swaps a record | pass |
| Your bets are matched, graded at your own line, and a contradicted settlement is flagged | pass |
| A win with no price stays out of the totals until its settled slip arrives | pass |
| A cash-out stands at the amount paid: never regraded, its loss in the totals | pass |
| The spot-check draw is reproducible and takes every club in turn; each card agrees with the report, for both clubs, and its votes add up to the System # | pass |
| A handicap the ratings imply exactly gets no power vote, for every rating pair that can tie | pass |
| The season file owns the fixture list: an older sheet cannot move or drop a fixture | pass |
| The power variant: 3 points back, none at a neutral venue, scored in the power vote's place | pass |
| The power rule comes back to you before a season it has not been decided for | pass |
| `test_independent.py`: every published number recomputed without the pipeline's code | 66 checks pass |
| `test_independent.py --self-test`: planted faults caught | 20 of 20 |
| An older copy of the entry sheet cannot change a played match's line | pass |
| An older copy cannot undo a line loaded after it was made, but can add one; the latest copy applies as it stands | pass |

That is a test of the plumbing, not evidence the system works on rugby.

## Run

```bash
pip install -r requirements.txt

python test_independent.py                         # the real numbers, recomputed
python test_independent.py --self-test             # plant faults; each must be caught
python test_pipeline.py                            # the plumbing, on generated data
python season_report.py                            # -> data/report_<year>.csv
python build_site.py                               # -> index.html
streamlit run app.py                               # browse it
python calibrate.py                                # fit the home-advantage terms
python factor_analysis.py                          # per-factor diagnostics
python shadow_factors.py                           # the ten candidate factors
python my_bets.py                                  # your bets beside the system
python spot_check.py draw --season 2026 --round 5  # the week's spot-check club
python import_fixtures.py paste.txt --season 2026  # fixture text -> season file (once a season)
```

The weekly steps are under *Each week*.

## The scrapers

The match centre is a JavaScript page. **Since 2 November 2026 its numbers come
from the URC website's own GraphQL API** (`www.unitedrugby.com/graphql`), and
`urc_scraper.py` calls it the way the page does, with `requests`. Each call is a
GET naming one of the page's stored ("persisted") queries by its hash:

| query | variables | what it gives |
|---|---|---|
| `GetRoundsData` | `{"seasonId": 202601}` | the season's matches: id, date, round, teams, score, status |
| `GetHomeTeamStatsQuery`, `GetAwayTeamStatsQuery` | `{"match_id": 292616}` | each side's team stats, turnovers included |
| `GetMatchEventsByTeamsQuery` | `{"match_id": [292616]}` | the match's events, each with its side |

The queries and hashes were read from a HAR export of a match page (DevTools,
Network tab, Fetch/XHR, *Export HAR*). If the site changes a query, its old hash
stops working, the error says so, and a fresh HAR gives the new one for
`QUERIES` in `urc_scraper.py`. Until 2 November the numbers came from InCrowd
Sports' feed (`rugby-union-feeds.incrowdsports.com`), which that day began
refusing outside requests (`"X-APP-ID": "Missing header"`) as the site moved
over.

**What the new source changes.** A match's replies are put together in the old
feed's shape, so the rest of the scraper is unchanged: it walks the whole
response, collects every stat carrying a home and an away value, and picks
turnovers won and conceded out by name. The names the pipeline reads are kept:

- **Turnovers won** is `defence.turnoverWon`. **Turnovers conceded** is
  `attack.totalTurnovers`, the ball a side gave away. Round 4, scraped from
  both sources, confirms both: all 32 counts agree. So do the tries, kicks
  made and missed, cards, points and scores.
- **Tries, conversions, penalties, drop goals**, made and missed, are counted
  from the events, so every side's points still reconcile, three ways: the
  events, the team stats' `points`, and the score.
- **Cards** come from the team stats' discipline counts.
- **Visits to the 22 are gone**: the new team stats do not carry them, so the
  *Scoring from the 22* shadow factor has no input from round 5 on.

The new team stats are about 35 per side, against the old feed's 100.

**The old feed was right on every real match it read**: all 151 of 2025-26
and 2026-27's rounds 1–4. Each score agreed across the three places it
reported it, and every side's points reconciled with its tries, conversions,
penalties and drop goals. The new source agrees with all 32 of those 2026-27
scores.

**When a request fails**, the error shows the site's own reply, not just the
status. If the season's match list alone will not load, *Paste match links*
takes bare match ids, and the error page lists the next round's: each round's
matches are numbered as a block of eight (round 1 was 292584–292591), so they
follow the last round saved, and the fetched table's team names confirm them.

**It saves every stat** in the round's CSV; `import_turnovers.py` keeps them in
`data/stats_<year>.csv` for the shadow factors.

### A whole past season: `urc_season_scraper.py`

For backtesting, `streamlit run urc_season_scraper.py` fetches every played
match of a finished season in one click — about 151 for a URC season — and
writes `entry/scraped/urc_202501_season.csv`. It leaves `urc_scraper.py`
untouched and **imports** its reading of the feed instead of copying it, so the
two must sit in the same folder and a fix to that code serves both. What it adds:
playoff rounds numbered 19, 20, 21 by the week each stage is played (the feed's
own knockout numbering is undocumented, and kept in `feed_round`); one retry per
failed request, with any still failing listed and a second click retrying only
those; and results held in the session, so downloading the CSV does not throw
away a two-minute pull.

Then load it, with the season's oddsportal results page pasted to a text file:

```bash
python import_season.py entry/scraped/urc_202501_season.csv --odds odds.txt --season 2025
python season_report.py && python factor_analysis.py
```

`import_season.py` takes the scraped file as the backbone — fixtures, dates,
rounds, scores and turnover counts all come from the feed — and hangs a
handicap on every match, inferred from its 1X2 odds and matched by club pair
and nearest date. Any line already quoted in the season file is kept, along
with opening lines and neutral-venue flags. Turnover counts already there are
**replaced** by the feed's, and each replaced value is listed, so the season
file holds the same statistic the live season is scraped with. It reports any
match with no odds, any quote that matched no match, and any score that
disagrees.

## View on a phone

**<https://zenoonan.github.io/Research/rugby_urc/>**

`index.html` is self-contained and phone-friendly: season tabs with the
system's record and profit curve, every match, the club × round heatmaps and
the shadow factors; then, in its own section at the foot of the page, your bet
tracker. Light and dark both work. GitHub Pages serves it from the repository's
default branch, so it updates each time a week's changes are merged.

## Roadmap

Done:

- The engine, pipeline, viewer, fixture importer and entry sheet, ported from
  `nfl_report`.
- The 2026-27 fixture list, with split rounds ordered by date and rated by
  match-week.
- 2025-26 loaded in full and backtested: 22–23, −3.3u.
- `sigma` measured against real lines (13.75), and the far tail shown to be
  un-inferable.
- The turnover definition settled on the conceded differential.
- Opening and closing lines recorded, with the model running on the close.
- Nine shadow factors, their rules fixed before any results; first look on
  2025-26. A tenth, the power factor with 3 points of home advantage added
  back, from round 6 of 2026-27.
- `HOME_ADVANTAGE` reviewed on this season's quoted lines after round 5, and
  left at 5.0.
- Your actual bets tracked beside the system, on the site and in the app.
- Older copies of the entry sheet barred from changing a played match's lines.

Next:

1. **Judge the shadow factors** at the end of 2026-27, both seasons pooled. The
   line-move factor gets its first look this season. The power variant is
   judged on the matches after round 5 only.
2. **Before 2027-28, decide the power rule** with you: keep it, or switch to
   the 3-point version. See *The power factor leans away*.
3. Firm up the backtest with the ten close-call lines (optional).
