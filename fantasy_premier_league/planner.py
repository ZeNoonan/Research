"""Weekly transfer, captain and Free Hit planner.

Brings four inputs together for the gameweek after the last one on the boards:

1. **drop**: the player board's "Aggregate, worst weeks dropped" order
2. **agg**:  the player board's "Aggregate ranking" order
3. **tick**: the club's next six fixtures, nearest weighted most (6,5,4,3,2,1)
4. **proj**: projected points typed in from an outside tool, averaged over the
   next few gameweeks

A transfer needs three of the four to favour the incoming player. Goalkeepers
are not on the boards in any useful way, so they need both of tick and proj.
Captain and line-up are one-week decisions, so there the projections lead.

The boards come from ``shots.py`` and ``teams.py``, never from a copy of their
logic. Not used, by choice: the repo's own pre-season projected points.

    python planner.py weekly
    python planner.py weekly --rest "Haaland=0.2"
    python planner.py free-hit --budget 100.7
    python planner.py weekly --as-of 17        # replay an old week

See README.md, "The weekly planner".
"""

from __future__ import annotations

import argparse
import json
import re
import unicodedata
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path

import pandas as pd

import shots as S
import teams as T

HERE = Path(__file__).parent
DATA = HERE / "data" / "2026-27"
PLANNER = DATA / "planner"

FLOOR = 5                 # gameweeks played before a player is ranked
TICKER_WEEKS = 6          # weights run 6,5,4,3,2,1
WINDOW = 3                # gameweeks the projection vote averages
MIN_RECENT_MINUTES = 170  # over the last three gameweeks, to be worth buying
BOARD_TOP = 30            # an incoming player must be this high on one sort
NEED = 3                  # checks needed for a transfer (keepers: 2 of 2)
CLUB_LIMIT = 3
AVG_WEEKS = 5             # weeks the projection tool's "Avg" column covers
CAMEO = 1.3               # points for a rested star's late appearance (a guess)
CAMEO_CHANCE = 0.7        # chance a rested star still comes on (a guess)
YELLOW_LIMIT, YELLOW_UNTIL = 5, 19   # five bookings by GW19 is a one-match ban

SQUAD_SHAPE = {"GK": 2, "DEF": 5, "MID": 5, "FWD": 3}
XI_RANGE = {"GK": (1, 1), "DEF": (3, 5), "MID": (2, 5), "FWD": (1, 3)}
FPL_POS = {"GK": "GK", "DF": "DEF", "MD": "MID", "FW": "FWD"}
CLUBS = {
    "ARS": "Arsenal", "AVL": "Aston Villa", "BOU": "Bournemouth", "BRE": "Brentford",
    "BHA": "Brighton", "CHE": "Chelsea", "COV": "Coventry City", "CRY": "Crystal Palace",
    "EVE": "Everton", "FUL": "Fulham", "HUL": "Hull City", "IPS": "Ipswich Town",
    "LEE": "Leeds", "LIV": "Liverpool", "MCI": "Man City", "MUN": "Man Utd",
    "NEW": "Newcastle", "NFO": "Nott'm Forest", "SUN": "Sunderland", "TOT": "Spurs",
}


# --------------------------------------------------------------------- names

_LETTERS = str.maketrans({"ø": "o", "Ø": "o", "ß": "ss", "ł": "l", "Ł": "l",
                          "đ": "d", "Đ": "d", "ı": "i", "æ": "ae", "Æ": "ae"})


def norm(text: str) -> str:
    """Lower case, no accents, only letters and single spaces."""
    text = unicodedata.normalize("NFKD", str(text).translate(_LETTERS))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z]+", " ", text).split())


