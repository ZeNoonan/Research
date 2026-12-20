"""Read the bank's CSV exports and stitch overlapping downloads into one history.

Each download reaches back only so far: 24 months until late 2026, and since
then a default range that differs between the accounts (about 4 months for the
current account and 7 weeks for the Visa in Dec 2026) and may change again. So
every download starts on a different day. Rather than treat any one download as
"the data", keep every export you ever download, unchanged, in one folder. Each
time the app runs this module rebuilds a single continuous history from all of
them:

- each file is recognised as Visa or current account from its column headings,
  so the file names don't matter (see EXPORT_COLUMNS);
- overlapping downloads are combined without double counting, however far back
  each one reaches (see stitch);
- coverage_gaps and daily_balance_check show whether the result is complete,
  and download_by when the next download is due to keep it that way;
- an export identical to one downloaded before it is marked (see
  load_exports), and stale_repeat says when that means the bank served an old
  export again.
"""

import hashlib
import re
from datetime import datetime
from pathlib import Path

import pandas as pd

VISA = 'Visa'
CURRENT_ACCOUNT = 'Current_Account'
DESCRIBED_AS = {VISA: 'a Visa export', CURRENT_ACCOUNT: 'a current account export'}

# Each column the app reads -> the headings the bank has given it. A file is recognised as an
# account's export when it has a heading for every one of that account's columns, matched ignoring
# case and spacing (the bank puts a space before most of them). If the bank renames a column, its
# files are skipped and the exports table says which heading is missing: add the new one here.
EXPORT_COLUMNS = {
    VISA: {'Date': ['Processed'], 'Description': ['Description'],
           'cash_out': ['Paid out'], 'cash_in': ['Paid in']},
    CURRENT_ACCOUNT: {'Date': ['Posted Transactions Date'],
                      'Description': ['Description1', 'Description'],   # just Description since Dec 2026
                      'cash_out': ['Debit Amount'], 'cash_in': ['Credit Amount'],
                      'Current_acc_Balance': ['Balance']},
}
# Read where there is one: since Dec 2026 the Visa export lists pending transactions, with no type
TRANSACTION_TYPE = 'Transaction Type'


def to_number(values):
    """'5,276.83' -> 5276.83; blank -> NaN."""
    return pd.to_numeric(values.astype(str).str.replace(',', '', regex=False).str.strip(), errors='coerce')


def to_date(values):
    """'05/12/2026' -> 5 Dec 2026, and '05/12/26' too (the current account since Dec 2026).

    Always day first. Anything else raises ValueError, so the file is skipped
    and listed as such rather than read with a guessed date.
    """
    text = values.astype(str).str.strip()
    dates = pd.to_datetime(text, format='%d/%m/%Y', errors='coerce')
    two_digit_year = dates.isna()
    dates[two_digit_year] = pd.to_datetime(text[two_digit_year], format='%d/%m/%y', errors='coerce')
    if dates.isna().any():
        raise ValueError(f"can't read the date {text[dates.isna()].iloc[0]!r}")
    return dates


def heading(name):
    """' Paid Out ' -> 'paid out'."""
    return ' '.join(str(name).split()).lower()


def recognise(headings):
    """Which account's export has these column headings.

    Returns (account, {heading as it is in the file: column name in the app}).
    Raises ValueError, saying why, when they fit neither account, or both.
    """
    present = {heading(name): name for name in headings}
    fits, nearest = [], None
    for account, columns in EXPORT_COLUMNS.items():
        found, missing = {}, []
        for column, names in columns.items():
            name = next((present[heading(n)] for n in names if heading(n) in present), None)
            if name is None:
                missing.append(' or '.join(names))
            else:
                found[name] = column
        if not missing:
            if heading(TRANSACTION_TYPE) in present:
                found[present[heading(TRANSACTION_TYPE)]] = 'type'
            fits.append((account, found))
        elif len(found) > len(missing) and (nearest is None or len(missing) < len(nearest[1])):
            nearest = account, missing
    if len(fits) == 1:
        return fits[0]
    if fits:
        raise ValueError('has the columns of both a Visa and a current account export')
    if nearest:
        account, missing = nearest
        raise ValueError(f"looks like {DESCRIBED_AS[account]} but has "
                         + ' and '.join(f'no {names} column' for names in missing))
    raise ValueError('not a Visa or current account export')


