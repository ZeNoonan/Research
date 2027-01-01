# How to win at Monopoly

A study of **Aaron Brown's "Monopoly 101"**, Parts I and II (*Wilmott*
magazine, January and March 2003; both PDFs are in `papers/`), turned into a
playing guide. It rebuilds the articles' maths from scratch, adds about a
million games played by computer, and says plainly what matched and what
didn't.

**Open the site: <https://zenoonan.github.io/Research/monopoly/>**

- [`index.html`](index.html): the playing guide. What to do and why, with a
  board you can tap, charts, a tool for trying trades and a cheat sheet to
  print.
- [`theory.html`](theory.html): the maths. Brown's argument in five steps, a
  calculator for pricing a set, and every published figure against ours.

## What the work says, in plain words

**1. Until someone builds, nobody can go broke.** All new money comes from the
Bank: about $28 a roll, mostly for passing Go. Rent only moves money between
players. With every property sold but no complete sets, an average roll costs
$14 in rent. Even a player who owns nothing gains on that.

**2. So somebody has to trade.** Only a complete set can be built on. In games
where nobody traded, 32% were over after 1,000 rolls. When each player had one
set, half were over within 104. When two of four players swapped their way to a
set each, one of those two won 98% of the time.

**3. Houses turn a small lead into a win.** Rent buys houses and houses bring
in rent, so a gap feeds itself. In the site's example a $5 lead in rent looks
harmless for 21 rolls and ends the game by roll 35.

**4. The third house is the one that counts.** On the oranges, $100 spent on
first houses adds $1.22 of rent a roll, on second houses $3.69, on third houses
$9.98, and after that $5.54. Seven of the eight sets peak at the third house.

**5. Jail makes orange the best set.** One roll in 11 ends in jail, and the
oranges are 6, 8 and 9 squares past it. 39% of first rolls out of jail land on
one.

**6. Cash matters as much as colour.** Orange beats green 76% of the time with
$1,000 each, but 22% if the orange player has only $300. Light blue is the set
to have when cash is short. It loses badly when everyone is rich.

**7. The printed price isn't the value.** Early on the four stations
(railroads) are worth about $1,429 by Brown's formula and cost $800. The greens
cost $920 and are worth about $531.

### At the table

| Stage | What to do | What the numbers say |
|---|---|---|
| Buying | Buy everything you land on. Pay to leave jail. | Players who paid to leave ended up with 7.1 properties, those who stayed in 6.7 |
| Trading | Offer swaps that complete a set for both of you. Keep cash back to build. | Swappers won 98% |
| Building | Spend nearly all your cash. Get to three houses each, then go on to hotels. | Keeping $100 or less won 27% of games, $300 won 21%, $600 won 9%. Stopping at three houses won 16%, hotels 26% |
| Two sets | Finish one first, don't keep them level. | 28% against 25% |
| Endgame | Stay in jail. | 25% against 21% for paying to leave |

An average player wins 25% of four-player games. House rules ($300 for landing
on Go, a Free Parking pot) make games drag: with two sets each, 31% were still
going after 500 rolls, against 6% under the printed rules.

## Brown's figures, checked

[`results/validation_report.md`](results/validation_report.md) has every row.
Of 70, **61 match** the printed figure, **1 is close**, **6 differ** and **2 are
inputs** used to work out the interest rate. One row covers all 40 square
frequencies, which all match.

The six that differ:

- **Bank money with the true odds** ($23.62, and $13.17 late in the game). We
  get $27.89 and $17.44. Leaving out trips past Go made by drawing a card,
  except one case Part II describes, gives $23.60 and $13.15, so that is
  probably what Brown counted.
- **The spread of rent rolls with no trading** ($28.63, leaving "about 40%" of
  players in trouble). We get $27.98 and 33%, or $22.66 and 25%, depending on
  how the cards are dealt. The article doesn't describe its method.