def find_player(name: str, club: str, pos: str, latest: pd.DataFrame) -> int:
    """FPL element id for a name as the projection tool shows it.

    ``B.Fernandes``, ``Bruno G.`` and ``Fernandez-Pa...`` all work. Club and
    position settle most ties, then who has actually played. Anything still ambiguous is an error naming the
    candidates: put the id in the file's ``element`` column.
    """
    key = re.sub(r"^\w\.\s*|\s+\w\.$", "", str(name).strip())
    cut = key.endswith(("...", "…"))
    key = norm(key)
    pool = latest[(latest["team"] == CLUBS[club]) & (latest["pos"] == pos)]
    names = pool["full_name"].map(norm)
    if cut:
        hit = pool[names.str.contains(key, regex=False)]
    else:
        hit = pool[names.map(lambda n: f" {key} " in f" {n} ")]
        if hit.empty:
            hit = pool[names.str.contains(key, regex=False)]
    if len(hit) > 1 and (hit["season_minutes"] > 0).sum() == 1:
        hit = hit[hit["season_minutes"] > 0]        # the other has not played
    if len(hit) != 1:
        found = ", ".join(f"{r.full_name} ({i})" for i, r in hit.iterrows()) or "nobody"
        raise ValueError(f"{name} ({club} {pos}) matches {found}; "
                         "fill in the element column")
    return int(hit.index[0])


# ------------------------------------------------------------------- inputs

def load_fpl(as_of: int | None = None) -> pd.DataFrame:
    raw = pd.read_csv(DATA / "all_gws.csv")
    return raw if as_of is None else raw[raw["round"] <= as_of]


def latest_rows(raw: pd.DataFrame) -> pd.DataFrame:
    out = raw.sort_values("round").groupby("element").tail(1).set_index("element").copy()
    out["pos"] = out["Position"].map(FPL_POS)
    out["season_minutes"] = raw.groupby("element")["minutes"].sum()
    return out


def player_boards(as_of: int | None = None) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    """Board places: everyone, then defenders only. Columns ``drop``, ``agg``.

    Defenders are ranked each week on the defcon board (with midfielders, as
    the page does) and then placed among defenders, which is the page's
    "defenders only" view.
    """
    week = S.weekly(DATA)
    attrs = dict(week.attrs)
    if as_of is not None:
        week = week[week["round"] <= as_of].copy()
        week.attrs = attrs
    last = int(week["round"].max())

    def places(b: pd.DataFrame) -> pd.DataFrame:
        b = b[b["played"] >= FLOOR].set_index("element")
        return pd.DataFrame({
            "drop": b["best_average"].rank(method="min").astype(int),
            "agg": b["average"].rank(method="min").astype(int)})

    everyone = places(S.board(S.rank_gameweeks(week, S.CATEGORIES)))
    d = S.board(S.rank_gameweeks(S.restrict(week, S.DEFCON_POSITIONS), S.DEFCON_CATEGORIES))
    return everyone, places(d[d["position"] == "DF"]), last


def club_ranks(as_of: int | None = None) -> pd.DataFrame:
    """Season attack and defence rank per club, 1 best, ties sharing a place."""
    wk = T.team_weeks()
    attrs = dict(wk.attrs)
    if as_of is not None:
        wk = wk[wk["gw"] <= as_of].copy()
        wk.attrs = attrs
    out = {}
    for side in ("attack", "defence"):
        b = T.board(T.rank_side(wk, side)).set_index("team")
        out[side] = b["total"].rank(method="min").astype(int)
    return pd.DataFrame(out)


def weighted_ticker(after_gw: int, ranks: pd.DataFrame) -> pd.DataFrame:
    """Clubs by how kind their next six gameweeks are, nearest weighted most.

    Attackers are judged on the opponent's defence rank, defenders and keepers
    on its attack rank. ``att_pos`` and ``def_pos`` are 1 for the kindest run.
    A blank gameweek adds nothing and a double counts both matches, so check
    any week with either by eye: the average cannot say that two games are
    better than one.
    """
    fx = T.ticker(after_gw)
    fx = fx[fx["gw"] <= after_gw + TICKER_WEEKS].copy()
    fx["w"] = after_gw + TICKER_WEEKS + 1 - fx["gw"]
    out = pd.DataFrame(index=ranks.index)
    for col, side in (("att", "defence"), ("def", "attack")):
        fx["r"] = fx["opponent"].map(ranks[side])
        out[col] = (fx["r"] * fx["w"]).groupby(fx["team"]).sum() / fx.groupby("team")["w"].sum()
        out[f"{col}_flat"] = fx.groupby("team")["r"].mean()
        out[f"{col}_pos"] = out[col].round(9).rank(ascending=False, method="min").astype(int)
    out["run"] = (fx["opponent"] + " " + fx["venue"]).groupby(fx["team"]).agg(", ".join)
    return out


