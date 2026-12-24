"""The long way down: a marble run for the Electronic Marble Run (Smyths 242702, 310 pieces),
built without the motor lift.

This file is the design: the nine pillars, every track and topper with its level, the build
stages and the marble tests that end them. ``python3 design.py`` prints the build chart and the
route from every starting point, then checks every rule below and exits 1 if one fails.
``build_site.py`` turns the design into index.html.

The pieces are the ones in the user's photos of their set (December 2026), named and coloured
as they look there. The manual lists four more that the photos don't show (NOT_IN_PHOTOS), so
the run doesn't use them.

How the pieces work (read off the manual; the README says which parts are estimates):

* Pillars are stacks. A base fills the first one or two *levels*; every tube, track ring,
  wheel holder and topper above it fills one more. A level is one tube-height. One pillar has
  no base: its bottom tube stands on the table.
* Every track has a ring at each end, on neighbouring pillars of a square grid (the tracks
  are all about the same length), and both rings sit at the same level. Two pieces are the
  exception (RAISED_START): the grey arc's end ring, where the marble comes in, stands a level
  above its ring part-way along, and the blue dish's spout ring stands a level above the ring
  under its middle. The user's arc won't stand flat on its two rings (the manual's step 12
  builds it that way), and their build showed the dish's bowl sitting on its middle ring with
  the spout level with its rim.
* The start ring has a floor: a marble falling down the pillar lands on it and rolls off along
  the track. The finish ring is open: the marble drops through and falls down that pillar until
  it lands on the next start ring below. Everything ends in one of the two tan dishes.

Sizes used by the clearance check (in pillar spacings and levels) are estimates from the
manual's drawings; they are written down in GEOMETRY so they can be changed in one place.
"""
import math
import sys
from collections import Counter

