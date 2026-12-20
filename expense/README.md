# Expense: cash flow from bank exports

A Streamlit app (`finance_cash.py`) that reads the CSV exports from the bank for a
Visa card and a current account. It:

- codes each transaction from a mapping spreadsheet and keyword rules;
- reconciles both accounts to their balances;
- shows monthly cash movement by category, with a drill-down and charts.

Since each export only reaches back so far, the app works from **a fixed start
date**, so the opening balances stop moving. Every export ever downloaded is
kept, and the app rebuilds one continuous history from all of them.

```bash
pip install -r requirements.txt
streamlit run finance_cash.py
pytest test_finance.py            # stitching, telling the accounts apart, checks, the app end to end
```

The tests never read your own Finance folder: they point the app's
`FINANCE_DATA_DIR` setting at one that doesn't exist, so it uses the sample data.
Run them with the Python the app runs in, so they test your Streamlit version.

When your own Finance folder isn't found, the app shows the made-up data in
`sample_data/` instead, and says so at the top, so it runs anywhere.

| File | What it is |
|---|---|
| `finance_cash.py` | the app |
| `bank_exports.py` | reads the exports, works out which account each is, stitches the overlapping downloads together, and runs the coverage and balance checks |
| `generate_sample_data.py` | writes `sample_data/`: three years of made-up transactions, saved as eight overlapping downloads in the bank's CSV layouts (the latest pair the way the bank has made them since Dec 2026), plus a coding mapping, keyword rules and config |
| `test_finance.py` | pytest suite |

## Your data folder

Nothing personal goes in this repo. It is **public** (GitHub Pages), and
`.gitignore` blocks CSVs, spreadsheets, `finance_config.json` and
`keyword_rules.json` everywhere except `sample_data/`, whose shops and places
are made up or chains found all over. The app reads your data from
`Documents/Finance` in your home folder, `C:/Users/<you>/Documents/Finance`
(`MY_DATA_DIR` at the top of the script):

```
Finance/
├── exports/              every Transaction_Export_*.csv you download, Visa and current account
│                         together. The app tells them apart by their columns.
│                         Never edit or delete them.
├── coding_mapping.xlsx   unchanged: Sheet1 Description -> Coding, Sheet2 Coding -> Alt_Coding
├── keyword_rules.json    text -> Coding, for whatever the mapping doesn't code
└── finance_config.json   start date, opening balances at that date, the Visa balance at each Visa download
```

`finance_config.json` (copy `sample_data/finance_config.json` and edit it):

```json
{
  "start_date": "2024-09-28",
  "opening_balances": {
    "Visa": 0.00,
    "Current_Account": 0.00
  },
  "visa_balances": [
    {"file": "Transaction_Export_28.09.2026_17.13.csv", "balance": 0.00},
    {"file": "Transaction_Export_16.11.2026_20.05.csv", "balance": 0.00, "note": "anything you like"}
  ]
}
```

`start_date` and `opening_balances` are set once and never touched again.
`visa_balances` gets an entry every time you download the Visa export: the
balance the bank shows then (leaving out pending transactions, and negative
when you owe it), with that export's file name (the `.csv` Windows hides can
be left off). Add one each visit. The app checks the latest one against the
history rebuilt from the Visa exports, and shows it next to the one before,
each against the Visa exports you had at the time. Only the latest decides:
when it agrees, the history as it stands is complete, so an earlier balance
that doesn't (typed in wrong, or short of something a later download filled
in) is shown with its difference but isn't an error. The bank's balance can
also leave out the transactions it processed that day, though the download
already lists them (see below), so a balance that agrees with the history up
to the day before the download is accepted too, and a note under the table
says so. Those transactions are counted all the same, and the next balance
includes them. When the newest Visa export has no balance yet, and isn't
identical to one that has, the app shows the line to paste and where, except
for an old export the bank served again: today's balance wouldn't match it.
A `note` is ignored.

`keyword_rules.json` codes whatever Sheet1 of `coding_mapping.xlsx` doesn't.
Each rule is a text and a coding: a description containing the text, in any
case, gets that coding. The first rule that matches wins, so put a longer,
more particular text before a shorter one it contains:

```json
{
  "tesco": "Groceries",
  "golf club": "Golf",
  "club": "Social"
}
```

The rules are kept here, not in the script, because they name the people and
places you pay, and the repo is public. Copy `sample_data/keyword_rules.json`
to start a file; without one, only the mapping codes, and the app says so.

## A fixed starting point

### The problem

Each export reaches back only so far from the day you download it: 24 months
until late 2026, and since then, by default, about 4 months for the current
account and 7 weeks for the Visa. That may change again. So the first date
moves every visit. The opening balances would have to move with it, and they
are the one number you can't read off the export.

### The fix: freeze the downloads, not the dates

An export you have already downloaded never changes. Keep every one, and
history the bank no longer shows is still on your disk. The app reads all of
them and keeps each transaction once, from the fixed start date onwards. The
opening balances at that date never change, because the transactions after it
never change.

You don't need to plan date ranges when you download, beyond making each one
overlap the last, and the app tells you when the next download is due for that.
Wherever downloads overlap, the newest one is used.

### One-time setup

1. **Gather every export you still have** into `Finance/exports/`, old ones
   included. Your script mentions exports from 1 Dec 2025 (current account) and
   19 Jan 2026 (Visa). Those were run when the bank still allowed earlier start
   dates, so they hold days the bank won't give you any more. The **Bank Exports
   Used** table shows how far back each file goes.
2. **Pick the start date.** It can't be earlier than the first date *both*
   accounts' exports cover; the app warns if it is. If you can, make it the
   day after a Visa statement date, so the Visa opening balance is printed on a
   statement.
3. **Set the opening balances**, as at the *start* of that day (before its
   transactions). Put in your best guess, run the app, then:
   - **Current account:** the bank prints a running balance, so if the guess is
     wrong the app shows the opening balance the bank's figures imply. Copy
     that in.
   - **Visa:** there's no balance column. Add the balance the bank shows today
     to `visa_balances`, against the Visa export you've just downloaded; if the
     reconciliation fails, it shows the opening balance that would make it
     agree. Once the coverage checks are clean, that is the opening balance.
     Copy it in. If the download lists transactions processed that same day,
     it gives a second figure, for a balance that leaves them out: so far the
     bank's always has (see "What the bank changed in Dec 2026"). A statement
     balance at the start date does the same job.
4. Never change them again. From now on, every run proves the history is
   complete, because the fixed opening balance plus every transaction has to
   land on the balances the bank shows you: each day's for the current
   account, the latest one in `visa_balances` for the Visa.

### Each visit to the bank

1. Download both exports. The bank's default date range is fine if it reaches
   back at least a couple of weeks before the last date of your previous
   download, because the bank can still revise its last few days. Under
   **Bank Exports Used** the app says the date to download by for that to
   hold. If you're later, move the start date in the bank's form back. The
   app warns about any gap.
2. Drop them in `Finance/exports/` as they are. Don't rename them, edit them or
   delete the old ones. You don't need to know which is which (see below).
3. Add the Visa balance the bank shows to `visa_balances` in
   `finance_config.json`, with the new Visa export's file name. The app shows
   the exact line to paste.
4. Run the app and check: no warnings under **Bank Exports Used**, and three ✅
   under **Reconciliation**.

The date to download by isn't worked out from a fixed range: the bank's default
has changed before and differs between the accounts. The app measures how far
back each account's latest export reached, from the day you downloaded it to
its first transaction, and allows that much again, less two weeks of overlap.
With the defaults of Dec 2026 that means downloading about once a month (the
Visa sets the pace). Miss it and nothing is lost as long as you widen the date
range in the bank's form to cover the gap.

### Which file is which

The bank names each export `Transaction_Export_<date>_<time>.csv`, the time
being when you downloaded it. If you download both in the same minute they can
get the same name, and your browser saves the second as `... (1).csv`:

```
Transaction_Export_05.12.2026_17.35.csv
Transaction_Export_05.12.2026_17.35 (1).csv
```

The names, which one you downloaded first and the date ranges don't show
which account is which, and the app doesn't rely on any of them. It reads each
file's column headings, which differ between the two:

| Account | Columns the app looks for |
|---|---|
| Current account | Posted Transactions Date, Description1 or Description, Debit Amount, Credit Amount, Balance |
| Visa | Processed, Description, Paid out, Paid in |

Only the current account has a Balance or a Posted Transactions Date, and only
the Visa has Processed or Paid out, so the two can't be confused. Headings are
matched ignoring case and spacing.

The **Account** column under **Bank Exports Used** shows what each file was
read as. A file that fits neither layout is never guessed at: it is listed as
skipped, with a warning, and the Account column says why, such as which
column it lacks or which date it couldn't read. If the bank renames a column,
that is what you'll see: add the new name to `EXPORT_COLUMNS` in
`bank_exports.py`. Saving the same export twice does no harm: it is counted
once. Test 6 runs your 5 Dec 2026 pair downloaded in either order, in the old
layouts and the new, and with one export saved twice; tests 5 and 17 cover
files that are neither.

The **Downloaded** column comes from the file name too, with one exception.
Until Dec 2026 current account names carried the right time but not always the
right date: exports made on 28 Sep, 2 Nov and 16 Nov 2026 were named
01.08.2026, 01.10.2026 and 01.10.2026. A name dated before the file's own last
transaction can't be when it was downloaded, so the app uses the file's
modified time instead (test 7).

**Back up `Finance/exports/`** (OneDrive or similar). It is now the only copy of
anything older than the bank will still give you.

### What the bank changed in Dec 2026

Found in the Dec 2026 downloads, and all handled:

- **The current account export has a new layout.** One `Description` column
  instead of `Description1` to `Description3`; two-digit years (`05/12/26`);
  no thousands commas; days listed newest first but each day's rows oldest
  first, with the day's closing balance on its last row (and sometimes a
  balance after an earlier row too). A direct debit's mandate reference, or
  an ATM's location and time, comes on a row of its own with 0.00, as do notes
  such as "Interest Rate". The app drops those rows after moving any balance
  on them to the transaction before, and puts each day's rows in the order
  that agrees with the bank's balances. Its descriptions match the old
  `Description1` exactly, so the coding mapping still works (test 15).
- **The Visa export lists pending transactions**, with a blank Transaction
  Type. The balance the bank shows leaves them out, so the app does too, and
  the **Pending** column counts them. A later download has each one once it is
  processed (test 16).
- **An evening Visa download can list that day's processed transactions
  before the balance the bank shows includes them.** The bank processes card
  transactions on weekdays. The download made at 20:53 on 7 Dec 2026 listed
  13 processed that day and the one at 21:03 on 15 Dec listed 10, and each
  balance was short of exactly those. Every earlier download with a balance
  was made before that day's processing, so whether this is new can't be
  told. The app accepts a balance that agrees with the history up to the day
  before the download, as well as one that agrees with all of it, and notes
  it under the latest (tests 21 and 22).
- **Shorter default ranges** (about 4 months and 7 weeks), and the Visa range
  starts part-way through its first processed day (see the next section).
  Every Visa export since 4 Dec 2026 has had exactly 250 transactions, so its
  range may be the latest 250 rather than a number of weeks: the more you
  spend, the less it covers. The date to download by is measured from the
  latest export, so after a busy spell, such as Christmas, download sooner.
- **Both names are dated the day you download**, so the two exports made in
  the same minute get the same name.
- **The bank can serve an old export again.** The current account export
  made at 21:03 on 15 Dec 2026 was the one made on 8 Dec, byte for byte, so
  the current account stopped at 8 Dec. When every export of an account made
  on its latest download day is identical to one downloaded on an earlier
  day, and the account ends more than 3 days before that day, the app says
  so. When that account is the one behind, this replaces the warning that the
  accounts end apart (test 23). Download it again; if the same comes back,
  set the dates in the bank's form. A repeat alone proves nothing: the bank
  processes nothing at weekends, so Saturday 5 Dec's export was Friday
  evening's again. And the current account can go over a week with nothing
  going through it, which looks just the same. A Visa export listing new
  pending purchases isn't identical, so it isn't taken for the old one
  (test 26).

  A copy holds what its original did, so the app files it with the original
  rather than by when it was downloaded. Otherwise it would count as newer
  than any export made in between, and the stitching would take their last
  day from the copy, losing whatever came in after the original was made,
  with every balance check still passing. Copies are also left out of the
  date to download by, and no Visa balance is asked for an old export, or
  for a copy of one that has a balance (tests 23 and 25).

