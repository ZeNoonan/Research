"""Tests for the export stitching and for finance_cash.py end to end on sample data.

Checks:
  1. stitching every sample download rebuilds the generated history exactly,
     row for row and in order - including the latest pair, made the way the
     bank has made them since Dec 2026
  2. two identical transactions on one day are both kept
  3. a download that caught its last day part-way through is completed by the
     next download
  4. a transaction the bank revises between downloads (re-dated, or its
     description re-spaced) counts once, as the newest download has it
  5. exports are recognised from their header, whatever the file is called;
     "5,276.83" amounts and balances become numbers; a newest-first file is
     put in date order; anything else is skipped
  6. the current account and Visa exports downloaded in the same minute (the
     second saved as "... (1).csv") are told apart by their columns, whichever
     came first, however far back each reaches and in either set of layouts;
     the same export saved twice counts once
  7. a current account export named with the wrong date gets its download
     time from the file instead
  8. a stretch no download covers is reported
  9. the daily balance check pins a missing transaction to its day
 10. the app runs on the sample data with every check passing, and the monthly
     table ties to the reconciliation (uncoded transactions included); there
     is no sidebar, and only the latest two Visa balances are shown
 11. the app warns when the exports don't reach back to the start date
 12. the latest Visa balance decides: typed in wrong, it is an error; an
     earlier one typed in wrong, once a later one agrees, is shown but isn't
 13. until the newest Visa export has a balance, the app shows the line to
     paste, and reconciles Visa at the latest balance it has
 14. a finance_config.json that isn't valid JSON gets a readable error, not a
     traceback
 15. the current account layout since Dec 2026: one Description column,
     two-digit years, days newest first with each day's rows oldest first,
     0.00 rows for references and notes, and each day's closing balance kept
 16. pending Visa transactions (no Transaction Type, since Dec 2026) are left
     out and counted
 17. a skipped file says which column it lacks, or which date it can't read
 18. a download that starts part-way through its first day doesn't lose that
     day's other transactions, which an older download has
 19. the date to download by is measured from each account's latest download
 20. a visa_balances file name without the .csv Windows hides is accepted, and
     naming the current account export by mistake gets a pointer to the Visa one
 21. a Visa balance without the transactions processed on the day of the
     download, which the download lists, agrees, with a note saying so; a
     balance at a download with nothing processed that day gets no note
 22. such a balance typed in wrong: the error says what the history comes to
     without that day, the minus-sign hint names the figure, and the opening
     balance hint gives both figures
 23. an old export served again (identical to one downloaded on an earlier
     day, with the account ending days before) is pointed out, in place of
     the warning that the accounts end apart when it is the account behind;
     it doesn't count towards the date to download by, and no Visa balance is
     asked for it, or for a copy of an export that has one. Which is the copy
     goes by download time, not name. A repeat after a weekend, on the same
     day, or alongside a fresh export isn't pointed out
 24. the monthly tables show amounts that cancel out to a speck of rounding as
     a dash, not a red '-0', and a few cents as such, not '-0'; the drill-down
     total shows no '-0.00' either
 25. an old export served again after a newer one ending the same day takes
     nothing from it: the newer one's transactions are kept, and for the Visa
     its balance is still asked for
 26. a Visa export with new pending purchases, and nothing newly processed,
     isn't taken for the old one
 27. an export with no transactions is never taken for the newest, isn't a
     copy of another, and doesn't stop the app when an account has nothing else
 28. accounts ending days apart: a warning when they were downloaded on
     different days, a note when together (one can just be quiet)
 29. the keyword rules come from keyword_rules.json in the data folder, not the
     script: without one, only the mapping codes and the app says so; a text
     in capitals matches, and the first rule that matches wins; a file that
     isn't valid JSON, isn't saved as UTF-8, or isn't text -> Coding gets a
     readable error

Run:  pytest test_finance.py
"""

import json
import os
import re
import shutil
from datetime import datetime

import pandas as pd
import pyarrow as pa
import pytest
from pathlib import Path
from streamlit.testing.v1 import AppTest

import bank_exports
import generate_sample_data

HERE = Path(__file__).resolve().parent
KEY = ['Date', 'Description', 'cash_in', 'cash_out']   # what the tests compare stitched rows on


@pytest.fixture(autouse=True)
def stay_off_real_data(monkeypatch, tmp_path_factory):
    """finance_cash.py reads your own Finance folder when it finds one: point it at one that isn't there."""
    monkeypatch.setenv('FINANCE_DATA_DIR', str(tmp_path_factory.mktemp('no_real_data') / 'Finance'))


def transactions(rows, balances=None):
    """Build a read_export-style DataFrame from (date, description, cash_out) rows."""
    df = pd.DataFrame(rows, columns=['Date', 'Description', 'cash_out'])
    df['Date'] = pd.to_datetime(df['Date'])
    df['cash_in'] = 0.0
    if balances is not None:
        df['Current_acc_Balance'] = balances
    return df


def test_stitched_sample_matches_history(tmp_path):
    history = generate_sample_data.write_sample_data(tmp_path)
    exports, files = bank_exports.load_exports(tmp_path / 'exports')
    for account in ['Visa', 'Current_Account']:
        stitched = bank_exports.stitch(exports[account])
        # What the downloads between them hold: everything from the oldest one's first day up to the
        # moment the newest one was made, which caught its last day part-way through
        full, newest = history[account], exports[account][-1]
        first_day, last_day = files.loc[files['Account'] == account, 'First date'].min(), newest['Date'].max()
        expected = pd.concat([full[(full['Date'] >= first_day) & (full['Date'] < last_day)],
                              newest[newest['Date'] == last_day]])

        pd.testing.assert_frame_equal(stitched[KEY].astype({'Description': object}).reset_index(drop=True),
                                      expected[KEY].astype({'Description': object}).reset_index(drop=True),
                                      check_dtype=False)
        assert files.loc[files['Account'] == account, 'Rows'].sum() > len(stitched)   # the overlaps were real

    # The newest Visa download starts part-way through its first day, so that day comes from an older one
    newest_visa = exports['Visa'][-1]
    first_day = newest_visa['Date'].min()
    assert 0 < (newest_visa['Date'] == first_day).sum() < (history['Visa']['Date'] == first_day).sum()
    assert files['Pending'].tolist()[-1] == len(generate_sample_data.PENDING)


def test_identical_transactions_on_one_day_are_kept():
    day = [('2025-03-01', 'COFFEE ANGEL', 4.50), ('2025-03-01', 'COFFEE ANGEL', 4.50), ('2025-03-01', 'TESCO', 30.0)]
    older = transactions([('2025-02-28', 'LIDL', 12.0)] + day)
    newer = transactions(day + [('2025-03-02', 'ALDI', 20.0)])
    stitched = bank_exports.stitch([older, newer])
    assert (stitched['Description'] == 'COFFEE ANGEL').sum() == 2
    assert stitched['cash_out'].sum() == 12.0 + 4.50 + 4.50 + 30.0 + 20.0