# --------------------------------------------------------------------------------------------
# The box: every piece the run uses, with the manual step where it first appears
# --------------------------------------------------------------------------------------------
TRACK_PIECES = {
    # key: name, colour, number in the photos, manual steps, what it looks like
    'straight_orange': ('orange straight', '#f2561d', 3, (14, 21, 22),
                        'a straight orange-red track with little steps along it'),
    'straight_red': ('red straight', '#d9262c', 3, (17, 21, 26), 'a plain straight red track'),
    'comb_green': ('green ribbed track', '#2f9a4a', 2, (13, 26),
                   'a green track made of a row of ribs that the marble clatters over'),
    'bumpy_yellow': ('yellow bumpy track', '#f5d316', 2, (1, 19),
                     'a straight yellow track that widens in the middle, dotted with bumps'),
    'round_lime': ('lime roundabout', '#a9d83b', 3, (4, 15, 27),
                   'a straight lime-green track with a round bowl in the middle'),
    's_darkblue': ('dark-blue S', '#1f4fbf', 3, (14, 24, 26),
                   'a dark-blue track with high sides that bends like an S'),
    'crank_green': ('dark-green bone', '#1d7a47', 1, (8, 17),
                    'a dark-green track with round bulges, shaped like a bone'),
    'halfcircle_pink': ('pink horseshoe', '#f3bcb6', 3, (2, 24, 25),
                        'a pale-pink track curved round like a horseshoe'),
    'fig8_lightblue': ('light-blue figure-8', '#3db4e4', 2, (14, 18),
                       'a light-blue track shaped like an 8, a ring in each loop'),
    'twocup_white': ('white two-cup', '#ebe7dc', 3, (18, 19, 25),
                     'a pearly-white track: a round cup at each end, joined by a zigzag'),
    'arc_grey': ('grey arc', '#8f9295', 2, (12, 24),
                 'a long grey curve: a ring at one end, a ring part-way along, a tail that '
                 'curls up'),
    'swoop_orange': ('orange swoop', '#f6a51f', 3, (6, 17, 25),
                     'a yellow-orange track: a ring at one end, a ring in the middle, a flat '
                     'spoon at the other end'),
    'squiggle_brown': ('brown squiggle', '#a66a40', 2, (12, 17),
                       'a brown track that winds round in a big S: at one end it curls into '
                       'the top of its ring, at the other it runs in through a window in the '
                       'side of its ring'),
    'curl_magenta': ('magenta curl', '#b01a63', 2, (4, 20),
                     'a magenta track that curls round in a loop'),
    'dish_blue': ('blue dish', '#3cb0df', 2, (13, 19),
                  'a big light-blue dish with a hole in the middle and a ring on a spout at its '
                  'edge'),
    'spiral_yellow': ('yellow spiral', '#f3dc29', 1, (23,), 'the big yellow spiral web'),
    'doubledish_tan': ('tan double dish', '#ddd3a4', 1, (25,),
                       'two tan spiral dishes joined like an 8'),
    'chute_purple': ('purple jump', '#a75fd3', 1, (22,),
                     'a lilac ramp: a ring at the top, a long scoop down to a notched ring at '
                     'the bottom'),
    'paddle_red': ('red wheel track', '#e0262e', 2, (3, 21),
                   'a red track with a yellow paddle wheel in the middle'),
}
SINGLE_PIECES = {
    'holder_purple': ('purple wheel holder', '#5d32b0', 2, (23, 27),
                      'a dark-purple ring with an arm that holds a yellow paddle wheel'),
    'funnel_lime': ('lime funnel', '#b4e03a', 2, (27, 31), 'a lime-green funnel with slots'),
    'funnel_pink': ('pink funnel', '#dd5cb8', 1, (19, 31),
                    'a pink six-sided funnel, like a web'),
    'cup_orange': ('orange cup', '#f2582a', 2, (26, 31),
                   'a small orange cup with a hole in the bottom'),
}
EXTRA_PIECES = {
    'wheel_yellow': ('yellow paddle wheel', '#f2d40f', 4, (3, 21, 23, 27),
                     'a small yellow paddle wheel; yours are already on the red wheel tracks and '
                     'the purple holders'),
    'spokes_yellow': ('steering wheel', '#f6b51c', 1, (13, 19),
                      'a yellow-orange ring with three spokes, like a steering wheel, that clips '
                      'on top of a blue dish'),
}
BASES = {
    # key: name, colour, number in the photos, manual steps, levels it fills, catches marbles?,
    # look
    'cone_blue': ('blue cone', '#1f4fbf', 2, (1, 10), 1, False, 'a dark-blue stepped cone'),
    'disc_teal': ('teal disc', '#2bb3a1', 1, (1,), 1, False,
                  'a round teal base with a raised middle'),
    'disc_red': ('red disc', '#e0262e', 1, (10,), 1, False,
                 'a round red base with a raised middle'),
    'legs_orange': ('orange legs', '#f2581f', 1, (6,), 3, False,
                    'two orange halves clipped together into an arch'),
    'block_yellow': ('yellow block', '#f7b524', 1, (3,), 2, False,
                     'a chunky yellow-orange block with a socket at one end and a tray'),
    'dish_tan': ('tan dish', '#e6d89c', 2, (6, 8), 1, True,
                 'a round tan dish with slots in its floor and a collar at its edge'),
    # not a piece: a pillar with no base, its bottom tube standing on the table
    'table': ('no base', '#d4d2cb', 9, (), 0, False,
              'the bottom tube stands straight on the table'),
}
# In the manual's parts boxes but not in the photos: the run is built without them
NOT_IN_PHOTOS = [
    ('the pink legs', 'manual step 3'),
    ('a second pink funnel', 'manual steps 19 and 31'),
    ('a second dark-green bone', 'manual steps 8 and 17'),
    ('a second steering wheel', 'manual steps 13 and 19'),
]
TUBES_IN_BOX = 80
LIFT_PARTS = [  # left out of this run: the build has no lift
    ('motor box and its red gear', 'step 10'),
    ('84 grey chain links', 'step 29'),
    ('14 red buckets', 'step 30'),
    ('green arch', 'step 31'),
    ('lilac track with the red flower', 'step 28'),
]

# --------------------------------------------------------------------------------------------
# The layout: a 3 x 3 square of pillars. x runs left to right, y from the front (Andrew's side)
# to the back.
# --------------------------------------------------------------------------------------------
PILLARS = {
    'A': (0, 2, 'disc_red'), 'B': (1, 2, 'legs_orange'), 'C': (2, 2, 'block_yellow'),
    'D': (0, 1, 'cone_blue'), 'E': (1, 1, 'disc_teal'), 'F': (2, 1, 'cone_blue'),
    'G': (0, 0, 'dish_tan'), 'H': (1, 0, 'table'), 'I': (2, 0, 'dish_tan'),
}
DIRECTIONS = {'front': (0, -1), 'back': (0, 1), 'left': (-1, 0), 'right': (1, 0)}


def track(tid, piece, start, finish, level, **extra):
    return dict(id=tid, piece=piece, start=start, finish=finish, level=level, **extra)


