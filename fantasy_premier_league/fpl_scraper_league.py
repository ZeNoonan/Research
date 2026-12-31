import time
from pathlib import Path

import pandas as pd
import requests
import streamlit as st
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Fill these two in. Both are in the web address on the FPL site:
#   LEAGUE_ID   fantasy.premierleague.com/leagues/<this number>/standings/c
#   MY_TEAM_ID  fantasy.premierleague.com/entry/<this number>/event/17
LEAGUE_ID = None
MY_TEAM_ID = None

# where to dump the csvs
OUT = Path(__file__).parent / 'data' / '2026-27'
OUT.mkdir(parents=True, exist_ok=True)

API = 'https://fantasy.premierleague.com/api/'
PAUSE = 0.1             # seconds between calls, to go easy on the API

if not LEAGUE_ID or not MY_TEAM_ID:
    st.error('Fill in LEAGUE_ID and MY_TEAM_ID at the top of fpl_scraper_league.py first.')
    st.stop()

# One connection for every call; a call that times out, is dropped or comes
# back 429/5xx is tried again, waiting longer each time.
session = requests.Session()
retries = Retry(total=6, backoff_factor=1,
                status_forcelist=[429, 500, 502, 503, 504], allowed_methods=['GET'])
session.mount('https://', HTTPAdapter(max_retries=retries))
session.mount('http://', HTTPAdapter(max_retries=retries))


def get_json(path):
    response = session.get(API + path, timeout=(10, 30))
    response.raise_for_status()
    time.sleep(PAUSE)
    return response.json()


# player names and clubs, written the same way as in all_gws.csv
data = get_json('bootstrap-static/')
clubs = {t['id']: t['name'] for t in data['teams']}
positions = {1: 'GK', 2: 'DF', 3: 'MD', 4: 'FW'}
players = {p['id']: {'full_name': (p['first_name'] + '_' + p['second_name']).lower(),
                     'team': clubs[p['team']],
                     'Position': positions.get(p['element_type'])}
           for p in data['elements']}

# the league table comes 50 teams to a page
teams = []
page = 1
while True:
    league = get_json(f'leagues-classic/{LEAGUE_ID}/standings/?page_standings={page}')
    for t in league['standings']['results']:
        teams.append({'entry': t['entry'], 'team_name': t['entry_name'],
                      'manager': t['player_name'], 'rank': t['rank'],
                      'last_rank': t['last_rank'], 'total': t['total']})
    if not league['standings']['has_next']:
        break
    page += 1

in_league = MY_TEAM_ID in [t['entry'] for t in teams]
if not in_league:
    me = get_json(f'entry/{MY_TEAM_ID}/')
    teams.append({'entry': MY_TEAM_ID, 'team_name': me['name'],
                  'manager': me['player_first_name'] + ' ' + me['player_last_name'],
                  'total': me['summary_overall_points']})
for t in teams:
    t['is_me'] = t['entry'] == MY_TEAM_ID

# Everything is collected before anything is written, so a failed run never
# leaves a file with teams missing.
gameweeks, picks, transfers = [], [], []
progress = st.progress(0.0, text='Downloading teams')
for n, t in enumerate(teams, 1):
    who = {'entry': t['entry'], 'team_name': t['team_name'], 'is_me': t['is_me']}
    history = get_json(f"entry/{t['entry']}/history/")
    chips = {c['event']: c['name'] for c in history['chips']}

    # only the gameweeks this team has played, so a late starter is fine
    for gw in history['current']:
        gw = dict(gw)
        gw_no = gw.pop('event')
        gameweeks.append({**who, 'round': gw_no, 'chip': chips.get(gw_no, ''), **gw})
        squad = get_json(f"entry/{t['entry']}/event/{gw_no}/picks/")
        for p in squad['picks']:
            picks.append({**who, 'round': gw_no, 'element': p['element'],
                          **players[p['element']], 'slot': p['position'],
                          'multiplier': p['multiplier'],
                          'is_captain': p['is_captain'],
                          'is_vice_captain': p['is_vice_captain']})

    for m in get_json(f"entry/{t['entry']}/transfers/"):
        transfers.append({**who, 'round': m['event'], 'time': m['time'],
                          'element_in': m['element_in'],
                          'in_name': players[m['element_in']]['full_name'],
                          'in_cost': m['element_in_cost'] / 10,
                          'element_out': m['element_out'],
                          'out_name': players[m['element_out']]['full_name'],
                          'out_cost': m['element_out_cost'] / 10})
    progress.progress(n / len(teams), text=f'{n} of {len(teams)} teams')

gameweeks = pd.DataFrame(gameweeks)
for col in ('bank', 'value'):       # the API gives these in tenths of a million
    gameweeks[col] = gameweeks[col] / 10

pd.DataFrame(teams).to_csv(OUT / 'league_teams.csv', index=False)
gameweeks.to_csv(OUT / 'league_gameweeks.csv', index=False)
pd.DataFrame(picks).to_csv(OUT / 'league_picks.csv', index=False)
pd.DataFrame(transfers).to_csv(OUT / 'league_transfers.csv', index=False)

st.success(f"{league['league']['name']}: {len(teams)} teams saved to {OUT}")
if not in_league:
    st.warning('Your team is not in this league, so it was added on the end.')
st.dataframe(pd.DataFrame(teams))