def test_partial_last_day_is_completed_by_next_download():
    lunchtime = transactions([('2025-03-01', 'LIDL', 12.0), ('2025-03-02', 'COFFEE ANGEL', 4.50)],
                             balances=[100.0, 95.50])
    evening = transactions([('2025-03-01', 'LIDL', 12.0), ('2025-03-02', 'COFFEE ANGEL', 4.50),
                            ('2025-03-02', 'COFFEE ANGEL', 4.50), ('2025-03-02', 'TESCO', 30.0)],
                           balances=[100.0, None, None, 61.0])
    stitched = bank_exports.stitch([lunchtime, evening])
    assert stitched['cash_out'].tolist() == [12.0, 4.50, 4.50, 30.0]
    # The lunchtime balance belonged to what was then the day's last row; the later download's copy wins
    assert stitched['Current_acc_Balance'].tolist()[1:] == pytest.approx([float('nan'), float('nan'), 61.0], nan_ok=True)


def test_a_transaction_the_bank_revises_is_counted_once():
    # The 15 Mar download listed a purchase provisionally, on the day it was made; the next one dates
    # it the day it was processed and spaces the shop's name differently. Each day comes whole from
    # the newest download that covers it, and the older one only fills in the days before that
    older = transactions([('2026-03-10', 'THE WILLOW CAFE', 4.20), ('2026-03-14', 'LIDL', 12.0),
                          ('2026-03-15', 'TESCO STORES 3245', 30.0)])
    newer = transactions([('2026-03-14', 'LIDL', 12.0), ('2026-03-16', 'TESCO STORES   3245', 30.0)])
    stitched = bank_exports.stitch([older, newer])
    assert stitched['Description'].tolist() == ['THE WILLOW CAFE', 'LIDL', 'TESCO STORES   3245']
    assert stitched['Date'].tolist() == pd.to_datetime(['2026-03-10', '2026-03-14', '2026-03-16']).tolist()


def test_read_export_recognises_files_and_parses_amounts(tmp_path):
    (tmp_path / 'current.csv').write_text(
        'Posted Account, Posted Transactions Date, Description1, Debit Amount, Credit Amount,Balance\n'
        '1,25/12/2025,ACME LTD SALARY,,"5,276.83","8,000.00"\n'
        '1,24/12/2025,TESCO,"1,058.41",,"1,058.41"\n')   # newest first
    (tmp_path / 'visa.csv').write_text(
        'Card, Processed, Description, Paid out, Paid in\n'
        '1,02/01/2026,NETFLIX.COM,17.99,\n'
        '1,03/01/2026,PAYMENT RECEIVED THANK YOU,,"1,200.00"\n')
    (tmp_path / 'something_else.csv').write_text('a,b\n1,2\n')

    account, current = bank_exports.read_export(tmp_path / 'current.csv')
    assert account == bank_exports.CURRENT_ACCOUNT
    assert current['Description'].tolist() == ['TESCO', 'ACME LTD SALARY']   # flipped to date order
    assert current['cash_in'].tolist() == [0, 5276.83]
    assert current['Current_acc_Balance'].tolist() == [1058.41, 8000.0]
    assert current['Date'].iloc[1] == pd.Timestamp('2025-12-25')

    account, visa = bank_exports.read_export(tmp_path / 'visa.csv')
    assert account == bank_exports.VISA
    assert visa['cash_in'].tolist() == [0, 1200.0]
    assert visa['Date'].iloc[0] == pd.Timestamp('2026-01-02')   # dd/mm, not mm/dd

    exports, files = bank_exports.load_exports(tmp_path)
    assert files.set_index('File')['Account'].to_dict() == {
        'current.csv': 'Current_Account', 'visa.csv': 'Visa',
        'something_else.csv': 'skipped: not a Visa or current account export'}


@pytest.mark.parametrize('layout_2026', [False, True], ids=['layouts-until-nov-2026', 'layouts-since-dec-2026'])
@pytest.mark.parametrize('downloads', [
    [('Current_Account', 4), ('Visa', 3)],
    [('Visa', 4), ('Current_Account', 3)],
    [('Current_Account', 4), ('Current_Account', 4), ('Visa', 3)],
], ids=['current-account-first', 'visa-first', 'current-account-twice'])
def test_same_minute_downloads_are_told_apart(tmp_path, downloads, layout_2026):
    # Downloaded one after another at 17:35 on 5 Dec 2026, as (account, months back). The bank
    # gives each the same name, so the first is Transaction_Export_05.12.2026_17.35.csv and the
    # browser saves the next as "... (1).csv": the names say nothing about which account is which
    downloaded_at = datetime(2026, 12, 5, 17, 35)
    history = generate_sample_data.simulate_history(end=downloaded_at.date())
    written = {}
    for account, months in downloads:
        since = pd.Timestamp(downloaded_at.date()) - pd.DateOffset(months=months)
        written[account] = history[account][history[account]['Date'] >= since]
        generate_sample_data.write_export(written[account], account, downloaded_at, tmp_path, layout_2026=layout_2026)

    exports, files = bank_exports.load_exports(tmp_path)
    names = ['Transaction_Export_05.12.2026_17.35.csv'] + [
        f'Transaction_Export_05.12.2026_17.35 ({copy}).csv' for copy in range(1, len(downloads))]
    assert files.set_index('File')['Account'].to_dict() == dict(zip(names, [account for account, _ in downloads]))
    assert (files['Downloaded'] == downloaded_at).all()   # read from the name, " (1)" or not
    for account, rows in written.items():
        # Each account gets its own transactions and nothing else; a file saved twice counts once
        expected = generate_sample_data.downloaded_rows(rows, downloaded_at)
        pd.testing.assert_frame_equal(bank_exports.stitch(exports[account])[KEY].astype({'Description': object}),
                                      expected[KEY].astype({'Description': object}).reset_index(drop=True),
                                      check_dtype=False)


def test_misdated_current_account_name_gives_way_to_the_file_time(tmp_path):
    # Current account names carried the right time but not always the right date: an export made at
    # 17:13 on 28 Sep 2026 was named 01.08.2026_17.13. A name dated before the file's own last
    # transaction can't be when it was made, so the file's modified time is used instead
    export = ('Posted Account, Posted Transactions Date, Description1, Debit Amount, Credit Amount,Balance\n'
              '1,27/09/2026,TESCO,30.00,,"1,000.00"\n')
    made = datetime(2026, 9, 28, 17, 13)
    misdated = tmp_path / 'Transaction_Export_01.08.2026_17.13.csv'
    dated = tmp_path / 'Transaction_Export_28.09.2026_17.13.csv'
    for path in [misdated, dated]:
        path.write_text(export)
    os.utime(misdated, (made.timestamp(), made.timestamp()))
    later = datetime(2026, 10, 5, 9, 0).timestamp()
    os.utime(dated, (later, later))   # touched since, but a name that can be right is kept

    _, files = bank_exports.load_exports(tmp_path)
    assert files.set_index('File')['Downloaded'].to_dict() == {misdated.name: made, dated.name: made}


def test_coverage_gap_is_reported():
    files = pd.DataFrame({'First date': pd.to_datetime(['2024-01-01', '2024-06-01', '2025-03-01']),
                          'Last date': pd.to_datetime(['2025-12-31', '2026-01-31', '2027-02-28'])})
    assert bank_exports.coverage_gaps(files) == []
    files.loc[2, 'First date'] = pd.Timestamp('2026-03-01')
    assert bank_exports.coverage_gaps(files) == [(pd.Timestamp('2026-01-31'), pd.Timestamp('2026-03-01'))]