TRACKS = [
    # The long way down: lime funnel on B, thirteen tracks to the front-right dish
    track('M1', 'dish_blue', 'B', 'A', 22),         # open: nothing stands over its hole
    track('M2', 'straight_orange', 'A', 'B', 21),
    track('M3', 'spiral_yellow', 'B', 'A', 19),
    track('M4', 'straight_orange', 'A', 'B', 17),
    track('M5', 'straight_red', 'B', 'A', 16),
    track('M6', 'crank_green', 'A', 'D', 15),
    track('M7', 'squiggle_brown', 'D', 'E', 14),
    track('M8', 'doubledish_tan', 'E', 'D', 12),    # the wheel track below holds D and E together
    track('M9', 'paddle_red', 'D', 'E', 10),
    track('M10', 'swoop_orange', 'E', 'B', 8),
    track('M11', 'arc_grey', 'B', 'C', 6),          # end ring on B at 7, over the wheel track
    track('M12', 's_darkblue', 'C', 'F', 3),
    track('M13', 'bumpy_yellow', 'F', 'I', 2),
    # The back-right start: top of C, fourteen tracks to the front-right dish
    track('R1', 'straight_red', 'C', 'F', 20),
    track('R2', 'halfcircle_pink', 'F', 'C', 19, bulge='right'),
    track('R3', 'fig8_lightblue', 'C', 'F', 18),
    track('R4', 'curl_magenta', 'F', 'C', 17),
    track('R5', 'swoop_orange', 'C', 'F', 15),
    track('R6', 'swoop_orange', 'F', 'C', 13),
    track('R7', 'comb_green', 'C', 'B', 12),
    track('R8', 'round_lime', 'B', 'C', 11),
    track('R9', 'comb_green', 'C', 'B', 10),
    track('R10', 'bumpy_yellow', 'B', 'C', 9),
    track('R11', 's_darkblue', 'C', 'F', 8),
    track('R12', 'round_lime', 'F', 'I', 6),
    track('R13', 's_darkblue', 'I', 'F', 5),
    track('R14', 'arc_grey', 'F', 'I', 3),          # end ring on F at 4, over the dark-blue S
    # Andrew's left cup on G: six tracks, the blue dish with the wheel, to the front-left dish
    track('L1', 'halfcircle_pink', 'G', 'D', 9, bulge='left'),
    track('L2', 'straight_red', 'D', 'A', 7),
    track('L3', 'round_lime', 'A', 'D', 6),
    track('L4', 'straight_orange', 'D', 'G', 5),
    track('L5', 'dish_blue', 'G', 'H', 3, spokes=True),   # spout ring on G at 4, over a tube
    track('L6', 'halfcircle_pink', 'H', 'G', 2, bulge='front'),
    # Andrew's middle funnel on H (where the jump lands too), into the long way down's tail
    track('H1', 'curl_magenta', 'H', 'E', 8),
    track('H2', 'paddle_red', 'E', 'B', 6),
    track('H3', 'squiggle_brown', 'B', 'C', 5),
    # The jump: over the gap from I into H's funnel. Nothing solid joins H and I
    track('J1', 'fig8_lightblue', 'F', 'I', 12),
    track('J2', 'chute_purple', 'I', 'H', 11, jump=True),
    # Andrew's side cups: a two-cup held by one ring, its floored cup sticking out
    track('S1', 'twocup_white', None, 'I', 13, cup='front'),
    track('S2', 'twocup_white', None, 'F', 13, cup='right', topper='cup_orange'),
    track('S3', 'twocup_white', None, 'D', 8, cup='left'),
]

SINGLES = [
    # pillar, level, piece, extra
    ('B', 24, 'funnel_lime', {}),
    ('A', 18, 'holder_purple', {'toward': 'B'}),   # under the spiral's centre, over M4
    ('C', 21, 'funnel_lime', {}),
    ('G', 11, 'cup_orange', {}),
    ('G', 10, 'holder_purple', {'toward': 'D'}),   # over L1
    ('H', 9, 'funnel_pink', {}),
]

# Pieces whose start ring stands higher than their finish ring, by this many levels. A track's
# level is its finish ring's, and its step comes on that level; the raised ring goes on last,
# on top of whatever its pillar holds at that level.
RAISED_START = {'arc_grey': 1, 'dish_blue': 1, 'paddle_red': 1, 'swoop_orange': 1,
                'doubledish_tan': 1, 'spiral_yellow': 1}

# Build in stages, bottom up; each stage ends with marble tests
STAGES = [(1, 3), (4, 6), (7, 9), (10, 12), (13, 15), (16, 20), (21, 24)]

# Names for the starting points, by where the marble goes in
START_NAMES = {
    'top:B': 'the lime funnel on top of B',
    'top:C': 'the lime funnel on top of C',
    'top:E': 'the top of E',
    'top:G': 'the orange cup on top of G',
    'top:H': 'the pink funnel on top of H',
    'cup:S1': 'the white cup in front of I',
    'cup:S2': 'the orange cup to the right of F',
    'cup:S3': 'the white cup to the left of D',
}

