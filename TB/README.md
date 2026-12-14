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
| Parent | The parent company. Charges the other two management fees. |
| Studio | The animation studio. Has outside clients, and recharges ProdCo for production work at cost plus 10%. |
| ProdCo | The production company. Capitalises everything the Studio charges into production WIP. |

To keep the focus on intercompany, the trial balances hold little else. No
intercompany charge has been settled yet, so each one also sits in the IC
current accounts (1900); only the Studio, which has outside clients, has any
cash. There is no share capital and no opening balance: every company starts
the year with nothing, so its net assets equal its profit for the year.

## How the accounts are set up

1. **IC accounts are for IC only.** Group and third-party activity never share
   an account. IC has its own codes, the same in every company.
2. **Every IC line carries a counterparty.** That tells you which pair is out,
   not just that the group is out. It also lets you consolidate any sub-group,
   by eliminating only the pairs inside it.
3. **The mirror is obvious from the code.** On the balance sheet, every
   company uses the same IC current account (1900), so it is its own mirror:
   A's balance with B must be exactly minus B's balance with A. On the P&L,
   income and expense share their last three digits: 4910 and 7910 for
   management fees, 4920 and 7920 for production services.
4. **Every IC account belongs to a family, and every family has its own
   differences account** (9901, 9903 and 9904). With one per family, a P&L mismatch
   and its balance sheet twin can't cancel each other out.

`data/account_map.csv` holds all of this, and everything else reads it.

## The two layers

| Layer | What it eliminates | Effect on group profit |
|---|---|---|
| L1 Plain IC | Current account and management fees | None, if both sides agree |
| L2 Capitalised IC | The Studio's charges that ProdCo capitalised | Takes out the markup (100) |

L2 is the one that breaks simple pair matching. When ProdCo capitalises the
Studio's charge, the other side of the Studio's IC income is an asset, not an
expense. So L2 takes out the IC income and the capitalised charge, then puts
back the Studio's own cost (1,100 ÷ 1.10 = 1,000) as the group's WIP, with a
matching credit to own work capitalised.

Group profit is 1,200: the companies' own profits of 1,300, less the Studio's
100 markup sitting in ProdCo's WIP. Group net assets are 1,200 too, as every
company started the year with nothing.

## The thirteen checks

| # | Check | What it catches |
|---|---|---|
| 1–3 | Each company's TB balances | A TB that doesn't add up to zero |
| 4 | IC pairs out of balance | Which pair is out, and in which family: the monthly rec |
| 5–7 | Each IC differences account is zero | Mismatches, one family at a time |
| 8 | Every IC account is zero after eliminations | An IC line nobody eliminated |
| 9–10 | L1 doesn't change group profit or net assets | One company booked a different amount, or coded its side elsewhere |
| 11 | L2 takes out exactly the markup | Markup left in the asset, or taken out twice |
| 12 | Every elimination layer balances | A one-legged elimination |
| 13 | The consolidated TB balances | Anything that fell through |

Check 8 matters most in the workbook, whose elimination lines are fixed when
it is built: a new IC line typed into a TB has no elimination until the
workbook is rebuilt. `consolidate.py` reverses every IC line it finds, so
there check 8 guards the code.

## Try it

On the web page, each problem is a button above the tabs; *Reset* puts the
numbers back. In the workbook, make the changes on the Company TBs tab, and put
the numbers back after each one.

1. **Both sides booked, but differently.** ProdCo books its management fee at
   54, not 60: set E17 to 54 and E15 to -54. ProdCo still balances and group
   profit doesn't move, but checks 4, 5, 6, 9 and 10 fail. Look at 9901 and
   9903: they are out by 6 in opposite directions. A single differences
   account would have shown zero.
2. **Cash in transit.** The Studio pays Parent its 120 management fee on 31
   December, and Parent hasn't booked it yet: set E7 to 80 and E8 to 0.
   Checks 4 and 5 fail, and 9901 holds 120. That 120 is real money in
   transit, so it needs a consolidation entry to cash, not a write-off.
3. **One side mis-coded.** ProdCo puts the management fee in Staff costs: set
   B17 to 5000 and clear D17. Group profit falls to 1,140, because a
   one-sided error reaches the group numbers. Checks 4, 6, 9 and 10 still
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

On the Consolidation tab, each pair of companies has its own colour (Parent
and Studio, Parent and ProdCo, Studio and ProdCo) in the company columns, so
you can see both sides of each transaction side by side. The aggregate and
the elimination layers stay uncoloured. Where an account holds more than one
pair, such as the IC current account, a row for each pair sits under its
total, with that pair's share of the aggregate and the eliminations. The split by pair is the page's own (the engine's `by_pair`);
`consolidate.py` and the workbook don't have it.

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
  line and layer total, the IC matrix and pair check, and the thirteen checks;
- **the workbook:** its inputs match `data/`, and every value the spreadsheet
  computed matches;
- **the three problems above,** run through `consolidate.py`;
- **the web page:** its inputs match `data/`, its three problems are the
  ones above, it is `template.html` rebuilt, and every link in it leads to a
  file in the repo. Then its own script, run under Node with nothing else
  from the page, has to give every figure the CSVs are held to: on the
  example, and on each problem as the page sets it, failing exactly the
  checks expected. Its split by pair, behind the Consolidation tab's colours,
  has to match the test's own, worked out line by line, and add up to the
  consolidation.

`--self-test` plants twenty-six faults in a copy of the outputs, the workbook
and the page, and confirms each one is caught. They include the markup left in
WIP, a dropped elimination, opposite errors that cancel in a grand total, a
workbook saved with no computed values, a page whose script never
eliminates the capitalised charge, and one that never says which pair a
difference came from.

## What this leaves out

Share capital and the investments it eliminates against, IC loans and
interest, FX, IC leases under IFRS 16, dividends, and the markup running
through amortisation once the production is finished. Each adds a line or a
layer, but the pattern is the same: flag it, give it a mirror, give it a
differences account.