def read_projections(path: Path, latest: pd.DataFrame) -> pd.DataFrame:
    """One typed-in list: ``name,club,pos,price,avg,gw18,gw19,...``.

    ``avg`` is the tool's own five-week average. It is used twice: with all
    five weeks typed it catches typing slips, and with fewer it gives the
    average of the weeks that were off the edge of the screen.
    """
    p = pd.read_csv(path)
    ids = p["element"] if "element" in p else pd.Series(pd.NA, index=p.index)
    found, wrong = [], []
    for given, name, club, pos in zip(ids, p["name"], p["club"], p["pos"]):
        try:
            found.append(int(given) if pd.notna(given) else find_player(name, club, pos, latest))
        except (KeyError, ValueError) as err:
            wrong.append(f"  {err}")
    if wrong:
        raise SystemExit(f"{path.name}:\n" + "\n".join(wrong))
    p["element"] = found
    if not p["element"].is_unique:
        dup = p.loc[p["element"].duplicated(keep=False), "name"].tolist()
        raise ValueError(f"{path.name}: the same player twice: {dup}")
    p = p.set_index("element")
    gws = sorted((c for c in p if re.fullmatch(r"gw\d+", c)), key=lambda c: int(c[2:]))
    if "avg" in p and p["avg"].notna().all():
        missing = AVG_WEEKS - len(gws)
        if missing == 0:
            bad = (p[gws].mean(axis=1) - p["avg"]).abs() > 0.011
            if bad.any():
                raise ValueError(f"{path.name}: weeks do not average to avg for "
                                 f"{p.loc[bad, 'name'].tolist()}; check the typing")
        elif missing > 0:
            rest = ((AVG_WEEKS * p["avg"] - p[gws].sum(axis=1)) / missing).round(2)
            first = int(gws[-1][2:]) + 1
            for g in range(first, first + missing):
                p[f"gw{g}"] = rest
    p.attrs["typed"] = gws
    # The tool's list is sorted by one column. Whoever is missing from it is
    # below its last figure for that week.
    p.attrs["floor"] = {c: float(p[c].iloc[-1]) for c in gws
                        if len(p) > 5 and p[c].is_monotonic_decreasing}
    return p


def merge_projections(lists: list[tuple[str, pd.DataFrame]], weeks: list[str]) -> pd.DataFrame:
    """Newest list first. Each player-week takes the newest figure there is."""
    rows = {}
    for tag, p in lists:
        for e, r in p.iterrows():
            row = rows.setdefault(e, {"name": r["name"], "club": CLUBS[r["club"]], "pos": r["pos"],
                                      "price": float(r["price"]), "source": tag})
            for w in weeks:
                if w not in row and w in p and pd.notna(r[w]):
                    row[w] = float(r[w])
    out = pd.DataFrame.from_dict(rows, orient="index").reindex(
        columns=["name", "club", "pos", "price", "source", *weeks])
    newest_tag, newest = lists[0]
    for w, low in newest.attrs["floor"].items():
        if w in weeks:
            stale = out["source"] != newest_tag
            out.loc[stale, w] = out.loc[stale, w].clip(upper=round(low - 0.01, 2))
    return out


# ------------------------------------------------------------------ context

@dataclass
class Context:
    """Everything one gameweek's decisions need."""
    players: pd.DataFrame          # element -> name, club, pos, price, gwN..., drop, agg, tick
    weeks: list[str]               # the projection window, next gameweek first
    ticker: pd.DataFrame
    ranks: pd.DataFrame
    last_gw: int
    squad: dict[int, float] = field(default_factory=dict)   # element -> selling price
    bank: float = 0.0
    free_transfers: int = 1
    plan_gw: int | None = None     # set when the boards are a gameweek behind

    @property
    def next_gw(self) -> int:
        return self.plan_gw or self.last_gw + 1

    @property
    def provisional(self) -> bool:
        return self.next_gw > self.last_gw + 1


