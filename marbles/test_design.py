"""Independent check of the marble-run page, rebuilt from the page alone.

index.html is the build, step by step. This file reads the steps off the page, stacks the
pillars itself and rolls its own marbles, then checks:

1. the page: template.html with only the instructions written in, loading nothing from
   anywhere else and linking only to its own sections and the 3D page's stages;
2. the steps: every level of every pillar filled exactly once, from its base to its top, with
   nothing inside a base; each piece put on top of what is already there, in the order the
   steps give; a pillar with no base held by a track by level 2; every track between
   neighbouring pillars, both ends at one level but a grey arc's and a blue dish's, whose end
   ring and spout ring stand a level above their middle rings; toppers on top; the steering wheel
   only on a blue dish, with a tube above the dish's centre for its hub; a wheel holder right
   above the start of the track its arm points along; nothing poking up into the spiral; the
   jump landing in a funnel at least two levels down; no two pieces where they would touch;
3. the box: nothing used more often than the user's photos of the set show it;
4. the tests: every marble test, rolled again on the part of the run built by then, takes the
   route the page says and ends in the dish it says, and each stage's tests run every track
   that stage adds and pass every topper and wheel holder it adds;
5. the finished run: a marble from the top of any pillar or either side cup ends in a catch
   dish, and every track is on some route;
6. the words: every step names its piece and its pillars, start first; every test sentence
   names its track and where the marble goes next;
7. the pictures: each level's map draws exactly that level's tracks, pointing the way the
   marble rolls, and greys out the finished pillars; every square of the build chart;
8. the claims: the facts at the top, the table of starts, the long way down, the parts list
   and the pillar-by-pillar lists;
9. the 3D page: template_3d.html with only the stages written in, loading nothing but one
   pinned three.js; its scene places the same pieces, in the same colours and sizes, at the
   same levels on the same pillars as the build page; its tests roll where the build page's
   do; each level shows the build page's map and steps word for word; each build-page stage
   links to its own 3D view.

Independence is the point. This file never imports design.py, build_site.py or build_3d.py and
uses only the standard library: its own parser, its own stacking, its own marble, its own clearance check. A
check that reuses the design's code repeats the design's mistakes. The first sketch of this
layout passed its own checker with a grey arc's tail rising into the blue dish above it; the
clearance check in section 2 is here because of that. Its own rules can still share the
design's beliefs: both drew the grey arc with its rings at one level until the user's arc,
which won't stand flat, showed otherwise, and both had the yellow block one level high and the
blue dish's two rings at one level until the user's half-built run showed otherwise.

    python3 test_design.py              # check the page
    python3 test_design.py --self-test  # plant faults in copies of the page; each must be caught

Exit status 0 means every check passed (with --self-test: every planted fault was caught).
"""
import argparse
import json
import math
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLOT = '<!--CONTENT-->'

# The pieces in the user's photos of their set (December 2026): the manual's parts list
# (Smyths 242702) less the lift, and less four pieces the photos don't show (the pink legs, a
# second pink funnel, a second dark-green bone, a second steering wheel). key: how many.
TRACKS_IN_BOX = {
    'straight_orange': 3, 'straight_red': 3, 'comb_green': 2, 'bumpy_yellow': 2, 'round_lime': 3,
    's_darkblue': 3, 'crank_green': 1, 'halfcircle_pink': 3, 'fig8_lightblue': 2,
    'twocup_white': 3, 'arc_grey': 2, 'swoop_orange': 3, 'squiggle_brown': 2,
    'curl_magenta': 2, 'dish_blue': 2, 'spiral_yellow': 1, 'doubledish_tan': 1,
    'chute_purple': 1, 'paddle_red': 2,
}
OTHERS_IN_BOX = {'holder_purple': 2, 'funnel_lime': 2, 'funnel_pink': 1, 'cup_orange': 2,
                 'wheel_yellow': 4, 'spokes_yellow': 1}
# base: (how many, levels it fills, catches marbles); the heights are the manual's step 1
# (cone = teal disc); the orange legs fill three, measured off the user's photos of the run
# built to level 7 (their top is level with the third tube-height on the pillars beside them),
# as in the manual's step 6 once the swoop's own step up is counted; and the user's half-built
# run for the yellow block: a track's ring sits straight on it level with the third tube on the
# pillars beside it, so it fills two (its socket is sunk into it). 'table' is no base: the first
# tube stands on the table, so it fills no levels.
BASES_IN_BOX = {'cone_blue': (2, 1, False), 'disc_teal': (1, 1, False),
                'disc_red': (1, 1, False), 'legs_orange': (1, 3, False),
                'block_yellow': (1, 2, False), 'dish_tan': (2, 1, True),
                'table': (9, 0, False)}
TUBES_IN_BOX = 80
# Estimated sizes, in pillar spacings and levels, judged from the manual's drawings; the grey
# arc's tail rise from the user's build, where its tip stands about as high as its end ring
SIZE = dict(spiral=1.0, dish=0.67, double_dish=0.45, tail_rise=1.0,
            horseshoe=0.5, curl=0.4, fig8=0.35, funnel=0.48, cup=0.3, arm=0.6, ring=0.15,
            plan_gap=0.1, pillar_gap=0.2, height_gap=0.05)
# The grey arc and the orange swoop, off the user's photos of December 2026: the channel doesn't
# go through the middle ring but past it, on the right of the way the marble goes, a short neck
# joining the two. As [share of the way along, distance to the right] up to the tip, and half the
# channel's width. Seen from the front of the user's build, the arc from F to I reached from I
# as far as the lower bowl's rim, and kept H and I a fifth of a track too far apart.
SIZE['arc'] = [[0, 0], [0.3, 0.06], [0.65, 0.25], [1, 0.35], [1.5, 0.35], [2.1, 0.28]]
SIZE['swoop'] = [[0, 0], [0.4, 0.06], [0.7, 0.2], [1, 0.28], [1.6, 0.28]]
SIZE['arc_half'], SIZE['swoop_half'] = 0.1, 0.15
# The brown squiggle's middle line, traced off the user's photo of their two squiggles lying
# on a table (December 2026): from the curl end (start) to the window end (finish), as [share
# of the way along, distance to the right of the way the marble goes], in track lengths. Out
# of the curl end it swings out to the left first, round its bigger loop, then back across and
# round its smaller loop on the right.
SIZE['squiggle'] = [[0, 0], [0.03, -0.17], [0.08, -0.4], [0.32, -0.64], [0.6, -0.63],
                    [0.62, -0.42], [0.5, -0.18], [0.32, 0.15], [0.32, 0.47], [0.59, 0.45],
                    [0.74, 0.11], [1, 0]]
# Pieces whose start ring stands a level above their finish ring. From the user's builds: the
# grey arc (it won't stand flat), the blue dish (its bowl sits on its middle ring), the red wheel
# track (its high end was a level above its low end) and the tan double dish (its high dish hung
# a level above the low one). From the manual's drawings: the orange swoop (steps 6, 17 and 25)
# and the yellow spiral (step 23). Every other track has both rings at one level.
RAISED = {'arc_grey': 1, 'dish_blue': 1, 'paddle_red': 1, 'doubledish_tan': 1, 'swoop_orange': 1,
          'spiral_yellow': 1}
# On the user's table I can't stand square to H: the grey arc beside it meets the lower bowl's rim
# (measured off the photos, a fifth to a quarter of a track too wide). It swings out round F.
STANDS = {'I': (2.25, 0.03)}
RAISED_RING = {'arc_grey': 'end ring', 'dish_blue': 'spout ring', 'paddle_red': 'high end',
               'doubledish_tan': 'high dish', 'swoop_orange': 'end ring',
               'spiral_yellow': 'outer ring'}
LOWER_RING = {'paddle_red': 'low end', 'doubledish_tan': 'low dish', 'spiral_yellow': 'centre ring'}
VOID = {'input', 'br', 'img', 'meta', 'link', 'hr', 'source', 'wbr'}


# --------------------------------------------------------------------------------------------
# A small DOM
# --------------------------------------------------------------------------------------------
class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.children = tag, dict(attrs), parent, []

    def get(self, key, default=None):
        return self.attrs.get(key, default)

    def has_class(self, name):
        return name in (self.attrs.get('class') or '').split()

    def walk(self):
        for child in self.children:
            if isinstance(child, Node):
                yield child
                yield from child.walk()

    def find(self, pred):
        return [n for n in self.walk() if pred(n)]

    def text(self):
        return ''.join(c if isinstance(c, str) else c.text() for c in self.children)

    def chips(self):
        return [n.text() for n in self.walk() if n.tag == 'b' and n.has_class('p')]


class Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node('root', {}, None)
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.cur)
        self.cur.children.append(node)
        if tag not in VOID:
            self.cur = node

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, attrs, self.cur))

    def handle_endtag(self, tag):
        node = self.cur
        while node is not self.root and node.tag != tag:
            node = node.parent
        if node is not self.root:
            self.cur = node.parent

    def handle_data(self, data):
        self.cur.children.append(data)


def parse(page):
    b = Builder()
    b.feed(page)
    return b.root