def test_daily_balance_check_pins_a_missing_transaction():
    current = transactions([('2025-03-01', 'A', 10.0), ('2025-03-02', 'B', 20.0), ('2025-03-03', 'C', 30.0)],
                           balances=[90.0, 70.0, 40.0])
    current['amount'] = -current['cash_out']
    assert (bank_exports.daily_balance_check(current, 100.0)['difference'] == 0).all()

    missing_b = current.drop(index=1)
    check = bank_exports.daily_balance_check(missing_b, 100.0)
    assert check.loc[check['difference'] != 0].index[0] == pd.Timestamp('2025-03-03')


def run_app(app_dir):
    return AppTest.from_file(str(app_dir / 'finance_cash.py'), default_timeout=120).run()


def messages(elements):
    """Message texts without the leading emoji (older Streamlit keeps it in .value)."""
    return [e.value.removeprefix('✅ ').removeprefix('❌ ') for e in elements]


def copy_app(tmp_path):
    """A copy of the app and its sample data, to change things in."""
    shutil.copy(HERE / 'finance_cash.py', tmp_path)
    shutil.copy(HERE / 'bank_exports.py', tmp_path)
    shutil.copytree(HERE / 'sample_data', tmp_path / 'sample_data')
    return tmp_path


def config_file(app_dir):
    return app_dir / 'sample_data' / 'finance_config.json'


def test_app_on_sample_data():
    at = run_app(HERE)
    assert not at.exception
    assert not at.error
    assert not at.warning
    assert messages(at.success) == [
        'Sum-preservation test passed', 'Reconciliation PASSED - Balances match!',
        'Visa agrees with the latest balance in visa_balances, from the download of 11 Oct 2026 12:30',
        "Current account agrees with the bank's balance at the end of all 307 days"]
    assert not at.sidebar.children   # nothing in the sidebar, so Streamlit doesn't show one
    # The sample's Visa balances include what was processed on the day of each download: no note about it
    assert not at.caption
    assert not any("didn't yet include" in m.value for m in at.markdown)
    visa_table = next(d.value for d in at.dataframe if 'Calculated' in d.value.columns)
    assert visa_table['File'].tolist() == ['Transaction_Export_28.09.2026_17.13.csv',
                                           'Transaction_Export_11.10.2026_12.30 (1).csv']   # the latest two of 4
    # The latest Visa export reached back 49 days, to 23 Aug, and its last date is 11 Oct: 49 - 14 days on
    assert any(m.value.startswith('Download both again by **15 Nov 2026**') and
               'reached back 49 days (Visa) and 119 days (Current account)' in m.value for m in at.info)

    reconciliation = next(d.value for d in at.dataframe if 'Visa' in d.value.index)
    monthly = next(d.value for d in at.dataframe if 'Net Cash Movement' in d.value.index)
    assert 'Uncoded' in monthly.index
    assert monthly.loc['Closing Balance', 'Total'] == pytest.approx(
        reconciliation.loc['Total', 'Expected Closing Balance'])
    assert monthly.loc['Net Cash Movement', 'Total'] == pytest.approx(reconciliation.loc['Total', 'Transactions'])


def test_app_warns_when_exports_dont_reach_start_date(tmp_path):
    app_dir = copy_app(tmp_path)
    # Lose the oldest current account download: the rest only reach back to April 2024
    (app_dir / 'sample_data' / 'exports' / 'Transaction_Export_01.12.2025_10.29.csv').unlink()

    at = run_app(app_dir)
    assert not at.exception
    assert any('Current account exports only go back to 01 Apr 2024' in w.value for w in at.warning)
    assert 'Reconciliation FAILED' in messages(at.error)


def test_app_goes_by_the_latest_visa_balance(tmp_path):
    app_dir = copy_app(tmp_path)
    config = json.loads(config_file(app_dir).read_text())
    config['visa_balances'][-1]['balance'] *= -1   # 11 Oct 2026's balance typed in without its minus sign
    config_file(app_dir).write_text(json.dumps(config))

    at = run_app(app_dir)
    assert not at.exception
    assert messages(at.error) == [
        'Reconciliation FAILED',
        'Visa agrees up to the download of 28 Sep 2026 but disagrees with the latest balance in visa_balances, '
        'from the download of 11 Oct 2026 12:30: that balance was typed in wrong, or the exports up to then '
        'are missing something']
    assert any('sign flipped' in m.value for m in at.markdown)

    # An earlier balance typed in wrong, with a later one that agrees: the history as it stands is
    # complete, so the earlier one is shown with its difference but isn't an error (the user's choice)
    config['visa_balances'][-1]['balance'] *= -1
    config['visa_balances'][2]['balance'] *= -1   # 28 Sep 2026's this time
    config_file(app_dir).write_text(json.dumps(config))

    at = run_app(app_dir)
    assert not at.exception
    assert not at.error
    assert 'Reconciliation PASSED - Balances match!' in messages(at.success)
    visa_table = next(d.value for d in at.dataframe if 'Calculated' in d.value.columns)
    assert visa_table['File'].tolist()[0] == 'Transaction_Export_28.09.2026_17.13.csv'
    assert abs(visa_table['Difference'].iloc[0]) > 1


def test_app_asks_for_the_newest_visa_balance(tmp_path):
    app_dir = copy_app(tmp_path)
    config = json.loads(config_file(app_dir).read_text())
    del config['visa_balances'][-1]   # the 11 Oct 2026 Visa export, its balance not added yet
    config_file(app_dir).write_text(json.dumps(config))

    at = run_app(app_dir)
    assert not at.exception
    assert not at.error
    assert any('Transaction_Export_11.10.2026_12.30 (1).csv' in m.value for m in at.info)
    assert at.code[0].value == ', {"file": "Transaction_Export_11.10.2026_12.30 (1).csv", "balance": ...}'
    # Meanwhile Visa is reconciled at the latest balance there is, 28 Sep 2026's
    reconciliation = next(d.value for d in at.dataframe if 'Visa' in d.value.index)
    assert reconciliation.loc['Visa', 'Actual Closing Balance'] == config['visa_balances'][-1]['balance']
    assert 'Reconciliation PASSED - Balances match!' in messages(at.success)


def test_app_explains_a_config_that_isnt_valid_json(tmp_path):
    app_dir = copy_app(tmp_path)
    text = config_file(app_dir).read_text()
    balance = json.loads(text)['visa_balances'][0]['balance']
    config_file(app_dir).write_text(text.replace(json.dumps(balance), f'{balance:,.2f}'))   # a thousands comma

    at = run_app(app_dir)
    assert not at.exception
    assert messages(at.error)[0].startswith("finance_config.json isn't valid JSON")
    assert f'{balance:,.2f}' in at.code[0].value   # the line it tripped on, shown with a ^ under the spot