# Estimated sizes (pillar spacings for plan sizes, levels for heights) for the clearance check
GEOMETRY = {
    'spiral_radius': 1.0, 'dish_radius': 0.67, 'double_dish_radius': 0.45,
    'tail_rise': 1.0,
    'horseshoe_radius': 0.5, 'curl_radius': 0.4, 'fig8_radius': 0.35,
    'funnel_radius': 0.48, 'cup_radius': 0.3, 'holder_arm': 0.6, 'ring_radius': 0.15,
    'clear_plan': 0.1, 'clear_pillar': 0.2, 'clear_height': 0.05,
    # The grey arc and the orange swoop don't run through their middle ring: the channel passes
    # it on the right of the way the marble goes, joined on by a short neck. Read off the user's
    # photos: [share of the way along, distance to the right], in track lengths, past the middle
    # ring at 1 to the tip; and how far the channel reaches either side of that line.
    'arc_path': [[0, 0], [0.3, 0.06], [0.65, 0.25], [1, 0.35], [1.5, 0.35], [2.1, 0.28]],
    'swoop_path': [[0, 0], [0.4, 0.06], [0.7, 0.2], [1, 0.28], [1.6, 0.28]],
    'arc_half': 0.1, 'swoop_half': 0.15,
    # The brown squiggle's middle line, traced off the user's photo of their two squiggles: from
    # its curl end (the start) to its window end (the finish), as [share of the way along,
    # distance to the right of the way the marble goes], in track lengths. Out of the curl end
    # it swings out to the left first, round its bigger loop, then round the smaller one on the
    # right.
    'squiggle_path': [[0, 0], [0.03, -0.17], [0.08, -0.4], [0.32, -0.64], [0.6, -0.63],
                      [0.62, -0.42], [0.5, -0.18], [0.32, 0.15], [0.32, 0.47], [0.59, 0.45],
                      [0.74, 0.11], [1, 0]],
}


# --------------------------------------------------------------------------------------------
# Building the stacks
# --------------------------------------------------------------------------------------------
def base_levels(pillar):
    return BASES[PILLARS[pillar][2]][4]


# Where a pillar really stands, when not on its spot in the grid. The grey arc's channel from F to
# I presses on the lower bowl's rim until I swings out, still a track's length from F. So I stands
# wide of H, and nothing solid may join the two: the user tried to stretch the tan dish across.
STANDS = {'I': (2.25, 0.03)}


def spot(p):
    return STANDS.get(p, PILLARS[p][:2])


def start_level(t):
    """The level of a track's start ring: its own level, or higher for a raised start."""
    return t['level'] + RAISED_START.get(t['piece'], 0)


def cup_position(t):
    x, y, _ = PILLARS[t['finish']]
    dx, dy = DIRECTIONS[t['cup']]
    return (x + dx, y + dy)


def cup_spot(t):
    (x, y), (dx, dy) = spot(t['finish']), DIRECTIONS[t['cup']]
    return (x + dx, y + dy)


def stacks_upto(top_level=99):
    """Pillar -> {level: item} for everything at or below top_level. Gaps become tubes."""
    stacks = {p: {} for p in PILLARS}
    for t in TRACKS:
        if t['level'] > top_level:
            continue
        if t['start']:
            stacks[t['start']][start_level(t)] = dict(kind='start', track=t['id'],
                                                      piece=t['piece'])
        if t.get('jump'):
            continue                       # the chute's far end hangs over a funnel
        stacks[t['finish']][t['level']] = dict(kind='finish', track=t['id'], piece=t['piece'])
        if t.get('spokes'):                # the wheel's hub holds the pillar up over the hole
            stacks[t['finish']][t['level'] + 1] = dict(kind='hub', piece='spokes_yellow')
    for p, lv, piece, extra in SINGLES:
        if lv <= top_level:
            stacks[p][lv] = dict(kind='single', piece=piece, **extra)
    for p, st in stacks.items():
        if st:
            for lv in range(base_levels(p) + 1, max(st)):
                st.setdefault(lv, dict(kind='tube', piece='tube'))
    return stacks


def add_item(stacks, p, lv, item, errors):
    if lv in stacks[p]:
        errors.append(f'{p}{lv} holds two things: {stacks[p][lv]} and {item}')
    stacks[p][lv] = item


def tops(stacks):
    return {p: max(st) if st else base_levels(p) for p, st in stacks.items()}


# --------------------------------------------------------------------------------------------
# Rolling a marble
# --------------------------------------------------------------------------------------------
TRACK_BY_ID = {t['id']: t for t in TRACKS}


def fall(stacks, pillar, above):
    """A marble falls down pillar from just under level `above`."""
    for lv in range(above - 1, base_levels(pillar), -1):
        item = stacks[pillar].get(lv)
        if item and item['kind'] == 'start':
            return [item['track']] + ride(stacks, item['track'])
    return ['dish:' + pillar] if BASES[PILLARS[pillar][2]][5] else ['stuck:' + pillar]


def ride(stacks, tid, seen=()):
    t = TRACK_BY_ID[tid]
    if t.get('jump'):
        landing = t['finish']
        return fall(stacks, landing, tops(stacks)[landing] + 1)
    return fall(stacks, t['finish'], t['level'])