def read_export(path):
    """Read one export file.

    Returns (account, transactions): the account, recognised from the column
    headings, and its transactions in the order they happened, oldest first,
    with numeric cash_in / cash_out (blank = 0) and, for the current account, a
    numeric Current_acc_Balance (blank where the bank printed none). Raises
    ValueError, saying why, for a file that isn't an export the app can read.

    Rows that move no money are left out (see drop_money_less_rows), and so are
    pending Visa transactions, counted in transactions.attrs['pending']. Since
    Dec 2026 the Visa export lists those too, with no Transaction Type, but the
    balance the bank shows leaves them out. A later download has each one once
    it is processed, dated then, sometimes for a different amount.
    """
    account, columns = recognise(pd.read_csv(path, nrows=0).columns)
    df = pd.read_csv(path, dtype=str)[list(columns)].rename(columns=columns)
    df['Date'] = to_date(df['Date'])
    df['cash_in'] = to_number(df['cash_in']).fillna(0)
    df['cash_out'] = to_number(df['cash_out']).fillna(0)
    if 'Current_acc_Balance' in df:
        df['Current_acc_Balance'] = to_number(df['Current_acc_Balance'])

    df = in_date_order(df)   # from the whole file: the order is plainest with every row in it
    pending = pd.Series(False, index=df.index)
    if account == VISA and 'type' in df:
        pending = df['type'].fillna('').str.strip() == ''
    df = drop_money_less_rows(df[~pending].drop(columns='type', errors='ignore')).reset_index(drop=True)
    df.attrs['pending'] = int(pending.sum())
    return account, df


def in_date_order(df):
    """The rows oldest first, and each day's rows in the order they happened.

    Exports have come in three orders. The current account's listed everything
    oldest first until Dec 2026; since then it lists the days newest first but
    each day's rows oldest first, with the day's closing balance on its last
    row. The Visa's lists everything newest first. So where there are balances,
    each day's rows are kept in whichever order agrees with them, and otherwise
    a newest-first file is turned round whole.
    """
    as_listed = df.sort_values('Date', kind='stable')
    turned = df.iloc[::-1].sort_values('Date', kind='stable')
    if 'Current_acc_Balance' in df:
        agree_as_listed, agree_turned = balances_agree(as_listed), balances_agree(turned)
        if agree_as_listed != agree_turned:
            return as_listed if agree_as_listed > agree_turned else turned
    newest_first = len(df) > 1 and df['Date'].iloc[0] > df['Date'].iloc[-1]
    return turned if newest_first else as_listed


def balances_agree(df):
    """How many of the bank's printed balances follow from the one before and the rows in between.

    In the right order, balance less the running total of amounts comes to the
    same figure (the opening balance) on every row the bank printed one on.
    """
    opening = df['Current_acc_Balance'] - (df['cash_in'] - df['cash_out']).cumsum()
    return int((opening.dropna().diff().abs() < 0.005).sum())


def drop_money_less_rows(df):
    """Leave out rows with nothing paid in or out, keeping any balance printed on them.

    Since Dec 2026 the current account export gives a transaction's extra lines
    of description (a direct debit's mandate reference, an ATM's location and
    time) rows of their own, with 0.00. The old layout had them in Description2
    and Description3, which the app never read. Notes such as 'Interest Rate'
    come the same way. Such a row often carries the day's balance, and since it
    moves no money, that is the balance after the row before it, which gets it.
    `df` must be in date order.
    """
    money = (df['cash_in'] != 0) | (df['cash_out'] != 0)
    if 'Current_acc_Balance' in df:
        # Each row that moves money, with the money-less rows after it on the same day
        after_each = [df['Date'], money.cumsum()]
        df = df.assign(Current_acc_Balance=df.groupby(after_each)['Current_acc_Balance'].transform('last'))
    return df[money]


def downloaded_at(path, last_date=pd.NaT):
    """When an export was made.

    The bank names each export after the minute it was made
    (Transaction_Export_28.09.2026_17.13.csv). Until Dec 2026 current account
    names carried the right time but some other date - downloads made on 28 Sep,
    2 Nov and 16 Nov 2026 were named 01.08.2026, 01.10.2026 and 01.10.2026 - so
    a name dated before the file's own last transaction, which can't be when it
    was downloaded, gives way to the file's modified time.
    """
    match = re.search(r'(\d{2})\.(\d{2})\.(\d{4})_(\d{2})\.(\d{2})', path.name)
    if match:
        day, month, year, hour, minute = map(int, match.groups())
        named = datetime(year, month, day, hour, minute)
        if pd.isna(last_date) or named.date() >= last_date.date():
            return named
    return datetime.fromtimestamp(path.stat().st_mtime)


