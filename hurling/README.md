# Hurling — GAA.ie Hurling Team of the Week 2026

A mobile-friendly app covering the **GAA.ie Hurling Team of the Week** and **Hurler of the
Week** for the 2026 championship, and how both lined up with the **2026 PwC All-Stars**.

## 🔗 View the app

**▶ [zenoonan.github.io/Research/hurling](https://zenoonan.github.io/Research/hurling/)**

Served by GitHub Pages from the default branch, so it updates when a pull request is merged.
The tabs across the top pick a view, and each view has its own link you can share or
bookmark:

| Tab | View | Link |
|---|---|---|
| Teams | **Grid**: player × week, the jersey number in each cell; each player's All-Star result and total picks sit side by side next to the name *(default)* | [`#grid`](https://zenoonan.github.io/Research/hurling/#grid) |
| Teams | **By week**: each week's XV laid out on a pitch, with that week's Hurler of the Week, counties, All-Star outcomes and notes | [`#by-week`](https://zenoonan.github.io/Research/hurling/#by-week) |
| Teams | **Most picked**: honours board grouped by number of picks | [`#most-picked`](https://zenoonan.github.io/Research/hurling/#most-picked) |
| Hurler of the Week | **By week**: the winner and the other two on the shortlist | [`#hotw`](https://zenoonan.github.io/Research/hurling/#hotw) |
| Hurler of the Week | **Shortlists**: player × week; gold star = won, gold outline = shortlisted | [`#hotw-grid`](https://zenoonan.github.io/Research/hurling/#hotw-grid) |
| Hurler of the Week | **Most wins**: honours board of winners | [`#hotw-wins`](https://zenoonan.github.io/Research/hurling/#hotw-wins) |
| All-Stars | **Did the weekly picks predict them?** The comparison described below | [`#all-stars`](https://zenoonan.github.io/Research/hurling/#all-stars) |

Visual cues used throughout: green squares are jersey numbers, gold marks the Hurler of the
Week, dark-green round tags (`Prov-F`, `Qtr-F`, `Semi-F`) are knockout weeks, and the blue
tags are All-Star outcomes (`#15` = on the 2026 All-Star team at No. 15, `Nom` = nominated).
Both grids read like a table: the columns are **Player | All-Star | Picks** (or
**Shortlisted**), then the weeks under "Round robin" and "Knockouts" headings, with the
knockout columns shaded. Each grid scrolls inside its own pane, so the headings and those
first three columns stay pinned. Hover over or tap any number, tag or card for the details.

To preview a branch before it is merged, open its `standalone.html` (data baked in) through
GitHub's HTML preview, e.g.
[this branch](https://htmlpreview.github.io/?https://github.com/ZeNoonan/Research/blob/claude/hurling-team-of-week-table-gb4eu5/hurling/standalone.html).

> `standalone.html` is a frozen snapshot — regenerate it with `python3 build_standalone.py`
> (from any folder) after any data or `index.html` change. `index.html` always reads the
> latest JSON.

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
data changes. It shows them as a row of headline figures, a dot-per-player chart of each
week's team, stacked bars, the All-Star team on a pitch with each player's week-by-week
record, a county table and a Hurler of the Week timeline, each beside the text that reads it.

## Files
- `index.html` — the app (renders from the JSON data files), laid out for phones and
  desktops alike. Filters by county, plus a player search that ignores accents
  (`gearoid` finds Gearóid); the by-week view also filters by week.
- `standalone.html` — self-contained build of `index.html` with all three datasets inlined.
- `build_standalone.py` — regenerates `standalone.html` from `index.html` + the JSON files.
- `data/teams_of_the_week_2026.json` — Team of the Week data store.
- `data/hurlers_of_the_week_2026.json` — Hurler of the Week data store (winner + nominees).
- `data/allstars_2026.json` — 2026 All-Star winners, nominees and Hurler of the Year nominees.

## Running it locally
`index.html` loads its data with `fetch()`, so it must be served over HTTP (it won't load
data from a `file://` path). Run `python3 -m http.server` inside the `hurling/` folder and
open `http://localhost:8000/`, or open `standalone.html` directly. The font (Archivo, at
normal and semi-condensed widths) comes from Google Fonts; offline, the page falls back to
system fonts.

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
earned the selection), `confidence` (`confirmed` or `unconfirmed`; anything but `confirmed`
is flagged on the player's card), `notes` (free text, listed under each week's pitch), and
optional `club`/`source` (kept in the data, not shown). A missing `opponent` shows as
"opponent to confirm" on the card and is listed in the page footer. `abbr` is the short
round label shown on the round chips. The standard 1–15 position names are in the
`positions` array at the top of the JSON.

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
`Gearóid Hegarty`, `Rob Downey`): the views join and group on name + county. Accents and
apostrophe styles are ignored as a safety net, but a different spelling (`Robert` for `Rob`)
still splits a player in two.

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