### How the stitching works (`bank_exports.stitch`)

A download lists every day from its first transaction to its last as the bank
had them when you downloaded it, except that its first and last days can be
incomplete. So each day is taken whole from the newest download that covers it
with a day to spare on either side, and failing that from the newest that
covers it at all. Older downloads fill in the days no newer one reaches,
including the newer ones' first days. Nothing is matched row by row, which
matters because:

- **The bank revises recent transactions.** A download made the evening a
  purchase is processed can list it provisionally. The 15 Mar 2026 Visa
  download had twenty purchases dated 12-15 Mar that every later download
  dates 16 Mar, and the 16 Nov one spaced a shop's name differently from the
  next day's. Matching rows across downloads, as the app first did, counted
  those twice. Now only the newest download's version is used.
- **A day can hold two identical transactions**, such as two €4.50 coffees in
  the same café (the sample data has 170 such rows). Both are kept.
- **A download catches its last day part-way through.** One made at lunchtime
  is missing that afternoon; the next download covers that day and replaces
  it.
- **A download can start part-way through its first day.** The Visa range goes
  by when a purchase was made, the app by when it was processed. The 5 Dec 2026
  Visa download started part-way through 19 Oct: it had some of the purchases
  processed that day, but not eight that the 17 Nov download had, made a few
  days earlier. Taking 19 Oct from the newer download, as the app first did,
  lost them, and the Visa balance check failed. Now that day comes from the
  17 Nov download, which has it in full.

This relies on each download reaching back a couple of weeks before the last
date of the one before, over the days the bank may still have been revising.
The app says when the next download is due for that. If it ever failed, the
balance checks would show it.

Tests 1 to 4 and 18 check the stitching, test 1 against the full generated
history: stitching all eight sample downloads rebuilds it exactly, row for row
and in order. The latest sample pair is made the way the bank has made them
since Dec 2026, so test 1 also checks the new layouts and a Visa download that
starts part-way through a day.

### Other ways of doing it

- **A master spreadsheet you paste new rows into.** It's the same idea done by
  hand, and it's easy to paste a day twice or miss a partial one. Keeping the
  raw downloads means the record is exactly what the bank gave you, and the app
  can always rebuild from it.
- **Downloading only "since last time".** Don't: a download that starts where
  the last one ended can't replace that one's last few days, which the bank
  may since have revised, so a revised purchase would count twice. An overlap
  lets the newer download replace them, and completes the previous download's
  partial last day.

## Checks the app runs