def route(stacks, start):
    """start is 'top:<pillar>' or 'cup:<cantilever id>'. Returns the list of track ids and an
    ending: 'dish:G', 'stuck:E' or 'loop'."""
    kind, name = start.split(':')
    if kind == 'top':
        path = fall(stacks, name, tops(stacks)[name] + 1)
    else:
        path = [name] + ride(stacks, name)
    seen = set()
    for i, step in enumerate(path):
        if step in seen:
            return path[:i] + ['loop']
        seen.add(step)
    return path


def passes(stacks, start):
    """Everything a marble meets, in order: track ids, and toppers and wheel holders as
    pillar+level ('G10')."""
    top = tops(stacks)
    kind, name = start.split(':')
    met = []
    if kind == 'top':
        pillar, above = name, top[name] + 1
    else:
        met.append(name)
        pillar, above = TRACK_BY_ID[name]['finish'], TRACK_BY_ID[name]['level']
    while True:
        landed = None
        for lv in range(above - 1, base_levels(pillar), -1):
            item = stacks[pillar].get(lv)
            if item and item['kind'] == 'single':
                met.append(f'{pillar}{lv}')
            if item and item['kind'] == 'start':
                landed = item['track']
                break
        if landed is None or landed in met:
            return met
        met.append(landed)
        t = TRACK_BY_ID[landed]
        pillar = t['finish']
        above = top[pillar] + 1 if t.get('jump') else t['level']


def starts(stacks, top_level=99):
    found = ['top:' + p for p in PILLARS if stacks[p]]
    found += ['cup:' + t['id'] for t in TRACKS if t.get('cup') and t['level'] <= top_level]
    return found


# --------------------------------------------------------------------------------------------
# The clearance check: footprints as sample points (x, y, z_low, z_high, owner)
# --------------------------------------------------------------------------------------------
def _disc(cx, cy, r, zlo, zhi, owner):
    pts = [(cx, cy, zlo, zhi, owner)]
    for ring in (r / 3, 2 * r / 3, r):
        for k in range(16):
            a = 2 * math.pi * k / 16
            pts.append((cx + ring * math.cos(a), cy + ring * math.sin(a), zlo, zhi, owner))
    return pts


def _circle(cx, cy, r, zlo, zhi, owner):
    return [(cx + r * math.cos(2 * math.pi * k / 16), cy + r * math.sin(2 * math.pi * k / 16),
             zlo, zhi, owner) for k in range(16)]


def _segment(a, b, zlo, zhi, owner, rise=0.0, n=10):
    return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n,
             zlo + rise * i / n, zhi + rise * i / n, owner) for i in range(n + 1)]


