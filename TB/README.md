# TB: intercompany consolidation, worked example

How to set up a group's trial balances so that consolidation eliminations
are mechanical, easy to see and easy to check. Three companies that recharge
each other, with invented figures in € thousands.

**Live page: <https://zenoonan.github.io/Research/TB/>**

There are three versions of the same consolidation:

- **`index.html`**, the web page. Change any figure in the trial balances, or
  the markup, and it flows through the IC matrix, the eliminations, the
  consolidation and the checks, worked out in the browser. The three problems
  in *Try it* below are one click each.
- **`ic_consolidation.xlsx`**, a live Excel workbook. Change a blue input and
  it flows through the IC matrix, the eliminations, the consolidation and the
  checks.
- **`consolidate.py`**, the same consolidation in Python, reading CSVs. Every
  change shows up in git, and the checks run as code.

`test_pipeline.py` recomputes all three from the raw CSVs, independently. It
also runs the three problems in *Try it* below, to prove the checks catch
them.

## The rule

Every intercompany account goes to zero on consolidation. Nobody types an
elimination journal. The journals are generated from the company TBs, line by
line and counterparty by counterparty. Whatever won't cancel lands in that
family's IC differences account (what consolidation software calls a plug),
and that account must be zero or explained.

## The group

| Company | What it does |
|---|---|
| Parent | Holds the other two. Charges them management fees, and has lent ProdCo 1,500 at 4%. |
| Studio | The animation studio. Has outside clients, and recharges ProdCo for production work at cost plus 10%. |
| ProdCo | The production company. Capitalises everything the Studio charges into production WIP. |

## How the accounts are set up

1. **IC accounts are for IC only.** Group and third-party activity never share
   an account. IC has its own codes, the same in every company.
2. **Every IC line carries a counterparty.** That tells you which pair is out,
   not just that the group is out. It also lets you consolidate any sub-group,
   by eliminating only the pairs inside it.
3. **The mirror is obvious from the code.** On the balance sheet, every
   company uses the same IC current account (1900) and IC loan account
   (1950), so each is its own mirror: A's balance with B must be exactly minus
   B's balance with A. On the P&L, income and expense share their last three
   digits: 4910 and 7910 for management fees, 4920 and 7920 for production
   services, 4950 and 7950 for interest.
4. **Every IC account belongs to a family, and every family has its own
   differences account** (9901 to 9906). With one per family, a P&L mismatch
   and its balance sheet twin can't cancel each other out.

`data/account_map.csv` holds all of this, and everything else reads it.

## The three layers

| Layer | What it eliminates | Effect on group profit |
|---|---|---|
| L1 Plain IC | Current account, loans, management fees, interest | None, if both sides agree |
| L2 Capitalised IC | The Studio's charges that ProdCo capitalised | Takes out the markup (100) |
| L3 Investments & equity | Parent's investments against the subsidiaries' share capital | None |

L2 is the one that breaks simple pair matching. When ProdCo capitalises the
Studio's charge, the other side of the Studio's IC income is an asset, not an
expense. So L2 takes out the IC income and the capitalised charge, then puts
back the Studio's own cost (1,100 ÷ 1.10 = 1,000) as the group's WIP, with a
matching credit to own work capitalised.

Group profit is 100: the companies' own profits of 200, less the Studio's 100
markup sitting in ProdCo's WIP. Group net assets are 2,100.

## The sixteen checks

| # | Check | What it catches |
|---|---|---|
| 1–3 | Each company's TB balances | A TB that doesn't add up to zero |
| 4 | IC pairs out of balance | Which pair is out, and in which family: the monthly rec |
| 5–9 | Each IC differences account is zero | Mismatches, one family at a time |
| 10 | Goodwill / equity difference is zero | Investment cost not equal to the share capital acquired |
| 11 | Every IC account is zero after eliminations | An IC line nobody eliminated |
| 12–13 | L1 doesn't change group profit or net assets | One company booked a different amount, or coded its side elsewhere |
| 14 | L2 takes out exactly the markup | Markup left in the asset, or taken out twice |
| 15 | Every elimination layer balances | A one-legged elimination |
| 16 | The consolidated TB balances | Anything that fell through |

Check 11 matters most in the workbook, whose elimination lines are fixed when
it is built: a new IC line typed into a TB has no elimination until the
workbook is rebuilt. `consolidate.py` reverses every IC line it finds, so
there check 11 guards the code.

## Try it

On the web page, each problem is a button above the tabs; *Reset* puts the
numbers back. In the workbook, make the changes on the Company TBs tab, and put
the numbers back after each one.

1. **Both sides booked, but differently.** ProdCo books its management fee at
   54, not 60: set E31 to 54 and E26 to -114. ProdCo still balances and group
   profit doesn't move, but checks 4, 5, 7, 12 and 13 fail. Look at 9901 and
   9903: they are out by 6 in opposite directions. A single differences
   account would have shown zero.
