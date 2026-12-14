# Hurling — GAA.ie Hurling Team of the Week 2026

A mobile-friendly app covering the **GAA.ie Hurling Team of the Week** and **Hurler of the
Week** for the 2026 championship, a **team for the All-Ireland final built from the media's
player ratings** (GAA.ie named none), and how they all lined up with the **2026 PwC
All-Stars**.

## 🔗 View the app

**▶ [zenoonan.github.io/Research/hurling](https://zenoonan.github.io/Research/hurling/)**

Served by GitHub Pages from the default branch, so it updates when a pull request is merged.
The tabs across the top pick a view, and each view has its own link you can share or
bookmark:

| Tab | View | Link |
|---|---|---|
| Teams | **Grid**: player × week, the jersey number in each cell; each player's All-Star result and total picks sit side by side next to the name *(default)* | [`#grid`](https://zenoonan.github.io/Research/hurling/#grid) |
| Teams | **By week**: each week's XV laid out on a pitch, with that week's Hurler of the Week, counties, All-Star outcomes and notes; for the final, every starter's ratings too | [`#by-week`](https://zenoonan.github.io/Research/hurling/#by-week) |
| Teams | **Most picked**: honours board grouped by number of picks | [`#most-picked`](https://zenoonan.github.io/Research/hurling/#most-picked) |
| Hurler of the Week | **By week**: the winner and the other two on the shortlist | [`#hotw`](https://zenoonan.github.io/Research/hurling/#hotw) |
| Hurler of the Week | **Shortlists**: player × week; gold star = won, gold outline = shortlisted | [`#hotw-grid`](https://zenoonan.github.io/Research/hurling/#hotw-grid) |
| Hurler of the Week | **Most wins**: honours board of winners | [`#hotw-wins`](https://zenoonan.github.io/Research/hurling/#hotw-wins) |
| All-Stars | **Did the weekly picks predict them?** The comparison described below | [`#all-stars`](https://zenoonan.github.io/Research/hurling/#all-stars) |

Visual cues used throughout: green squares are jersey numbers, gold marks the Hurler of the
Week, dark-green round tags (`Prov-F`, `Qtr-F`, `Semi-F`) are knockout weeks, and the blue
tags are All-Star outcomes (`#15` = on the 2026 All-Star team at No. 15, `Nom` = nominated).
An **outlined** square or tag (`Final`) is a pick in the final's team, which comes from media
ratings rather than from GAA.ie; on the final's pitch, the grey tag on each card is the
player's average rating.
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

## The final's team, from media player ratings
GAA.ie named no Team of the Week for the All-Ireland final (Limerick 1-29 Galway 1-18, Croke
Park, 19 July), so the app builds one from the player ratings three national outlets gave
every starter, marked out of 10:

- **RTÉ**: [Limerick](https://www.rte.ie/sport/hurling/2026/0719/1584093-limerick-ratings-hegarty-shines-as-treaty-have-too-much/), [Galway](https://www.rte.ie/sport/hurling/2026/0719/1584105-galway-ratings-credit-for-fahy-and-niland-on-tough-day/)
- **The Irish Times**: [Limerick](https://www.irishtimes.com/sport/gaelic-games/2026/07/19/limerick-player-ratings-cian-lynch-impresses-as-treaty-win-liam-maccarthy-cup/), [Galway](https://www.irishtimes.com/sport/gaelic-games/2026/07/19/galway-player-ratings-jason-rabbitte-talented-beyond-his-years-but-tribesmen-outclassed-all-over/)
- **Irish Examiner**: [both teams](https://www.irishexaminer.com/sport/gaa/arid-41882344.html)

Each starter's mark is the average of the marks found for them. The team is the best-rated
goalkeeper, six backs, two midfielders and six forwards, by the line each player started in;
each pick keeps their starting number where it is free. Substitutes are left out, as The Irish
Times rated each bench as a group. The Limerick Leader and the Connacht Tribune rated only
their own county, so they are not in the average.

| No. | Player | Avg | | No. | Player | Avg |
|---|---|---|---|---|---|---|
| 1 | Nickie Quaid (Limerick) | 7.0 | | 9 | Cian Lynch (Limerick) | 8.5 |
| 2 | Seán Finn (Limerick) | 6.7 | | 10 | Gearóid Hegarty (Limerick) | 8.5 |
| 3 | Daithí Burke (Galway) | 6.5 | | 11 | Aidan O'Connor (Limerick) | 7.2 |
| 4 | Barry Nash (Limerick) | 7.3 | | 12 | Cathal O'Neill (Limerick) | 8.0 |
| 5 | Diarmaid Byrnes (Limerick) | 8.2 | | 13 | Aaron Gillane (Limerick) | 8.0 |
| 6 | William O'Donoghue (Limerick) | 7.3 | | 14 | Jason Rabbitte (Galway) | 6.7 |
| 7 | Kyle Hayes (Limerick) | 7.8 | | 15 | Peter Casey (Limerick) | 7.3 |
| 8 | Adam English (Limerick) | 7.8 | | | | |

Daithí Burke started at centre-back for Galway and moves to full-back, as the three Limerick
half-backs rated higher. Cathal O'Neill (1-4 from play, man of the match) was also the fans'
Hurler of the Week, so O'Neill's number shows in gold.

The closest calls: Darach Fahy (6.5) in goal; Cillian Trayers and Darren Morrissey (6.0)
behind Burke in the backs; Aaron Niland (6.3) behind Rabbitte up front. There is no tie at
any cut. The By week view shows every starter's marks, unit by unit, so each cut can be
checked by eye.

## Did the weekly picks predict the All-Stars?
Mostly. Being picked at all was a good guide to a **nomination**; being picked in the
**knockouts** was the guide to **winning**. In the 2026 data, counting the final's team:

- All 15 All-Stars and 43 of the 45 nominees made at least one team. All 9 players picked
  three or more times were nominated, and 4 of them won.
- Winning rose with picks, but only from one pick to two: 2% of the players picked once won
  an All-Star, against 48% of those picked twice and 44% of those picked three or more times.
- Players picked in a knockout week (provincial finals, quarter-finals, semi-finals or the
  final) won an All-Star at about 12× the rate of those picked only in the round robin (33% v
  3%). The final's team contained 10 of the 15 All-Stars.
- The awards followed the trophy: Limerick had 20% of the weekly picks and 9 of the 15
  All-Stars. In GAA.ie's own teams, Cork had the most picks (26 to Limerick's 14) and got 2.
- Every Hurler of the Week from the provincial finals on became an All-Star; two earlier
  winners (Darragh Fitzgibbon, Diarmuid Stritch) weren't even nominated.

The final's team matters. Without it, 14 of the 15 All-Stars and 40 of the 45 nominees made a
team (Barry Nash was picked only in the final), the knockout edge is about 4× (31% v 8%), and
an All-Star team picked from the weekly teams alone gets 6 of 15 right instead of 10. Its
marks also come from the same sports press that picks the All-Stars, so it is less
independent of them than GAA.ie's teams; the app says so in its caveats.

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

**A team built from ratings** — a week GAA.ie named no team for (so far only the final) has
`"basis": "media-ratings"` and `"confirmed": false`, and a `selection` object: `summary` (shown
under the week's heading), `method`, `not_used`, `outlets` (each with a `key`, `name`, `short`
name for phones and `links`) and `ratings`, one row per starter of both teams. A row has
`player`, `county`, `named` (the number on the team sheet, which sets the line: 1 goalkeeper,
2–7 backs, 8–9 midfield, 10–15 forwards) and a mark under each outlet's `key`, with `null` for a
mark that could not be found. The app averages the marks itself; `players` holds the picks,
like any other week. Any week with a `basis` gets the outlined look and the ratings table.

Keep player spellings identical across all three files (e.g. `Seán Rynne`, `Dónal Burke`,
`Gearóid Hegarty`, `Rob Downey`): the views join and group on name + county. Accents and
apostrophe styles are ignored as a safety net, but a different spelling (`Robert` for `Rob`)
still splits a player in two.

## Data status
Built from the official GAA.ie graphics (supplied as screenshots), championship weeks only.
Names are transcribed directly from each graphic and every county is confirmed.

- **Team of the Week:** all 8 GAA.ie weeks, 20 Apr to the 6 Jul semi-finals, plus the
  **final's team built from media ratings** (dated 20 Jul, the Monday after, like the GAA.ie
  teams). There was no Team of the Week for **5 May** (only one match was played); that week
  appears only through Hurler of the Week.
- **Final ratings:** read from search-engine excerpts of the three outlets' pages, as the news
  sites themselves could not be opened from the build environment; worth a check against the
  pages. Marks not found (shown as a dash): Darach Fahy (Irish Examiner), Padraic Mannion
  (Irish Times, Irish Examiner), Tiernan Killeen (RTÉ, Irish Times), Gavin Lee (RTÉ, Irish
  Examiner), Tom Monaghan, Cathal Mannion and Conor Whelan (RTÉ). None is likely to change the
  team: Fahy would need 8 or more from the Irish Examiner to draw level with Quaid, Monaghan
  8.5 or more from RTÉ to draw level with Rabbitte, and Padraic Mannion 7.5 from both papers to
  pass Burke; the others would need marks of 9 or more, and Whelan cannot get there at all.
- **Hurler of the Week:** winner + nominees for all 10 weeks, 20 Apr to the final.
- **All-Stars:** the full 2026 team, all 45 nominations and the 3 Hurler of the Year nominees.
- **Opponents** come from the Munster/Leinster SHC and All-Ireland results. Six tier-2
  selections (Joe McDonagh Cup / Christy Ring) have no opponent recorded yet.