- **The printed solution of the growth equation** has two signs the wrong way
  round. Nothing that follows depends on them.
- **The chance of a third double** is printed as 1/16. It is 1/6, and the
  printed frequencies only come out with 1/6.

Not checked at all: Brown's eight fitted returns on houses and ten "maximum"
values, which came from simulations that weren't published. Our values take the
returns as given.

### Corrections to the July 2026 version

The first version of this project got several things wrong, all now fixed:

- It said the PDFs had lost their equations. They hadn't.
- It claimed to correct Brown's survival rule. The printed rule is exact.
- It gave Bank money under house rules as about $69. The article prints $53.75,
  which is right.
- It claimed 68 of 70 figures were verified. That mixed in our own checks,
  widened the allowance on two rows that failed, and counted inputs as results.
- It said the third orange house pays ten times what the hotel does. It is
  about twice.
- Its game simulator sold houses unevenly and never lifted mortgages, so every
  win rate has been played again with a new engine.

## Rebuilding it

Needs Python 3.10 or later and numpy.

```bash
cd monopoly/analysis
python3 papers.py                # Brown's figures (about 20 seconds)
python3 playing.py               # rents, values, returns on houses
python3 experiments.py board     # exact odds after jail
python3 experiments.py games     # game length, swaps (under a minute)
python3 experiments.py duels     # set against set, at 25 cash levels
python3 experiments.py choices   # cash kept back, hotels, jail (5 minutes)
cd ..
python3 build_site.py            # writes index.html and theory.html
python3 test_pipeline.py         # must end "All checks passed"
python3 test_pipeline.py --self-test   # must catch every planted fault
```

Times are for four cores. Seeds are fixed, so the results repeat exactly. To
change only the wording or the look, edit `template.html`,
`template_theory.html` or `style.css`, then run the last three.

Numbers in the text are written `{{name}}` and worked out in `facts()` in
`build_site.py`. The build stops if one is missing or unused. The advice itself
is prose: if a result changes, read the text around it again.

`test_pipeline.py` uses only the standard library and **never imports the
pipeline**. It types out the board and cards again, works out every exact figure
its own way, and replays a sample of games with a second engine.

## How the computer players behave

They follow fixed rules, and the win rates depend on them.

- They buy any unowned property they land on if they have the cash. There are
  no auctions and no haggling.
- After each turn they spend down to a reserve ($150 unless being tested),
  building evenly. With two sets, they build on orange first, then light blue,
  dark blue, red, yellow, pink, green and brown. They take every set to three
  houses before going higher, unless being tested.
- To raise cash they mortgage loose cards first, lowest rent first, then sets
  with no houses. Then they sell houses, from the last set in that order, tallest
  street first.
- They leave jail while there is still property to buy and stay in afterwards,
  unless being tested.
- A bankrupt player's property goes to whoever they owed. If that's the Bank, the
  richest player buys it at half price.

In the four-player tests everyone starts with $1,000 and one or two complete sets,
with all other cards scattered. One player does something different and the other
three don't. Each setting is 10,000 games, good to about one point either way.
In the trade tool two players have one set each and nothing else is owned: 1,000
games a combination, good to about three points.

## Files

```
monopoly/
├── index.html, theory.html            the site (built, don't edit)
├── template.html, template_theory.html, style.css
├── build_site.py                      results/ + templates -> the site
├── test_pipeline.py                   independent check
├── analysis/
│   ├── board.py                       squares, rents, prices, cards
│   ├── markov.py                      exact odds: the 120-state chain
│   ├── valuation.py                   Brown's formula and printed table
│   ├── papers.py                      every published figure, recomputed
│   ├── playing.py                     the numbers used at the table
│   ├── engine.py                      a full-rules game engine
│   └── experiments.py                 the games
├── docs/theory.md                     the maths, step by step
├── fonts/                             Jost and Libre Franklin (open licence)
├── papers/                            the two articles
└── results/                           what the scripts wrote
```
