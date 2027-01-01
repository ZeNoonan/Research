# Research

A workspace for experimental projects, proof-of-concepts, and research work —
much of it recreating and extending the quantitative-finance-meets-sports
work of **Aaron Brown** (Wilmott magazine, *Pulling the Goalie*, the NFL
demonstration system, the March Madness bracket model), plus assorted games
and analysis apps.

Most projects generate a **self-contained, phone-friendly web page**
(`<project>/index.html`) served from GitHub Pages at
`https://zenoonan.github.io/Research/<project>/`.

## Projects

| Project | What it is | Web view |
|---|---|---|
| [`fantasy_premier_league/`](fantasy_premier_league/) | Seven-factor weekly FPL pick sheet (Quality, Value, Form, Minutes, Nailed, Justice, Crowd vs position peers), backtested on 2025/26, ready for 2026/27; plus a pre-season draft board, a shots/xG/xA board by gameweek, a defcon board for defenders and midfielders, and a team attack/defence board | [open](https://zenoonan.github.io/Research/fantasy_premier_league/) · [pre-season](https://zenoonan.github.io/Research/fantasy_premier_league/preseason.html) · [shots & xG](https://zenoonan.github.io/Research/fantasy_premier_league/shots.html) · [defcon](https://zenoonan.github.io/Research/fantasy_premier_league/defcon.html) · [teams](https://zenoonan.github.io/Research/fantasy_premier_league/teams.html) · [weekly planner](https://zenoonan.github.io/Research/fantasy_premier_league/planner.html) · [Aaron Brown review](https://zenoonan.github.io/Research/fantasy_premier_league/brown_review.html) |
| [`nfl_report/`](nfl_report/) | Replication of Aaron Brown's NFL against-the-spread five-factor demonstration system (2010–2016), extended to 2019–2025 from raw data | [open](https://zenoonan.github.io/Research/nfl_report/) |
| [`rugby_urc/`](rugby_urc/) | The same five-factor system ported to the United Rugby Championship, live on 2026-27: weekly picks, a 2025-26 backtest, nine shadow factors under test, and actual bets tracked beside the system's picks | [open](https://zenoonan.github.io/Research/rugby_urc/) |
| [`march_madness/`](march_madness/) | Brown's "Quants go mad in March" factor-investing bracket model, re-implemented and verified, with a Value-pipeline bug found and fixed | [open](https://zenoonan.github.io/Research/march_madness/) · [Value tutorial](https://zenoonan.github.io/Research/march_madness/value_tutorial.html) |
| [`pulling_the_goalie/`](pulling_the_goalie/) | Replication of Asness & Brown (2018), *Pulling the Goalie: Hockey and Investment Implications* | [open](https://zenoonan.github.io/Research/pulling_the_goalie/) |
| [`monopoly/`](monopoly/) | How to win at Monopoly, from Brown's "Monopoly 101" (Wilmott 2003): a playing guide with a board of landing odds, a trade tool and a cheat sheet, backed by about a million games played by computer. A second page explains the maths and lists which published figures could be reproduced | [open](https://zenoonan.github.io/Research/monopoly/) · [the maths](https://zenoonan.github.io/Research/monopoly/theory.html) |
| [`security_trading_game/`](security_trading_game/) | Brown's "Rouge et Noir" (Wilmott 2013): a security-pricing dice game | [open](https://zenoonan.github.io/Research/security_trading_game/) |
| [`VAR/`](VAR/) | Value-at-Risk backtesting on the NASDAQ Composite, from Brown's *"Forced by the Sternest Circumstances"* (Wilmott 2009): historical simulation, RiskMetrics and Brown's double-on-break rule scored against his three tests, with every published figure recomputed by an independent check | [open](https://zenoonan.github.io/Research/VAR/) |
| [`expense/`](expense/) | Personal cash-flow app (Streamlit) on Visa and current account bank exports: codes and reconciles transactions, and stitches every download together so the history keeps a fixed start date past the bank's 24-month export limit. Runs on generated sample data; real data never enters the repo | — |
| [`TB/`](TB/) | Intercompany consolidation worked example: three companies that recharge each other, an account map built so the eliminations are generated rather than typed, two elimination layers and thirteen checks. As an interactive web page (change any figure and it flows through), as CSVs and Python, and as a live Excel workbook, with every figure recomputed by an independent check | [open](https://zenoonan.github.io/Research/TB/) |
| [`kelly_sim/`](kelly_sim/) | Kelly Criterion coin-flip game: optimal bet sizing, in web and Python CLI versions | [open](https://zenoonan.github.io/Research/kelly_sim/) |
| [`premier_league_handicap/`](premier_league_handicap/) | Per-team handicap (bonus points) applied to the Premier League: adjusted table, game-by-game race, cumulative and position grids, the odds market on winning the handicap league, and each club's record against the weekly Asian handicap set beside its pre-season table position. 2026/27 live and updated weekly; 2025/26 complete (web + Streamlit) | [26/27](https://zenoonan.github.io/Research/premier_league_handicap/) · [25/26](https://zenoonan.github.io/Research/premier_league_handicap/2025_2026/) |
| [`baseball_var/`](baseball_var/) | Little League WAR/WAA explorer, from the GameChanger spreadsheet | [open](https://zenoonan.github.io/Research/baseball_var/) |
| [`golf/`](golf/) | Golf form and course-fit research | [open](https://zenoonan.github.io/Research/golf/) |
| [`hurling/`](hurling/) | GAA.ie Hurling Team of the Week and Hurler of the Week, 2026 championship: every weekly XV on a pitch, grids and honours boards, and whether the weekly picks predicted the All-Stars | [open](https://zenoonan.github.io/Research/hurling/) |
| [`animation_workflow/`](animation_workflow/) | Interactive explainer of a 3D animation studio pipeline: one six-second shot of a little robot followed through all fourteen departments (story, storyboard, modelling, rigging, animation, FX, lighting, rendering, compositing…), rendered live in three.js | [open](https://zenoonan.github.io/Research/animation_workflow/) |
| [`generals.bot/`](generals.bot/) | Guide to [generals.io](https://generals.io) and the [Generals bot competition](https://generals.bot), with a playable 12x12 game porting the real engine's rules — plus **Boot Camp**, eight learn-by-doing lessons from guided first moves to a real-time game | [guide](https://zenoonan.github.io/Research/generals.bot/) · [Boot Camp](https://zenoonan.github.io/Research/generals.bot/bootcamp/) |
| [`marbles/`](marbles/) | "The long way down": a step-by-step build for the 310-piece Electronic Marble Run without its motor lift, using all 41 tracks in the photos of the set. Built in seven stages from the table up, each ending with marble tests that show a mistake while it's still easy to fix; every step and test re-checked by an independent check. Each stage can also be seen built up in 3D, with the tests rolled by a marble | [open](https://zenoonan.github.io/Research/marbles/) · [3D](https://zenoonan.github.io/Research/marbles/3d.html) |
| [`Lego/`](Lego/) | Step-by-step 3D building instructions for models made from the Lego already in the house. A honey shop, a castle full of secret rooms, a tower house, and a floating island with a dragon | [honey shop](https://zenoonan.github.io/Research/Lego/honey_shop/) · [castle, tower house and island](https://zenoonan.github.io/Research/Lego/secret_tower/) |
| [`card_trick/`](card_trick/) | The 21 card trick (three piles, three deals) as an eight-step picture guide for a child: tap a card and watch it move to 11th place | [open](https://zenoonan.github.io/Research/card_trick/) |

Each project folder has its own README with the model details, data notes,
validation results and how to run it. The web-view links are GitHub Pages,
which serves the repo's default branch — a change goes live when its branch
is merged.

## Highlights

- **Fantasy Premier League** (new): an additive binary-factor model in the
  family of `nfl_report/` and `march_madness/` — six one-star factors
  judged against position peers behind a minutes gate. Backtested over the
  full 2025/26 season: star buckets rise from 1.27 to 3.61 actual
  next-week points, and the 5–6★ pick sheet beat the eligible pool 3.19 vs
  2.21 points per week.
- **NFL Report**: the betting logic of Brown's published sheets is fully
  reproduced (System # 98.8%, 595/599 bets), then the same report is
  generated from raw odds and results for 2019–2025.
- **March Madness**: 4,224/4,224 slot-calculation cells reproduced exactly,
  plus a fill-down bug and a sign bug in the published Value pipeline,
  found and fixed — with a
  [Value-factor tutorial](https://zenoonan.github.io/Research/march_madness/value_tutorial.html)
  that builds the calculation step by step as an Excel sheet, for any 2019
  team and round, with a companion workbook.

## Development

- **For AI assistants**: see [CLAUDE.md](CLAUDE.md) for repo conventions,
  git workflow and guidelines.
- **Branching**: feature work happens on `claude/<name>-<session-id>`
  branches and merges to the default branch by pull request.
- **Python projects**: each carries its own `requirements.txt`; typically
  `pip install -r <project>/requirements.txt` then run the scripts named in
  the project README.

---

**Status**: Active

**Last Updated**: 2026-12-22