def bans(raw: pd.DataFrame, last: int) -> tuple[pd.Series, pd.Series]:
    """(out next gameweek, one booking from a ban), as element-indexed flags.

    A red card is treated as out for the next match only; longer bans, and
    anything the club has announced, still need checking by eye.
    """
    total = raw.groupby("element")["yellow_cards"].sum()
    now = raw[raw["round"] == last].groupby("element")[["yellow_cards", "red_cards"]].sum()
    now = now.reindex(total.index).fillna(0)
    fifth = (total == YELLOW_LIMIT) & (now["yellow_cards"] > 0) & (last <= YELLOW_UNTIL)
    return fifth | (now["red_cards"] > 0), (total == YELLOW_LIMIT - 1) & (last < YELLOW_UNTIL)


def projection_files(folder: Path = PLANNER / "projections", until: str | None = None) -> list[Path]:
    """Dated lists, newest first: ``2026-12-28.csv``."""
    files = [f for f in folder.glob("*.csv") if re.fullmatch(r"\d{4}-\d\d-\d\d", f.stem)]
    return sorted((f for f in files if until is None or f.stem <= until), reverse=True)


def build_context(files: list[Path], team: dict | None = None, as_of: int | None = None,
                  window: int = WINDOW, plan_gw: int | None = None) -> Context:
    """``plan_gw`` allows a provisional plan one gameweek past the usual one,
    for when the last gameweek has been played but is not on the boards yet.
    """
    if not files:
        raise SystemExit("No projections: save the tool's list as "
                         f"{PLANNER / 'projections'}/YYYY-MM-DD.csv (see README).")
    raw = load_fpl(as_of)
    everyone, defenders, last = player_boards(as_of)
    if last != int(raw["round"].max()):
        raise SystemExit(f"The boards stop at GW{last} but all_gws.csv has GW{raw['round'].max()}: "
                         "add the fbref sheet first.")
    ranks = club_ranks(as_of)
    # teams.py leaves a gameweek off until the results file has it too.
    club_gws = [g for g in T.team_weeks().attrs["gameweeks"] if as_of is None or g <= as_of]
    if max(club_gws) != last:
        raise SystemExit(f"The team board stops at GW{max(club_gws)}, the players at GW{last}: "
                         "update premier_league_handicap's results.csv.")
    nxt = plan_gw or last + 1
    if nxt not in (last + 1, last + 2):
        raise SystemExit(f"The boards stop at GW{last}: they can plan GW{last + 1}, or GW{last + 2} "
                         "provisionally.")
    tick = weighted_ticker(nxt - 1, ranks)
    weeks = [f"gw{nxt - 1 + i}" for i in range(1, window + 1)]
    latest = latest_rows(raw)
    lists = [(f.stem, read_projections(f, latest)) for f in files]
    p = merge_projections(lists, weeks)
    if p[weeks[0]].notna().sum() == 0:
        raise SystemExit(f"No list has a {weeks[0]} column: the projections are out of date.")

    squad, bank, ft, chance = {}, 0.0, 1, {}
    if team:
        bank, ft = float(team["bank"]), int(team["free_transfers"])
        for m in team["players"]:
            squad[int(m["element"])] = float(m["sell"])
            chance[int(m["element"])] = float(m.get("start_chance", 1))
            if int(m["element"]) not in p.index:
                raise SystemExit(f"{m['name']} is in your team but on no projection list: "
                                 "add his row to the newest one.")
        shape = p.loc[list(squad), "pos"].value_counts().to_dict()
        if shape != SQUAD_SHAPE:
            raise SystemExit(f"my_team.json is not a legal squad: {shape}")

    is_def = p["pos"] == "DEF"
    for col in ("drop", "agg"):
        p[col] = defenders[col].reindex(p.index).where(is_def, everyone[col].reindex(p.index))
        p.loc[p["pos"] == "GK", col] = float("nan")
    behind = p["pos"].isin(["GK", "DEF"])
    p["tick"] = p["club"].map(tick["def_pos"]).where(behind, p["club"].map(tick["att_pos"]))
    p["proj"] = p[weeks].mean(axis=1)
    p["mins3"] = raw[raw["round"] > last - 3].groupby("element")["minutes"].sum().reindex(p.index).fillna(0)
    out, risk = bans(raw, last)
    if nxt > last + 1:
        out = out & False       # served in the missing gameweek; new bans are unknown
    p["banned"] = out.reindex(p.index).fillna(False).astype(bool)
    p["booking_risk"] = risk.reindex(p.index).fillna(False).astype(bool)
    p["chance"] = pd.Series(chance, dtype=float).reindex(p.index).fillna(1.0)
    p.loc[p["banned"], "chance"] = 0.0
    p["now"] = [value_now(v, c) for v, c in zip(p[weeks[0]].fillna(0), p["chance"])]
    return Context(p, weeks, tick, ranks, last, squad, bank, ft, nxt)


