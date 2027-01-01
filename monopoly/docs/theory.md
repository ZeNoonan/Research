# The maths behind "Monopoly 101"

Aaron Brown's two articles (*Wilmott*, January and March 2003), step by step,
with what we found when we worked through them. Page numbers are the
magazine's. The plain-language version is [`../theory.html`](../theory.html),
and every figure is in
[`../results/validation_report.md`](../results/validation_report.md).

## Symbols

| Symbol | Meaning |
|---|---|
| n | players |
| ℜᵢ | rent roll: what player i collects, on average, from one roll by one opponent |
| Φ | what the Bank pays a player, net, per roll |
| Wᵢ(t) | player i's wealth after t rounds |
| βᵢ | extra rent roll for each dollar player i puts into houses |
| β | the same for the opponents combined, or the game's interest rate |

## 1. Bank money and the safe zone (Part I, page 21)

Part I treats all 40 squares as equally likely. Then

Φ = (1/40) [ −200 − 75 + 7 × 200 + 6 × 485/32 ] = $30.40

The terms are income tax, luxury tax, Go money for an average roll of 7, and six
card squares whose 32 cards are worth $485 in all. Under popular house rules
($300 for landing on Go, taxes and fines into a $500 Free Parking pot) it is

Φ = (1/40) [ 7 × 200 + 6 × 800/32 + 100 + 500 ] = $53.75

In one round player i receives Φ, collects ℜᵢ from each of n−1 opponents, and
pays ℜⱼ to each other player j:

net = Φ + (n−1)ℜᵢ − Σⱼ≠ᵢ ℜⱼ = Φ + nℜᵢ − Σⱼ ℜⱼ

That is negative only when ℜᵢ is more than Φ/n below the average. With four
players the safe zone is $7.60. With no sets, all 28 properties together collect
$547 per 40 rolls, an average of $3.42 a player, so nobody can be outside it.
Fully built, the figure is $22,790, or about $142 a player (the article prints
144).

Brown then says that without trading the difference from the average would have a
standard deviation of $28.63, leaving about 40% of players outside the zone. We
couldn't reproduce either figure. Giving each property to a random player gives
$27.98 and 33%. Having four players walk the board and buy gives $22.66 and 25%.

## 2. The growth equation (pages 22 and 23)

Let rent rolls grow with wealth, ℜᵢ = αᵢ + βᵢWᵢ. For player 1 against the rest,

dW₁/dt = Φ + (n−1)[α₁ + β₁W₁] − [α + βW]

Total wealth grows by nΦ a round, which removes W and leaves one equation with the
solution

W₁(t) = C·e^{kt} + (1/k)[ βnΦ(t + 1/k) − Φ − (n−1)α₁ + βW₁(0) + ℜ(0) ],
with k = (n−1)β₁ + β

The article prints this with t − 1/k and −βW₁(t). Put back into the equation,
that version fails. The version above passes in all 500 random cases.

If C is positive, player 1's wealth takes off. If it is negative, player 1 goes
broke. C is positive exactly when

ℜ₁(0) + β₁Φ/k > ℜ(0)/(n−1) + βΦ/k

This is the rule as printed on page 23, and it picked the right sign of C in all
500 cases. Each side is today's rent plus a share of the Bank's money, where the
share depends on who earns more from houses.

For the shares of all players to add to 1, β has to be close to the geometric mean
of the βᵢ. That is what lets one β stand for the whole game.

## 3. The price (pages 23 and 24)

Divide by β to turn income per roll into a value today:

V = (1/β) [ ℜ₁ + β₁Φ / ((n−1)β₁ + β) ]

- **No building possible** (stations, utilities, or a set already at hotels):
  V = ℜ/β. At 4% on the equal-odds board that is 0.625 × the rent.
- **Part I's returns.** Extra rent per dollar spent taking a set to hotels: 3.2%
  for green, 5.5% for light blue, about 4% on average.
- **How long until the board is sold.** Brown uses 40 × [ln 28.5 − ln 0.5] = 161
  rolls. The exact average is 157. At 4% a roll, $10,000 that far off is worth
  $18 today.

## 4. The true odds (Part II, pages 12 and 13)

The chain has 120 states: 40 squares, each with 0, 1 or 2 doubles just rolled.
Nobody ends a roll on Go to Jail, so its three states stand for the three turns in
jail. Players stay in jail as long as they can, which is the tournament habit late
in a game.

All 40 long-run frequencies agree with the printed ones, with a largest gap of
0.005 of a percentage point. The text says the chance of going to jail from two
doubles is 1/16. It has to be 1/6, and the printed frequencies agree with 1/6.

### Bank money with these odds

| Per roll | |
|---|---:|
| Go, reached by dice | $28.33 |
| Go, reached by a card | $4.40 |
| Income tax | −$4.39 |
| Luxury tax | −$1.54 |
| Cards | $2.18 |
| Jail fines | −$1.07 |
| **Total** (before rounding) | **$27.89** |

The article prints $23.62. Leaving out the "by a card" line gives $23.49. Adding back the
one case the article describes (rolling past Go to Chance, then drawing "Take a
trip on the Reading") gives $23.60. That is close enough to suggest it is what was
counted, but the article doesn't say so.

Repair cards cost $0.29 a roll for each house on the board and $0.96 for each
hotel, divided among the players. Both match.

## 5. The value table (page 14)

Rents use the true odds. For the stations, two Chance cards pay double rent, which
adds $1.79 to the $21.25 from ordinary landings and gives $23.04.

"Early" is no houses, four players, Φ = $23.62 and a rate of 1.6%. "Late" is hotels
everywhere at 6%. The stations can't be built on, so their printed values give the
rates more exactly: 23.04/1,429 = 1.612% and 23.04/382 = 6.031%. With those, the
other 38 figures in the table match.

The βᵢ in this table are Brown's own, fitted to simulated endgames that weren't
published. We take them as given, and the same goes for the "maximum" column.

## 6. What the formula leaves out

Houses don't all earn the same. The extra rent per roll for each $100 spent, by
step:

| Set | 1st | 2nd | 3rd | 4th | Hotel |
|---|---:|---:|---:|---:|---:|
| Brown | 0.37 | 1.22 | 3.65 | 4.26 | 4.46 |
| Light blue | 0.87 | 2.60 | 8.08 | 5.92 | 6.50 |
| Pink | 0.76 | 2.55 | 7.32 | 4.38 | 3.59 |
| Orange | 1.22 | 3.69 | 9.98 | 5.54 | 5.54 |
| Red | 1.02 | 3.17 | 8.18 | 3.18 | 3.18 |
| Yellow | 1.13 | 3.77 | 7.94 | 2.92 | 2.92 |
| Green | 1.02 | 3.35 | 6.41 | 2.45 | 2.24 |
| Dark blue | 1.16 | 4.16 | 8.06 | 2.90 | 2.90 |

The third house is best on every set but brown. The first two are poor, so after
three houses on light blue or orange it pays more to carry on to hotels ($5.54 or
better) than to start any other set from nothing (at most $4.46 on average for
its first three, leaving aside orange itself). From red up it's the other way
round, unless the other set is brown.
