# generals.bot — Generals in Ten Minutes

A short, self-contained guide to **[generals.io](https://generals.io)** and the
**[Generals bot competition](https://generals.bot)**, with a **playable
12 × 12 game** on the same page so the rules land by playing them rather than by
reading them.

**➤ Open [`index.html`](index.html) for the guide and the game** — one file, no
dependencies, no build step, works from GitHub Pages or straight off disk.

Live: <https://zenoonan.github.io/Research/generals.bot/>

**➤ New to the game? Open [`bootcamp/`](bootcamp/) — Generals Boot Camp**, a
learn-by-doing tutorial: eight short lessons that graduate from guided,
turn-based first moves to a full real-time game against the bot.

Live: <https://zenoonan.github.io/Research/generals.bot/bootcamp/>

## What's in it

The page runs top to bottom as: the game in one sentence → the five tile types →
**the playable board** → the three rules (growth, movement, fog) → what happens
each tick, in order → the observation and action a *program* receives → the
reference bot in twenty lines → how the competition ruleset differs.

The game itself is a faithful port of the engine, not an approximation:

- **Growth** — generals and castles +1 on even turns; every owned tile +1 every
  50th turn. Nothing else generates armies.
- **Movement** — one move per turn into an orthogonal neighbour, always leaving
  one army behind; send all-but-one or half (floor division).
- **Combat** — strictly more attackers than defenders takes the tile, with
  `|attackers − defenders|` left standing. Capturing a general ends the game and
  transfers every tile the loser owned.
- **Move order** — chasing beats reinforcing beats the smaller army, resolved
  one move at a time, exactly as `game._determine_move_order` does it.
- **Fog** — you see only the 3 × 3 neighbourhood of each tile you own; castles
  and mountains persist as indistinguishable dark shapes; the opponent's army
  and land totals are never hidden.
- **Competition rules** (toggle on the board) — no neutral castles; build your
  own for `35 + Σ max(0, 14 − 2 × manhattan_distance)` over your own structures;
  deathtouch, where any legal move onto the enemy general wins outright
  regardless of army size.

Two opponents: **Expander**, a move-for-move port of the reference agent that
ships with the engine (score every legal move as `army × 10 if new land × 2 if
enemy land`, take the best), and **Hunter**, which garrisons its own general,
conveys the surplus forward as one advancing stack, and walks it at your crown
the moment it sees it.

## Sources

Every rule, constant and formula was read out of the
[strakam/generals-bots](https://github.com/strakam/generals-bots) JAX engine
rather than from prose:

| Source file | What was taken from it |
|---|---|
| `generals/core/game.py` | growth phase, combat arithmetic, move order, spoils transfer, fog visibility |
| `generals/core/grid.py` | mountain density, castle values, minimum BFS distance between generals |
| `generals/core/action.py` | the 5-integer action and its validity test |
| `generals/core/env.py` | the `mode="competition"` preset — board sizes, 1200-turn cap, thresholds |
| `generals/modifiers/build_castles.py` | build pricing and the build-as-pass rewrite |
| `generals/modifiers/deathtouch.py` | the turn-800 rule and the mutual-touch draw |
| `competition/protocol.py`, `competition/agents/expander_python/` | the stdio frame and the reference agent |

## Generals Boot Camp (`bootcamp/`)

The guide explains the rules; the boot camp makes you *do* them, one idea per
lesson. Each lesson earns a rank, and the next one unlocks when you pass.

| # | Lesson | Clock | What you do | Earns |
|---|---|---|---|---|
| 1 | First steps | turn-based | Scripted: pick up your general, march it tile by tile, then claim 4 tiles yourself | Private |
| 2 | Where soldiers come from | turn-based | Press *Wait* and watch the general grow +1 every 2 turns; spend it on 10 tiles | Corporal |
| 3 | Gather your army | turn-based | Scripted stacking (3 + 5 = 8 …), then take a castle guarded by 10 | Sergeant |
| 4 | Attack! | turn-based | A deliberate 4-vs-5 attack that fails, then take that tile and the enemy general | Lieutenant |
| 5 | Fog of war | turn-based | Find a hidden general in the fog and capture it | Captain |
| 6 | Against the clock | real time, 1 s/turn | Queue paths; own 15 tiles by turn 50 and watch the payday | Major |
| 7 | Your first opponent | real time, 0.8 s/turn | Beat a sleepy Expander (moves every 3rd turn) on a random 10 × 10 map | Colonel |
| 8 | The real thing | real time, 0.5 s/turn | Beat the full-speed Expander on a random 12 × 12 map | General |

After lesson 8, **free play** opens: Sleepy Expander, Expander or Hunter; 10, 12 or
15 square; three speeds; fog on or off.

How it teaches:

- **Gold means "look here."** The coach's pulsing tile, your selection, the
  lesson objective and the ✓ / ✗ forecast on tiles you could attack are all gold.
- **Every number in the coach's text is live.** "3 + 5 = 8" is read from the move
  you just made, and "you'd hit it with about 10" is computed from your real
  stack and the path to the target.
- **Show me** plays the next move for you, visibly: it points at the tile first,
  then moves. In scripted steps it does the scripted move. In free steps it
  plays like a sensible player: it gathers into one stack until that stack
  would win, then strikes.
- **The last-turn readout** spells out every clash, e.g. "Hit a blue tile (5)
  with 4 → held, 1 left".
- Progress and rank are saved in the browser (`localStorage`). There's an
  "unlock every lesson" link for people who already know the basics.

The rules are the same engine port as the guide, generalised to rectangular,
hand-drawn lesson maps: classic rules, with no castle-building or deathtouch.
Every lesson was checked by playing it through with *Show me* alone. All six
guided lessons finish (in 7, 18, 8, 12, 11 and 50 turns), and Show me beats
the lesson 7 bot 20/20 and the lesson 8 bot 17/20.

## Scaled down for a phone

The competition plays 18–21 rectangles over 1200 turns with deathtouch at 800.
The board here is 12 × 12 over 500 turns with deathtouch at 330 — the same
proportion of the game, short enough to finish in a few minutes. Every other
constant is the engine's own. The page says so where it matters.

## Contents

```
generals.bot/
├── index.html          # the guide: rules, playable game, engine port
├── bootcamp/
│   └── index.html      # Generals Boot Camp: 8 lessons + free play, same engine port
└── README.md           # this file
```

Not affiliated with generals.io or the Generals Competition.