| Check | Catches |
|---|---|
| Exports table | a file that isn't a Visa or current account export, or that the bank has changed (skipped, listed, and the Account column says why); the pending Visa transactions left out of each file |
| Start date covered | exports that don't reach back to the start date, so the opening balance can't hold |
| Coverage gaps | a stretch no download covers (you left it too long and didn't widen the date range) |
| End dates line up | Visa and current account downloaded on different days, with their transactions ending more than 3 days apart, so the last months only have one account. Downloaded the same day, it's only a note: an account can just have had nothing through it (test 28) |
| Repeated export | an account whose exports made on its latest download day are all identical to ones made on earlier days, ending more than 3 days before it: the bank most likely served the old export again, so that account stops short. Shown in place of the end-dates warning when it explains it; copies are filed with their originals and left out of the date to download by |
| Download by | the date the next downloads are due, from how far back the latest ones reached, so the default range still overlaps by two weeks |
| Sum preservation + row count | the coding merge duplicating rows |
| Reconciliation, per account | opening + transactions ≠ closing, for each account separately so errors can't cancel out; Visa at its latest balance in `visa_balances` |
| Latest Visa balance | the latest balance in `visa_balances`, against the history rebuilt from the Visa exports there were at that download, shown with the one before; when it disagrees, the error names the last download that agreed and points out a missing minus sign. An earlier balance that disagrees isn't an error once a later one agrees. A balance without the transactions processed on the day of the download, which the download lists, agrees too, with a note saying so |
| Daily current account balance | the bank prints a balance every day; the first day that disagrees is where a transaction is missing or doubled |
| `finance_config.json` | not valid JSON, or a `visa_balances` entry with no matching Visa export, no balance or a duplicate: says which and why, instead of a traceback |
| `keyword_rules.json` | not valid JSON, not saved as UTF-8, or not text -> Coding: says which, instead of a traceback. Missing: a note that only the mapping codes (test 29) |

## Review notes on the original script

Found by running it on the sample data.

**Fixed**

1. **Balance with thousand separators crashed it.** Commas were stripped from
   Debit/Credit but not from Balance, so `"3,129.53"` stayed text and the
   closing balance sum raised `TypeError`. Your exports evidently don't put
   commas in Balance, or you'd have seen this; the fix makes it safe either way.
2. **The monthly table left out uncoded transactions.** `pivot_table` drops rows
   with a blank Coding, so Net Cash Movement and every Closing Balance in that
   table missed whatever wasn't coded yet. On the sample data the final Closing
   Balance was €12,676.00 out: exactly the 94 uncoded rows. They now appear as an
   `Uncoded` row, and the table ties to the reconciliation (tested).
3. **No common start date.** Visa and current account came from separate files
   with their own windows, and nothing tied their dates together. From the file
   names in the script, the Visa data ran to 28 Sep 2026 but the current account
   only to 1 Aug 2026, so Aug and Sep 2026 had Visa spending and no current
   account. Both accounts are now trimmed to the same start date, and the app
   warns if their end dates differ, unless both were downloaded the same day.
4. **Closing balance row.** The script took the first row after sorting by date
   descending. If the bank prints a balance on several rows in a day, that sort
   doesn't preserve their order, so it could pick a mid-day balance. Now it uses
   the last balance the bank printed, in the file's own order.
5. **The reconciliation only checked the net of both accounts**, where an error
   in one could hide behind the other. It is now per account, plus the daily
   current account check.
6. **Table and chart widths.** Current Streamlit deprecates
   `use_container_width=True`, but its replacement, `width='stretch'`, crashes
   older versions: 1.45 raises `TypeError: 'str' object cannot be interpreted
   as an integer`. Both versions already default to full width (faceted charts
   to their natural width), so the tables and charts now pass neither. Tested
   on Streamlit 1.45.1 and 1.67.
7. Sheet2 was read twice; once is enough. A row-count check now sits next to
   the sum-preservation test.
8. **A red '-0' in the monthly tables** (found on real data). Amounts that
   cancel out, like a Visa repayment and its receipt in one category, can sum
   to a speck of rounding such as -0.00000000000006 rather than 0, which the
   tables showed as a red -0 (or 0). Anything under half a cent now shows as a
   dash, and anything else that would round to 0, like a 30c charge, to the
   cent. The drill-down's total no longer shows €-0.00 either (test 24).
9. **The keyword rules were in the script**, in a public repo, naming family
   and the places you go, and the sample data used some of the same places.
   The rules are now in `keyword_rules.json` in your Finance folder (test 29),
   with three slips fixed: a rule that added nothing, a typo, and two
   spellings of one coding. The sample data's shops and places are made up or
   chains found all over.

**Not changed (your call)**

- **Keyword rules match anywhere in the description**, and the first match
  wins. The sample's `'car'` codes `HALLMARK CARDS` as Car, and would do the
  same to anything containing "card", "scar" or "Carrolls". `'gas'` is just as
  loose ("Vegas", "gastro"). Matching whole words
  (`re.search(rf'\b{re.escape(k)}\b', desc)`) would fix that but could stop
  some intended matches, so check the drill-down after any change.
- **The expense charts treat every category except 'Salary' / 'Salary (Income)'
  as spending, and take `.abs()`**. So other income (Child Benefit in the
  sample, refunds) and transfers (Visa repayments, Revolut top-ups) show up as
  spend bars. Adding those codings next to `'Salary (Income)', 'Salary'` where
  `expense_df` and `expense_categories_ordered_filtered` are built would take
  them out.
- `get_close_matches` is imported but not used.
