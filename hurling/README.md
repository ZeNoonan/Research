# Hurling — GAA.ie Hurling Team of the Week 2026

A mobile-friendly app covering the **GAA.ie Hurling Team of the Week** and **Hurler of the
Week** for the 2026 championship, and how both lined up with the **2026 PwC All-Stars**.

## 🔗 View the app

**▶ [Open the live table](https://htmlpreview.github.io/?https://github.com/ZeNoonan/Research/blob/claude/hurling-team-of-week-table-gb4eu5/hurling/standalone.html)**

This link renders `standalone.html` (data baked in) through GitHub's HTML-preview proxy, so
it works straight from a phone with no server. The view selector switches between:

- **Teams: grid (player × week)** — pivot/dataframe (jersey number per cell, totals) *(default)*
- **Teams: by week** — full XV for each week
- **Teams: most selected** — leaderboard of appearances
- **Hurler of the Week: by week** — weekly winner + the three nominees
- **Hurler of the Week: nominations grid** — player × week; ★ = won, • = nominated
- **Hurler of the Week: most awards** — leaderboard of winners
- **All-Stars: did the weekly picks predict them?** — the comparison described below

Both grids scroll inside their own pane, so the week headings (with round abbreviations such
as `RD 1`, `PROV-F`, `QTR-F`, `SEMI-F`) and the player column stay pinned while you scroll.
The grids and leaderboards also carry an **All-Star** column: `#15` = on the 2026 All-Star
team at No. 15, `nom` = nominated.

> `standalone.html` is a frozen snapshot — regenerate it with `python3 build_standalone.py`
> (from any folder) after any data change. The live `index.html` always reflects the latest JSON.

## Did the weekly picks predict the All-Stars?
Partly: they were a good guide to who would be **nominated**, but not to who would **win**.
In the 2026 data:

- 14 of the 15 All-Stars and 40 of the 45 nominees had made at least one Team of the Week.
  All 8 players picked three or more times were nominated, but only 3 of them won.
- Players picked in a knockout week (provincial finals, quarter- or semi-finals) won an
  All-Star at about 4× the rate of those picked only in the round robin (31% v 8%). The
  semi-final Team of the Week alone contained 8 of the 15 All-Stars.
- The awards followed the trophy: Limerick turned 12% of the weekly picks into 9 of the 15
  All-Stars, while Cork had the most picks (22%) and got 2.
- Every Hurler of the Week from the provincial finals on became an All-Star; two earlier
  winners (Darragh Fitzgibbon, Diarmuid Stritch) weren't even nominated.

The view computes all of this live from the three data files, so the numbers update if the
data changes. It shows them as stat tiles, stacked bars, a square-per-player chart of each
week's team, the All-Star team with each player's week-by-week record, a county table and a
Hurler of the Week timeline.

## Files
- `index.html` — responsive app (renders from the JSON data files). On a phone, the list
  views collapse into stacked cards; the grids keep their columns and scroll. Filters by
  week/county plus a player search.
- `standalone.html` — self-contained build of `index.html` with all three datasets inlined.
- `build_standalone.py` — regenerates `standalone.html` from `index.html` + the JSON files.
- `data/teams_of_the_week_2026.json` — Team of the Week data store.
- `data/hurlers_of_the_week_2026.json` — Hurler of the Week data store (winner + nominees).
- `data/allstars_2026.json` — 2026 All-Star winners, nominees and Hurler of the Year nominees.

## Viewing on your phone
The page loads its data with `fetch()`, so it must be served over HTTP (it won't load data
from a `file://` path). The simplest route is **GitHub Pages** — once pushed, the page is
available at `…/hurling/index.html`. Locally you can run `python3 -m http.server` inside the
`hurling/` folder and open `http://localhost:8000/`.

## Data model
**Team of the Week** — each week is an object in `weeks[]`:

```json
{
  "id": "ai-shc-qf",
  "label": "All-Ireland SHC Quarter-Finals (21 Jun 2026)",
  "date": "2026-06-21",
  "round": "All-Ireland SHC Quarter-Finals",
  "abbr": "Qtr-F",
  "hurler_of_the_week": { "player": "Brian Hayes", "county": "Cork" },
  "players": [
    { "no": 1, "position": "Goalkeeper", "player": "Éibhear Quilligan", "club": "",
      "county": "Clare", "opponent": "Dublin", "notes": "", "confidence": "confirmed" }
  ]
}
```

Per-player fields: `county`, `opponent` (the team that county played in the round that
earned the selection), `confidence` (`confirmed` or `unconfirmed`), `notes` (free text), and
optional `club`/`source` (`source` is only shown as a link when it is a URL). `abbr` is the
short round label shown above the date in the grid. The standard 1–15 position names are in
the `positions` array at the top of the JSON.

**Hurler of the Week** — each week has the winner (`player`, `county`, `opponent`), a
`nominees` list of `{player, county}`, and an `abbr`. This file is the source of truth for
winners: the team views badge a player as Hurler of the Week by matching the HotW week dated
within two days of the team week, on player **and** county (there are two Brian Hayes —
Cork and Dublin).

**All-Stars** — `winners` (No. 1–15 with `previous` All-Star years), `nominees` (with their
line: goalkeeper, defender, midfielder, forward), `hurler_of_the_year_nominees`,
`top_tier_counties` (the Liam MacCarthy Cup counties) and `season_result` (champions,
runners-up). The All-Stars view treats `Prov-F`, `Qtr-F`, `Semi-F` and `Final` weeks as the
knockout stages.

Keep player spellings identical across all three files (e.g. `Seán Rynne`, `Dónal Burke`,
`Gearóid Hegarty`, `Rob Downey`): the grids and leaderboards group on the exact name + county.
(The All-Stars join also ignores accents and apostrophe styles, as a safety net.)

## Data status
Built from the official GAA.ie graphics (supplied as screenshots), championship weeks only.
Names are transcribed directly from each graphic and every county is confirmed.

- **Team of the Week:** all 8 weeks, 20 Apr to the 6 Jul semi-finals. There was no Team of the
  Week for **5 May** (only one match was played) or for the **final**; those two weeks appear
  only through Hurler of the Week.
- **Hurler of the Week:** winner + nominees for all 10 weeks, 20 Apr to the final.
- **All-Stars:** the full 2026 team, all 45 nominations and the 3 Hurler of the Year nominees.
- **Opponents** come from the Munster/Leinster SHC and All-Ireland results. Six tier-2
  selections (Joe McDonagh Cup / Christy Ring) have no opponent recorded yet.