def value_now(proj: float, chance: float) -> float:
    """Next week's projection, allowing for a chance of not starting."""
    if chance <= 0:
        return 0.0
    return chance * proj + (1 - chance) * (CAMEO_CHANCE * CAMEO if chance < 1 else 0)


# --------------------------------------------------------------- the choices

def checks(ctx: Context, out: int, inn: int) -> dict[str, bool]:
    """Which of the four inputs favour ``inn`` over ``out``. Ties do not."""
    a, b = ctx.players.loc[out], ctx.players.loc[inn]
    got = {"tick": bool(b["tick"] < a["tick"]), "proj": bool(b["proj"] > a["proj"])}
    if a["pos"] != "GK":
        for col in ("drop", "agg"):
            got[col] = bool(pd.notna(b[col]) and (pd.isna(a[col]) or b[col] < a[col]))
    return got


def best_xi(ids, points: dict, pos: dict) -> tuple[float, list[int]]:
    """Highest-scoring legal eleven, best player doubled. Returns (points, ids)."""
    g = {k: sorted((e for e in ids if pos[e] == k), key=lambda e: -points[e]) for k in SQUAD_SHAPE}
    best = (-1.0, [])
    for d in range(3, 6):
        for f in range(1, 4):
            m = 10 - d - f
            if not 2 <= m <= 5:
                continue
            xi = g["GK"][:1] + g["DEF"][:d] + g["MID"][:m] + g["FWD"][:f]
            total = sum(points[e] for e in xi)
            if total > best[0]:
                best = (total, xi)
    return best[0] + max(points[e] for e in best[1]), best[1]


def candidates(ctx: Context) -> list[int]:
    p = ctx.players
    high = p[["drop", "agg"]].min(axis=1) <= BOARD_TOP
    ok = (high | (p["pos"] == "GK")) & (p["mins3"] >= MIN_RECENT_MINUTES) & ~p["banned"] \
        & p[ctx.weeks].notna().all(axis=1) & ~p.index.isin(ctx.squad)
    return list(p.index[ok])