def test_current_account_layout_since_dec_2026(tmp_path):
    # Made up, laid out like the real 5 Dec 2026 export. Opening balance 1,900.00. On 1 Dec the
    # bank printed the balance after the first transaction as well as at the end of the day, on
    # the ATM withdrawal's location row; on 4 Dec, on the direct debit's reference row
    (tmp_path / 'current.csv').write_text(
        'Posted Account, Posted Transactions Date, Description, Debit Amount, Credit Amount,Balance,Transaction Type\n'
        '931122-00012345,04/12/26,"D/D ELECTRIC IRELAND",80.00,,,Debit\n'
        '931122-00012345,04/12/26,"IE26120400000001",,0.00,2390.00,Credit\n'
        '931122-00012345,03/12/26,"VISA",300.00,,2470.00,Debit\n'
        '931122-00012345,01/12/26,"Interest Rate",,0.00,,Credit\n'
        '931122-00012345,01/12/26,"Lending @ 9.99%",,0.00,,Credit\n'
        '931122-00012345,01/12/26,"D/D ACME FITNESS",30.00,,1870.00,Debit\n'
        '931122-00012345,01/12/26,"IE26120100000002",,0.00,,Credit\n'
        '931122-00012345,01/12/26,"ACME LTD SALARY",,1000.00,,Credit\n'
        '931122-00012345,01/12/26,"ATM POINT CASH",100.00,,,Debit\n'
        '931122-00012345,01/12/26,"Z99 ZZ99",,0.00,2770.00,Credit\n')

    account, current = bank_exports.read_export(tmp_path / 'current.csv')
    assert account == bank_exports.CURRENT_ACCOUNT
    assert current['Description'].tolist() == ['D/D ACME FITNESS', 'ACME LTD SALARY', 'ATM POINT CASH', 'VISA',
                                               'D/D ELECTRIC IRELAND']   # in the order they happened
    assert current['Date'].dt.strftime('%d %b %Y').tolist() == ['01 Dec 2026'] * 3 + ['03 Dec 2026', '04 Dec 2026']
    assert current['cash_out'].tolist() == [30.0, 0, 100.0, 300.0, 80.0]
    assert current['cash_in'].tolist() == [0, 1000.0, 0, 0, 0]

    current['amount'] = current['cash_in'] - current['cash_out']
    check = bank_exports.daily_balance_check(current, 1900.0)
    assert check['bank_balance'].tolist() == [2770.0, 2470.0, 2390.0]   # each day's closing balance
    assert (check['difference'] == 0).all()


def test_pending_visa_transactions_are_left_out(tmp_path):
    (tmp_path / 'visa.csv').write_text(
        'Masked Card Number, Transaction date/time, Processed, Description, Paid out, Paid in, Posted Currency, '
        'Transaction Type, Category\n'
        '"************4417","17:20, 05/12/2026","05/12/2026","COFFEE ANGEL","4.50","","EUR","","Leisure"\n'
        '"************4417","09:10, 05/12/2026","05/12/2026","TESCO STORES 3245","30.00","","EUR","","Groceries"\n'
        '"************4417","14:57, 04/12/2026","04/12/2026","PAYMENT THANK YOU","","500.00","EUR","Bill Payment",""\n'
        '"************4417","08:55, 03/12/2026","04/12/2026","LIDL IRELAND GMBH","12.00","","EUR","Purchase","Groceries"\n')

    account, visa = bank_exports.read_export(tmp_path / 'visa.csv')
    assert account == bank_exports.VISA
    assert visa['Description'].tolist() == ['LIDL IRELAND GMBH', 'PAYMENT THANK YOU']
    assert visa.attrs['pending'] == 2
    _, files = bank_exports.load_exports(tmp_path)
    assert files[['Rows', 'Pending']].values.tolist() == [[2, 2]]


def test_a_skipped_file_says_why(tmp_path):
    (tmp_path / 'renamed.csv').write_text(
        'Posted Account, Posted Transactions Date, Narrative, Debit Amount, Credit Amount,Balance\n'
        '1,01/12/2026,TESCO,30.00,,"1,000.00"\n')
    (tmp_path / 'iso_dates.csv').write_text(
        'Card, Processed, Description, Paid out, Paid in\n'
        '1,2026-12-01,TESCO,30.00,\n')

    _, files = bank_exports.load_exports(tmp_path)
    assert files.set_index('File')['Account'].to_dict() == {
        'renamed.csv': 'skipped: looks like a current account export but has no Description1 or Description column',
        'iso_dates.csv': "skipped: can't read the date '2026-12-01'"}


def test_a_download_starting_part_way_through_a_day():
    # As the 5 Dec 2026 Visa download did, through 19 Oct: it had the purchase processed that day
    # that was made on the 17th, but not the two made on the 15th and 16th. The 17 Nov download
    # has all three, in the middle of its range, so 19 Oct comes from that one
    older = transactions([('2026-10-15', 'THE WILLOW CAFE', 4.20), ('2026-10-19', 'MADE 15 OCT', 7.35),
                          ('2026-10-19', 'MADE 16 OCT', 38.60), ('2026-10-19', 'MADE 17 OCT', 41.20),
                          ('2026-10-20', 'LIDL', 12.0), ('2026-11-16', 'TESCO', 30.0)])
    newer = transactions([('2026-10-19', 'MADE 17 OCT', 41.20), ('2026-10-20', 'LIDL', 12.0),
                          ('2026-11-16', 'TESCO', 30.0), ('2026-12-04', 'ALDI', 20.0)])
    stitched = bank_exports.stitch([older, newer])
    assert stitched['Description'].tolist() == ['THE WILLOW CAFE', 'MADE 15 OCT', 'MADE 16 OCT', 'MADE 17 OCT',
                                                'LIDL', 'TESCO', 'ALDI']


def test_download_by_measures_each_accounts_reach():
    # A 24-month download each on 2 Dec, then the default ranges on 5 Dec 2026: the Visa one reached
    # back 47 days and the current account one 117. Only the latest download of each counts
    files = pd.DataFrame({
        'Account': ['Visa', 'Current_Account', 'Current_Account', 'Visa'],
        'First date': pd.to_datetime(['2024-12-02', '2024-12-02', '2026-08-10', '2026-10-19']),
        'Last date': pd.to_datetime(['2026-12-01', '2026-12-01', '2026-12-04', '2026-12-05']),
        'Downloaded': pd.to_datetime(['2026-12-02 10:00', '2026-12-02 10:00', '2026-12-05 17:35',
                                      '2026-12-05 17:35']),
    })
    due = bank_exports.download_by(files)
    assert due['Reach'].to_dict() == {'Visa': 47, 'Current_Account': 117}
    # So that the next download, reaching back as far, overlaps the last by 14 days
    assert due['Due'].to_dict() == {'Visa': pd.Timestamp('2027-01-07'), 'Current_Account': pd.Timestamp('2027-03-17')}


def test_visa_balance_file_names_as_windows_shows_them(tmp_path):
    # Explorer shows "Transaction_Export_11.10.2026_12.30 (1)", without the .csv, and the current
    # account export made in the same minute is the same name without " (1)"
    app_dir = copy_app(tmp_path)
    config = json.loads(config_file(app_dir).read_text())
    config['visa_balances'][-1]['file'] = 'Transaction_Export_11.10.2026_12.30 (1)'
    config_file(app_dir).write_text(json.dumps(config))

    at = run_app(app_dir)
    assert not at.exception
    assert not at.error
    assert ('Visa agrees with the latest balance in visa_balances, from the download of 11 Oct 2026 12:30'
            in messages(at.success))

    config['visa_balances'][-1]['file'] = 'Transaction_Export_11.10.2026_12.30'
    config_file(app_dir).write_text(json.dumps(config))
    at = run_app(app_dir)
    assert not at.exception
    assert messages(at.error)[0] == (
        "visa_balances entry 4: there's no Visa export called Transaction_Export_11.10.2026_12.30.csv in exports/ "
        "- that's the current account export. Did you mean Transaction_Export_11.10.2026_12.30 (1).csv?")