def load_exports(folder):
    """Read every CSV in `folder`.

    Returns (exports, files):
      exports  {account: [transactions, ...]}, each list oldest first: by the
               last day each export covers, then by when what it holds was made
      files    one row per CSV, in that order: what it was recognised as (or
               why it was skipped), the dates it covers, the pending
               transactions left out and, in Same as, the first export
               downloaded that is identical to it (line endings aside), where
               that's another one. Files with no transactions come first, so
               none is ever taken for the newest export.

    The current account export made at 21:03 on 15 Dec 2026 was the one made on
    8 Dec, byte for byte, though the day the downloads started on had been
    moving on with each weekday: the bank evidently served the old export again
    (see stale_repeat). Browsers also save a second click as "... (1).csv".
    Either way the copy holds what its original did when that was made, so it
    goes with its original. Put by its own download time, it would count as
    newer than any export made in between that ends on the same day, and
    stitch would take that day from the copy, losing what came in after the
    original was made. Empty exports aren't matched up.
    """
    found = []
    for path in sorted(Path(folder).glob('*.csv')):
        try:
            account, df = read_export(path)
            label = account
        except (pd.errors.EmptyDataError, pd.errors.ParserError, ValueError) as error:
            df, label = None, f'skipped: {error}'
        has_rows = df is not None and not df.empty
        found.append({
            'File': path.name,
            'Account': label,
            'Rows': 0 if df is None else len(df),
            'Pending': 0 if df is None else df.attrs.get('pending', 0),
            'First date': df['Date'].min() if has_rows else pd.NaT,
            'Last date': df['Date'].max() if has_rows else pd.NaT,
            'Downloaded': downloaded_at(path, df['Date'].max() if has_rows else pd.NaT),
            'transactions': df,
            # The whole file, pending transactions and all: a Visa export with nothing newly processed
            # but new pending purchases is a fresh one
            'content': hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest() if has_rows else None,
        })

    files = pd.DataFrame(found, columns=['File', 'Account', 'Rows', 'Pending', 'First date', 'Last date',
                                         'Downloaded', 'transactions', 'content'])
    files[['First date', 'Last date']] = files[['First date', 'Last date']].apply(pd.to_datetime)
    by_download = files.sort_values(['Downloaded', 'File'])
    first = by_download.groupby(['Account', 'content'])['File'].transform('first')
    files['Same as'] = first.where(first != by_download['File'])
    made = files['Same as'].map(files.set_index('File')['Downloaded']).fillna(files['Downloaded'])
    order = files.assign(made=made).sort_values(['Last date', 'made', 'Downloaded', 'File'], na_position='first').index
    files = files.loc[order].reset_index(drop=True)
    exports = {account: files.loc[files['Account'] == account, 'transactions'].tolist()
               for account in EXPORT_COLUMNS}
    return exports, files.drop(columns=['transactions', 'content'])


def stitch(downloads):
    """Combine overlapping downloads of one account into one history, each transaction once.

    `downloads` is a list of DataFrames from read_export, oldest download first.

    A download lists the days from its first transaction to its last as the bank
    had them when it was made, except that its first and last days can each be
    incomplete:

    - the last because the download caught it part-way through: one made at
      lunchtime is missing that afternoon;
    - the first because the bank's date range needn't start at the beginning of
      the day the app goes by. The 5 Dec 2026 Visa download started part-way
      through 19 Oct: it had some of the purchases processed that day, but not
      eight that the 17 Nov download had, all made a few days before. The
      bank's range evidently goes by when a purchase was made, not by the
      processed date the app uses.

    So each day is taken whole from the newest download that has it with a day
    to spare on either side, and failing that from the newest that has it at
    all. Older downloads fill in what newer ones don't reach, including the
    newer ones' first days.

    Nothing is matched row by row, so a day that genuinely holds two identical
    transactions (two 4.50 coffees in the same cafe) keeps both, and when the
    bank revises a transaction the newest version is the one used. Revisions
    happen: a download made the evening a transaction is processed can list it
    provisionally. The 16 Nov 2026 Visa download had 'TESCO STORES nnnn' where
    the next day's had 'TESCO STORES   nnnn', and the 15 Mar 2026 one had twenty
    purchases dated 12-15 Mar that every later download dates 16 Mar. Matching
    rows across downloads, as this used to, counts those twice.

    This relies on each download overlapping the one before by more than the
    few days the bank may still revise (download_by says when the next is due).
    If one ever didn't, the app's balance checks would show it.
    """
    downloads = [df for df in downloads if not df.empty] or downloads
    days = pd.Index(pd.concat([df['Date'] for df in downloads]).unique())
    reaches, inside = pd.Series(-1, index=days), pd.Series(-1, index=days)
    for number, df in enumerate(downloads):   # oldest first, so each newer one takes over
        first, last = df['Date'].min(), df['Date'].max()
        reaches[(days >= first) & (days <= last)] = number
        inside[(days > first) & (days < last)] = number
    source = inside.where(inside >= 0, reaches)
    taken = [df[df['Date'].map(source) == number] for number, df in enumerate(downloads)]
    # A stable sort keeps each day in its download's own order, so a day's last row is its latest
    return pd.concat(taken, ignore_index=True).sort_values('Date', kind='stable', ignore_index=True)