def footprints(stacks):
    g = GEOMETRY
    pts = []
    top = tops(stacks)
    for p in PILLARS:
        x, y = spot(p)
        pts.append((x, y, 0, top[p], 'pillar:' + p))
    for t in TRACKS:
        L, owner = t['level'], t['id']
        f = spot(t['finish'])
        s = spot(t['start']) if t['start'] else cup_spot(t)
        d = (f[0] - s[0], f[1] - s[1])
        piece = t['piece']
        if t.get('jump'):
            pts += _segment(s, f, L - 1, L, owner)
        elif t.get('cup'):
            c = cup_spot(t)
            pts += _segment(f, c, L - 0.5, L, owner)
            if t.get('topper'):
                r = g['funnel_radius'] if t['topper'].startswith('funnel') else g['cup_radius']
                pts += _disc(c[0], c[1], r, L + 0.8, L + 2.5, owner)
            else:                          # no topper: the cup itself is where the marble goes in
                pts += _disc(c[0], c[1], g['cup_radius'], L - 0.5, L, owner)
        elif piece == 'spiral_yellow':
            pts += _disc(f[0], f[1], g['spiral_radius'], L - 0.4, L + 0.6, owner)
        elif piece == 'dish_blue':                # the bowl sits on its middle ring, rim level
            pts += _disc(f[0], f[1], g['dish_radius'], L - 0.1, L + 0.9, owner)   # with the spout
        elif piece == 'doubledish_tan':
            S = start_level(t)                    # the first dish stands a level higher
            pts += _disc(s[0], s[1], g['double_dish_radius'], S - 0.6, S, owner)
            pts += _disc(f[0], f[1], g['double_dish_radius'], L - 0.6, L, owner)
        elif piece in ('arc_grey', 'swoop_orange'):   # past the middle ring, on its right
            S, kind = start_level(t), piece.split('_')[0]
            right, half = (d[1], -d[0]), g[kind + '_half']
            tip_at = g[kind + '_path'][-1][0]
            rise = g['tail_rise'] if kind == 'arc' else 0.5
            for (a0, b0), (a1, b1) in zip(g[kind + '_path'], g[kind + '_path'][1:]):
                for k in range(7):
                    a, b = a0 + (a1 - a0) * k / 6, b0 + (b1 - b0) * k / 6
                    z = S + (L - S) * a if a <= 1 else L + rise * (a - 1) / (tip_at - 1)
                    for e in (-half, 0, half):
                        pts.append((s[0] + d[0] * a + right[0] * (b + e),
                                    s[1] + d[1] * a + right[1] * (b + e), z - 0.5, z, owner))
        elif piece == 'halfcircle_pink':
            n = DIRECTIONS[t['bulge']]
            mx, my = (s[0] + f[0]) / 2, (s[1] + f[1]) / 2
            r = g['horseshoe_radius']
            pts += [(mx + r * (math.cos(a) * d[0] + math.sin(a) * n[0]),
                     my + r * (math.cos(a) * d[1] + math.sin(a) * n[1]), L - 0.5, L, owner)
                    for a in (math.pi * k / 12 for k in range(13))]
        elif piece == 'curl_magenta':
            pts += _segment(s, f, L - 0.5, L, owner)
            pts += _circle(s[0], s[1], g['curl_radius'], L - 0.5, L, owner)
        elif piece == 'fig8_lightblue':
            pts += _circle(s[0], s[1], g['fig8_radius'], L - 0.5, L, owner)
            pts += _circle(f[0], f[1], g['fig8_radius'], L - 0.5, L, owner)
        elif piece == 'squiggle_brown':           # the S swings out to both sides
            right = (d[1], -d[0])
            way = [(s[0] + d[0] * a + right[0] * b, s[1] + d[1] * a + right[1] * b)
                   for a, b in g['squiggle_path']]
            for p, q in zip(way, way[1:]):
                pts += _segment(p, q, L - 0.5, L, owner, n=4)
        elif piece == 'paddle_red':               # a steep ramp, then the wheel
            S = start_level(t)
            pts += _segment(s, f, S - 0.5, S, owner, rise=L - S)
        else:
            pts += _segment(s, f, L - 0.5, L, owner)
    for p, L, piece, extra in SINGLES:
        x, y = spot(p)
        owner = f'{p}{L}'
        if piece.startswith('funnel'):
            pts += _disc(x, y, g['funnel_radius'], L - 0.2, L + 1.5, owner)
        elif piece.startswith('cup'):
            pts += _disc(x, y, g['cup_radius'], L - 0.2, L + 0.8, owner)
        elif piece == 'holder_purple':
            q = spot(extra['toward'])
            tip = (x + (q[0] - x) * g['holder_arm'], y + (q[1] - y) * g['holder_arm'])
            pts += _segment((x, y), tip, L - 1.0, L + 0.4, owner)
    # a ring is part of its pillar's stack (one thing per level): drop the points inside it
    attached = {t['id']: [t['start'], t['finish']] for t in TRACKS}
    attached.update({f'{p}{L}': [p] for p, L, _, _ in SINGLES})
    return [pt for pt in pts if pt[4].startswith('pillar:') or not any(
        p and math.dist(pt[:2], spot(p)) < g['ring_radius']
        for p in attached[pt[4]])]


def allowed_pairs():
    """Owners whose footprints may touch: a piece and the pillars it sits on, a jump and the
    funnel it drops into, a wheel holder and the track whose marble turns its wheel."""
    ok = set()
    for t in TRACKS:
        for p in (t['start'], t['finish']):
            if p:
                ok.add(frozenset((t['id'], 'pillar:' + p)))
        if t.get('jump'):
            for p, L, piece, _ in SINGLES:
                if p == t['finish'] and piece.startswith('funnel'):
                    ok.add(frozenset((t['id'], f'{p}{L}')))
    for p, L, piece, extra in SINGLES:
        ok.add(frozenset((f'{p}{L}', 'pillar:' + p)))
        if piece == 'holder_purple':
            below = stacks_upto()[p][L - 1]
            ok.add(frozenset((f'{p}{L}', below['track'])))
    return ok


def clashes(stacks):
    g = GEOMETRY
    pts = footprints(stacks)
    ok = allowed_pairs()
    found = set()
    for i, a in enumerate(pts):
        for b in pts[i + 1:]:
            if a[4] == b[4] or frozenset((a[4], b[4])) in ok:
                continue
            if min(a[3], b[3]) - max(a[2], b[2]) <= g['clear_height']:
                continue
            gap = g['clear_pillar'] if 'pillar:' in a[4] + b[4] else g['clear_plan']
            if math.hypot(a[0] - b[0], a[1] - b[1]) < gap:
                found.add(tuple(sorted((a[4], b[4]))))
    return sorted(found)