# --------------------------------------------------------------------------------------------
# Reading the run off the page
# --------------------------------------------------------------------------------------------
class Run:
    """Everything the page says, as data."""

    def __init__(self, root):
        self.root = root
        self.errors = []
        self.steps = root.find(lambda n: n.tag == 'li' and n.has_class('step'))
        self.levels = {}       # level -> its div
        self.stage_of = {}     # level -> stage number
        self.stage_top = {}    # stage number -> highest level in it
        for sec in root.find(lambda n: n.tag == 'section' and (n.get('id') or '').startswith('stage-')):
            no = int(sec.get('id').split('-')[1])
            for div in sec.find(lambda n: n.tag == 'div' and n.has_class('level')):
                lv = int(div.get('id').split('-')[1])
                self.levels[lv] = div
                self.stage_of[lv] = no
                self.stage_top[no] = max(self.stage_top.get(no, 0), lv)
        self.bases, self.tracks, self.singles, self.tubes = {}, {}, [], []
        for st in self.steps:
            kind = st.get('data-kind')
            level = self.level_of(st)
            if kind == 'bases':
                for pair in st.get('data-bases').split():
                    p, b = pair.split(':')
                    self.bases[p] = b
            elif kind == 'track':
                tid = st.get('data-track')
                if tid in self.tracks:
                    self.errors.append(f'track {tid} is placed twice')
                self.tracks[tid] = dict(
                    id=tid, piece=st.get('data-piece'), start=st.get('data-start') or None,
                    finish=st.get('data-finish'), level=int(st.get('data-level')),
                    start_level=int(st.get('data-start-level') or st.get('data-level')),
                    cup=st.get('data-cup'), topper=st.get('data-topper') or None,
                    jump=st.get('data-jump') == '1', bulge=st.get('data-bulge'),
                    spokes=st.get('data-spokes') == '1', node=st)
            elif kind == 'single':
                self.singles.append(dict(pillar=st.get('data-pillar'), piece=st.get('data-piece'),
                                         level=int(st.get('data-level')),
                                         toward=st.get('data-toward'), node=st))
            elif kind == 'tubes':
                for p in st.get('data-pillars').split():
                    self.tubes.append((p, int(st.get('data-level'))))
            else:
                self.errors.append(f'a step of unknown kind {kind!r}')
            if kind != 'bases' and st.get('data-level') and int(st.get('data-level')) != level:
                self.errors.append(f'a step says level {st.get("data-level")} under the heading '
                                   f'for level {level}')
        # where the pillars stand: from the first level map
        self.pos, self.spacing, self.origin = {}, None, None
        first = self.levels.get(1)
        if first is None:
            self.errors.append('no level 1')
            return
        circles = first.find(lambda n: n.tag == 'circle' and n.has_class('pillar'))
        xs = sorted({float(c.get('cx')) for c in circles})
        ys = sorted({float(c.get('cy')) for c in circles}, reverse=True)
        self.spacing = xs[1] - xs[0]
        self.origin = (xs[0], ys[0])
        for c in circles:
            self.pos[c.get('data-pillar')] = self.grid(float(c.get('cx')), float(c.get('cy')))

    def grid(self, cx, cy):
        return (round((cx - self.origin[0]) / self.spacing, 3),
                round((self.origin[1] - cy) / self.spacing, 3))

    def level_of(self, node):
        while node is not None:
            if node.tag == 'div' and node.has_class('level'):
                return int(node.get('id').split('-')[1])
            node = node.parent
        return None

    def base_h(self, p):
        return BASES_IN_BOX[self.bases[p]][1]

    def stacks(self, upto=99, errors=None):
        """Pillar -> {level: (kind, ref)} for everything placed at or below `upto`."""
        errors = self.errors if errors is None else errors
        st = {p: {} for p in self.bases}

        def put(p, lv, item):
            if p not in st:
                errors.append(f'{item} is on {p}, which has no base')
                return
            if lv in st[p]:
                errors.append(f'{p}{lv} holds two things: {st[p][lv]} and {item}')
            if lv <= self.base_h(p):
                errors.append(f'{item} at {p}{lv} is inside the {self.bases[p]}')
            st[p][lv] = item
        for t in self.tracks.values():
            if t['level'] <= upto:
                if t['start']:
                    put(t['start'], t['start_level'], ('start', t['id']))
                if not t['jump']:
                    put(t['finish'], t['level'], ('finish', t['id']))
                if t['spokes']:          # its hub, held over the bowl, takes the level above
                    put(t['finish'], t['level'] + 1, ('hub', t['id']))
        for s in self.singles:
            if s['level'] <= upto:
                put(s['pillar'], s['level'], ('single', s['piece']))
        for p, lv in self.tubes:
            if lv <= upto:
                put(p, lv, ('tube', None))
        for p, levels in st.items():
            if levels:
                gaps = [lv for lv in range(self.base_h(p) + 1, max(levels)) if lv not in levels]
                if gaps:
                    errors.append(f'{p} has nothing at level {gaps}')
        return st

    def top(self, st, p):
        return max(st[p]) if st[p] else self.base_h(p)

    def roll(self, st, start, met=None):
        """The tracks a marble runs, then 'dish:P', 'stuck:P' or 'loop'. Toppers and wheel
        holders it falls past go into `met`, as pillar+level ('G10')."""
        kind, ref = start.split(':')
        path = []
        if kind == 'top':
            pillar, above = ref, self.top(st, ref) + 1
        else:
            t = self.tracks[ref]
            path, pillar, above = [ref], t['finish'], t['level']
        while True:
            landed = None
            for lv in range(above - 1, self.base_h(pillar), -1):
                item = st[pillar].get(lv)
                if item and item[0] == 'single' and met is not None:
                    met.add(f'{pillar}{lv}')
                if item and item[0] == 'start':
                    landed = item[1]
                    break
            if landed is None:
                catch = BASES_IN_BOX[self.bases[pillar]][2]
                return path + [('dish:' if catch else 'stuck:') + pillar]
            if landed in path or len(path) > 200:
                return path + ['loop']
            path.append(landed)
            t = self.tracks[landed]
            pillar = t['finish']
            above = self.top(st, pillar) + 1 if t['jump'] else t['level']

    def stands(self, p):
        return STANDS.get(p, self.pos[p])

    def cup_stands(self, t):
        there, grid, cup = self.stands(t['finish']), self.pos[t['finish']], self.cup_pos(t)
        return (there[0] + cup[0] - grid[0], there[1] + cup[1] - grid[1])

    def cup_pos(self, t):
        x, y = self.pos[t['finish']]
        dx, dy = {'front': (0, -1), 'back': (0, 1), 'left': (-1, 0), 'right': (1, 0)}[t['cup']]
        return (x + dx, y + dy)

    def neighbours(self, a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1


# --------------------------------------------------------------------------------------------
# 1. The page
# --------------------------------------------------------------------------------------------
def check_page(page, template):
    errs = []
    if template.count(SLOT) != 1:
        errs.append('template.html must have one content slot')
    else:
        head, tail = template.split(SLOT)
        if not (page.startswith(head) and page.endswith(tail)):
            errs.append('index.html is not template.html with only the content written in')
    for pattern in (r'\bsrc\s*=', r'href\s*=\s*"(?!#|3d\.html#stage-\d+")', r'@import', r'url\(', r'<link\b',
                    r'<iframe\b', r'https?://'):
        if re.search(pattern, page, re.I):
            errs.append(f'the page loads or links to something outside it ({pattern})')
    return errs


# --------------------------------------------------------------------------------------------
# 2-3. The steps and the box
# --------------------------------------------------------------------------------------------
def footprint_points(run, st):
    """Sample points (x, y, z_low, z_high, owner) of everything that reaches past its pillar."""
    pts = []

    def disc(c, r, zlo, zhi, owner):
        out = [(c[0], c[1], zlo, zhi, owner)]
        for k in range(1, 4):
            for j in range(16):
                a = 2 * math.pi * j / 16
                out.append((c[0] + r * k / 3 * math.cos(a), c[1] + r * k / 3 * math.sin(a),
                            zlo, zhi, owner))
        return out

    def ring(c, r, zlo, zhi, owner):
        return [(c[0] + r * math.cos(2 * math.pi * j / 16), c[1] + r * math.sin(2 * math.pi * j / 16),
                 zlo, zhi, owner) for j in range(16)]

    def line(a, b, zlo, zhi, owner, rise=0.0):
        return [(a[0] + (b[0] - a[0]) * i / 10, a[1] + (b[1] - a[1]) * i / 10,
                 zlo + rise * i / 10, zhi + rise * i / 10, owner) for i in range(11)]

    for p in run.bases:
        pts.append((run.stands(p)[0], run.stands(p)[1], 0, run.top(st, p), 'pillar ' + p))
    for t in run.tracks.values():
        L, own = t['level'], t['id']
        f = run.stands(t['finish'])
        s = run.cup_stands(t) if t['cup'] else run.stands(t['start'])
        d = (f[0] - s[0], f[1] - s[1])
        beyond = lambda k: (f[0] + d[0] * k, f[1] + d[1] * k)
        piece = t['piece']
        if t['jump']:
            pts += line(s, f, L - 1, L, own)
        elif t['cup'] and t['topper']:
            pts += line(f, s, L - 0.5, L, own)
            r = SIZE['funnel'] if t['topper'].startswith('funnel') else SIZE['cup']
            pts += disc(s, r, L + 0.8, L + 2.5, own)
        elif t['cup']:
            pts += line(f, s, L - 0.5, L, own) + disc(s, SIZE['cup'], L - 0.5, L, own)
        elif piece == 'spiral_yellow':
            pts += disc(f, SIZE['spiral'], L - 0.4, t['start_level'] - 0.4, own)
        elif piece == 'dish_blue':       # the bowl sits on its middle ring and rises a level
            S = t['start_level']
            pts += disc(f, SIZE['dish'], L - 0.1, L + 1, own)
            pts += line(s, f, S - 0.5, S, own)
        elif piece == 'doubledish_tan':
            pts += disc(s, SIZE['double_dish'], t['start_level'] - 0.6, t['start_level'], own)
            pts += disc(f, SIZE['double_dish'], L - 0.6, L, own)
        elif piece in ('arc_grey', 'swoop_orange'):
            way, w, up = (SIZE['arc'], SIZE['arc_half'], SIZE['tail_rise']) if piece == 'arc_grey' \
                else (SIZE['swoop'], SIZE['swoop_half'], 0.5)
            S, end = t['start_level'], way[-1][0]
            level = lambda a: S + (L - S) * a if a <= 1 else L + up * (a - 1) / (end - 1)
            for side in (-w, 0, w):      # both walls of the channel and its middle
                at = [((s[0] + a * d[0] + (b + side) * d[1], s[1] + a * d[1] - (b + side) * d[0]),
                       level(a)) for a, b in way]
                for (here, z0), (there, z1) in zip(at, at[1:]):
                    pts += line(here, there, z0 - 0.5, z0, own, rise=z1 - z0)
        elif piece == 'halfcircle_pink':
            n = {'front': (0, -1), 'back': (0, 1), 'left': (-1, 0), 'right': (1, 0)}[t['bulge']]
            m = ((s[0] + f[0]) / 2, (s[1] + f[1]) / 2)
            r = SIZE['horseshoe']
            for j in range(13):
                a = math.pi * j / 12
                pts.append((m[0] + r * (math.cos(a) * d[0] + math.sin(a) * n[0]),
                            m[1] + r * (math.cos(a) * d[1] + math.sin(a) * n[1]), L - 0.5, L, own))
        elif piece == 'curl_magenta':
            pts += line(s, f, L - 0.5, L, own) + ring(s, SIZE['curl'], L - 0.5, L, own)
        elif piece == 'fig8_lightblue':
            pts += ring(s, SIZE['fig8'], L - 0.5, L, own) + ring(f, SIZE['fig8'], L - 0.5, L, own)
        elif piece == 'squiggle_brown':  # an S, out to both sides of the line between its rings
            rx, ry = d[1], -d[0]         # the right-hand side, going from start to finish
            way = [(s[0] + a * d[0] + b * rx, s[1] + a * d[1] + b * ry) for a, b in SIZE['squiggle']]
            for here, there in zip(way, way[1:]):
                pts += line(here, there, L - 0.5, L, own)
        elif piece == 'paddle_red':      # down a steep ramp to the wheel
            pts += line(s, f, t['start_level'] - 0.5, t['start_level'], own, rise=L - t['start_level'])
        else:
            pts += line(s, f, L - 0.5, L, own)
    for sg in run.singles:
        c, L, own = run.stands(sg['pillar']), sg['level'], f'{sg["pillar"]}{sg["level"]}'
        if sg['piece'].startswith('funnel'):
            pts += disc(c, SIZE['funnel'], L - 0.2, L + 1.5, own)
        elif sg['piece'].startswith('cup'):
            pts += disc(c, SIZE['cup'], L - 0.2, L + 0.8, own)
        elif sg['piece'] == 'holder_purple':
            q = run.stands(sg['toward'])
            tip = (c[0] + (q[0] - c[0]) * SIZE['arm'], c[1] + (q[1] - c[1]) * SIZE['arm'])
            pts += line(c, tip, L - 1.0, L + 0.4, own)
    # inside a ring is the pillar's own business (one thing per level)
    home = {t['id']: [t['start'], t['finish']] for t in run.tracks.values()}
    home.update({f'{s["pillar"]}{s["level"]}': [s['pillar']] for s in run.singles})
    return [pt for pt in pts if pt[4].startswith('pillar ') or not any(
        p and math.dist(pt[:2], run.stands(p)) < SIZE['ring'] for p in home[pt[4]])]


def touching(run, st):
    ok = set()
    for t in run.tracks.values():
        for p in (t['start'], t['finish']):
            if p:
                ok.add(frozenset((t['id'], 'pillar ' + p)))
        if t['jump']:
            ok.add(frozenset((t['id'], f'{t["finish"]}{run.top(st, t["finish"])}')))
    for s in run.singles:
        own = f'{s["pillar"]}{s["level"]}'
        ok.add(frozenset((own, 'pillar ' + s['pillar'])))
        below = st[s['pillar']].get(s['level'] - 1)
        if s['piece'] == 'holder_purple' and below and below[0] == 'start':
            ok.add(frozenset((own, below[1])))
    pts = footprint_points(run, st)
    found = set()
    for i, a in enumerate(pts):
        for b in pts[i + 1:]:
            if a[4] == b[4] or frozenset((a[4], b[4])) in ok:
                continue
            if min(a[3], b[3]) - max(a[2], b[2]) <= SIZE['height_gap']:
                continue
            gap = SIZE['pillar_gap'] if 'pillar ' in a[4] + b[4] else SIZE['plan_gap']
            if math.dist(a[:2], b[:2]) < gap:
                found.add(' and '.join(sorted((a[4], b[4]))))
    return sorted(found)


def check_steps(run):
    errs = list(run.errors)
    if not run.pos or set(run.pos) != set(run.bases):
        return errs + ['the level-1 map and the bases step name different pillars']
    st = run.stacks(errors=errs)
    tops = {p: run.top(st, p) for p in st}
    if sorted(run.levels) != list(range(1, max(tops.values()) + 1)):
        errs.append('the level headings do not run 1, 2, 3 ... to the top')
    order = [run.level_of(s) for s in run.steps]
    if order != sorted(order):
        errs.append('the steps are not in level order')
    # in the order given, each step puts its rings and tubes on top of what is already there
    placed = {p: set() for p in run.bases}
    for step in run.steps:
        kind = step.get('data-kind')
        if kind == 'track':
            t = run.tracks[step.get('data-track')]
            what = t['id']
            puts = ([(t['start'], t['start_level'])] if t['start'] else []) + \
                ([] if t['jump'] else [(t['finish'], t['level'])]) + \
                ([(t['finish'], t['level'] + 1)] if t['spokes'] else [])
        elif kind == 'single':
            what = step.get('data-piece')
            puts = [(step.get('data-pillar'), int(step.get('data-level')))]
        elif kind == 'tubes':
            what = 'a tube'
            puts = [(p, int(step.get('data-level'))) for p in step.get('data-pillars').split()]
        else:
            continue
        for p, lv in puts:
            if p not in placed or lv <= run.base_h(p):
                continue
            if lv > run.base_h(p) + 1 and lv - 1 not in placed[p]:
                errs.append(f'{what} goes on {p}{lv} before anything is on {p}{lv - 1}')
            if placed[p] and max(placed[p]) > lv:
                errs.append(f'{what} goes on {p}{lv} under {p}{max(placed[p])}, which is '
                            f'already on')
            placed[p].add(lv)
    for t in run.tracks.values():
        rise, ring = RAISED.get(t['piece'], 0), RAISED_RING.get(t['piece'], 'end ring')
        if t['start'] and t['start_level'] - t['level'] != rise:
            want = f'its {ring} a level above its {LOWER_RING.get(t["piece"], "middle ring")}' if rise == 1 else \
                f'its {ring} {rise} levels above' if rise else 'both rings at one level'
            errs.append(f'{t["id"]}, the {t["piece"]}, needs {want}; the step puts its start '
                        f'ring at level {t["start_level"]} and its finish ring at {t["level"]}')
    for p in st:
        if run.base_h(p) == 0:
            ends = [lv for lv, item in st[p].items() if item[0] in ('start', 'finish')]
            if not ends or min(ends) > 2:
                errs.append(f'{p} has no base, and nothing holds it up until level '
                            f'{min(ends) if ends else "-"}')
    grid = set(run.pos.values())
    for t in run.tracks.values():
        f = run.pos.get(t['finish'])
        if t['cup']:
            c = run.cup_pos(t)
            if c in grid:
                errs.append(f'{t["id"]}: its cup is where a pillar stands')
            if t['piece'] != 'twocup_white':
                errs.append(f'{t["id"]}: only a two-cup can stick out on its own')
        elif not run.neighbours(run.pos[t['start']], f):
            errs.append(f'{t["id"]} does not join neighbouring pillars')
        elif not t['jump'] and abs(math.dist(run.stands(t['start']), run.stands(t['finish'])) - 1) > 0.02:
            errs.append(f'{t["id"]} cannot reach across from {t["start"]} to {t["finish"]}')
        if t['jump'] and t['piece'] != 'chute_purple':
            errs.append(f'{t["id"]}: only the jump flies')
    for s in run.singles:
        p = s['pillar']
        if s['piece'].startswith(('funnel', 'cup')) and s['level'] != tops[p]:
            errs.append(f'the {s["piece"]} on {p}{s["level"]} is not on top')
        if s['piece'] == 'holder_purple':
            below = st[p].get(s['level'] - 1)
            if not below or below[0] != 'start' or run.tracks[below[1]]['finish'] != s['toward']:
                errs.append(f'the holder on {p}{s["level"]} is not right above a track running to '
                            f'{s["toward"]}')
    for t in run.tracks.values():
        if t['jump']:
            q = t['finish']
            item = st[q][tops[q]]
            if not (item[0] == 'single' and item[1].startswith('funnel')):
                errs.append(f'{t["id"]} does not land in a funnel')
            if tops[q] > t['level'] - 2:
                errs.append(f'{t["id"]}: the funnel on {q} is too high to land in')
            if not run.neighbours(run.pos[t['start']], run.pos[q]):
                errs.append(f'{t["id"]} lands too far away')
        if t['spokes'] and t['piece'] != 'dish_blue':
            errs.append(f'{t["id"]}: a steering wheel on a {t["piece"]}')
        # the user's photos: a blue dish is a bowl with a bare hole in the middle. The steering
        # wheel clips to the rim and carries the pillar over it; a tube straight on it is a plug
        if t['piece'] == 'dish_blue':
            q = t['finish']
            over = st[q].get(t['level'] + 1)
            if over and over[0] != 'hub' or not over and tops[q] > t['level']:
                errs.append(f'{t["id"]}: the bowl on {q} has its hole plugged by what stands on it')
        if t['piece'] == 'spiral_yellow':
            centre = run.pos[t['finish']]
            for q, qp in run.pos.items():
                if q not in (t['start'], t['finish']) and run.neighbours(qp, centre) \
                        and tops[q] > t['level'] - 2:
                    errs.append(f'{q} pokes up into the spiral')
    for pair in touching(run, st):
        errs.append('these would touch: ' + pair)
    return errs


def check_box(run):
    errs = []
    used = {}
    for t in run.tracks.values():
        used[t['piece']] = used.get(t['piece'], 0) + 1
        if t['topper']:
            used[t['topper']] = used.get(t['topper'], 0) + 1
    for s in run.singles:
        used[s['piece']] = used.get(s['piece'], 0) + 1
    used['wheel_yellow'] = used.get('paddle_red', 0) + used.get('holder_purple', 0)
    used['spokes_yellow'] = sum(1 for t in run.tracks.values() if t['spokes'])
    for key, n in used.items():
        have = TRACKS_IN_BOX.get(key, OTHERS_IN_BOX.get(key))
        if have is None:
            errs.append(f'{key} is not in the box')
        elif n > have:
            errs.append(f'{key}: {n} used, {have} in the box')
    bases = {}
    for b in run.bases.values():
        bases[b] = bases.get(b, 0) + 1
    for b, n in bases.items():
        if b not in BASES_IN_BOX:
            errs.append(f'{b} is not in the box')
        elif n > BASES_IN_BOX[b][0]:
            errs.append(f'{b}: {n} used, {BASES_IN_BOX[b][0]} in the box')
    if len(run.tubes) > TUBES_IN_BOX:
        errs.append(f'{len(run.tubes)} tubes, {TUBES_IN_BOX} in the box')
    return errs, used, bases


# --------------------------------------------------------------------------------------------
# 4-5. The tests and the finished run
# --------------------------------------------------------------------------------------------
def names(run):
    """The page's name for each piece, from its parts list."""
    out = {}
    for tr in run.root.find(lambda n: n.tag == 'tr' and (n.get('data-piece') or n.get('data-base'))):
        b = tr.find(lambda n: n.tag == 'b')
        out[tr.get('data-piece') or tr.get('data-base')] = b[0].text() if b else ''
    return out


def dish_words(run, p):
    x, y = run.pos[p]
    xs = sorted({q[0] for q in run.pos.values()})
    side = 'left' if x == xs[0] else 'right' if x == xs[-1] else 'middle'
    return f'front-{side} dish (on {p})' if y == 0 else f'dish (on {p})'


def check_tests(run):
    errs = []
    word = names(run)
    tests = run.root.find(lambda n: n.tag == 'div' and n.has_class('test'))
    if not tests:
        return ['no tests on the page']
    covered, passed = {}, {}
    for div in tests:
        key, stage = div.get('id'), int(div.get('data-stage'))
        top_level = run.stage_top.get(stage)
        if top_level is None:
            errs.append(f'{key}: stage {stage} has no levels')
            continue
        sec = div
        while sec is not None and not (sec.tag == 'section' and sec.get('id') == f'stage-{stage}'):
            sec = sec.parent
        if sec is None:
            errs.append(f'{key} sits outside stage {stage}')
        st = run.stacks(top_level, errors=[])
        start = div.get('data-start')
        kind, ref = start.split(':')
        if kind == 'top' and not st.get(ref):
            errs.append(f'{key}: nothing is built on {ref} yet')
            continue
        if kind == 'cup' and (ref not in run.tracks or run.tracks[ref]['level'] > top_level):
            errs.append(f'{key}: that cup is not built yet')
            continue
        met = set()
        path = run.roll(st, start, met)
        said = div.get('data-path').split()
        if path[:-1] != said or path[-1] != 'dish:' + div.get('data-dish'):
            errs.append(f'{key}: the page says {said} to dish {div.get("data-dish")}, the marble '
                        f'goes {path}')
        items = div.find(lambda n: n.tag == 'li')
        sentences = [li for li in items if li.get('data-track')]
        if [li.get('data-track') for li in sentences] != said:
            errs.append(f'{key}: the sentences do not follow the route')
        prev = None
        for li in sentences:
            t = run.tracks.get(li.get('data-track'))
            if t is None:
                continue
            text = li.text()
            if word.get(t['piece'], '?') not in text:
                errs.append(f'{key}: "{text}" does not name the {t["piece"]}')
            if not re.search(rf'\b{t["finish"]}\b', text):
                errs.append(f'{key}: "{text}" does not say it goes to {t["finish"]}')
            if prev is None and kind == 'top' and not re.search(rf'\b{ref}\b', text):
                errs.append(f'{key}: the first sentence does not start on {ref}')
            prev = t
        ends = [li for li in items if li.get('data-end')]
        dish = div.get('data-dish')
        if len(ends) != 1 or ends[0].get('data-end') != dish or \
                dish_words(run, dish) not in ends[0].text():
            errs.append(f'{key}: the last line does not say {dish_words(run, dish)}')
        intro = div.find(lambda n: n.tag == 'p')[0]
        chips = intro.chips()
        want = run.tracks[ref]['finish'] if kind == 'cup' else ref
        if chips != [want]:
            errs.append(f'{key}: says to drop the marble at {chips}, not {want}')
        if kind == 'top':
            item = st[ref][run.top(st, ref)]
            if item[0] == 'single' and word.get(item[1], '?') not in intro.text():
                errs.append(f'{key}: does not say the marble goes into the {item[1]}')
        else:
            cup = run.tracks[ref]
            if word.get(cup['topper'] or cup['piece'], '?') not in intro.text():
                errs.append(f'{key}: does not name the side cup or what tops it')
        covered.setdefault(stage, set()).update(said)
        passed.setdefault(stage, set()).update(met)
    for stage, top_level in run.stage_top.items():
        lo = min(lv for lv, s in run.stage_of.items() if s == stage)
        added = {t['id'] for t in run.tracks.values() if lo <= t['level'] <= top_level}
        missing = added - covered.get(stage, set())
        if missing:
            errs.append(f'stage {stage}: no test runs {sorted(missing)}')
        added = {f'{s["pillar"]}{s["level"]}' for s in run.singles if lo <= s['level'] <= top_level}
        missing = added - passed.get(stage, set())
        if missing:
            errs.append(f'stage {stage}: no test passes {sorted(missing)}')
    return errs


def check_finished(run):
    errs = []
    st = run.stacks(errors=[])
    reached = set()
    starts = ['top:' + p for p in st if st[p]] + ['cup:' + t for t, v in run.tracks.items() if v['cup']]
    for s in starts:
        path = run.roll(st, s)
        if not path[-1].startswith('dish:'):
            errs.append(f'a marble from {s} ends {path[-1]}')
        reached.update(path)
    for tid in run.tracks:
        if tid not in reached:
            errs.append(f'track {tid} is on no route')
    return errs


# --------------------------------------------------------------------------------------------
# 6-8. Words, pictures, claims
# --------------------------------------------------------------------------------------------
def check_words(run):
    errs = []
    word = names(run)
    side = {'front': 'in front of', 'back': 'behind', 'left': 'to the left of',
            'right': 'to the right of'}
    for t in run.tracks.values():
        node, text = t['node'], t['node'].text()
        want = [t['finish']] if t['cup'] else [t['start'], t['finish']]
        if node.chips() != want:
            errs.append(f'{t["id"]}: the step names pillars {node.chips()}, not {want}')
        if word.get(t['piece'], '?') not in text:
            errs.append(f'{t["id"]}: the step does not name the {t["piece"]}')
        if t['cup'] and (side[t['cup']] not in text or
                         (t['topper'] and word.get(t['topper'], '?') not in text)):
            errs.append(f'{t["id"]}: the step does not say where the cup goes or what tops it')
        if t['spokes'] and word.get('spokes_yellow', '?') not in text:
            errs.append(f'{t["id"]}: the step does not say to put the steering wheel on')
        if t['bulge'] and f'bulge out to the {t["bulge"]}' not in text:
            errs.append(f'{t["id"]}: the step does not say which way the curve bulges')
        if t['piece'] == 'squiggle_brown':
            a, b = run.pos[t['start']], run.pos[t['finish']]
            left = {(0, 1): 'back', (0, -1): 'front', (-1, 0): 'left', (1, 0): 'right'}.get(
                (round(a[1] - b[1]), round(b[0] - a[0])))
            if 'curl end on' not in text or 'window end on' not in text or \
                    f'swings out to the {left} first' not in text:
                errs.append(f'{t["id"]}: the step does not say which end of the squiggle goes '
                            f'where, or that it swings out to the {left} first')
        if not t['cup'] and t['start']:
            a, b = run.pos[t['start']], run.pos[t['finish']]
            way = {(0, -1): 'front', (0, 1): 'back', (-1, 0): 'left', (1, 0): 'right'}.get(
                (round(b[0] - a[0]), round(b[1] - a[1])))
            if t['piece'] in ('arc_grey', 'swoop_orange', 'chute_purple') and \
                    f'to the {way}' not in text:
                errs.append(f'{t["id"]}: the step does not say it points to the {way}')
            on = {'front': 'left', 'left': 'back', 'back': 'right', 'right': 'front'}.get(way)
            if t['piece'] in ('arc_grey', 'swoop_orange') and f'on its {on} side' not in text:
                errs.append(f'{t["id"]}: the step does not say its channel passes on the {on}')
        if t['start'] and t['start_level'] != t['level'] and \
                f'level {t["start_level"]}' not in text:
            errs.append(f'{t["id"]}: the step does not say its '
                        f'{RAISED_RING.get(t["piece"], "end ring")} goes on at level '
                        f'{t["start_level"]}')
        if t['start'] and not t['jump'] and t['piece'] not in ('dish_blue', 'spiral_yellow') \
                and '(start)' not in text and 'start end' not in text:
            errs.append(f'{t["id"]}: the step does not say which end is the start')
    for s in run.singles:
        text, chips = s['node'].text(), s['node'].chips()
        want = [s['pillar'], s['toward']] if s['toward'] else [s['pillar']]
        if chips != want or word.get(s['piece'], '?') not in text:
            errs.append(f'the {s["piece"]} step on {s["pillar"]} names {chips}')
    for st in run.steps:
        if st.get('data-kind') == 'tubes' and st.chips() != st.get('data-pillars').split():
            errs.append(f'the tubes step at level {st.get("data-level")} names other pillars')
        if st.get('data-kind') == 'bases':
            if st.chips() != list(run.bases):
                errs.append('the bases step names other pillars')
            for p, b in run.bases.items():
                if b == 'table':
                    if not re.search(rf'\b{p} none \(its first tube stands straight on the '
                                     rf'table\)', ' '.join(st.text().split())):
                        errs.append(f'the bases step does not say {p} stands on the table')
                elif word.get(b, '?') not in st.text():
                    errs.append(f'the bases step does not name the {b}')
    return errs


def check_pictures(run):
    errs = []
    st = run.stacks(errors=[])
    tops = {p: run.top(st, p) for p in st}
    for lv, div in run.levels.items():
        svgs = div.find(lambda n: n.tag == 'svg')
        if len(svgs) != 1 or svgs[0].get('data-level') != str(lv):
            errs.append(f'level {lv}: no map, or the map of another level')
            continue
        svg = svgs[0]
        drawn = {}
        for g in svg.find(lambda n: n.tag == 'g' and n.has_class('arrow')):
            drawn[g.get('data-track')] = (g.get('data-from'), g.get('data-to'), g)
        here = {t['id']: t for t in run.tracks.values() if t['level'] == lv}
        if set(drawn) != set(here):
            errs.append(f'level {lv}: the map draws {sorted(drawn)}, the steps place {sorted(here)}')
            continue
        cups = [run.grid(float(c.get('cx')), float(c.get('cy')))
                for c in svg.find(lambda n: n.tag == 'circle' and n.has_class('cup'))]
        for tid, (frm, to, g) in drawn.items():
            t = here[tid]
            if to != t['finish'] or frm != (t['start'] or 'cup'):
                errs.append(f'level {lv}: the arrow for {tid} runs {frm} to {to}')
                continue
            a = run.cup_pos(t) if t['cup'] else run.pos[t['start']]
            b = run.pos[t['finish']]
            if t['cup'] and run.cup_pos(t) not in cups:
                errs.append(f'level {lv}: the cup of {tid} is not drawn where it goes')
            ln = g.find(lambda n: n.tag == 'line')[0]
            vx = float(ln.get('x2')) - float(ln.get('x1'))
            vy = float(ln.get('y1')) - float(ln.get('y2'))      # the map's y runs down
            wx, wy = b[0] - a[0], b[1] - a[1]
            if vx * wx + vy * wy <= 0 or abs(vx * wy - vy * wx) > 1e-6 * (abs(vx) + abs(vy)) + 0.2:
                errs.append(f'level {lv}: the arrow for {tid} points the wrong way')
        for c in svg.find(lambda n: n.tag == 'circle' and n.has_class('pillar')):
            p = c.get('data-pillar')
            done = c.get('fill') == 'none'
            if done != (lv > tops[p]):
                errs.append(f'level {lv}: pillar {p} is drawn {"finished" if done else "in use"}')
    # the build chart
    cells = {(td.get('data-pillar'), int(td.get('data-level'))): td
             for td in run.root.find(lambda n: n.tag == 'td' and n.get('data-pillar'))}
    for p in st:
        for lv in range(1, max(tops.values()) + 1):
            td = cells.get((p, lv))
            if td is None:
                errs.append(f'the chart has no square for {p}{lv}')
                continue
            item = st[p].get(lv)
            if lv <= run.base_h(p):
                want = ('base', None)
            elif item is None:
                want = ('none', None)
            elif item[0] in ('start', 'finish'):
                want = (item[0], item[1])
            elif item[0] == 'single':
                want = ('single', item[1])
            elif item[0] == 'hub':
                want = ('hub', None)
            else:
                want = ('tube', None)
            got = (td.get('data-kind'), td.get('data-track') or td.get('data-piece'))
            if got != want:
                errs.append(f'the chart square {p}{lv} shows {got}, the steps make it {want}')
            letter = {'start': 'S', 'finish': 'F'}.get(want[0])
            if letter and td.text().strip() != letter:
                errs.append(f'the chart square {p}{lv} is not marked {letter}')
    return errs


def check_claims(run, used, bases):
    errs = []
    st = run.stacks(errors=[])
    tops = {p: run.top(st, p) for p in st}
    facts = {b.get('data-fact'): int(b.text()) for b in run.root.find(
        lambda n: n.tag == 'b' and n.get('data-fact'))}
    long_way = [x for x in run.roll(st, 'top:B') if x in run.tracks]
    tests = run.root.find(lambda n: n.tag == 'div' and n.has_class('test'))
    table = run.root.find(lambda n: n.tag == 'tr' and n.get('data-start'))
    want = {'tracks': len(run.tracks), 'long-way': len(long_way), 'starts': len(table),
            'levels': max(tops.values()), 'tests': len(tests), 'tubes': len(run.tubes)}
    for key, value in want.items():
        if facts.get(key) != value:
            errs.append(f'the page says {facts.get(key)} {key}, the steps make it {value}')
    for node in run.root.find(lambda n: n.get('data-start') and n.get('data-tracks')):
        path = run.roll(st, node.get('data-start'))
        n = len([x for x in path if x in run.tracks])
        if int(node.get('data-tracks')) != n:
            errs.append(f'{node.get("data-start")}: the page says {node.get("data-tracks")} '
                        f'tracks, the marble runs {n}')
        if node.get('data-dish') and 'dish:' + node.get('data-dish') != path[-1]:
            errs.append(f'{node.get("data-start")}: the page says dish {node.get("data-dish")}')
    listed = [li.get('data-track') for li in run.root.find(
        lambda n: n.tag == 'li' and n.get('data-track') and n.parent.has_class('longway'))]
    if listed != long_way:
        errs.append(f'the long way down is listed as {listed}, the marble runs {long_way}')
    for tr in run.root.find(lambda n: n.tag == 'tr' and n.get('data-used')):
        key = tr.get('data-piece') or tr.get('data-base')
        n = len(run.tubes) if key == 'tube' else bases.get(key) if tr.get('data-base') else used.get(key)
        if int(tr.get('data-used')) != n:
            errs.append(f'the parts list says {tr.get("data-used")} {key}, the steps use {n}')
    for li in run.root.find(lambda n: n.tag == 'li' and n.get('data-pillar')
                            and n.parent.has_class('pillars')):
        p = li.get('data-pillar')
        levels = [int(x) for x in re.findall(r'\((\d+)\)', li.text())]
        if levels != sorted(lv for lv in st[p] if lv > run.base_h(p)):
            errs.append(f'the pillar list for {p} does not match its stack')
    return errs


# --------------------------------------------------------------------------------------------
# 9. The 3D page
# --------------------------------------------------------------------------------------------
# All the 3D page may load from outside: three.js and its orbit controls, one pinned version
THREE_JS = ['https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js',
            'https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js']
# the scene's names for the estimates in SIZE
SCENE_SIZE = {'spiral_radius': 'spiral', 'dish_radius': 'dish', 'double_dish_radius': 'double_dish',
              'tail_rise': 'tail_rise', 'arc_path': 'arc', 'swoop_path': 'swoop',
              'arc_half': 'arc_half', 'swoop_half': 'swoop_half',
              'horseshoe_radius': 'horseshoe', 'curl_radius': 'curl', 'fig8_radius': 'fig8',
              'funnel_radius': 'funnel', 'cup_radius': 'cup', 'holder_arm': 'arm',
              'ring_radius': 'ring', 'squiggle_path': 'squiggle'}
SCENE_RE = re.compile(r'(<script type="application/json" id="scene">)(.*?)(</script>)', re.S)


def words(node):
    return ' '.join(node.text().split())


def shape(node):
    """A node and everything in it, as nested tuples: two pages' copies compare equal."""
    kids = tuple(' '.join(c.split()) if isinstance(c, str) else shape(c)
                 for c in node.children if not isinstance(c, str) or c.strip())
    return node.tag, tuple(sorted(node.attrs.items())), kids


def scene_items(scene, errs):
    """The scene's pieces, keyed like the build page's: what each is and where."""
    got = {}
    for it in scene.get('items', []):
        if it['kind'] == 'track':
            cup = tuple(float(v) for v in it['cupAt']) if it.get('cupAt') else None
            key = f'track {it["id"]}'
            val = (it['piece'], it.get('start'), it['finish'], it['level'],
                   it.get('startLevel', it['level']) if it.get('start') else None, it.get('cup'),
                   it.get('topper'), bool(it.get('jump')), it.get('bulge'), cup,
                   bool(it.get('spokes')))
        elif it['kind'] == 'single':
            key, val = f'{it["piece"]} on {it["pillar"]}{it["level"]}', (it.get('toward'),)
        elif it['kind'] == 'tube':
            key, val = f'tube on {it["pillar"]}{it["level"]}', ()
        else:
            errs.append(f'the 3D scene has an item of unknown kind {it["kind"]!r}')
            continue
        if key in got:
            errs.append(f'the 3D page places the {key} twice')
        got[key] = val
    return got


def check_3d(run, page, page3d, template3d):
    errs = []
    # each build-page stage sends you to its own 3D view
    for sec in run.root.find(lambda n: n.tag == 'section' and re.fullmatch(r'stage-[1-9]\d*', n.get('id') or '')):
        no = sec.get('id').split('-')[1]
        hrefs = [a.get('href') for a in sec.find(lambda n: n.tag == 'a' and (n.get('href') or '').startswith('3d.html'))]
        if hrefs != [f'3d.html#stage-{no}']:
            errs.append(f'stage {no} on the build page links to {hrefs or "no 3D view"}, not to its own')
    # template_3d.html with only the content written in; from outside, three.js and nothing else
    if template3d.count(SLOT) != 1:
        return errs + ['template_3d.html must have one content slot']
    head, tail = template3d.split(SLOT)
    if not (page3d.startswith(head) and page3d.endswith(tail)):
        return errs + ['3d.html is not template_3d.html with only the content written in']
    loads = re.findall(r'<script\b[^>]*\bsrc\s*=\s*"([^"]*)"', page3d)
    if loads != THREE_JS:
        errs.append(f'the 3D page loads {loads}, not only three.js 0.128.0')
    rest = re.sub(r'<script src="[^"]*"></script>', '', page3d)
    for pattern in (r'\bsrc\s*=', r'@import', r'url\(', r'<link\b', r'<iframe\b', r'https?://',
                    r'\bfetch\b', r'XMLHttpRequest', r'\bimport\s*\('):
        if re.search(pattern, rest, re.I):
            errs.append(f'the 3D page loads something besides three.js ({pattern})')
    root3 = parse(page3d)
    for node in root3.find(lambda n: n.get('href') is not None):
        if not re.fullmatch(r'#stage-\d+|index\.html#stage-\d+', node.get('href')):
            errs.append(f'the 3D page links to {node.get("href")}')
    m = SCENE_RE.search(page3d[len(head):len(page3d) - len(tail)])
    if not m:
        return errs + ['the 3D page has no scene']
    scene = json.loads(m.group(2))
    ids = [it['id'] for it in scene.get('items', [])]
    if len(ids) != len(set(ids)):
        errs.append('two pieces in the 3D scene share an id')

    # where the pillars stand and what they stand on
    pillars = scene.get('pillars', {})
    if set(pillars) != set(run.pos):
        errs.append(f'the 3D page has pillars {sorted(pillars)}, the maps {sorted(run.pos)}')
    for p, q in pillars.items():
        if p not in run.pos:
            continue
        if math.dist((q['x'], q['y']), run.stands(p)) > 1e-9:
            errs.append(f'in 3D pillar {p} stands at ({q["x"]}, {q["y"]}), it should be at {run.stands(p)}')
        base = run.bases.get(p)
        _, levels, catches = BASES_IN_BOX.get(base, (0, None, None))
        if (q['base'], q['levels'], q['catches']) != (base, levels, catches):
            errs.append(f'in 3D pillar {p} stands on {q["base"]} ({q["levels"]} levels), on the '
                        f'build page on {base} ({levels})')

    # the same pieces at the same levels on the same pillars
    want = {}
    for t in run.tracks.values():
        want[f'track {t["id"]}'] = (t['piece'], t['start'], t['finish'], t['level'],
                                    t['start_level'] if t['start'] else None, t['cup'],
                                    t['topper'], t['jump'], t['bulge'],
                                    run.cup_stands(t) if t['cup'] else None, t['spokes'])
    for x in run.singles:
        want[f'{x["piece"]} on {x["pillar"]}{x["level"]}'] = (x['toward'],)
    for p, lv in run.tubes:
        want[f'tube on {p}{lv}'] = ()
    got = scene_items(scene, errs)
    for k in sorted(set(want) - set(got)):
        errs.append(f'the 3D page leaves out the {k}')
    for k in sorted(set(got) - set(want)):
        errs.append(f'the 3D page adds a {k} that the build page does not place')
    for k in sorted(set(want) & set(got)):
        if want[k] != got[k]:
            errs.append(f'the {k} in 3D is {got[k]}, on the build page {want[k]}')

    # in the parts list's names and colours, at the estimated sizes
    pieces = scene.get('pieces', {})
    for tr in run.root.find(lambda n: n.tag == 'tr' and (n.get('data-piece') or n.get('data-base'))):
        key = tr.get('data-piece') or tr.get('data-base')
        chip = tr.find(lambda n: n.tag == 'span' and n.has_class('chip'))
        b = tr.find(lambda n: n.tag == 'b')
        if not chip or not b:
            continue
        nm, col = b[0].text(), chip[0].get('style', '').split('background:')[-1].strip().lower()
        q = pieces.get(key)
        if q is None:
            errs.append(f'the 3D page has no {nm}')
        elif q['name'] != nm or q['colour'].lower() != col:
            errs.append(f'the {nm} is drawn as {q["name"]} in {q["colour"]} in 3D, {col} on the build page')
    for it in scene.get('items', []):
        for key in (it.get('piece'), it.get('topper')):
            if key and key not in pieces:
                errs.append(f'the 3D scene has no colour for {key}')
    geo = scene.get('geometry', {})
    for k, mine in SCENE_SIZE.items():
        if geo.get(k) != SIZE[mine]:
            errs.append(f'the 3D page draws {k} as {geo.get(k)}; the estimate is {SIZE[mine]}')

    # the same stages, and tests that roll where the build page's do
    cards = {d.get('id'): d for d in run.root.find(lambda n: n.tag == 'div' and n.has_class('test'))}
    stages = scene.get('stages', [])
    if [x['number'] for x in stages] != sorted(run.stage_top):
        errs.append(f'the 3D page has stages {[x["number"] for x in stages]}, the build page '
                    f'{sorted(run.stage_top)}')
    for x in stages:
        no = x['number']
        levels = sorted(lv for lv, n in run.stage_of.items() if n == no)
        if not levels:
            continue
        if x['levels'] != [levels[0], levels[-1]]:
            errs.append(f'stage {no} is levels {x["levels"]} in 3D, {levels[0]}-{levels[-1]} on the build page')
        mine = sorted(k for k, d in cards.items() if d.get('data-stage') == str(no))
        if sorted(f'test-{t["id"]}' for t in x['tests']) != mine:
            errs.append(f'stage {no} has tests {[t["id"] for t in x["tests"]]} in 3D, {mine} on the build page')
        st = run.stacks(upto=levels[-1], errors=[])
        for t in x['tests']:
            card = cards.get(f'test-{t["id"]}')
            if card is not None:
                said = (card.get('data-start'), card.get('data-path').split(), card.get('data-dish'))
                if (t['start'], t['path'], t['dish']) != said:
                    errs.append(f'test {t["id"]} in 3D starts {t["start"]} and runs {t["path"]} to '
                                f'{t["dish"]}; the build page says {said}')
            rolled = run.roll(st, t['start'])
            if rolled != t['path'] + ['dish:' + t['dish']]:
                errs.append(f'test {t["id"]} in 3D runs {t["path"]} to {t["dish"]}, but a marble goes {rolled}')

    # each level panel: the build page's map, note and steps; each test panel: its cards
    order, expect = [], []
    for no in sorted(run.stage_top):
        expect += [(no, f'level-{lv}') for lv in sorted(lv for lv, n in run.stage_of.items() if n == no)]
        expect.append((no, 'test'))
    for sec in root3.find(lambda n: n.tag == 'section' and n.has_class('panel')):
        no, step = int(sec.get('data-stage')), sec.get('data-step')
        order.append((no, step))
        if step.startswith('level-'):
            lv = int(step.split('-')[1])
            div = run.levels.get(lv)
            if div is None or run.stage_of.get(lv) != no:
                continue
            maps = [shape(x) for x in div.find(lambda n: n.tag == 'svg')]
            if [shape(x) for x in sec.find(lambda n: n.tag == 'svg')] != maps:
                errs.append(f"level {lv}: the 3D page's map is not the build page's")
            notes = [words(n) for n in div.find(lambda n: n.tag == 'p' and n.has_class('quiet'))]
            notes3 = [words(n) for n in sec.find(lambda n: n.tag == 'p' and n.has_class('quiet'))
                      if not words(n).startswith('The map is this level')]
            steps = [(tuple(sorted(li.attrs.items())), words(li))
                     for li in div.find(lambda n: n.tag == 'li' and n.has_class('step'))]
            steps3 = [(tuple(sorted(li.attrs.items())), words(li)) for li in sec.find(lambda n: n.tag == 'li')]
            if steps3 != steps or notes3 != notes:
                errs.append(f"level {lv}: the 3D page's steps are not the build page's, word for word")
        elif step == 'test':
            mine = sorted(k for k, d in cards.items() if d.get('data-stage') == str(no))
            cards3 = sec.find(lambda n: n.tag == 'div' and n.has_class('test'))
            if sorted(c.get('id') for c in cards3) != mine:
                errs.append(f'stage {no}: the 3D page shows tests {[c.get("id") for c in cards3]}, '
                            f'the build page {mine}')
            for c3 in cards3:
                c = cards.get(c3.get('id'))
                if c is None:
                    continue
                said = [(n.tag, words(n)) for n in c.walk() if n.tag in ('h3', 'p', 'li')]
                said3 = [(n.tag, words(n)) for n in c3.walk() if n.tag in ('h3', 'p', 'li')]
                if said3 != said or c3.attrs != c.attrs:
                    errs.append(f"{c3.get('id')}: the 3D page's card is not the build page's")
                rolls = [b.get('data-roll') for b in c3.find(lambda n: n.tag == 'button')]
                if rolls != [c3.get('id')[len('test-'):]]:
                    errs.append(f"{c3.get('id')}: its button in 3D rolls {rolls}")
    if order != expect:
        errs.append(f"the 3D page steps through {order}, not the build page's levels and tests")
    links = [a.get('href') for a in root3.find(lambda n: n.tag == 'a' and n.get('data-stage-link'))]
    if links != [f'#stage-{no}' for no in sorted(run.stage_top)]:
        errs.append(f"the 3D page's stage links are {links}")
    return errs


# --------------------------------------------------------------------------------------------
# Running
# --------------------------------------------------------------------------------------------
def checks(page, template, page3d, template3d):
    """All checks on the build page and the 3D page; returns {section: [errors]}."""
    out = {'1 page': check_page(page, template)}
    try:
        run = Run(parse(page))
        out['2 steps'] = check_steps(run)
        box, used, bases = check_box(run)
        out['3 box'] = box
        out['4 tests'] = check_tests(run)
        out['5 finished run'] = check_finished(run)
        out['6 words'] = check_words(run)
        out['7 pictures'] = check_pictures(run)
        out['8 claims'] = check_claims(run, used, bases)
        out['9 3D page'] = check_3d(run, page, page3d, template3d)
    except (KeyError, ValueError, IndexError, TypeError, AttributeError) as exc:
        out['reading the page'] = [f'{type(exc).__name__}: {exc}']
    return out


def read_pages():
    return [(HERE / name).read_text(encoding='utf-8')
            for name in ('index.html', 'template.html', '3d.html', 'template_3d.html')]


def run_checks():
    page, template, page3d, template3d = read_pages()
    results = checks(page, template, page3d, template3d)
    bad = 0
    for section, errs in results.items():
        print(f'{section}: {"ok" if not errs else str(len(errs)) + " problem(s)"}')
        for e in errs[:20]:
            print('   ', e)
        bad += len(errs)
    run = Run(parse(page))
    st = run.stacks(errors=[])
    levels3d, rolls3d = page3d.count('data-step="level-'), page3d.count('data-roll="')
    print(f'\n{len(run.tracks)} tracks, {len(run.tubes)} tubes, '
          f'{len(run.root.find(lambda n: n.tag == "div" and n.has_class("test")))} tests; '
          f'the long way down runs {len([x for x in run.roll(st, "top:B") if x in run.tracks])} tracks; '
          f'the 3D page shows {levels3d} levels and {rolls3d} tests to roll')
    print('all checks passed' if not bad else f'{bad} problem(s)')
    return 0 if not bad else 1


# --self-test: faults planted on purpose -------------------------------------------------------
def step_li(page, pattern):
    """The whole <li> of the first step whose opening tag matches pattern."""
    m = re.search(r'<li class="step"[^>]*' + pattern + r'[^>]*>.*?</li>', page, re.S)
    if not m:
        raise ValueError(f'no step matching {pattern}')
    return m.group(0)


def into_level(page, level, li):
    """Add a step to the end of a level's list, as if it were written there."""
    m = re.search(rf'<div class="level" id="level-{level}">.*?</ul>', page, re.S)
    if not m:
        raise ValueError(f'no level {level}')
    return page[:m.end() - 5] + li + page[m.end() - 5:]


def move_step(page, pattern, level):
    li = step_li(page, pattern)
    moved = re.sub(r'data-level="\d+"', f'data-level="{level}"', li, count=1)
    return into_level(page.replace(li, '', 1), level, moved)


def plant_swap_ends(page):
    li = step_li(page, r'data-piece="(?:straight|s_)[a-z_]*"')
    tag = li[:li.index('>') + 1]
    s = re.search(r'data-start="(\w)"', tag).group(1)
    f = re.search(r'data-finish="(\w)"', tag).group(1)
    new = tag.replace(f'data-start="{s}"', 'data-start="#"').replace(
        f'data-finish="{f}"', f'data-finish="{s}"').replace('data-start="#"', f'data-start="{f}"')
    return page.replace(tag, new, 1)


def plant_wrong_dish(page):
    m = re.search(r'(<div class="test"[^>]*data-dish=")(\w)(")', page)
    other = 'I' if m.group(2) == 'G' else 'G'
    return page[:m.start(2)] + other + page[m.end(2):]


def plant_missing_tube(page):
    m = re.search(r'(<li class="step" data-kind="tubes" data-pillars=")(\w) ', page)
    return page[:m.start(2)] + page[m.end(0):]


def plant_holder_up(page):
    li = step_li(page, r'data-piece="holder_purple"')
    level = int(re.search(r'data-level="(\d+)"', li).group(1))
    return move_step(page, r'data-piece="holder_purple"', level + 2)


def plant_holder_turned(page):
    li = step_li(page, r'data-piece="holder_purple"')
    toward = re.search(r'data-toward="(\w)"', li).group(1)
    other = 'E' if toward != 'E' else 'C'
    return page.replace(li, li.replace(f'data-toward="{toward}"', f'data-toward="{other}"'), 1)


def plant_arrow_backwards(page):
    m = re.search(r'<g class="arrow" data-track="(\w+)" data-from="(\w)" data-to="(\w)"', page)
    return page.replace(m.group(0), f'<g class="arrow" data-track="{m.group(1)}" '
                                    f'data-from="{m.group(3)}" data-to="{m.group(2)}"', 1)


def plant_chart_square(page):
    m = re.search(r'<td class="tube" data-pillar="(\w)" data-level="(\d+)" data-kind="tube"', page)
    return page.replace(m.group(0), m.group(0).replace('data-kind="tube"', 'data-kind="none"'), 1)


def plant_fact(page):
    m = re.search(r'<b data-fact="long-way">(\d+)</b>', page)
    return page.replace(m.group(0), f'<b data-fact="long-way">{int(m.group(1)) + 1}</b>', 1)


def plant_external(page):
    return page.replace('<footer>', '<img alt="" src="https://example.com/x.png"><footer>', 1)


def plant_sentence(page):
    m = re.search(r'<li data-track="(\w+)">It drops down (\w) onto the ([a-z\- ]+?),', page)
    return page.replace(m.group(0), m.group(0).replace(m.group(3), 'mystery piece'), 1)


def plant_step_words(page):
    li = step_li(page, r'data-piece="straight_red"')
    chips = re.findall(r'<b class="p">(\w)</b>', li)
    wrong = li.replace(f'<b class="p">{chips[0]}</b>', '<b class="p">E</b>', 1)
    return page.replace(li, wrong, 1)


def plant_drop_test(page):
    m = re.search(r'<div class="test" id="test-2b".*?</div>', page, re.S)
    return page.replace(m.group(0), '', 1)


def plant_drop_holder_test(page):
    """Stage 4's test from the top of G is the only one past G's cup and wheel holder."""
    m = re.search(r'<div class="test" id="test-4\w" data-stage="4" data-start="top:G".*?</div>',
                  page, re.S)
    return page.replace(m.group(0), '', 1)


def plant_spiral_crowded(page):
    """Build D up into the spiral: tubes on D from its top to just under the spiral."""
    spiral = step_li(page, r'data-piece="spiral_yellow"')
    top = int(re.search(r'data-level="(\d+)"', spiral).group(1))
    run = Run(parse(page))
    st = run.stacks(errors=[])
    d_top = run.top(st, 'D')
    for lv in range(d_top + 1, top):
        page = into_level(page, lv, f'<li class="step" data-kind="tubes" data-pillars="D" '
                                    f'data-level="{lv}"><span><b class="p">D</b></span></li>')
    return page


def plant_base(page):
    m = re.search(r'data-bases="([^"]*)"', page)
    swapped = m.group(1).replace('B:legs_orange', 'B:cone_blue', 1)
    return page.replace(m.group(0), f'data-bases="{swapped}"', 1)


def plant_bare_pillar(page):
    """E's base taken away, and a tube put in its place: E stands loose up to level 5."""
    m = re.search(r'data-bases="([^"]*)"', page)
    page = page.replace(m.group(0), 'data-bases="{}"'.format(
        re.sub(r'E:\w+', 'E:table', m.group(1))), 1)
    return into_level(page, 1, '<li class="step" data-kind="tubes" data-pillars="E" '
                               'data-level="1"><span><b class="p">E</b></span></li>')


def plant_spokes_twice(page):
    """A steering wheel on both blue dishes: the photos show one."""
    m = re.search(r'<li class="step" data-kind="track"[^>]*data-piece="dish_blue"'
                  r'(?![^>]*data-spokes)[^>]*', page)
    return page.replace(m.group(0), m.group(0) + ' data-spokes="1"', 1)


def plant_spokes_on_straight(page):
    m = re.search(r'<li class="step" data-kind="track"[^>]*data-piece="straight_red"[^>]*', page)
    return page.replace(m.group(0), m.group(0) + ' data-spokes="1"', 1)


def plant_dish_tube(page):
    """A tube standing in the bowl under the steering wheel, as the steps once had it."""
    m = re.search(r'data-piece="dish_blue" data-start="\w" data-finish="(\w)" data-level="(\d+)"'
                  r'[^>]*data-spokes', page)
    p, lv = m.group(1), int(m.group(2)) + 1
    return into_level(page, lv, f'<li class="step" data-kind="tubes" data-pillars="{p}" '
                                f'data-level="{lv}"><span><b class="p">{p}</b></span></li>')


def plant_across_the_gap(page):
    """The tan double dish from I to H, where the user could not make it reach."""
    li = step_li(page, r'data-piece="doubledish_tan"')
    new = re.sub(r'data-start="\w" data-finish="\w"', 'data-start="I" data-finish="H"', li, count=1)
    return page.replace(li, new, 1)


def plant_bowl_plugged(page):
    """A tube on the open bowl's hole: the plan the user caught, where no marble could drop."""
    m = re.search(r'data-piece="dish_blue" data-start="\w" data-finish="(\w)" data-level="(\d+)"'
                  r'(?![^>]*data-spokes)', page)
    p, lv = m.group(1), int(m.group(2)) + 1
    return into_level(page, lv, f'<li class="step" data-kind="tubes" data-pillars="{p}" '
                                f'data-level="{lv}"><span><b class="p">{p}</b></span></li>')


def plant_track_in_tail(page):
    """The first sketch's kind of mistake: a track where a grey arc's tail runs. A straight from C
    to F, level with the arc from B to C, crosses its channel."""
    lv = re.search(r'data-piece="arc_grey" data-start="B" data-finish="C" data-level="(\d+)"', page).group(1)
    return into_level(page, lv, f'<li class="step" data-kind="track" data-track="X1" '
                                f'data-piece="straight_red" data-start="C" data-finish="F" '
                                f'data-level="{lv}"><span><b class="p">C</b> '
                                f'<b class="p">F</b></span></li>')


def tail_pair(page):
    """What the clearance check must say about plant_track_in_tail: the arc and the new track."""
    arc = re.search(r'data-track="(\w+)" data-piece="arc_grey" data-start="B"', page).group(1)
    return 'these would touch: ' + ' and '.join(sorted((arc, 'X1')))


def plant_arc_flat(page):
    """A grey arc with both rings at one level, as the layout first had it."""
    li = step_li(page, r'data-piece="arc_grey"')
    return page.replace(li, re.sub(r' data-start-level="\d+"', '', li, count=1), 1)


def plant_dish_flat(page):
    """A blue dish with its spout ring at its middle ring's level, as the layout first had it."""
    li = step_li(page, r'data-piece="dish_blue"')
    return page.replace(li, re.sub(r' data-start-level="\d+"', '', li, count=1), 1)


def plant_flat(piece):
    """One of the other stepped pieces with both rings at one level, as the layout first had it."""
    def plant(page):
        li = step_li(page, rf'data-piece="{piece}"')
        return page.replace(li, re.sub(r' data-start-level="\d+"', '', li, count=1), 1)
    return plant


def plant_legs_short(page):
    """A tube on B at level 3, where the orange legs still are: the plan once had them as 2."""
    return into_level(page, 3, '<li class="step" data-kind="tubes" data-pillars="B" '
                               'data-level="3"><span><b class="p">B</b></span></li>')


def plant_3d_dish_flat(page3d):
    def flatten(scene):
        dish = next(it for it in scene['items'] if it.get('startLevel') and it['piece'] == 'dish_blue')
        del dish['startLevel']
    return scene_edit(page3d, flatten)


def plant_arc_early(page):
    """A grey arc fitted first on its level, before the ring its end ring goes on top of."""
    li = step_li(page, r'data-piece="arc_grey"')
    level = int(re.search(r'data-level="(\d+)"', li).group(1))
    page = page.replace(li, '', 1)
    m = re.search(rf'<div class="level" id="level-{level}">.*?<ul class="steps">', page, re.S)
    return page[:m.end()] + li + page[m.end():]


def plant_jump_off_target(page):
    li = step_li(page, r'data-jump="1"')
    tag = li[:li.index('>') + 1]
    to = re.search(r'data-finish="(\w)"', tag).group(1)
    return page.replace(tag, tag.replace(f'data-finish="{to}"', 'data-finish="F"'), 1)


def plant_cup_on_pillar(page):
    li = step_li(page, r'data-cup="right"')
    return page.replace(li, li.replace('data-cup="right"', 'data-cup="left"', 1), 1)


def plant_parts_count(page):
    m = re.search(r'<tr data-piece="(\w+)" data-used="(\d+)">', page)
    return page.replace(m.group(0), f'<tr data-piece="{m.group(1)}" data-used="{int(m.group(2)) + 1}">', 1)


def scene_edit(page3d, edit):
    m = SCENE_RE.search(page3d)
    scene = json.loads(m.group(2))
    edit(scene)
    text = json.dumps(scene, separators=(',', ':')).replace('<', '\\u003c')
    return page3d[:m.start(2)] + text + page3d[m.end(2):]


def scene_item(scene, iid):
    return next(it for it in scene['items'] if it['id'] == iid)


def panel_edit(page3d, step, old, new):
    """Replace the first `old` inside the 3D panel for `step` (level-N or test)."""
    i = page3d.index(f'data-step="{step}"')
    j = page3d.index('</section>', i)
    k = page3d.index(old, i)
    if k > j:
        raise ValueError(f'{old!r} is not in the panel for {step}')
    return page3d[:k] + new + page3d[k + len(old):]


def plant_3d_level(page3d):
    return scene_edit(page3d, lambda s: scene_item(s, 'M13').update(level=scene_item(s, 'M13')['level'] + 1))


def plant_3d_arc_flat(page3d):
    def flatten(scene):
        arc = next(it for it in scene['items'] if it.get('startLevel') and it['piece'] == 'arc_grey')
        del arc['startLevel']
    return scene_edit(page3d, flatten)


def plant_3d_tube(page3d):
    return scene_edit(page3d, lambda s: s['items'].remove(next(it for it in s['items'] if it['kind'] == 'tube')))


def plant_3d_pillar(page3d):
    return scene_edit(page3d, lambda s: s['pillars']['A'].update(x=s['pillars']['A']['x'] + 1))


def plant_3d_colour(page3d):
    return scene_edit(page3d, lambda s: s['pieces']['bumpy_yellow'].update(colour='#000000'))


def plant_3d_size(page3d):
    return scene_edit(page3d, lambda s: s['geometry'].update(dish_radius=0.5))


def plant_3d_path(page3d):
    return scene_edit(page3d, lambda s: s['stages'][0]['tests'][0]['path'].pop())


def plant_squiggle_side(page):
    return page.replace('swings out to the back first', 'swings out to the front first', 1)


def plant_3d_squiggle(page3d):
    # the squiggle drawn the other way out: its big loop on the right
    return scene_edit(page3d, lambda s: s['geometry'].update(
        squiggle_path=[[a, -b] for a, b in s['geometry']['squiggle_path']]))


def plant_3d_script(page3d):
    return page3d.replace('<h1>', '<script src="https://example.com/extra.js"></script><h1>', 1)


def plant_3d_map(page3d):
    return panel_edit(page3d, 'level-2', 'data-to="G"', 'data-to="D"')


def plant_3d_step(page3d):
    return panel_edit(page3d, 'level-2', 'finish end on', 'finish end beside')


def plant_3d_link(page):
    return page.replace('href="3d.html#stage-2"', 'href="3d.html#stage-3"', 1)


PLANTS = [  # what is planted, how, and words the check must say about it (or how to find them)
    ('a track put on the wrong way round', plant_swap_ends, 'the marble goes'),
    ('a test promising the wrong dish', plant_wrong_dish, 'the marble goes'),
    ('a tube left out', plant_missing_tube, 'has nothing at level'),
    ('a wheel holder two levels up', plant_holder_up, 'is not right above'),
    ('a wheel holder pointing the wrong way', plant_holder_turned, 'is not right above'),
    ('a map arrow drawn backwards', plant_arrow_backwards, 'the arrow for'),
    ('a chart square left blank', plant_chart_square, 'the chart square'),
    ('the long way down miscounted', plant_fact, 'long-way'),
    ('a picture loaded from the web', plant_external, 'outside it'),
    ('a test sentence naming the wrong piece', plant_sentence, 'does not name'),
    ('a step naming the wrong pillar', plant_step_words, 'names pillars'),
    ('a stage test removed', plant_drop_test, 'no test runs'),
    ('the only test past a wheel holder removed', plant_drop_holder_test, 'no test passes'),
    ('a pillar built up into the spiral', plant_spiral_crowded, 'pokes up into the spiral'),
    ('the wrong base under B', plant_base, 'B has nothing at level'),
    ('a pillar with no base standing loose', plant_bare_pillar, 'nothing holds it up'),
    ('a tube in the bowl under the steering wheel', plant_dish_tube, 'holds two things'),
    ('the tan double dish across the gap from I to H', plant_across_the_gap, 'cannot reach across from I to H'),
    ('a tube over the open bowl\'s hole', plant_bowl_plugged, 'has its hole plugged'),
    ('a steering wheel on both blue dishes', plant_spokes_twice,
     'spokes_yellow: 2 used, 1 in the box'),
    ('a steering wheel on a straight', plant_spokes_on_straight, 'a steering wheel on a'),
    ('a track across a grey arc\'s tail', plant_track_in_tail, tail_pair),
    ('a grey arc with both rings at one level', plant_arc_flat,
     'its end ring a level above its middle ring'),
    ('a blue dish with both rings at one level', plant_dish_flat,
     'its spout ring a level above its middle ring'),
    ('a wheel track with both ends at one level', plant_flat('paddle_red'),
     'its high end a level above its low end'),
    ('a tan double dish with both dishes at one level', plant_flat('doubledish_tan'),
     'its high dish a level above its low dish'),
    ('an orange swoop with both rings at one level', plant_flat('swoop_orange'),
     'its end ring a level above its middle ring'),
    ('a yellow spiral with both rings at one level', plant_flat('spiral_yellow'),
     'its outer ring a level above its centre ring'),
    ('a tube on B inside the orange legs', plant_legs_short, 'is inside the legs_orange'),
    ('a grey arc fitted before the ring under its end ring', plant_arc_early,
     'before anything is on'),
    ('the jump aimed at a pillar with no funnel', plant_jump_off_target, 'does not land in a funnel'),
    ('a side cup sticking out onto a pillar', plant_cup_on_pillar, 'where a pillar stands'),
    ('the parts list miscounted', plant_parts_count, 'the parts list says'),
    ('a squiggle step swinging out the wrong way', plant_squiggle_side,
     'which end of the squiggle'),
    # on the 3D page, or in the build page's links to it
    ('a 3D track a level too high', plant_3d_level, 'in 3D is', '3d'),
    ('a 3D grey arc with both rings at one level', plant_3d_arc_flat, 'in 3D is', '3d'),
    ('a 3D blue dish with both rings at one level', plant_3d_dish_flat, 'in 3D is', '3d'),
    ('a 3D tube left out', plant_3d_tube, 'leaves out the tube', '3d'),
    ('a 3D pillar moved', plant_3d_pillar, 'stands at', '3d'),
    ('a 3D piece in the wrong colour', plant_3d_colour, 'is drawn as', '3d'),
    ('a 3D dish drawn the wrong size', plant_3d_size, 'draws dish_radius', '3d'),
    ('a 3D squiggle drawn the other way out', plant_3d_squiggle, 'draws squiggle_path', '3d'),
    ('a 3D test cut short', plant_3d_path, 'but a marble goes', '3d'),
    ('the 3D page loading another script', plant_3d_script, 'not only three.js', '3d'),
    ('a 3D map drawn differently', plant_3d_map, "map is not the build page's", '3d'),
    ('a 3D step in other words', plant_3d_step, 'word for word', '3d'),
    ('a stage linked to the wrong 3D view', plant_3d_link, 'not to its own'),
]


def self_test():
    page, template, page3d, template3d = read_pages()
    clean = checks(page, template, page3d, template3d)
    if any(clean.values()):
        print('the page itself fails its checks; run without --self-test first')
        return 1
    missed = 0
    for label, plant, expect, *where in PLANTS:
        on_3d = where == ['3d']
        before = page3d if on_3d else page
        try:
            bad = plant(before)
        except (AttributeError, ValueError, IndexError, KeyError, StopIteration) as exc:
            print(f'  could not plant {label}: {exc}')
            missed += 1
            continue
        if bad == before:
            print(f'  planting {label} changed nothing')
            missed += 1
            continue
        pages = (page, template, bad, template3d) if on_3d else (bad, template, page3d, template3d)
        found = [f'{k}: {e}' for k, v in checks(*pages).items() for e in v]
        words = expect(before) if callable(expect) else expect
        hit = [e for e in found if words in e]
        if hit:
            print(f'  caught: {label}  [{hit[0]}]')
        else:
            print(f'  MISSED: {label}' + (f' (only: {found[0]})' if found else ''))
            missed += 1
    print(f'{len(PLANTS) - missed} of {len(PLANTS)} planted faults caught by the check meant '
          f'for them')
    return 0 if not missed else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--self-test', action='store_true',
                        help='plant faults in copies of the page and check each is caught')
    args = parser.parse_args()
    return self_test() if args.self_test else run_checks()


if __name__ == '__main__':
    sys.exit(main())