def packages(ctx: Context, max_moves: int | None = None) -> pd.DataFrame:
    """Every affordable set of one to three transfers, best first.

    ``gain`` is the change in the best eleven's projected points over the
    window. ``status`` says how the package stands against the rule: ``pass``
    (every move has its checks) or ``funded`` (one move is a check short and
    pays for the others, a judgement call).
    """
    p, weeks = ctx.players, ctx.weeks
    pos, club, name = p["pos"].to_dict(), p["club"].to_dict(), p["name"].to_dict()
    pts = {w: p[w].fillna(0).to_dict() for w in weeks}
    pts[weeks[0]] = p["now"].to_dict()
    base = [best_xi(ctx.squad, pts[w], pos)[0] for w in weeks]

    singles = []
    for o, sell in ctx.squad.items():
        for i in candidates(ctx):
            if pos[i] != pos[o]:
                continue
            n = sum(checks(ctx, o, i).values())
            short = (2 if pos[o] == "GK" else NEED) - n
            if short <= 1 and not (short == 1 and pos[o] == "GK"):
                singles.append((o, i, round(p.at[i, "price"] - sell, 1), n, max(short, 0)))

    held = pd.Series([club[e] for e in ctx.squad]).value_counts().to_dict()
    rows = []
    for k in range(1, min(max_moves or ctx.free_transfers, ctx.free_transfers, 3) + 1):
        for c in combinations(singles, k):
            if sum(m[4] for m in c) > 1 or sum(m[2] for m in c) > ctx.bank + 1e-9:
                continue
            outs, ins = {m[0] for m in c}, {m[1] for m in c}
            if len(outs) < k or len(ins) < k:
                continue
            count = dict(held)
            for m in c:
                count[club[m[0]]] -= 1
                count[club[m[1]]] = count.get(club[m[1]], 0) + 1
            if max(count.values()) > CLUB_LIMIT:
                continue
            ids = [e for e in ctx.squad if e not in outs] + list(ins)
            diff = [best_xi(ids, pts[w], pos)[0] - b for w, b in zip(weeks, base)]
            rows.append({
                "moves": " + ".join(f"{name[m[0]]} > {name[m[1]]} ({m[3]})" for m in c),
                "k": k, "status": "funded" if any(m[4] for m in c) else "pass",
                "gain": round(sum(diff), 2), **{w: round(d, 2) for w, d in zip(weeks, diff)},
                "bank": round(ctx.bank - sum(m[2] for m in c), 1),
                "pairs": tuple((m[0], m[1]) for m in c)})
    if not rows:
        return pd.DataFrame(columns=["moves", "k", "status", "gain", *weeks, "bank", "pairs"])
    # Leave out a package when dropping one of its moves does at least as well.
    gain = {frozenset(r["pairs"]): r["gain"] for r in rows}
    rows = [r for r in rows if not any(
        gain.get(frozenset(r["pairs"]) - {m}, float("-inf")) >= r["gain"] for m in r["pairs"])]
    return pd.DataFrame(rows).sort_values(["gain", "bank"], ascending=False).reset_index(drop=True)


def after_moves(ctx: Context, pairs) -> list[int]:
    outs = {o for o, _ in pairs}
    return [e for e in ctx.squad if e not in outs] + [i for _, i in pairs]


def line_up(ctx: Context, ids, xi=None, captain: int | None = None) -> dict:
    """Eleven, bench order, captain and vice for the next gameweek.

    ``xi`` fixes the eleven, as a Free Hit must when the board check has
    barred someone on the bench from starting. ``captain`` overrides the choice.

    A captain who does not play passes the armband to the vice, but one who
    comes on late does not, so a possible rest costs a captain more than his
    projection shows. The vice is the likeliest starter among the rest.
    """
    p = ctx.players
    now, pos = p["now"].to_dict(), p["pos"].to_dict()
    proj, chance = p[ctx.weeks[0]].fillna(0).to_dict(), p["chance"].to_dict()
    xi = xi or best_xi(ids, now, pos)[1]

    def armband(e):
        backup = max(now[v] for v in xi if v != e)
        rested = CAMEO_CHANCE * CAMEO + (1 - CAMEO_CHANCE) * backup if 0 < chance[e] < 1 else backup
        return chance[e] * proj[e] + (1 - chance[e]) * rested

    order = sorted(xi, key=armband, reverse=True)
    cap = captain or order[0]
    vice = max((e for e in xi if e != cap), key=lambda e: (chance[e] >= 1, now[e]))
    bench = [e for e in ids if e not in xi]
    bench.sort(key=lambda e: (pos[e] != "GK", -now[e]))
    return {"xi": xi, "bench": bench, "captain": cap, "vice": vice,
            "total": sum(now[e] for e in xi) + armband(cap),
            "armband": [(e, armband(e)) for e in order[:3]]}


def break_even_rest(captain_proj: float, rival_proj: float) -> float:
    """Chance of a rest above which the rival is the better captain."""
    rested = CAMEO_CHANCE * CAMEO + (1 - CAMEO_CHANCE) * rival_proj
    return max(0.0, (captain_proj - rival_proj) / (captain_proj - rested))