def without_the_download_day(app_dir, position=-1):
    """The sample config with one Visa balance as the bank shows it when it leaves out what it processed
    that day, and that day's total. The sample Visa downloads of 28 Sep and 11 Oct 2026 each list one
    transaction processed on the day they were made, which their balances in visa_balances include."""
    config = json.loads(config_file(app_dir).read_text())
    entry = config['visa_balances'][position]
    _, download = bank_exports.read_export(app_dir / 'sample_data' / 'exports' / entry['file'])
    day = pd.Timestamp(datetime.strptime(entry['file'][len('Transaction_Export_'):][:10], '%d.%m.%Y'))
    on_the_day = download[download['Date'] == day]
    assert len(on_the_day) == 1
    day_total = (on_the_day['cash_in'] - on_the_day['cash_out']).sum()
    entry['balance'] = round(entry['balance'] - day_total, 2)
    return config, day_total


def test_a_visa_balance_without_the_download_days_transactions(tmp_path):
    # The Visa download made at 21:03 on 15 Dec 2026 listed ten transactions the bank processed that
    # day, but the balance the bank showed didn't include them yet
    app_dir = copy_app(tmp_path)
    config, day_total = without_the_download_day(app_dir)
    before_the_day = config['visa_balances'][-1]['balance']
    config_file(app_dir).write_text(json.dumps(config))

    at = run_app(app_dir)
    assert not at.exception
    assert not at.error
    assert 'Reconciliation PASSED - Balances match!' in messages(at.success)
    assert ('Visa agrees with the latest balance in visa_balances, from the download of 11 Oct 2026 12:30'
            in messages(at.success))
    visa_table = next(d.value for d in at.dataframe if 'Calculated' in d.value.columns)
    assert visa_table['Calculated'].iloc[-1] == pytest.approx(before_the_day)
    reconciliation = next(d.value for d in at.dataframe if 'Visa' in d.value.index)
    assert reconciliation.loc['Visa', 'Expected Closing Balance'] == pytest.approx(before_the_day)
    assert any("11 Oct 2026 12:30, which didn't yet include the transaction processed that day (see below)"
               in m.value for m in at.markdown)
    assert [c.value for c in at.caption] == [
        f"The bank's balance at 11 Oct 2026 12:30 didn't yet include the transaction it processed that day "
        f"({day_total:,.2f}), which the download lists, so Calculated and the reconciliation's Visa row leave it "
        "out too. All Transactions and the monthly tables include it, and the next Visa balance will."]
    # So the monthly tables, which count it, close that much apart from the reconciliation
    monthly = next(d.value for d in at.dataframe if 'Net Cash Movement' in d.value.index)
    assert monthly.loc['Closing Balance', 'Total'] == pytest.approx(
        reconciliation.loc['Total', 'Expected Closing Balance'] + day_total)

    # An earlier balance that left out its day, shown above a latest one that agrees, gets no note:
    # only the latest decides
    shutil.copy(config_file(HERE), config_file(app_dir))   # the latest as it was
    config, _ = without_the_download_day(app_dir, position=2)   # 28 Sep 2026's
    config_file(app_dir).write_text(json.dumps(config))
    at = run_app(app_dir)
    assert not at.exception
    assert not at.error
    visa_table = next(d.value for d in at.dataframe if 'Calculated' in d.value.columns)
    assert visa_table['File'].iloc[0] == 'Transaction_Export_28.09.2026_17.13.csv'
    assert (visa_table['Difference'].abs() < 0.005).all()
    assert not at.caption

    # A balance at a download with nothing processed that day needs no note: 19 Jan 2026's, the first
    config['visa_balances'] = config['visa_balances'][:1]
    config_file(app_dir).write_text(json.dumps(config))
    at = run_app(app_dir)
    assert not at.exception
    assert not at.error
    assert ('Visa agrees with the latest balance in visa_balances, from the download of 19 Jan 2026 10:28'
            in messages(at.success))
    assert not at.caption
    assert not any("didn't yet include" in m.value for m in at.markdown)


def test_a_visa_balance_without_the_download_day_typed_in_wrong(tmp_path):
    app_dir = copy_app(tmp_path)
    config, day_total = without_the_download_day(app_dir)
    latest = config['visa_balances'][-1]
    before_the_day = latest['balance']

    # It agrees with neither figure, and the error says what the history comes to without that day
    latest['balance'] = before_the_day + 10
    config_file(app_dir).write_text(json.dumps(config))
    at = run_app(app_dir)
    assert not at.exception
    assert 'Reconciliation FAILED' in messages(at.error)
    assert any('The download lists the transaction the bank processed that day, which its balance can leave out: '
               f'without it the history comes to {before_the_day:,.2f}.' == m.value for m in at.markdown)
    assert not at.caption

    # Without its minus sign, the hint names the figure it is the flip of
    latest['balance'] = -before_the_day
    config_file(app_dir).write_text(json.dumps(config))
    at = run_app(app_dir)
    assert any(f'That balance is {before_the_day:,.2f} with its sign flipped' in m.value for m in at.markdown)

    # Setting up, with no earlier balance to go by: the opening balance hint gives both figures, the
    # second being the real opening balance
    opening = config['opening_balances']['Visa']
    config['opening_balances']['Visa'] = opening + 5
    config['visa_balances'] = [dict(latest, balance=before_the_day)]
    config_file(app_dir).write_text(json.dumps(config))
    at = run_app(app_dir)
    assert not at.exception
    assert any(f'or €{opening:,.2f} if it leaves out the transaction processed on the day of the download.'
               in m.value for m in at.markdown)

    # Typed in wrong at a download with nothing processed that day: no line about that day
    sample = json.loads(config_file(HERE).read_text())
    first = sample['visa_balances'][0]   # 19 Jan 2026's
    sample['visa_balances'] = [dict(first, balance=first['balance'] + 10)]
    config_file(app_dir).write_text(json.dumps(sample))
    at = run_app(app_dir)
    assert not at.exception
    assert 'Reconciliation FAILED' in messages(at.error)
    assert not any('processed that day' in m.value or 'processed on the day' in m.value for m in at.markdown)


def old_export(copy, original, downloaded, account, ends):
    """The warning about an old export the bank served again."""
    return (f"Transaction_Export_{copy}.csv is identical to Transaction_Export_{original}.csv, downloaded "
            f"{downloaded}, so {account} still ends on {ends}. Unless nothing has gone through it since, the bank "
            "has given you the old export: download it again, and if the same comes back, set the dates in the "
            "bank's form.")


def asks_for_a_visa_balance(at):
    """The Visa export the app asks for a balance for, if any."""
    asked = [re.search(r'when you downloaded (.+?\.csv)', m.value) for m in at.info if 'Add the Visa balance' in m.value]
    return asked[0].group(1) if asked else None


def all_transactions(at):
    return max((d.value for d in at.dataframe if {'Coding', 'source'} <= set(d.value.columns)), key=len)


def without_the_first_day(export):
    """A current account export (2026 layout, days newest first) as the bank would give it a few days
    later with nothing new: its range has moved past the first day."""
    header, *rows = export.read_bytes().splitlines(keepends=True)
    first_day = rows[-1].split(b',')[1]
    kept = [row for row in rows if row.split(b',')[1] != first_day]
    assert 0 < len(kept) < len(rows)
    return header + b''.join(kept)