2. **Cash in transit.** ProdCo pays the Studio its 100 on 31 December, and the
   Studio hasn't booked it yet: set E23 to 250 and E27 to 0. Checks 4 and 5
   fail, and 9901 holds 100. That 100 is real money in transit, so it needs a
   consolidation entry to cash, not a write-off.
3. **One side mis-coded.** ProdCo puts the management fee in Other operating
   costs: set B31 to 5100 and clear D31. Group profit falls to 40, because a
   one-sided error reaches the group numbers. Checks 4, 7, 12 and 13 still
   catch it, because Parent coded its side correctly. If both sides were
   mis-coded, nothing would. That is why coding has to be controlled at
   source, with each group company set up as a customer and supplier that
   defaults to IC accounts.

`test_pipeline.py` makes the same three changes to `data/company_tbs.csv`,
runs `consolidate.py` on each, and checks that exactly those checks fail and
that group profit comes out as stated.

## Files

| File | What it is |
|---|---|
| `data/account_map.csv` | Every account: IC flag, mirror, family, layer, differences account |
| `data/company_tbs.csv` | The three trial balances (debits +, credits −), with counterparties |
| `data/settings.csv` | The Studio's markup (cost plus 10%) |
| `consolidate.py` | The consolidation in Python, standard library only |
| `output/` | What it publishes: eliminations, consolidation, IC matrix, pair check, checks |
| `build_workbook.py` | Builds `ic_consolidation.xlsx` from `data/` |
| `ic_consolidation.xlsx` | The live workbook |
| `template.html` | The web page, without its data |
| `build_site.py` | Builds `index.html`: `template.html` with `data/` dropped in |
| `index.html` | The web page, served by GitHub Pages |
| `test_pipeline.py` | The independent check |

## Running it

```bash
cd TB
python3 consolidate.py               # writes output/ and prints the checks
python3 test_pipeline.py             # must end "All checks passed"
python3 test_pipeline.py --self-test # must catch every planted fault
```

After changing anything in `data/`:

1. run `python3 consolidate.py`;
2. run `python3 build_workbook.py` (it needs openpyxl:
   `pip install -r requirements.txt`);
3. open the new workbook in Excel and save it, or recalculate it with
   LibreOffice. openpyxl writes formulas without their values, and the test
   checks the values the spreadsheet worked out;
4. run `python3 build_site.py`;
5. run `python3 test_pipeline.py` and `python3 test_pipeline.py --self-test`.

After changing `template.html`, run steps 4 and 5. The page goes live when its
branch is merged: GitHub Pages serves the repo's default branch.

## The web page

`build_site.py` drops `data/` into `template.html` as JSON and writes
`index.html`. The page does the consolidation itself, with a line-for-line
port of `consolidate.py` in JavaScript (the `tb-engine` script), so it needs
no server. It starts from the published example; nothing you change there is
saved, but *Download company_tbs.csv* gives you the trial balances as they
stand, ready for `data/` and `consolidate.py`.

## The independent check

`test_pipeline.py` never imports `consolidate.py`, `build_workbook.py` or
`build_site.py`, and uses only the standard library, plus
[Node](https://nodejs.org) to run the page's script. A check that reuses the
pipeline's code repeats the pipeline's mistakes. So it works by account balance rather than by
journal line. An IC account's consolidated balance is zero by rule. Each
differences account holds the sum of its family's IC balances. L2 puts back
the capitalised charge divided by (1 + markup).

It checks:

- **the inputs:** every account mapped; every IC account with a layer, its
  family's differences account and a mirror in the same family; P&L mirrors
  sharing their last three digits; and every IC line carrying a counterparty
  that is another group company;
- **the published CSVs:** every cell of the consolidation, every elimination
  line and layer total, the IC matrix and pair check, and the sixteen checks;
- **the workbook:** its inputs match `data/`, and every value the spreadsheet
  computed matches;
- **the three problems above,** run through `consolidate.py`;
- **the web page:** its inputs match `data/`, its three problems are the
  ones above, it is `template.html` rebuilt, and every link in it leads to a
  file in the repo. Then its own script, run under Node with nothing else
  from the page, has to give every figure the CSVs are held to: on the
  example, and on each problem as the page sets it, failing exactly the
  checks expected.

`--self-test` plants twenty-four faults in a copy of the outputs, the workbook
and the page, and confirms each one is caught. They include the markup left in
WIP, a dropped elimination, opposite errors that cancel in a grand total, a
workbook saved with no computed values, and a page whose script never
eliminates the share capital.

## What this leaves out

FX, IC leases under IFRS 16, dividends, and the markup running through
amortisation once the production is finished. Each adds a line or a layer,
but the pattern is the same: flag it, give it a mirror, give it a
differences account.