# --------------------------------------------------------------------------------------------
# Every rule the run must keep
# --------------------------------------------------------------------------------------------
def check():
    errors = []
    # one thing per pillar level, nothing inside a base
    stacks = {p: {} for p in PILLARS}
    for t in TRACKS:
        if t['start']:
            add_item(stacks, t['start'], start_level(t), ('start', t['id']), errors)
        if not t.get('jump'):
            add_item(stacks, t['finish'], t['level'], ('finish', t['id']), errors)
        if t.get('spokes'):
            add_item(stacks, t['finish'], t['level'] + 1, ('hub', t['id']), errors)
    for p, lv, piece, _ in SINGLES:
        add_item(stacks, p, lv, ('single', piece), errors)
    for p, st in stacks.items():
        for lv in st:
            if lv <= base_levels(p):
                errors.append(f'{p}{lv} is inside the {BASES[PILLARS[p][2]][0]}')
    full = stacks_upto()
    top = tops(full)
    # tracks join neighbours; side cups stick out where there is no pillar
    grid = {(x, y) for x, y, _ in PILLARS.values()}
    for t in TRACKS:
        f = PILLARS[t['finish']][:2]
        s = cup_position(t) if t.get('cup') else PILLARS[t['start']][:2]
        if abs(f[0] - s[0]) + abs(f[1] - s[1]) != 1:
            errors.append(f"{t['id']} does not join neighbours")
        if not t.get('cup') and not t.get('jump') and \
                abs(math.dist(spot(t['start']), spot(t['finish'])) - 1) > 0.02:
            errors.append(f"{t['id']} can't reach from {t['start']} to {t['finish']}")
        if t.get('cup') and s in grid:
            errors.append(f"{t['id']}'s cup is where a pillar stands")
    # toppers sit on top; the jump lands in a funnel at least two levels below its ring
    for p, lv, piece, _ in SINGLES:
        if piece.startswith(('funnel', 'cup')) and lv != top[p]:
            errors.append(f'{piece} on {p}{lv} is not on top of its pillar')
    for t in TRACKS:
        if t.get('jump'):
            landing = full[t['finish']][top[t['finish']]]
            if not landing['piece'].startswith('funnel'):
                errors.append(f"{t['id']} lands on {t['finish']}, which has no funnel on top")
            if top[t['finish']] > t['level'] - 2:
                errors.append(f"{t['id']}: the funnel on {t['finish']} is too high")
    # a wheel holder sits right above a start ring, its arm along that track
    for p, lv, piece, extra in SINGLES:
        if piece == 'holder_purple':
            below = full[p].get(lv - 1, {})
            if below.get('kind') != 'start' or TRACK_BY_ID[below['track']]['finish'] != extra['toward']:
                errors.append(f'holder on {p}{lv} is not over a track running to {extra["toward"]}')
    # a pillar with no base is one loose tube until a track ties it to a neighbour: by level 2
    for p in PILLARS:
        if base_levels(p) == 0:
            ends = [lv for lv, it in full[p].items() if it['kind'] in ('start', 'finish')]
            if not ends or min(ends) > 2:
                errors.append(f'{p} has no base and no track holding it up by level 2')
    # a blue dish is a bowl with an open hole: a tube standing on it would plug the hole. Only the
    # steering wheel, clipped to the rim, can hold a pillar up over it; otherwise the bowl is the top
    for t in TRACKS:
        if t.get('spokes') and t['piece'] != 'dish_blue':
            errors.append(f"{t['id']}: a steering wheel only goes on a blue dish")
        if t['piece'] == 'dish_blue' and not t.get('spokes') and top[t['finish']] > t['level']:
            errors.append(f"{t['id']}: what stands on {t['finish']} plugs the bowl's hole")
    # the spiral hangs round its centre pillar: the other neighbours stay two levels below it
    for t in TRACKS:
        if t['piece'] == 'spiral_yellow':
            cx, cy, _ = PILLARS[t['finish']]
            for q, (qx, qy, _) in PILLARS.items():
                if q not in (t['start'], t['finish']) and abs(qx - cx) + abs(qy - cy) == 1:
                    if top[q] > t['level'] - 2:
                        errors.append(f"{q} pokes up into the spiral")
    for pair in clashes(full):
        errors.append('these would touch: ' + ' and '.join(pair))
    # every start leads to a dish, every track is used
    reached = set()
    for s in starts(full):
        path = route(full, s)
        if not path[-1].startswith('dish:'):
            errors.append(f'a marble from {s} ends {path[-1]}: {path}')
        reached.update(path)
    for t in TRACKS:
        if t['id'] not in reached:
            errors.append(f"{t['id']} is never reached")
    # the box has enough of everything
    used = Counter(t['piece'] for t in TRACKS)
    used.update(piece for _, _, piece, _ in SINGLES)
    used.update(t['topper'] for t in TRACKS if t.get('topper'))
    for key, (name, _, count, *_rest) in {**TRACK_PIECES, **SINGLE_PIECES}.items():
        if used[key] > count:
            errors.append(f'{name}: {used[key]} used, {count} in the box')
    wheels = used['paddle_red'] + used['holder_purple']
    if wheels > EXTRA_PIECES['wheel_yellow'][2]:
        errors.append(f'{wheels} yellow paddle wheels needed')
    if sum(1 for t in TRACKS if t.get('spokes')) > EXTRA_PIECES['spokes_yellow'][2]:
        errors.append('not enough steering wheels')
    for key, n in Counter(b for _, _, b in PILLARS.values()).items():
        if n > BASES[key][2]:
            errors.append(f'{BASES[key][0]}: {n} used, {BASES[key][2]} in the box')
    if tube_count(full) > TUBES_IN_BOX:
        errors.append(f'{tube_count(full)} tubes needed')
    # stages: cover every level once, and every stage's tests use every track it adds
    levels = [lv for a, b in STAGES for lv in range(a, b + 1)]
    if levels != list(range(1, max(top.values()) + 1)):
        errors.append('the stages do not cover every level exactly once')
    for stage in plan():
        missing = set(stage['tracks'] + stage['singles']) - {
            x for test in stage['tests'] for x in test['passes']}
        if missing:
            errors.append(f"stage {stage['number']} tests miss {sorted(missing)}")
        for test in stage['tests']:
            if not test['path'][-1].startswith('dish:'):
                errors.append(f"stage {stage['number']} test from {test['start']} fails")
    return errors