def test_app_points_out_a_repeated_export(tmp_path):
    # The current account export made at 21:03 on 15 Dec 2026 was the one made on 8 Dec, byte for
    # byte: the bank served the old export again. Here the one made on 11 Oct is the 1 Aug one again
    app_dir = copy_app(tmp_path)
    exports = app_dir / 'sample_data' / 'exports'
    shutil.copy(exports / 'Transaction_Export_01.08.2026_17.09.csv', exports / 'Transaction_Export_11.10.2026_12.30.csv')

    _, files = bank_exports.load_exports(exports)
    assert files.set_index('File')['Same as'].dropna().to_dict() == {
        'Transaction_Export_11.10.2026_12.30.csv': 'Transaction_Export_01.08.2026_17.09.csv'}

    at = run_app(app_dir)
    assert not at.exception
    assert not at.error
    # In place of "Visa runs to 11 Oct 2026 but the current account to 28 Jul 2026 - download both..."
    assert [w.value for w in at.warning] == [
        old_export('11.10.2026_12.30', '01.08.2026_17.09', '01 Aug 2026 17:09', 'the current account', '28 Jul 2026')]
    assert not any('though both were downloaded' in m.value for m in at.info)
    # How far back the current account downloads reach is measured from the 1 Aug one (730 days),
    # not from the copy made later (801)
    assert any('reached back 49 days (Visa) and 730 days (Current account)' in m.value for m in at.info)

    # Downloaded the day after the Visa, it's still the old export that explains why the accounts end
    # apart, so that's all that's said
    (exports / 'Transaction_Export_11.10.2026_12.30.csv').rename(exports / 'Transaction_Export_12.10.2026_09.00.csv')
    at = run_app(app_dir)
    assert not at.exception
    assert [w.value for w in at.warning] == [
        old_export('12.10.2026_09.00', '01.08.2026_17.09', '01 Aug 2026 17:09', 'the current account', '28 Jul 2026')]
    (exports / 'Transaction_Export_12.10.2026_09.00.csv').unlink()

    # Which is the copy goes by when each was downloaded: the names, day first, sort 05.11 before 11.10
    shutil.copy(HERE / 'sample_data' / 'exports' / 'Transaction_Export_11.10.2026_12.30.csv', exports)
    shutil.copy(exports / 'Transaction_Export_11.10.2026_12.30.csv', exports / 'Transaction_Export_05.11.2026_20.00.csv')
    at = run_app(app_dir)
    assert not at.exception
    assert [w.value for w in at.warning] == [
        old_export('05.11.2026_20.00', '11.10.2026_12.30', '11 Oct 2026 12:30', 'the current account', '09 Oct 2026')]

    # The bank doesn't process anything at weekends: downloaded again on Monday morning, the current
    # account, last used on Friday 9 Oct, has nothing new, as Saturday 5 Dec 2026's export hadn't
    (exports / 'Transaction_Export_05.11.2026_20.00.csv').unlink()
    shutil.copy(exports / 'Transaction_Export_11.10.2026_12.30.csv', exports / 'Transaction_Export_12.10.2026_09.00.csv')
    at = run_app(app_dir)
    assert not at.exception
    assert not at.error
    assert not at.warning

    # Downloaded again the same day, or saved twice by the browser: the copies don't count towards the
    # date to download by, and the Visa copy of an export with a balance in visa_balances needs none
    (exports / 'Transaction_Export_12.10.2026_09.00.csv').unlink()
    shutil.copy(exports / 'Transaction_Export_11.10.2026_12.30.csv', exports / 'Transaction_Export_11.10.2026_12.31.csv')
    shutil.copy(exports / 'Transaction_Export_11.10.2026_12.30.csv',
                exports / 'Transaction_Export_11.10.2026_12.30 (2).csv')
    shutil.copy(exports / 'Transaction_Export_11.10.2026_12.30 (1).csv',
                exports / 'Transaction_Export_11.10.2026_12.32.csv')
    at = run_app(app_dir)
    assert not at.exception
    assert not at.error
    assert not at.warning
    assert asks_for_a_visa_balance(at) is None
    assert any('reached back 49 days (Visa) and 119 days (Current account)' in m.value for m in at.info)

    # Thu 15 Oct, more than 3 days after the current account's last transaction: a fresh export, with
    # nothing new at the end, downloaded again and saved twice, and the 11 Oct one served again too.
    # The fresh one shows the account has just been quiet, so nothing is pointed out
    for name in ['11.10.2026_12.31', '11.10.2026_12.30 (2)', '11.10.2026_12.32']:
        (exports / f'Transaction_Export_{name}.csv').unlink()
    fresh = without_the_first_day(exports / 'Transaction_Export_11.10.2026_12.30.csv')
    for name in ['15.10.2026_12.00', '15.10.2026_12.00 (1)', '15.10.2026_12.01']:
        (exports / f'Transaction_Export_{name}.csv').write_bytes(fresh)
    shutil.copy(exports / 'Transaction_Export_11.10.2026_12.30.csv', exports / 'Transaction_Export_15.10.2026_12.05.csv')
    at = run_app(app_dir)
    assert not at.exception
    assert not at.error
    assert not at.warning


def test_app_points_out_an_old_visa_export_ahead_of_the_current_account(tmp_path):
    # The Visa export downloaded on 20 Oct is the 11 Oct one again, with no balance in visa_balances,
    # and the current account's latest download is missing, so it ends on 28 Jul. The Visa repeat is
    # pointed out, and so is the current account being behind, which the repeat doesn't explain. No
    # balance is asked for: today's wouldn't match the old export
    app_dir = copy_app(tmp_path)
    exports = app_dir / 'sample_data' / 'exports'
    config = json.loads(config_file(app_dir).read_text())
    assert config['visa_balances'].pop()['file'] == 'Transaction_Export_11.10.2026_12.30 (1).csv'
    config_file(app_dir).write_text(json.dumps(config))
    shutil.copy(exports / 'Transaction_Export_11.10.2026_12.30 (1).csv', exports / 'Transaction_Export_20.10.2026_10.00.csv')
    (exports / 'Transaction_Export_11.10.2026_12.30.csv').unlink()

    at = run_app(app_dir)
    assert not at.exception
    assert not at.error
    assert [w.value for w in at.warning] == [
        old_export('20.10.2026_10.00', '11.10.2026_12.30 (1)', '11 Oct 2026 12:30', 'the Visa', '11 Oct 2026'),
        'Visa runs to 11 Oct 2026 but the current account to 28 Jul 2026 - download both so the months line up']
    assert asks_for_a_visa_balance(at) is None


