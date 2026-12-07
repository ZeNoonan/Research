"""Tests for the export stitching and for finance_cash.py end to end on sample data.

Checks:
  1. stitching every sample download rebuilds the generated history exactly,
     row for row and in order
  2. two identical transactions on one day are both kept
  3. a download that caught its last day part-way through is completed by the
     next download
  4. a transaction the bank revises between downloads (re-dated, or its
     description re-spaced) counts once, as the newest download has it
  5. exports are recognised from their header, whatever the file is called;
     "6,941.59" amounts and balances become numbers; a newest-first file is
     put in date order; anything else is skipped
  6. the current account and Visa exports downloaded in the same minute (the
     second saved as "... (1).csv") are told apart by their columns, whichever
     came first and however far back each reaches; the same export saved
     twice counts once
  7. a current account export named with the wrong date gets its download
     time from the file instead
  8. a stretch no download covers is reported
  9. the daily balance check pins a missing transaction to its day
 10. the app runs on the sample data with every check passing, and the monthly
     table ties to the reconciliation (uncoded transactions included)
 11. the app warns when the exports don't reach back to the start date
 12. a mistyped Visa balance is pinned to its download, even when the latest
     balance agrees
 13. until the newest Visa export has a balance, the app shows the line to
     paste, and reconciles Visa at the latest balance it has
 14. a finance_config.json that isn't valid JSON gets a readable error, not a
     traceback

Run:  pytest test_finance.py
"""

import json
import os
import shutil
from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import bank_exports
import generate_sample_data

HERE = Path(__file__).resolve().parent
KEY = ['Date', 'Description', 'cash_in', 'cash_out']   # what the tests compare stitched rows on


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
    for account, downloads in [('Visa', generate_sample_data.VISA_DOWNLOADS),
                               ('Current_Account', generate_sample_data.CURRENT_ACCOUNT_DOWNLOADS)]:
        stitched = bank_exports.stitch(exports[account])
        # What the downloads between them hold: everything from the oldest one's
        # first day up to the moment the newest one was made
        full = history[account]
        newest = generate_sample_data.downloaded_rows(full, downloads[-1])
        first_day = files.loc[files['Account'] == account, 'First date'].min()
        expected = pd.concat([full[(full['Date'] >= first_day) & (full['Date'] < newest['Date'].min())], newest])

        pd.testing.assert_frame_equal(stitched[KEY].astype({'Description': object}).reset_index(drop=True),
                                      expected[KEY].astype({'Description': object}).reset_index(drop=True),
                                      check_dtype=False)
        assert files.loc[files['Account'] == account, 'Rows'].sum() > len(stitched)   # the overlaps were real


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
    older = transactions([('2026-03-10', 'BROWNES DELI', 4.20), ('2026-03-14', 'LIDL', 12.0),
                          ('2026-03-15', 'TESCO STORES 3245', 30.0)])
    newer = transactions([('2026-03-14', 'LIDL', 12.0), ('2026-03-16', 'TESCO STORES   3245', 30.0)])
    stitched = bank_exports.stitch([older, newer])
    assert stitched['Description'].tolist() == ['BROWNES DELI', 'LIDL', 'TESCO STORES   3245']
    assert stitched['Date'].tolist() == pd.to_datetime(['2026-03-10', '2026-03-14', '2026-03-16']).tolist()


def test_read_export_recognises_files_and_parses_amounts(tmp_path):
    (tmp_path / 'current.csv').write_text(
        'Posted Account, Posted Transactions Date, Description1, Debit Amount, Credit Amount,Balance\n'
        '1,25/12/2025,ACME LTD SALARY,,"6,941.59","8,000.00"\n'
        '1,24/12/2025,TESCO,"1,058.41",,"1,058.41"\n')   # newest first
    (tmp_path / 'visa.csv').write_text(
        'Card, Processed, Description, Paid out, Paid in\n'
        '1,02/01/2026,NETFLIX.COM,17.99,\n'
        '1,03/01/2026,PAYMENT RECEIVED THANK YOU,,"1,200.00"\n')
    (tmp_path / 'something_else.csv').write_text('a,b\n1,2\n')

    account, current = bank_exports.read_export(tmp_path / 'current.csv')
    assert account == bank_exports.CURRENT_ACCOUNT
    assert current['Description'].tolist() == ['TESCO', 'ACME LTD SALARY']   # flipped to date order
    assert current['cash_in'].tolist() == [0, 6941.59]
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


@pytest.mark.parametrize('downloads', [
    [('Current_Account', 4), ('Visa', 3)],
    [('Visa', 4), ('Current_Account', 3)],
    [('Current_Account', 4), ('Current_Account', 4), ('Visa', 3)],
], ids=['current-account-first', 'visa-first', 'current-account-twice'])
def test_same_minute_downloads_are_told_apart(tmp_path, downloads):
    # Downloaded one after another at 17:35 on 5 Dec 2026, as (account, months back). The bank
    # gives each the same name, so the first is Transaction_Export_05.12.2026_17.35.csv and the
    # browser saves the next as "... (1).csv": the names say nothing about which account is which
    downloaded_at = datetime(2026, 12, 5, 17, 35)
    history = generate_sample_data.simulate_history(end=downloaded_at.date())
    written = {}
    for account, months in downloads:
        since = pd.Timestamp(downloaded_at.date()) - pd.DateOffset(months=months)
        written[account] = history[account][history[account]['Date'] >= since]
        generate_sample_data.write_export(written[account], account, downloaded_at, tmp_path)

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
    # Current account names carry the right time but not always the right date: an export made at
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
        'Visa agrees with every balance in visa_balances (4)',
        "Current account agrees with the bank's balance at the end of all 307 days"]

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


def test_app_pins_a_mistyped_visa_balance_to_its_download(tmp_path):
    app_dir = copy_app(tmp_path)
    config = json.loads(config_file(app_dir).read_text())
    config['visa_balances'][2]['balance'] *= -1   # 28 Sep 2026's balance typed in without its minus sign
    config_file(app_dir).write_text(json.dumps(config))

    at = run_app(app_dir)
    assert not at.exception
    assert messages(at.error) == [
        'Visa agrees up to the download of 27 May 2026 but disagrees at the download of 28 Sep 2026 17:13: '
        'that balance was typed in wrong, or the exports up to then are missing something']
    assert any('sign flipped' in m.value for m in at.markdown)
    # The latest balance agrees, so only checking every balance in the history catches this one
    assert 'Reconciliation PASSED - Balances match!' in messages(at.success)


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