def tube_count(stacks):
    return sum(1 for st in stacks.values() for item in st.values() if item['kind'] == 'tube')


# --------------------------------------------------------------------------------------------
# Stages and their tests
# --------------------------------------------------------------------------------------------
def stage_of_level(level):
    for i, (a, b) in enumerate(STAGES, 1):
        if a <= level <= b:
            return i
    raise ValueError(level)


def plan():
    """Each stage: its levels, what it adds, and the fewest marble drops that between them run
    every new track and pass every new topper and wheel holder (longest routes first)."""
    out = []
    for number, (lo, hi) in enumerate(STAGES, 1):
        stacks = stacks_upto(hi)
        new = [t['id'] for t in TRACKS if lo <= t['level'] <= hi]
        singles = [f'{p}{lv}' for p, lv, _, _ in SINGLES if lo <= lv <= hi]
        options = []
        for s in starts(stacks, hi):
            path = route(stacks, s)
            if path[-1].startswith('dish:'):
                options.append((s, path, set(passes(stacks, s))))
        tests, todo = [], set(new + singles)
        while todo:
            s, path, met = max(options, key=lambda o: (len(todo & o[2]), len(o[1]), o[0]))
            if not todo & met:
                break
            tests.append(dict(start=s, path=path, passes=sorted(met)))
            todo -= met
        order = {s: i for i, s in enumerate(starts(stacks, hi))}
        tests.sort(key=lambda test: order[test['start']])
        out.append(dict(number=number, levels=(lo, hi), tracks=new, singles=singles,
                        tests=tests))
    return out


# --------------------------------------------------------------------------------------------
# Printing
# --------------------------------------------------------------------------------------------
def chart_text(stacks):
    top = tops(stacks)
    lines = ['lvl ' + ''.join(f'{p:>9}' for p in PILLARS)]
    for lv in range(max(top.values()), 0, -1):
        row = []
        for p in PILLARS:
            item = stacks[p].get(lv)
            if item is None:
                cell = BASES[PILLARS[p][2]][0].split()[1] if lv <= base_levels(p) else ''
            elif item['kind'] == 'start':
                cell = '>' + item['track']
            elif item['kind'] == 'finish':
                cell = '<' + item['track']
            elif item['kind'] == 'tube':
                cell = '.'
            else:
                cell = item['piece'].split('_')[0]
            row.append(f'{cell:>9}')
        lines.append(f'{lv:>3} ' + ''.join(row))
    return '\n'.join(lines)


def main():
    full = stacks_upto()
    print(chart_text(full))
    print()
    for s in starts(full):
        path = route(full, s)
        n = sum(1 for step in path if step in TRACK_BY_ID)
        print(f'{s:8} {n:2} tracks: {" ".join(path)}')
    used = Counter(t['piece'] for t in TRACKS)
    spare = {k: v[2] - used[k] for k, v in TRACK_PIECES.items() if v[2] > used[k]}
    print(f'\ntracks {len(TRACKS)} of {sum(v[2] for v in TRACK_PIECES.values())}, '
          f'spare {spare}, tubes {tube_count(full)} of {TUBES_IN_BOX}')
    for stage in plan():
        print(f"stage {stage['number']} levels {stage['levels']}: "
              + '; '.join(f"{t['start']} -> {len(t['path']) - 1} tracks" for t in stage['tests']))
    errors = check()
    print('\n'.join(errors) if errors else '\nall checks passed')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