def test_an_old_export_served_again_takes_nothing_from_a_newer_one(tmp_path):
    # A is made at 13:00 on 9 Oct. B, made on 11 Oct, ends on the same day but has a transfer that went
    # through that afternoon. At 12:45 the bank serves A again (C). C holds what A did, so B stays the
    # newest: the transfer is kept, though every balance check would pass without it
    app_dir = copy_app(tmp_path)
    exports = app_dir / 'sample_data' / 'exports'
    fresh = exports / 'Transaction_Export_11.10.2026_12.30.csv'
    shutil.copy(fresh, exports / 'Transaction_Export_09.10.2026_13.00.csv')
    header, newest_row, *rows = fresh.read_bytes().splitlines(keepends=True)
    account, day, description, paid_out, _, balance, kind = newest_row.decode().rstrip('\r\n').split(',')
    assert day == '09/10/26' and kind == 'Debit'
    transfer = f'{account},{day},TRANSFER TO SAVINGS,40.00,,{float(balance) - 40:.2f},Debit\r\n'.encode()
    fresh.write_bytes(header + newest_row + transfer + b''.join(rows))
    shutil.copy(exports / 'Transaction_Export_09.10.2026_13.00.csv', exports / 'Transaction_Export_11.10.2026_12.45.csv')

    _, files = bank_exports.load_exports(exports)
    current = files.loc[files['Account'] == bank_exports.CURRENT_ACCOUNT, 'File'].str[len('Transaction_Export_'):]
    assert current.tolist()[-3:] == ['09.10.2026_13.00.csv', '11.10.2026_12.45.csv', '11.10.2026_12.30.csv']
    at = run_app(app_dir)
    assert not at.exception
    assert not at.error
    assert not at.warning
    transactions = all_transactions(at)
    assert ((transactions['Description'] == 'TRANSFER TO SAVINGS') & (transactions['Date'] == '2026-10-09')).sum() == 1

    # The same with the Visa: A, made at 11:45 on 11 Oct, has its balance in visa_balances; B, made at
    # 12:30, has one more purchase processed that day and no balance yet. With C, the old A served again
    # at 12:45, the app still asks for B's balance and keeps the purchase
    visa_b = exports / 'Transaction_Export_11.10.2026_12.30 (1).csv'
    visa_a = exports / 'Transaction_Export_11.10.2026_11.45.csv'
    shutil.copy(visa_b, visa_a)
    config = json.loads(config_file(app_dir).read_text())
    assert config['visa_balances'][-1]['file'] == visa_b.name
    config['visa_balances'][-1]['file'] = visa_a.name
    config_file(app_dir).write_text(json.dumps(config))
    header, *rows = visa_b.read_bytes().splitlines(keepends=True)
    purchase = b'************4417,"11:05, 11/10/2026",11/10/2026,LIDL IRELAND GMBH,25.00,,EUR,Purchase,General\r\n'
    visa_b.write_bytes(header + purchase + b''.join(rows))
    shutil.copy(visa_a, exports / 'Transaction_Export_11.10.2026_12.45 (1).csv')
    at = run_app(app_dir)
    assert not at.exception
    assert not at.error
    assert asks_for_a_visa_balance(at) == visa_b.name
    transactions = all_transactions(at)
    assert ((transactions['Description'] == 'LIDL IRELAND GMBH') & (transactions['Date'] == '2026-10-11')
            & (transactions['cash_out'] == 25.0)).sum() == 1


def test_a_visa_export_with_new_pending_purchases_is_a_fresh_one(tmp_path):
    # Made on Thu 15 Oct, four days after anything was last processed, it lists the same processed
    # transactions as the 11 Oct export but three new pending purchases: not the old export again
    app_dir = copy_app(tmp_path)
    exports = app_dir / 'sample_data' / 'exports'
    header, *rows = (exports / 'Transaction_Export_11.10.2026_12.30 (1).csv').read_bytes().splitlines(keepends=True)
    processed = [row for row in rows if b',EUR,,' not in row]
    assert len(processed) == len(rows) - 2
    pending = [b'************4417,"18:40, 14/10/2026",15/10/2026,LIDL IRELAND GMBH,31.20,,EUR,,General\r\n',
               b'************4417,"12:05, 14/10/2026",15/10/2026,COFFEE ANGEL,4.50,,EUR,,General\r\n',
               b'************4417,"09:15, 13/10/2026",15/10/2026,MAXOL SERVICE STATION,60.00,,EUR,,General\r\n']
    later = exports / 'Transaction_Export_15.10.2026_08.30.csv'
    later.write_bytes(header + b''.join(pending + processed))

    _, files = bank_exports.load_exports(exports)
    row = files.set_index('File').loc[later.name]
    assert row['Pending'] == 3 and pd.isna(row['Same as'])
    at = run_app(app_dir)
    assert not at.exception
    assert not at.error
    assert not at.warning
    assert asks_for_a_visa_balance(at) == later.name   # a balance at a fresh export is a fresh check


def test_exports_without_transactions(tmp_path):
    # A Visa export listing only a pending purchase, made after the newest, isn't taken for the newest
    app_dir = copy_app(tmp_path)
    exports = app_dir / 'sample_data' / 'exports'
    header = (exports / 'Transaction_Export_11.10.2026_12.30 (1).csv').read_bytes().splitlines(keepends=True)[0]
    (exports / 'Transaction_Export_12.10.2026_09.00.csv').write_bytes(
        header + b'************4417,"08:40, 12/10/2026",12/10/2026,COFFEE ANGEL,4.50,,EUR,,General\r\n')
    at = run_app(app_dir)
    assert not at.exception
    assert not at.error
    assert asks_for_a_visa_balance(at) is None

    # Nor do they stop the app when an account has nothing else
    for visa in [path for path in exports.glob('*.csv') if bank_exports.read_export(path)[0] == bank_exports.VISA]:
        visa.write_bytes(visa.read_bytes().splitlines(keepends=True)[0])
    assert not run_app(app_dir).exception

    # Empty exports have no transactions to be identical in: two downloads of a quiet card after a
    # real one aren't taken for copies of each other, nor for the newest
    (tmp_path / 'empty').mkdir()
    (tmp_path / 'empty' / 'Transaction_Export_24.11.2026_10.00.csv').write_text(
        'Card, Processed, Description, Paid out, Paid in\n1,24/11/2026,TESCO,30.00,\n')
    for day in ['01', '08']:
        (tmp_path / 'empty' / f'Transaction_Export_{day}.12.2026_10.00.csv').write_text(
            'Card, Processed, Description, Paid out, Paid in\n')
    _, files = bank_exports.load_exports(tmp_path / 'empty')
    assert files['Account'].tolist() == [bank_exports.VISA] * 3
    assert files['Same as'].isna().all()
    assert files['File'].iloc[-1] == 'Transaction_Export_24.11.2026_10.00.csv'
    assert bank_exports.stale_repeat(files) is None


def test_accounts_ending_apart(tmp_path):
    # Nothing went through the current account after 5 Oct. Downloaded with the Visa on 11 Oct, there's
    # nothing to do, so it's no warning; downloaded the day before, download both
    app_dir = copy_app(tmp_path)
    exports = app_dir / 'sample_data' / 'exports'
    current = exports / 'Transaction_Export_11.10.2026_12.30.csv'
    header, newest_row, *rows = current.read_bytes().splitlines(keepends=True)
    assert newest_row.split(b',')[1] == b'09/10/26' and rows[0].split(b',')[1] == b'05/10/26'
    current.write_bytes(header + b''.join(rows))
    at = run_app(app_dir)
    assert not at.exception
    assert not at.error
    assert not at.warning
    assert [m.value for m in at.info if 'though both' in m.value] == [
        "The current account's transactions end on 05 Oct 2026 and the Visa's on 11 Oct 2026, though both were "
        "downloaded on 11 Oct 2026: nothing has gone through the current account since, unless the bank gave you "
        "an old export."]

    current.rename(exports / 'Transaction_Export_10.10.2026_12.30.csv')
    at = run_app(app_dir)
    assert not at.exception
    assert [w.value for w in at.warning] == [
        'Visa runs to 11 Oct 2026 but the current account to 05 Oct 2026 - download both so the months line up']
    assert not any('though both' in m.value for m in at.info)