def free_hit(ctx: Context, budget: float, bench_weight: float = 0.1, board_check: bool = True) -> dict:
    """Best 15 for the next gameweek alone, solved exactly with pulp.

    Owned players cost their selling price, everyone else the list price.
    With ``board_check`` a starter must be in the top 30 of one board sort.
    """
    import pulp
    p = ctx.players
    p = p[(p["now"] > 0) & (p["mins3"] > 0)]
    price = {e: ctx.squad.get(e, p.at[e, "price"]) for e in p.index}
    v, pos, club = p["now"].to_dict(), p["pos"].to_dict(), p["club"].to_dict()
    ok = {e: not board_check or pos[e] == "GK" or
          min(x for x in (p.at[e, "drop"], p.at[e, "agg"], 999) if pd.notna(x)) <= BOARD_TOP for e in p.index}
    prob = pulp.LpProblem("free_hit", pulp.LpMaximize)
    x, y, c = (pulp.LpVariable.dicts(n, list(p.index), cat="Binary") for n in "xyc")
    prob += pulp.lpSum(v[e] * (bench_weight * x[e] + (1 - bench_weight) * y[e] + c[e])
                       - 0.0001 * price[e] * x[e] for e in p.index)
    prob += pulp.lpSum(price[e] * x[e] for e in p.index) <= budget
    prob += pulp.lpSum(c.values()) == 1
    prob += pulp.lpSum(y.values()) == 11
    for k, n in SQUAD_SHAPE.items():
        mine = [e for e in p.index if pos[e] == k]
        prob += pulp.lpSum(x[e] for e in mine) == n
        prob += pulp.lpSum(y[e] for e in mine) >= XI_RANGE[k][0]
        prob += pulp.lpSum(y[e] for e in mine) <= XI_RANGE[k][1]
    for t in set(club.values()):
        prob += pulp.lpSum(x[e] for e in p.index if club[e] == t) <= CLUB_LIMIT
    for e in p.index:
        prob += y[e] <= (x[e] if ok[e] else 0)
        prob += c[e] <= y[e]
    prob.solve(pulp.PULP_CBC_CMD(msg=0))
    if pulp.LpStatus[prob.status] != "Optimal":
        raise SystemExit("No legal Free Hit team fits that budget and list.")
    ids = [e for e in p.index if x[e].value() > 0.5]
    eleven = [e for e in ids if y[e].value() > 0.5]
    return {**line_up(ctx, ids, eleven), "spend": round(sum(price[e] for e in ids), 1)}


# ------------------------------------------------------------------- report

def show_line_up(ctx: Context, lu: dict) -> None:
    p, nxt = ctx.players, ctx.weeks[0]
    for k in SQUAD_SHAPE:
        names = [f"{p.at[e, 'name']} {p.at[e, 'now']:.1f}" +
                 (" (C)" if e == lu["captain"] else " (V)" if e == lu["vice"] else "")
                 for e in sorted(lu["xi"], key=lambda e: -p.at[e, "now"]) if p.at[e, "pos"] == k]
        print(f"  {k:4s}{', '.join(names)}")
    print("  Bench, in order: " + ", ".join(f"{p.at[e, 'name']} {p.at[e, 'now']:.1f}" for e in lu["bench"]))
    print(f"  Projected {lu['total']:.1f}, captain doubled")
    (a, _), (b, _) = lu["armband"][:2]
    lead, rival = max((a, b), key=lambda e: p.at[e, nxt]), min((a, b), key=lambda e: p.at[e, nxt])
    if p.at[lead, nxt] > p.at[rival, nxt]:
        be = break_even_rest(p.at[lead, nxt], p.at[rival, nxt])
        print(f"  Armband: {p.at[lead, 'name']} {p.at[lead, nxt]:.2f} v {p.at[rival, 'name']} "
              f"{p.at[rival, nxt]:.2f}; {p.at[rival, 'name']} is better if {p.at[lead, 'name']} "
              f"has more than a {be:.0%} chance of being rested")


