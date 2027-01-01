# Brown's figures, recomputed

Written by `analysis/papers.py`. "Match" means agreement to the last printed digit, give or take one in that digit. "Close" means within 1.5%. "Given" marks two figures used to work out the interest rate, so they agree by construction.

**70 rows: 61 match, 1 close, 6 differ, 2 given.** The square frequencies are one row covering 40 figures.

Not reproduced: the eight fitted betas and the ten "maximum" values in the Part II table. They come from Brown's own unpublished simulations, and the values built on those betas take them as given.

| Part | Figure | Printed | Recomputed | Result | Note |
|---|---|---:|---:|---|---|
| I | Bank money per roll, equal-odds board ($) | 30.40 | 30.40 | match |  |
| I | The same under popular house rules ($) | 53.75 | 53.75 | match |  |
| I | Cards, net from the Bank ($) | 485 | 485 | match |  |
| I | Rent on all 28 properties, no sets ($) | 547 | 547 | match |  |
| I | … per roll ($) | 13.68 | 13.68 | match |  |
| I | … per player, four players ($) | 3.42 | 3.42 | match |  |
| I | Safe zone, four players ($) | 7.60 | 7.60 | match |  |
| I | Rent on a fully built board ($) | 22,790 | 22,790 | match |  |
| I | … per roll ($) | 570 | 570 | match |  |
| I | … per player, four players ($) | 144 | 142 | close | 570 / 4 is 142.5, so the printed 144 looks like a slip |
| I | Spread of rent rolls with no trading, std. dev. ($) | 28.63 | 27.98 | differs | Random owners. If players walk the board and the first to land buys, 22.7. Brown's method isn't described |
| I | Players left below the safe zone with no trading (%) | 40 | 33 | differs | “About 40%”. Random owners. Walking the board gives 25% |
| I | Return on houses, green (%) | 3.2 | 3.2 | match |  |
| I | Return on houses, light blue (%) | 5.5 | 5.5 | match |  |
| I | Return on houses, average (%) | 4 | 4 | match | “About 4%” |
| I | Hotel rents, green ($) | 3,950 | 3,950 | match |  |
| I | Hotel rents, light blue ($) | 1,700 | 1,700 | match |  |
| I | Value of a deed that can't be built on (× rent) | 0.625 | 0.625 | match |  |
| I | Rolls until every property is sold | 161 | 162 | match | The exact average is 157; Brown uses a close approximation |
| I | $10,000 that many rolls away, at 4% a roll ($) | 18 | 18 | match |  |
| I | Survival rule, page 23 | exact | right in 500 of 500 | match | Random cases with two to six players |
| I | Solution of the growth equation, page 22 | two signs | both flipped | differs | As printed it doesn't satisfy equation (1); with “t + 1/k” and “+ βW₁(0)” it does. The survival rule is unaffected |
| II | How often each of the 40 squares is hit | 40 figures | 40 of 40 | match | 40 agree to the printed digit; largest gap 0.005 of a percentage point |
| II | Oranges hit, per roll (%) | 8.31 | 8.31 | match |  |
| II | Oranges hit from the worst square to be on (%) | 42 | 42 | match | From St. Charles Place |
| II | Bank money per roll, true odds ($) | 23.62 | 27.89 | differs | Counting every trip past Go. Counting dice moves and the one card case Part II describes gives 23.60 |
| II | … fully built, two players ($) | 13.17 | 17.44 | differs | On the narrower count, 13.15 |
| II | Cost of repair cards, per house ($) | 0.29 | 0.29 | match |  |
| II | Cost of repair cards, per hotel ($) | 0.96 | 0.96 | match |  |
| II | Chance of jail for a third double | 0.0625 | 0.1667 | differs | Printed as 1/16. Six doubles in 36 make 1/6, and the printed frequencies only come out with 1/6 |
| II | Mediterranean + Baltic: rent per roll, no houses ($) | 0.24 | 0.24 | match |  |
| II | Mediterranean + Baltic: value at the start ($) | 435 | 436 | match |  |
| II | Mediterranean + Baltic: rent per roll, hotels ($) | 14.20 | 14.20 | match |  |
| II | Mediterranean + Baltic: value at the end ($) | 235 | 236 | match |  |
| II | Oriental + Vermont + Connecticut: rent per roll, no houses ($) | 0.87 | 0.87 | match |  |
| II | Oriental + Vermont + Connecticut: value at the start ($) | 510 | 510 | match |  |
| II | Oriental + Vermont + Connecticut: rent per roll, hotels ($) | 36.81 | 36.81 | match |  |
| II | Oriental + Vermont + Connecticut: value at the end ($) | 610 | 610 | match |  |
| II | St. Charles + States + Virginia: rent per roll, no houses ($) | 1.53 | 1.53 | match |  |
| II | St. Charles + States + Virginia: value at the start ($) | 529 | 530 | match |  |
| II | St. Charles + States + Virginia: rent per roll, hotels ($) | 57.34 | 57.34 | match |  |
| II | St. Charles + States + Virginia: value at the end ($) | 950 | 951 | match |  |
| II | St. James + Tennessee + New York: rent per roll, no houses ($) | 2.44 | 2.44 | match |  |
| II | St. James + Tennessee + New York: value at the start ($) | 618 | 618 | match |  |
| II | St. James + Tennessee + New York: rent per roll, hotels ($) | 80.35 | 80.35 | match |  |
| II | St. James + Tennessee + New York: value at the end ($) | 1,332 | 1,332 | match |  |
| II | Kentucky + Indiana + Illinois: rent per roll, no houses ($) | 3.06 | 3.06 | match |  |
| II | Kentucky + Indiana + Illinois: value at the start ($) | 601 | 602 | match |  |
| II | Kentucky + Indiana + Illinois: rent per roll, hotels ($) | 87.36 | 87.36 | match |  |
| II | Kentucky + Indiana + Illinois: value at the end ($) | 1,448 | 1,448 | match |  |
| II | Atlantic + Ventnor + Marvin Gardens: rent per roll, no houses ($) | 3.40 | 3.40 | match |  |
| II | Atlantic + Ventnor + Marvin Gardens: value at the start ($) | 632 | 633 | match |  |
| II | Atlantic + Ventnor + Marvin Gardens: rent per roll, hotels ($) | 87.45 | 87.45 | match |  |
| II | Atlantic + Ventnor + Marvin Gardens: value at the end ($) | 1,450 | 1,450 | match |  |
| II | Pacific + North Carolina + Pennsylvania: rent per roll, no houses ($) | 3.92 | 3.92 | match |  |
| II | Pacific + North Carolina + Pennsylvania: value at the start ($) | 530 | 531 | match |  |
| II | Pacific + North Carolina + Pennsylvania: rent per roll, hotels ($) | 96.78 | 96.78 | match |  |
| II | Pacific + North Carolina + Pennsylvania: value at the end ($) | 1,604 | 1,605 | match |  |
| II | Park Place + Boardwalk: rent per roll, no houses ($) | 3.93 | 3.93 | match |  |
| II | Park Place + Boardwalk: value at the start ($) | 694 | 694 | match |  |
| II | Park Place + Boardwalk: rent per roll, hotels ($) | 80.65 | 80.65 | match |  |
| II | Park Place + Boardwalk: value at the end ($) | 1,337 | 1,337 | match |  |
| II | All four Railroads: rent per roll, no houses ($) | 23.04 | 23.04 | match |  |
| II | All four Railroads: value at the start ($) | 1,429 | 1,429 | given | Used to pin down the interest rate, so it must agree |
| II | All four Railroads: rent per roll, hotels ($) | 23.04 | 23.04 | match |  |
| II | All four Railroads: value at the end ($) | 382 | 382 | given | Used to pin down the interest rate, so it must agree |
| II | Both Utilities: rent per roll, no houses ($) | 3.69 | 3.69 | match |  |
| II | Both Utilities: value at the start ($) | 229 | 229 | match |  |
| II | Both Utilities: rent per roll, hotels ($) | 3.69 | 3.69 | match |  |
| II | Both Utilities: value at the end ($) | 61 | 61 | match |  |