def test_stale_repeat_allows_for_weekends_and_quiet_spells():
    def files(*rows):   # (File, Downloaded, Last date, Same as)
        table = pd.DataFrame(rows, columns=['File', 'Downloaded', 'Last date', 'Same as'])
        return table.astype({'Downloaded': 'datetime64[ns]', 'Last date': 'datetime64[ns]'})

    def stale(table):
        repeat = bank_exports.stale_repeat(table)
        return repeat and (repeat[0]['File'], repeat[1]['File'])

    tuesday = ('tue', '2026-12-08 14:14', '2026-12-08', None)
    # Byte for byte the Tuesday before, as the real current account export of 15 Dec 2026 was
    assert stale(files(tuesday, ('next tue', '2026-12-15 21:03', '2026-12-08', 'tue'))) == ('next tue', 'tue')
    # Friday evening's export again on Monday morning is just the weekend; on Tuesday, more than 3
    # days after the last transaction, it's taken to be the old one
    friday = ('fri', '2026-12-04 19:48', '2026-12-04', None)
    assert not stale(files(friday, ('mon', '2026-12-07 09:00', '2026-12-04', 'fri')))
    assert stale(files(friday, ('tue', '2026-12-08 09:00', '2026-12-04', 'fri'))) == ('tue', 'fri')
    # The same day, one fresh export with nothing new at the end shows the account has just been quiet
    assert not stale(files(tuesday, ('fresh', '2026-12-15 21:00', '2026-12-08', None),
                           ('next tue', '2026-12-15 21:03', '2026-12-08', 'tue')))
    # Saved twice on one day
    assert not stale(files(('a', '2026-12-15 21:03', '2026-12-08', None), ('a (1)', '2026-12-15 21:03', '2026-12-08', 'a')))


def shown_cells(frame):
    """A styled st.dataframe as the user sees it: each cell's text, and the cells coloured red."""
    styler = frame.proto.styler
    shown = pa.ipc.open_stream(styler.display_values).read_all().to_pandas()
    shown.index, shown.columns = frame.value.index, frame.value.columns
    red = set()
    for rule in styler.styles.split('}'):
        if 'color: red' in rule:
            red |= {(int(row), int(column)) for row, column in re.findall(rf'#T_{styler.uuid}_row(\d+)_col(\d+)', rule)}
    return shown, red


def test_monthly_tables_show_amounts_that_cancel_out_as_nothing(tmp_path):
    # A Visa repayment and its receipt, both coded Bank/Visa Charges, came to -0.00000000000006 in Feb
    # 2026, not 0, and the monthly tables showed a red '-0'. Here three made-up Visa rows on 15 Sep
    # 2026, coded on their own, come to -0.00000000000000003. Two more, a 30c charge and a 30c refund,
    # would have shown as '-0' and '0'
    app_dir = copy_app(tmp_path)
    mapping = app_dir / 'sample_data' / 'coding_mapping.xlsx'
    sheets = pd.read_excel(mapping, sheet_name=None)
    sheets['Sheet1'] = pd.concat([sheets['Sheet1'], pd.DataFrame({
        'Description': ['ROUNDING TEST', 'SMALL CHARGE TEST', 'SMALL REFUND TEST'],
        'Coding': ['Rounding Test', 'Small Charge Test', 'Small Refund Test']})])
    with pd.ExcelWriter(mapping) as writer:
        for name, sheet in sheets.items():
            sheet.to_excel(writer, sheet_name=name, index=False)
    with open(app_dir / 'sample_data' / 'exports' / 'Transaction_Export_11.10.2026_12.30 (1).csv', 'a') as visa:
        for description, paid_out, paid_in, kind in [
                ('ROUNDING TEST', '0.10', '', 'Purchase'), ('ROUNDING TEST', '0.20', '', 'Purchase'),
                ('ROUNDING TEST', '', '0.30', 'Refund'),
                ('SMALL CHARGE TEST', '0.30', '', 'Purchase'), ('SMALL REFUND TEST', '', '0.30', 'Refund')]:
            visa.write(f'************4417,"12:00, 15/09/2026",15/09/2026,{description},{paid_out},{paid_in},EUR,'
                       f'{kind},General\r\n')

    at = run_app(app_dir)
    assert not at.exception
    assert not at.error
    monthly_tables = [d for d in at.dataframe if 'Net Cash Movement' in d.value.index]
    assert len(monthly_tables) == 2   # by Coding, and by Alt_Coding
    for frame in monthly_tables:
        speck = frame.value.loc['Rounding Test', '2026-09']
        assert speck != 0 and abs(speck) < 1e-12
        shown, red = shown_cells(frame)
        for coding, text, negative in [('Rounding Test', '-', False), ('Small Charge Test', '-0.30', True),
                                       ('Small Refund Test', '0.30', False)]:
            row = list(frame.value.index).index(coding)
            for column in ['2026-09', 'Total']:
                assert shown.loc[coding, column] == text
                assert ((row, list(frame.value.columns).index(column)) in red) == negative
        assert shown.loc['Net Cash Movement'].str.fullmatch(r'-|-?[\d,]+').all()   # euros elsewhere

    # The drill-down's total, too, is no '-0.00'
    pick = next(box for box in at.selectbox if box.label.startswith('Select a category'))
    at = pick.set_value('Rounding Test').run()
    assert not at.exception
    assert '**Rounding Test** - 3 transactions, Total: €0.00' in [m.value for m in at.markdown]


def test_keyword_rules_come_from_the_data_folder(tmp_path):
    # Your rules name family, shops and places, so they're kept with your data, not in the public script
    app_dir = copy_app(tmp_path)
    rules_file = app_dir / 'sample_data' / 'keyword_rules.json'

    def codings(at, description):
        table = all_transactions(at)
        return set(table.loc[table['Description'] == description, 'Coding'].fillna('(uncoded)'))

    # Without the file, only coding_mapping.xlsx codes, and the app says why the rest is uncoded
    rules_file.unlink()
    at = run_app(app_dir)
    assert not at.exception
    assert not at.error
    assert any(m.value.startswith("There's no keyword_rules.json in") for m in at.info)
    assert codings(at, 'LANTERN CAFE') == {'(uncoded)'}
    assert codings(at, 'BOOTS IRELAND') == {'Pharmacy'}

    # A text typed in capitals matches, and the first rule that matches wins
    rules_file.write_text(json.dumps({'LANTERN': 'Coffee Shop', 'cafe': 'Café'}), encoding='utf-8')
    at = run_app(app_dir)
    assert not at.exception
    assert not at.error
    assert not any('keyword_rules.json' in m.value for m in at.info)
    assert codings(at, 'LANTERN CAFE') == {'Coffee Shop'}
    assert codings(at, 'THE WILLOW CAFE') == {'Café'}

    # A file that can't be used gets a readable error, not a traceback
    rules_file.write_text('{"tesco": "Groceries",}', encoding='utf-8')   # a comma after the last rule
    at = run_app(app_dir)
    assert not at.exception
    assert messages(at.error)[0].startswith("keyword_rules.json isn't valid JSON - ")
    assert any(c.value.startswith('{"tesco": "Groceries",}\n') for c in at.code)
    rules_file.write_bytes('{"cafe": "Café"}'.encode('cp1252'))   # saved in the old Windows encoding
    at = run_app(app_dir)
    assert not at.exception
    assert messages(at.error) == [
        "keyword_rules.json isn't saved as UTF-8: open it in an editor and save it again as UTF-8."]
    for wrong in ['[["tesco", "Groceries"]]', '{"tesco": ""}', '{" ": "Groceries"}', '{"tesco": null}']:
        rules_file.write_text(wrong, encoding='utf-8')
        at = run_app(app_dir)
        assert not at.exception
        assert messages(at.error) == ['keyword_rules.json should be {"text": "Coding", ...}, with every text and '
                                      'Coding in quotes and none of them empty'], wrong