def report_weekly(ctx: Context) -> None:
    p, weeks = ctx.players, ctx.weeks
    if ctx.provisional:
        print(f"!! PROVISIONAL: GW{ctx.last_gw + 1} is not on the boards, so new bans and form are missing\n")
    print(f"GW{ctx.next_gw} plan. Boards to GW{ctx.last_gw}; {ctx.free_transfers} free transfer(s), "
          f"£{ctx.bank:.1f}m in the bank\n")
    mine = p.loc[list(ctx.squad)].copy()
    mine["sell"] = pd.Series(ctx.squad)
    print(mine.sort_values("pos", key=lambda s: s.map(list(SQUAD_SHAPE).index))[
        ["name", "club", "pos", "sell", "drop", "agg", "tick", *weeks, "proj", "source", "mins3",
         "banned", "booking_risk"]].round(2).to_string(index=False))
    pk = packages(ctx)
    cols = ["moves", "gain", *weeks, "bank"]
    for status, title in (("pass", "Every move passes its checks (3 of 4; keepers 2 of 2)"),
                          ("funded", "One move is a check short: a judgement call")):
        sub = pk[pk["status"] == status].head(8)
        print(f"\n{title}\n" + (sub[cols].to_string(index=False) if len(sub) else "  none affordable"))
    good = pk[(pk["status"] == "pass") & (pk["gain"] > 0)]
    singles = good[good["k"] == 1]
    print("\nLine-up if you make no transfer")
    show_line_up(ctx, line_up(ctx, list(ctx.squad)))
    if len(singles):
        top = singles.iloc[0]
        print(f"\nLine-up after {top['moves']}")
        show_line_up(ctx, line_up(ctx, after_moves(ctx, top["pairs"])))


def apply_rests(team: dict, rests: list[str]) -> None:
    """``Haaland=0.2`` sets a 20% chance that he is rested next gameweek."""
    for r in rests:
        name, _, ch = r.partition("=")
        hit = [m for m in team["players"] if norm(m["name"]) == norm(name)]
        if len(hit) != 1:
            raise SystemExit(f"--rest: no single player called {name!r} in my_team.json")
        hit[0]["start_chance"] = 1 - float(ch)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("mode", choices=["weekly", "free-hit", "ticker"])
    ap.add_argument("--team", type=Path, default=PLANNER / "my_team.json")
    ap.add_argument("--projections", type=Path, default=PLANNER / "projections", help="folder of dated lists")
    ap.add_argument("--as-of", type=int, help="replay: boards up to this gameweek only")
    ap.add_argument("--plan-gw", type=int, help="provisional plan, one gameweek past the usual one")
    ap.add_argument("--until", help="replay: ignore projection lists dated after YYYY-MM-DD")
    ap.add_argument("--window", type=int, default=WINDOW, help="gameweeks in the projection check")
    ap.add_argument("--rest", action="append", default=[], metavar="NAME=CHANCE",
                    help="chance a player is rested next gameweek, e.g. Haaland=0.2")
    ap.add_argument("--budget", type=float, help="Free Hit budget; default squad value plus bank")
    ap.add_argument("--no-team", action="store_true", help="Free Hit at list prices; needs --budget")
    a = ap.parse_args()
    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 120)

    if a.mode == "ticker":
        last = player_boards(a.as_of)[2]
        print(weighted_ticker(last, club_ranks(a.as_of)).sort_values("att_pos").round(2).to_string())
        return
    if a.no_team and (a.mode != "free-hit" or a.budget is None):
        raise SystemExit("--no-team is for free-hit, and needs --budget")
    team = None if a.no_team else json.loads(a.team.read_text(encoding="utf-8"))
    if a.rest and team is None:
        raise SystemExit("--rest needs my_team.json")
    if team:
        apply_rests(team, a.rest)
    ctx = build_context(projection_files(a.projections, a.until), team, a.as_of, a.window, a.plan_gw)
    if a.mode == "weekly":
        if team.get("gameweek") != ctx.next_gw:
            print(f"!! my_team.json is for GW{team.get('gameweek')}, this plan is for GW{ctx.next_gw}\n")
        report_weekly(ctx)
    else:
        budget = a.budget or round(sum(ctx.squad.values()) + ctx.bank, 1)
        lu = free_hit(ctx, budget)
        print(f"Free Hit for GW{ctx.next_gw}: £{lu['spend']}m of £{budget}m")
        show_line_up(ctx, lu)


if __name__ == "__main__":
    main()