def coverage_gaps(files):
    """Stretches no download covers, as (last covered date, next covered date) pairs.

    `files` is the load_exports table for one account. Coverage is judged from
    each file's first and last transaction, so a short gap can simply be a few
    days with no transactions; a long one means a download is missing.
    """
    gaps = []
    covered_to = None
    for first, last in files.dropna(subset=['First date']).sort_values('First date')[['First date', 'Last date']].itertuples(index=False):
        if covered_to is not None and first > covered_to + pd.Timedelta(days=1):
            gaps.append((covered_to, first))
        covered_to = last if covered_to is None else max(covered_to, last)
    return gaps


def stale_repeat(files, days=3):
    """Whether an account's latest download is an old export the bank served again.

    `files` is the load_exports table for one account. Returns the rows of its
    latest download and of the earlier export it repeats, or None.

    That is taken to be so when every export of the account downloaded on its
    latest download day is identical (Same as) to one downloaded on an
    earlier day, and the account's transactions end more than `days` days
    before that day. Identical takes in pending card transactions, so a Visa
    export made after a weekend with new pending purchases isn't taken for
    the old one. A repeat alone isn't enough: the bank doesn't process
    transactions at weekends, so Saturday's export can be Friday evening's
    again (5 Dec 2026's was), and a second export the same day may simply
    have nothing new in it. An account nothing has gone through for longer
    than that, as the current account sometimes goes over a week, looks the
    same, so the app's warning allows for it.
    """
    if files.empty or 'Same as' not in files:
        return None
    day = files['Downloaded'].max().normalize()
    that_day = files[files['Downloaded'] >= day]
    # Same as names the first export with the same transactions: when every one of that day's has one,
    # none of them is the first, so each repeats an export from an earlier day
    if that_day['Same as'].isna().any() or not files['Last date'].max() < day - pd.Timedelta(days=days):
        return None
    latest = that_day.loc[that_day['Downloaded'].idxmax()]
    return latest, files.loc[files['File'] == latest['Same as']].iloc[0]


def download_by(files, overlap_days=14):
    """The day by which each account needs downloading again.

    The bank's default date range has changed before and differs between the
    accounts, so it isn't assumed: it is measured from each account's latest
    download, as how many days before the day it was made its first transaction
    was. A next download with the same range overlaps the last by `overlap_days`
    only if it is made by the account's last date plus that reach, less
    `overlap_days`. Any later, set an earlier start date in the bank's form.

    `files` is the load_exports table. Returns one row per account in it, with
    Reach (days), Last date and Due. An export that repeats an earlier one
    (Same as) is left out: made later than what it holds, it would overstate
    the reach.
    """
    if 'Same as' in files:
        files = files[files['Same as'].isna()]
    due = {}
    for account in EXPORT_COLUMNS:
        account_files = files[files['Account'] == account].dropna(subset=['First date'])
        if account_files.empty:
            continue
        latest = account_files.sort_values(['Last date', 'Downloaded']).iloc[-1]
        reach = pd.Timestamp(latest['Downloaded']).normalize() - latest['First date']
        last_date = account_files['Last date'].max()
        due[account] = {'Reach': reach.days, 'Last date': last_date,
                        'Due': last_date + reach - pd.Timedelta(days=overlap_days)}
    return pd.DataFrame.from_dict(due, orient='index', columns=['Reach', 'Last date', 'Due'])


def daily_balance_check(transactions, opening_balance):
    """Re-add the current account from the opening balance and compare with the
    bank's own Balance at the end of every day.

    One row per day: the day's movement, the balance worked out from the
    opening balance plus every transaction so far, the last balance the bank
    printed that day, and the difference. A transaction missing from the
    stitched history, or counted twice, shows as a difference from that day on.
    """
    daily = transactions.groupby('Date').agg(movement=('amount', 'sum'),
                                             bank_balance=('Current_acc_Balance', 'last'))
    daily['calculated_balance'] = opening_balance + daily['movement'].cumsum()
    daily['difference'] = (daily['bank_balance'] - daily['calculated_balance']).round(2)
    return daily
