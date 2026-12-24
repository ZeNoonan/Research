"""Build index.html, the step-by-step page, from the design in design.py; then 3d.html.

    python3 build_site.py

The page is template.html with the instructions written into its <!--CONTENT--> slot. Every
step, map arrow, chart square and marble test carries its facts as data- attributes as well as
words, so test_design.py can rebuild the run from the page alone and check the two agree.
Once index.html is written, build_3d.py writes 3d.html, reusing this file's maps, steps and
test cards.
"""
from pathlib import Path
import hashlib
import json

import design as D

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / 'template.html'
OUT = HERE / 'index.html'
SLOT = '<!--CONTENT-->'

FULL = D.stacks_upto()
TOP = D.tops(FULL)
DISH_WORDS = {'G': 'the front-left dish (on G)', 'I': 'the front-right dish (on I)'}
TO_WORDS = {'front': 'the front', 'back': 'the back', 'left': 'the left', 'right': 'the right'}
RAISED_RING = {'arc_grey': 'end ring', 'dish_blue': 'spout ring', 'paddle_red': 'high end',
               'swoop_orange': 'end ring', 'doubledish_tan': 'high dish',
               'spiral_yellow': 'outer ring'}
SIDE_WORDS = {'front': 'in front of', 'back': 'behind', 'left': 'to the left of',
              'right': 'to the right of'}
# the side on your left as you walk that way, and the way back
LEFT_OF = {'right': 'back', 'left': 'front', 'back': 'left', 'front': 'right'}
RIGHT_OF = {way: {'front': 'back', 'back': 'front', 'left': 'right', 'right': 'left'}[side]
            for way, side in LEFT_OF.items()}
OPPOSITE = {'right': 'left', 'left': 'right', 'back': 'front', 'front': 'back'}
STAGE_LEDES = {
    1: 'The bases, then the bottom of the run, where every route ends: the last tracks into '
       'both catch dishes, including the blue dish with the steering wheel and the first grey arc.',
    2: 'A brown squiggle, the first wheel track, the orange straight from D to G, two lime '
       'roundabouts and the second grey arc.',
    3: 'A red straight from D to A, a curl, a swoop, the cup to the left of D and the pink funnel '
       'on H. Leave I standing a little wide of H: nothing solid joins them.',
    4: 'The second wheel track from D to E, then the tan double dish straight above it, the '
       'figure-8, the jump from I into H\'s funnel, and the orange cup on G.',
    5: 'The second squiggle, the dark-green bone, two swoops, and the cups '
       'in front of I and to the right of F.',
    6: 'The zigzag between A and B, the second wheel holder, the yellow spiral, and the last '
       'four tracks of the right-hand route.',
    7: 'The grand opening: the second blue dish at the very top, a big open bowl for the marble '
       'to spin round, with a lime funnel beside it, and another on C. The long way down is complete.',
}


# --------------------------------------------------------------------------------------------
# Small pieces of markup
# --------------------------------------------------------------------------------------------
def info(key):
    for table in (D.TRACK_PIECES, D.SINGLE_PIECES, D.EXTRA_PIECES, D.BASES):
        if key in table:
            return table[key]
    raise KeyError(key)


def name(key):
    return info(key)[0]


def colour(key):
    return info(key)[1]


def pc(p):
    return f'<b class="p">{p}</b>'


def chip(key):
    return f'<span class="chip" style="background:{colour(key)}"></span>'


def nm(key):
    return f'{chip(key)}<b>{name(key)}</b>'


def ink_on(hex_colour):
    r, g, b = (int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))
    return '#111' if 0.299 * r + 0.587 * g + 0.114 * b > 140 else '#fff'


def on_top_of(p, level):
    """Words for what pillar p holds at a level, for a ring that goes on top of it."""
    item = FULL[p][level]
    if item['kind'] == 'tube':
        return f'the tube on {p}'
    if item['kind'] == 'hub':
        return f'the steering wheel\'s hub on {p}'
    if item['kind'] in ('start', 'finish'):
        return f'the {name(item["piece"])}\'s ring on {p}'
    return f'the {name(item["piece"])} on {p}'


def direction(a, b):
    """Word for the way from pillar a to pillar b."""
    (xa, ya, _), (xb, yb, _) = D.PILLARS[a], D.PILLARS[b]
    for word, vec in D.DIRECTIONS.items():
        if vec == (xb - xa, yb - ya):
            return word
    raise ValueError((a, b))


def manual(steps):
    return ('manual step ' if len(steps) == 1 else 'manual steps ') + ', '.join(map(str, steps))


# --------------------------------------------------------------------------------------------
# What each step says
# --------------------------------------------------------------------------------------------
def track_text(t):
    """The pillar chips appear in the order start, finish (a side cup has only its finish)."""
    s, f, piece = t['start'], t['finish'], t['piece']
    n = nm(piece)
    if t.get('cup'):
        text = (f'{n}: its open cup on {pc(f)}. The cup with a floor sticks straight out '
                f'{SIDE_WORDS[t["cup"]]} {f}, level, with nothing under it.')
        if t.get('topper'):
            return text + (f' Put the {nm(t["topper"])} on that cup (manual step 19 shows one '
                           f'like it).')
        return text + ' Nothing goes on that cup: Andrew drops marbles straight into it.'
    if t.get('jump'):
        return (f'{n}: its ring on {pc(s)}, the ramp pointing to {TO_WORDS[direction(s, f)]} so '
                f'its down-pointing end hangs over the middle of {pc(f)}\'s funnel (manual '
                f'step 22 shows the right way and the wrong way).')
    beyond = TO_WORDS[direction(s, f)]
    if piece == 'spiral_yellow':
        return (f'{n}, once the rest of this level is on: outer ring on {pc(s)} (start) at level '
                f'{D.start_level(t)}, one higher than its centre ring, so it goes on top of '
                f'{on_top_of(s, t["level"])}. Centre ring on {pc(f)} (finish), at this level. '
                f'The web spreads out round {f}, over the corner.')
    if piece == 'dish_blue':
        text = (f'{n}, once the rest of this level is on: spout ring on {pc(s)} (start) at '
                f'level {D.start_level(t)}, one higher than the dish\'s middle ring and level '
                f'with its rim, so it goes on top of {on_top_of(s, t["level"])}. Middle ring on '
                f'{pc(f)} (finish), at this level, with the bowl on top.')
        if t.get('spokes'):
            return text + (f' Clip the {nm("spokes_yellow")} onto its rim now (manual step 13). It '
                           f'holds the rest of {f} up over the bowl: never stand a tube in the '
                           f'bowl itself, or the marble can\'t drop through.')
        return text + (f' Nothing goes on top of this bowl: leave its hole open, so the marble '
                       f'can spin round and drop down {f}.')
    if piece == 'doubledish_tan':
        return (f'{n}, once the rest of this level is on: the high dish on {pc(s)} (start) at '
                f'level {D.start_level(t)}, one higher than the low dish, so it goes on top of '
                f'{on_top_of(s, t["level"])}. The low dish on {pc(f)} (finish), at this level. '
                f'The marble drops down {s} into the high dish. The red wheel '
                f'track below already holds {s} and {f} the right distance apart, so it should '
                f'drop straight on.')
    if piece == 'paddle_red':
        return (f'{n}, once the rest of this level is on: its high end on {pc(s)} (start) at '
                f'level {D.start_level(t)}, one higher than its low end, so it goes on top of '
                f'{on_top_of(s, t["level"])}. Low end on {pc(f)} (finish), at this level. The '
                f'high end is the one with the long steep ramp. Flick its {nm("wheel_yellow")}: '
                f'it should spin freely (manual step 3 shows it clipped in).')
    if piece == 'arc_grey':
        return (f'{n}, once the rest of this level is on: end ring on {pc(s)} (start) at level '
                f'{D.start_level(t)}, one higher than its middle ring, so it goes on top of '
                f'{on_top_of(s, t["level"])}. Middle ring on {pc(f)} (finish), at this level. '
                f'The channel runs past {f} on its {RIGHT_OF[direction(s, f)]} side, joined on by a '
                f'short neck, and the tail curls up beyond, out to {beyond}.')
    if piece == 'swoop_orange':
        return (f'{n}, once the rest of this level is on: end ring on {pc(s)} (start) at level '
                f'{D.start_level(t)}, one higher than its middle ring, so it goes on top of '
                f'{on_top_of(s, t["level"])}. Middle ring on {pc(f)} (finish), at this level. '
                f'The channel runs past {f} on its {RIGHT_OF[direction(s, f)]} side, and the spoon '
                f'sticks out beyond, to {beyond}.')
    if piece == 'fig8_lightblue':
        return f'{n}: one loop\'s ring on {pc(s)} (start), the other\'s on {pc(f)} (finish).'
    if piece == 'twocup_white':
        return (f'{n}: the cup with a floor on {pc(s)} (start), the open cup on {pc(f)} '
                f'(finish).')
    if piece == 'squiggle_brown':
        first = LEFT_OF[direction(s, f)]   # the way its first loop goes, as traced
        return (f'{n}: curl end on {pc(s)} (start), window end on {pc(f)} (finish). The curl '
                f'end is the ring the track curls into at the top; the window end has a slot in '
                f'its side where the track runs in. Both rings sit straight on their pillars at '
                f'this level, with nothing in between. Out of the curl end the track swings out '
                f'to {TO_WORDS[first]} first, then round to {TO_WORDS[OPPOSITE[first]]} and '
                f'into the window end.')
    text = f'{n}: start end on {pc(s)}, finish end on {pc(f)}.'
    if piece == 'halfcircle_pink':
        text += f' Let the curve bulge out to {TO_WORDS[t["bulge"]]}, away from the middle.'
    if piece == 'curl_magenta':
        text += ' The loop curls round one of the two pillars; either way round is fine.'
    return text


def single_text(p, piece, extra):
    if piece == 'holder_purple':
        q = extra['toward']
        return (f'{nm(piece)} on {pc(p)}, like a tube, its arm pointing toward {pc(q)}: along '
                f'the track just below it, so the {nm("wheel_yellow")} on the arm hangs over '
                f'the start of that track (manual step 23). Flick the wheel: it should spin '
                f'freely.')
    return f'{nm(piece)} on top of {pc(p)}.'


def hub_pillars():
    """Pillars whose tube at a level stands on the steering wheel's hub."""
    return {(t['finish'], t['level'] + 2) for t in D.TRACKS if t.get('spokes')}


def tubes_text(level, pillars):
    hubs = [p for p in pillars if (p, level) in hub_pillars()]
    on_base = [p for p in pillars if D.base_levels(p) == level - 1 and D.base_levels(p) > 1]
    on_table = [p for p in pillars if level == 1 and D.base_levels(p) == 0]
    text = '<b>Tube</b> (any colour) on ' + ', '.join(pc(p) for p in pillars) + '.'
    for p in hubs:
        text += f' The tube on {p} stands on the steering wheel\'s hub, clear of the bowl.'
    for p in on_base:
        text += f' The tube on {p} sits on top of the {name(D.PILLARS[p][2])}.'
    for p in on_table:
        text += (f' {p} has no base: its tube stands straight on the table, where the map '
                 f'shows {p}.')
    return text


# --------------------------------------------------------------------------------------------
# Maps
# --------------------------------------------------------------------------------------------
def X(x, scale=46, margin=22):
    return margin + x * scale


def Y(y, scale=46, margin=22):
    return margin + (2 - y) * scale


def arrow(a, b, colour_hex, dashed=False, attrs=''):
    (x1, y1), (x2, y2) = a, b
    dx, dy = x2 - x1, y2 - y1
    length = (dx * dx + dy * dy) ** 0.5
    ux, uy = dx / length, dy / length
    sx, sy = x1 + ux * 15, y1 + uy * 15
    ex, ey = x2 - ux * 16, y2 - uy * 16
    bx, by = ex - ux * 8, ey - uy * 8
    head = (f'{ex:.1f},{ey:.1f} {bx - uy * 6:.1f},{by + ux * 6:.1f} '
            f'{bx + uy * 6:.1f},{by - ux * 6:.1f}')
    dash = ' stroke-dasharray="5 4"' if dashed else ''
    line = f'x1="{sx:.1f}" y1="{sy:.1f}" x2="{bx:.1f}" y2="{by:.1f}"'
    return (f'<g class="arrow"{attrs}><line {line} stroke="#222" stroke-width="7" '
            f'stroke-linecap="round"{dash}/><line {line} stroke="{colour_hex}" '
            f'stroke-width="4.5" stroke-linecap="round"{dash}/>'
            f'<polygon points="{head}" fill="{colour_hex}" stroke="#222" stroke-width="1.2"/></g>')


def pillar_state(p, level):
    item = FULL[p].get(level)
    if level <= D.base_levels(p):
        return 'base', colour(D.PILLARS[p][2])
    if level > TOP[p]:
        return 'done', None
    if item['kind'] == 'tube':
        return 'tube', '#d4d2cb'
    return item['kind'], colour(item['piece'])


def level_map(level):
    parts = [f'<svg class="levelmap" data-level="{level}" viewBox="0 0 178 182" role="img" '
             f'aria-label="Level {level} from above, front at the bottom">']
    parts.append(f'<text x="{X(1)}" y="179" font-size="11" text-anchor="middle" '
                 f'fill="#8a877e">front</text>')
    for p, (x, y, _) in D.PILLARS.items():
        for q, (u, v, _) in D.PILLARS.items():
            if (u - x, v - y) in ((1, 0), (0, 1)):
                parts.append(f'<line x1="{X(x)}" y1="{Y(y)}" x2="{X(u)}" y2="{Y(v)}" '
                             f'stroke="#bdb9ae" stroke-width="1" stroke-dasharray="2 3"/>')
    for t in D.TRACKS:
        if t['level'] != level:
            continue
        f = (X(D.PILLARS[t['finish']][0]), Y(D.PILLARS[t['finish']][1]))
        if t.get('cup'):
            cx, cy = D.cup_position(t)
            c = (X(cx), Y(cy))
            parts.append(f'<circle class="cup" cx="{c[0]}" cy="{c[1]}" r="10" '
                         f'fill="{colour(t.get("topper") or t["piece"])}" stroke="#222" '
                         f'stroke-width="1.5"/>')
            parts.append(arrow(c, f, colour(t['piece']), attrs=f' data-track="{t["id"]}" '
                               f'data-from="cup" data-to="{t["finish"]}"'))
            continue
        s = (X(D.PILLARS[t['start']][0]), Y(D.PILLARS[t['start']][1]))
        parts.append(arrow(s, f, colour(t['piece']), dashed=bool(t.get('jump')),
                           attrs=f' data-track="{t["id"]}" data-from="{t["start"]}" '
                                 f'data-to="{t["finish"]}"'))
    for p, (x, y, _) in D.PILLARS.items():
        state, fill = pillar_state(p, level)
        cx, cy = X(x), Y(y)
        if state == 'done':
            parts.append(f'<circle class="pillar" data-pillar="{p}" cx="{cx}" cy="{cy}" r="14" '
                         f'fill="none" stroke="#b9b6ad" stroke-dasharray="3 3"/>'
                         f'<text x="{cx}" y="{cy + 4.5}" font-size="13" text-anchor="middle" '
                         f'fill="#b9b6ad">{p}</text>')
            continue
        opacity = ' fill-opacity="0.45"' if state == 'base' else ''
        parts.append(f'<circle class="pillar" data-pillar="{p}" cx="{cx}" cy="{cy}" r="14" '
                     f'fill="{fill}"{opacity} stroke="#222" stroke-width="1.5"/>'
                     f'<text x="{cx}" y="{cy + 4.5}" font-size="13" font-weight="700" '
                     f'text-anchor="middle" fill="{ink_on(fill) if state != "base" else "#111"}"'
                     f'>{p}</text>')
    parts.append('</svg>')
    return ''.join(parts)


def overview_map():
    s, m = 64, 60
    parts = ['<svg class="overview" viewBox="0 0 300 300" role="img" aria-label="The nine '
             'pillars from above, front at the bottom">']
    ax, ay = X(0, s, m), Y(2, s, m)
    parts.append(f'<circle cx="{ax}" cy="{ay}" r="{s}" fill="{colour("spiral_yellow")}" '
                 f'fill-opacity="0.18" stroke="#c9a800" stroke-dasharray="5 4"/>')
    parts.append(f'<text x="{ax - 26}" y="{ay - 40}" font-size="10" fill="#8a6f00">spiral '
                 f'(top)</text>')
    parts.append('<text x="124" y="14" font-size="11" text-anchor="middle" fill="#8a877e">'
                 'BACK</text>')
    parts.append('<text x="124" y="296" font-size="11" text-anchor="middle" fill="#8a877e">'
                 "FRONT: Andrew's side</text>")
    for t in D.TRACKS:
        if t.get('cup'):
            cx, cy = D.cup_position(t)
            x, y = X(cx, s, m), Y(cy, s, m)
            label = name(t['topper']) if t.get('topper') else 'white cup'
            parts.append(f'<circle cx="{x}" cy="{y}" r="11" '
                         f'fill="{colour(t.get("topper") or t["piece"])}" stroke="#222"/>'
                         f'<text x="{x}" y="{y + 24}" font-size="9" text-anchor="middle" '
                         f'fill="#55524b">{label}</text>')
    for p, (x, y, base) in D.PILLARS.items():
        cx, cy = X(x, s, m), Y(y, s, m)
        catch = D.BASES[base][5]
        if base == 'block_yellow':   # the block reaches back behind its socket
            parts.append(f'<rect x="{cx - 15}" y="{cy - 38}" width="30" height="50" rx="8" '
                         f'fill="{colour(base)}" stroke="#a5781a" stroke-width="1.5"/>')
        if catch:   # the dish sits in front of its pillar, which stands in the collar
            parts.append(f'<circle cx="{cx}" cy="{cy + 9}" r="22" fill="{colour(base)}" '
                         f'stroke="#8c7a45" stroke-width="1.5"/>')
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="14" fill="{colour(base)}" stroke="#222" '
                     f'stroke-width="1.5"/><text x="{cx}" y="{cy + 5}" font-size="14" '
                     f'font-weight="700" text-anchor="middle" fill="{ink_on(colour(base))}">'
                     f'{p}</text><text x="{cx}" y="{cy + (42 if catch else 34)}" font-size="9.5" '
                     f'text-anchor="middle" fill="#55524b">{name(base)}</text>')
    parts.append('</svg>')
    return ''.join(parts)


# --------------------------------------------------------------------------------------------
# Levels
# --------------------------------------------------------------------------------------------
def tick(key, body):
    return f'<li{body[0]}><input type="checkbox" data-tick="{key}"><span>{body[1]}</span></li>'


def level_items(level):
    """The steps for one level, in order: (tick key, attributes, words)."""
    items = []
    if level == 1:
        bases = ' '.join(f'{p}:{b}' for p, (_, _, b) in D.PILLARS.items())
        turn = {'block_yellow': ' (its socket on the spot, the tray behind it)',
                'dish_tan': ' (its collar on the spot, the dish in front of it)'}
        words = ', '.join(f'{pc(p)} {name(b)}{turn.get(b, "")}' if D.BASES[b][4] else
                          f'{pc(p)} none (its first tube stands straight on the table)'
                          for p, (_, _, b) in D.PILLARS.items())
        items.append(('L1-bases', f' class="step" data-kind="bases" data-bases="{bases}"',
                      f'<b>Bases</b> where the map shows them: {words}.'))
    raised = []   # a raised start ring goes on top of its pillar's ring at this level: last
    for t in D.TRACKS:
        if t['level'] == level:
            attrs = (f' class="step" data-kind="track" data-track="{t["id"]}" '
                     f'data-piece="{t["piece"]}" data-start="{t["start"] or ""}" '
                     f'data-finish="{t["finish"]}" data-level="{level}"')
            if t.get('cup'):
                attrs += f' data-cup="{t["cup"]}" data-topper="{t.get("topper") or ""}"'
            if t.get('spokes'):
                attrs += ' data-spokes="1"'
            if t.get('jump'):
                attrs += ' data-jump="1"'
            if t.get('bulge'):
                attrs += f' data-bulge="{t["bulge"]}"'
            if D.start_level(t) != level:
                attrs += f' data-start-level="{D.start_level(t)}"'
                raised.append((t, (f'{t["id"]}', attrs, track_text(t))))
            else:
                items.append((f'{t["id"]}', attrs, track_text(t)))
    for p, lv, piece, extra in D.SINGLES:
        if lv == level:
            attrs = (f' class="step" data-kind="single" data-pillar="{p}" data-piece="{piece}" '
                     f'data-level="{level}"')
            if 'toward' in extra:
                attrs += f' data-toward="{extra["toward"]}"'
            items.append((f'{p}{lv}', attrs, single_text(p, piece, extra)))
    tubes = [p for p in D.PILLARS if FULL[p].get(level, {}).get('kind') == 'tube']
    if tubes:
        items.append((f'L{level}-tubes', f' class="step" data-kind="tubes" data-pillars='
                                         f'"{" ".join(tubes)}" data-level="{level}"',
                      tubes_text(level, tubes)))
    # and where one raised ring goes on top of another raised track's low ring, the low one first
    while raised:
        ready = next(r for r in raised if r[0]['start'] not in
                     [o[0]['finish'] for o in raised if o is not r])
        raised.remove(ready)
        items.append(ready[1])
    return items


def level_note(level):
    """The quiet line under a level's heading: pillars resting on their bases, or finished."""
    resting = [p for p in D.PILLARS if 1 < level <= D.base_levels(p)]
    finished = [p for p in D.PILLARS if level > TOP[p]]
    early = [t for t in D.TRACKS if t['start'] and t['level'] < D.start_level(t) == level]
    notes = [f'{t["start"]} already has the {name(t["piece"])}\'s {RAISED_RING[t["piece"]]}, '
             f'from level {t["level"]}' for t in early]
    notes += [f'nothing on {p}: the steering wheel\'s hub fills this level, and the bowl under it '
              f'stays empty' for p in D.PILLARS if FULL[p].get(level, {}).get('kind') == 'hub']
    if resting:
        notes.append('nothing on ' + ', '.join(resting) + (' (its base fills this level)'
                                                          if len(resting) == 1 else
                                                          ' (their bases fill this level)'))
    if finished:
        notes.append(', '.join(finished) + (' is' if len(finished) == 1 else ' are')
                     + ' finished')
    text = '; '.join(notes)
    return f'<p class="quiet">{text[:1].upper() + text[1:]}.</p>' if notes else ''


def level_block(level):
    items = ''.join(tick(key, (attrs, text)) for key, attrs, text in level_items(level))
    return (f'<div class="level" id="level-{level}"><div class="level-top">{level_map(level)}'
            f'<div><h3>Level {level}</h3>{level_note(level)}</div></div>'
            f'<ul class="steps">{items}</ul></div>')


# --------------------------------------------------------------------------------------------
# Tests
# --------------------------------------------------------------------------------------------
def start_words(start, stacks):
    kind, ref = start.split(':')
    if kind == 'cup':
        t = D.TRACK_BY_ID[ref]
        what = name(t['topper']) if t.get('topper') else f'cup of the {name(t["piece"])}'
        return f'the {what} sticking out {SIDE_WORDS[t["cup"]]} {pc(t["finish"])}'
    item = stacks[ref][max(stacks[ref])]
    if item['kind'] == 'single' and item['piece'].startswith(('funnel', 'cup')):
        return f'the {name(item["piece"])} on top of {pc(ref)}'
    return f'the top of {pc(ref)}'


VERBS = {
    'spiral_yellow': 'spirals round the web to its centre and drops out on {f}',
    'dish_blue': 'circles round the dish and drops through its middle on {f}',
    'doubledish_tan': 'circles the first dish, crosses into the second and drops through its '
                      'middle on {f}',
    'chute_purple': 'shoots down the jump and flies into the funnel on {f}',
    'paddle_red': 'rolls to {f}, spinning its yellow paddle wheel',
    'arc_grey': 'rolls to {f}, swings up the tail and back, and drops in',
    'swoop_orange': 'rolls to {f}, runs up the spoon and back, and drops in',
    'fig8_lightblue': 'loops round the figure-8 to {f}',
    'curl_magenta': 'runs round the curl to {f}',
    'squiggle_brown': 'winds round the squiggle\'s two loops to {f}',
}


def narrate(start, path, stacks):
    """One sentence per track, in order, then where the marble ends up."""
    top = D.tops(stacks)
    kind, ref = start.split(':')
    tids = [x for x in path if x in D.TRACK_BY_ID]
    lines, pillar, above, after_jump = [], None, None, False
    if kind == 'top':
        pillar, above = ref, top[ref] + 1
    for i, tid in enumerate(tids):
        t = D.TRACK_BY_ID[tid]
        n = name(t['piece'])
        if t.get('cup'):
            lines.append((tid, f'It rolls out of the cup along the {n} and drops into '
                               f'{t["finish"]}.'))
            pillar, above = t['finish'], t['level']
            continue
        ring = D.start_level(t)
        holders = [lv for lv in range(ring + 1, above)
                   if stacks[pillar].get(lv, {}).get('piece') == 'holder_purple']
        if i == 0 and above == ring + 1:
            how = f'It lands on the {n} on {pillar}'
        elif i == 0:
            how = f'It falls down {pillar} onto the {n}'
        elif after_jump:
            how = f'It drops through the funnel onto the {n}'
        else:
            how = f'It drops down {pillar} onto the {n}'
        if holders:
            how += ', flicking the wheel on the purple holder'
        does = VERBS.get(t['piece'], 'rolls to {f}').format(f=t['finish'])
        lines.append((tid, f'{how}, then {does}.'))
        after_jump = bool(t.get('jump'))
        pillar = t['finish']
        above = top[pillar] + 1 if after_jump else t['level']
    end = path[-1].split(':')[1]
    return lines, end, f'It lands in {DISH_WORDS[end]}.'


def test_card(stage_no, letter, test, stacks, footer):
    lines, end, last = narrate(test['start'], test['path'], stacks)
    key = f'test-{stage_no}{letter}'
    tids = ' '.join(tid for tid, _ in lines)
    items = ''.join(f'<li data-track="{tid}">{text}</li>' for tid, text in lines)
    return (f'<div class="test" id="{key}" data-stage="{stage_no}" data-start="{test["start"]}" '
            f'data-path="{tids}" data-dish="{end}"><h3>Test {stage_no}{letter} '
            f'<span class="quiet">· {len(lines)} track{"s" if len(lines) != 1 else ""}</span></h3>'
            f'<p>Drop a marble into {start_words(test["start"], stacks)}.</p><ol>{items}'
            f'<li data-end="{end}">{last}</li></ol>{footer}</div>')


def test_block(stage_no, letter, test, stacks):
    key = f'test-{stage_no}{letter}'
    return test_card(stage_no, letter, test, stacks,
                     f'<label class="pass"><input type="checkbox" data-tick="{key}"> It did all '
                     f'that</label>')


TIPS = {
    'paddle_red': 'Stops at a yellow paddle wheel on a wheel track: check the wheel is clipped '
                  'fully in and spins freely, and that the high end, with the steep ramp, is '
                  'where the marble comes in.',
    'holder_purple': 'Stops under a purple holder\'s wheel: turn the holder a little on its '
                     'pillar, so the wheel only just brushes the marble.',
    'dish_blue': 'Stays in a blue dish, or flies out: the spout ring must stand a whole level '
                 'above the middle ring, level with the rim. Nothing may stand in the bowl or '
                 'over its hole but the steering wheel, which clips onto the rim.',
    'doubledish_tan': 'Stays in the first tan dish: that dish must stand a whole level above '
                      'the other. Press both fully down and count the levels under each.',
    'squiggle_brown': 'Stops in a brown squiggle: it is on backwards. The marble comes in at '
                      'the curl end, where the track curls into the top of the ring, and leaves '
                      'through the slot in the window end.',
    'spiral_yellow': 'Flies off the spiral: push its outer ring fully down on B and check the '
                     'web is not resting on anything.',
    'chute_purple': 'Misses the funnel after the jump: turn the jump a little on I until its '
                    'down-pointing end is over the middle of the funnel (manual step 22).',
    'twocup_white': 'A side cup droops: press its open cup fully down on the pillar so the '
                    'other cup sticks out level.',
    'arc_grey': 'Rocks back and forth on a grey arc for a few seconds: that\'s normal; it '
                'drops into the middle ring in the end. Stops in the end ring: that ring must '
                'stand a whole level above the middle ring; count the levels under each.',
    'swoop_orange': 'Rocks back and forth on an orange swoop for a moment: also normal.',
    'halfcircle_pink': 'Catches on something on a pink horseshoe: swing the curve the other '
                       'way round so it bulges out away from the run.',
}
GENERAL_TIPS = [
    'Stops part-way along a track: that track isn\'t level, so its finish end is too high. '
    'Count the levels under both ends against the build chart, and push every ring and tube '
    'fully down.',
    'Comes out somewhere unexpected: a track is on the wrong way round. Do the floor test on '
    'it (see Get ready) and swap its ends.',
    'Jumps out of a track or misses the next one: straighten the pillar it should drop down, '
    'and press the joints together.',
    'Falls onto the table: see which joint it left from; usually a ring not pushed fully onto '
    'its pillar.',
]


def stage_section(stage):
    no, (lo, hi) = stage['number'], stage['levels']
    stacks = D.stacks_upto(hi)
    tracks = [D.TRACK_BY_ID[t] for t in stage['tracks']]
    pieces = []
    for t in tracks:
        if name(t['piece']) not in pieces:
            pieces.append(name(t['piece']))
    levels = ''.join(level_block(lv) for lv in range(lo, hi + 1))
    tests = ''.join(test_block(no, chr(ord('a') + i), test, stacks)
                    for i, test in enumerate(stage['tests']))
    kinds = {t['piece'] for t in tracks} | {piece for p, lv, piece, _ in D.SINGLES
                                           if lo <= lv <= hi}
    tips = [TIPS[k] for k in TIPS if k in kinds] + GENERAL_TIPS
    span = f'level {lo}' if lo == hi else f'levels {lo}–{hi}'
    count = len(stage['tests'])
    return (f'<section class="stage" id="stage-{no}"><div class="stage-head">'
            f'<h2>Stage {no} · {span}</h2><span class="progress" data-progress="stage-{no}">'
            f'</span></div><p class="lede">{STAGE_LEDES[no]}</p>'
            f'<p class="see3d"><a href="3d.html#stage-{no}">See Stage {no} in 3D</a></p>'
            f'<p class="quiet">{len(tracks)} track{"s" if len(tracks) != 1 else ""} this stage. '
            f'Do each level in turn: everything on a level goes on before you start the next.'
            f'</p>{levels}<h3>Test {"it" if count == 1 else "it: " + str(count) + " marbles"}'
            f'</h3><p class="quiet">Drop marbles only where a test says: some pillars '
            f'don\'t lead anywhere until later.</p>{tests}<details><summary>If a test goes '
            f'wrong</summary><ul>{"".join(f"<li>{tip}</li>" for tip in tips)}</ul>'
            f'</details></section>')


# --------------------------------------------------------------------------------------------
# Get ready, play, reference
# --------------------------------------------------------------------------------------------
def pieces_table():
    used = {}
    for t in D.TRACKS:
        used[t['piece']] = used.get(t['piece'], 0) + 1
        if t.get('topper'):
            used[t['topper']] = used.get(t['topper'], 0) + 1
    for _, _, piece, _ in D.SINGLES:
        used[piece] = used.get(piece, 0) + 1
    used['wheel_yellow'] = used.get('paddle_red', 0) + used.get('holder_purple', 0)
    used['spokes_yellow'] = sum(1 for t in D.TRACKS if t.get('spokes'))
    rows = []
    groups = [('Tracks', D.TRACK_PIECES), ('Toppers and wheels',
                                           {**D.SINGLE_PIECES, **D.EXTRA_PIECES})]
    for title, table in groups:
        rows.append(f'<tr><td colspan="3"><h3>{title}</h3></td></tr>')
        for key, (nme, col, count, steps, look) in table.items():
            if not used.get(key):
                continue
            spare = f' <span class="quiet">({count - used[key]} stays in the box)</span>' \
                if count > used[key] else ''
            rows.append(f'<tr data-piece="{key}" data-used="{used[key]}"><td class="n">'
                        f'{used[key]}×</td><td>{chip(key)}<b>{nme}</b>{spare}<br>'
                        f'<span class="quiet">{look}; {manual(steps)}</span></td></tr>')
    bases = {}
    for _, _, b in D.PILLARS.values():
        bases[b] = bases.get(b, 0) + 1
    rows.append('<tr><td colspan="3"><h3>Bases</h3></td></tr>')
    for key, n in bases.items():
        if key == 'table':
            continue
        nme, col, count, steps, lv, catch, look = D.BASES[key]
        extra = ', catches the marbles' if catch else ''
        rows.append(f'<tr data-base="{key}" data-used="{n}"><td class="n">{n}×</td><td>'
                    f'{chip(key)}<b>{nme}</b><br><span class="quiet">{look}; fills {lv} '
                    f'level{"s" if lv > 1 else ""}{extra}; {manual(steps)}</span></td></tr>')
    tubes = D.tube_count(FULL)
    rows.append(f'<tr data-piece="tube" data-used="{tubes}"><td class="n">{tubes}×</td><td>'
                f'<b>tubes</b>, any colour <span class="quiet">(about {D.TUBES_IN_BOX - tubes} '
                f'stay in the box)</span></td></tr>')
    return f'<table class="pieces">{"".join(rows)}</table>'


def get_ready():
    lift = ', '.join(f'{part} ({step})' for part, step in D.LIFT_PARTS)
    missing = ', '.join(f'{part} ({where})' for part, where in D.NOT_IN_PHOTOS[:-1])
    missing += f' or {D.NOT_IN_PHOTOS[-1][0]} ({D.NOT_IN_PHOTOS[-1][1]})'
    bare = [p for p in D.PILLARS if D.base_levels(p) == 0]
    return f'''<section class="stage" id="stage-0"><div class="stage-head"><h2>Get ready</h2>
<span class="progress" data-progress="stage-0"></span></div>
<p class="lede">About fifteen minutes, before any building.</p>
<ul class="steps">
<li><input type="checkbox" data-tick="ready-lift"><span><b>Put the lift away.</b> This run has
no motor: {lift}. The red disc and blue cone that held up the motor box are used here.</span></li>
<li><input type="checkbox" data-tick="ready-sort"><span><b>Sort the pieces</b> below into
piles. The names and colours are the pieces as they look in your photos; the manual's step
numbers show each one too. This run doesn't need {missing}: they weren't in your
photos.</span></li>
<li><input type="checkbox" data-tick="ready-legs"><span><b>The orange legs:</b> if the two
orange halves are apart, clip them together into the arch (manual step 6).</span></li>
<li><input type="checkbox" data-tick="ready-floor"><span><b>The floor test.</b> Every track has
a ring at each end. Hold a track level and drop a marble into each ring from above: at the
<b>start</b> end the marble lands on a floor and rolls off along the track; at the
<b>finish</b> end it falls straight through. On pieces with a ring part-way along (the grey
arcs and orange swoops) the end ring is the start. Six kinds of piece won't stand flat, because
their start ring sits a level higher than their finish: the grey arcs, orange swoops, red wheel
tracks, blue dishes, the tan double dish and the yellow spiral. The steps build them that way.
Check any track whose way round you're unsure of: a track on backwards is the commonest
mistake.</span></li>
<li><input type="checkbox" data-tick="ready-level"><span><b>The level check.</b> The steps count
<b>levels</b>: one tube-height each, counted up from the table. The bases fill the first ones:
the {name('cone_blue')}s, the {name('disc_teal')}, the {name('disc_red')} and the
{name('dish_tan')}es fill 1; the {name('block_yellow')} fills 2; the {name('legs_orange')} fill 3.
{", ".join(bare)} {"has" if len(bare) == 1 else "have"} no base: {"its" if len(bare) == 1 else
"their"} bottom tube stands straight on the table and fills level 1. Check yours: put 2 tubes
on each cone and disc and on each tan dish (in its collar), 1 in the block's socket, nothing on
the {name('legs_orange')}, and stand 3 tubes on the table for
{", ".join(bare)}. All of them should
now stand the same height. If one is a
whole tube short, give that pillar an extra tube at the bottom when you build it. If one is a
whole tube taller, give every other pillar an extra tube at the bottom instead. Then take the
tubes off again.</span></li>
<li><input type="checkbox" data-tick="ready-place"><span><b>Choose the spot:</b> the middle of
the table, the front row (G, H, I) on Andrew's side. Leave room for the spiral, which spreads
a track's length round A at the back-left, for the three side cups, which stick out a
track's length in front of I, to the right of F and to the left of D, and for the yellow block, which reaches back
behind C.</span></li>
</ul>
{overview_map()}
<p id="square-up"><b>Square it up.</b> Every pillar stands exactly one track's length from the
next, but for one pair: I stands a little wide of H, so the grey arc beside I clears the blue bowl
on H. Nothing solid joins those two; a marble jumps the gap. Other pillars with no track between them yet drift apart as you build. A loose red straight is
your ruler: both its rings should fit over two neighbouring pillars. If a track won't reach,
don't add a piece: slide the bases, low down, until it drops on.</p>
<p class="quiet"> The two tan dishes, G and I, catch every
marble: turn each so its dish sits in front of its pillar, on Andrew's side.</p>
<details><summary>The pieces this run uses</summary>{pieces_table()}</details>
</section>'''


def route_rows():
    rows = []
    order = ['top:B', 'top:C', 'top:E', 'top:G', 'top:H', 'cup:S1', 'cup:S2', 'cup:S3']
    who = {'top:B': 'The long way down', 'top:C': 'Back-right', 'top:E': 'The tan dishes',
           'top:G': "Andrew's left cup", 'top:H': "Andrew's middle funnel",
           'cup:S1': "Andrew's front cup, over the jump",
           'cup:S2': "Andrew's right cup, over the jump", 'cup:S3': "Andrew's low cup"}
    for s in order:
        path = D.route(FULL, s)
        n = sum(1 for x in path if x in D.TRACK_BY_ID)
        end = path[-1].split(':')[1]
        rows.append(f'<tr data-start="{s}" data-tracks="{n}" data-dish="{end}"><td class="n">'
                    f'{n}</td><td><b>{who[s]}</b>: {start_words(s, FULL)}, to '
                    f'{DISH_WORDS[end]}.</td></tr>')
    others = []
    for p in D.PILLARS:
        s = 'top:' + p
        if s not in order:
            path = D.route(FULL, s)
            n = sum(1 for x in path if x in D.TRACK_BY_ID)
            others.append(f'<span data-start="{s}" data-tracks="{n}">{pc(p)} {n}</span>')
    return (f'<table class="routes">{"".join(rows)}</table><p class="quiet">The tops of the '
            f'other pillars work too (tracks to the dish): {", ".join(others)}.</p>')


def long_way():
    path = D.route(FULL, 'top:B')
    items = ''.join(f'<li data-track="{tid}">{nm(D.TRACK_BY_ID[tid]["piece"])} '
                    f'<span class="quiet">{D.TRACK_BY_ID[tid]["start"]} to '
                    f'{D.TRACK_BY_ID[tid]["finish"]}</span></li>'
                    for tid in path if tid in D.TRACK_BY_ID)
    return f'<ol class="longway">{items}</ol>'


def play():
    options = ''.join(f'<option>{w}</option>' for w in (
        'B (long way down)', 'C', 'E (tan dishes)', 'G', 'H', 'front cup (jump)', 'right cup (jump)', 'low cup'))
    return f'''<section class="stage" id="play"><h2>Play</h2>
<p class="lede">Eight ways in, five of them at Andrew's height.</p>
{route_rows()}
<h3>The long way down, track by track</h3>
{long_way()}
<p>It passes two of the four yellow paddle wheels: the one under the spiral and the wheel track
from D to E. Andrew's left cup on G turns the third, and his middle funnel on H the fourth.</p>
<h3>The timing game</h3>
<div class="card stopwatch"><label>Start point <select id="sw-start">{options}</select></label>
<div class="sw-time" id="sw-time">0.0 s</div>
<button class="go" id="sw-go" type="button">Start</button>
<button id="sw-clear" type="button">Clear times</button>
<ol id="sw-log"></ol></div>
<ul>
<li>Time the long way down three times: is it the same every time?</li>
<li>Race: one marble into B's funnel, one into the top of C, together. Both end in the
front-right dish: which gets there first?</li>
<li>Make it slower: turn the purple wheel holder under the spiral a little, so its paddles
brush the marble more, and time it again. Too far and the marble stops, so go a little at a
time.</li>
<li>Guess the time: before each drop, Andrew guesses how many seconds the marble will take,
and the stopwatch settles it.</li>
</ul>
</section>'''


def chart():
    head = '<tr><th class="lv"></th>' + ''.join(f'<th>{p}</th>' for p in D.PILLARS) + '</tr>'
    rows = []
    for lv in range(max(TOP.values()), 0, -1):
        cells = [f'<th class="lv">{lv}</th>']
        for p in D.PILLARS:
            item = FULL[p].get(lv)
            if lv <= D.base_levels(p):
                b = D.PILLARS[p][2]
                cells.append(f'<td class="base" data-pillar="{p}" data-level="{lv}" '
                             f'data-kind="base" style="background:{colour(b)}" data-info="{p}, '
                             f'level {lv}: the {name(b)}"></td>')
            elif item is None:
                cells.append(f'<td class="empty" data-pillar="{p}" data-level="{lv}" '
                             f'data-kind="none"></td>')
            elif item['kind'] == 'tube':
                cells.append(f'<td class="tube" data-pillar="{p}" data-level="{lv}" '
                             f'data-kind="tube" data-info="{p}, level {lv}: a tube">·</td>')
            elif item['kind'] == 'hub':
                col = colour(item['piece'])
                cells.append(f'<td data-pillar="{p}" data-level="{lv}" data-kind="hub" '
                             f'style="background:{col};color:{ink_on(col)}" data-info="{p}, level '
                             f'{lv}: the steering wheel\'s hub, over the open bowl">O</td>')
            elif item['kind'] in ('start', 'finish'):
                t = D.TRACK_BY_ID[item['track']]
                other = t['finish'] if item['kind'] == 'start' else (t['start'] or 'its cup')
                word = 'from' if item['kind'] == 'finish' else 'to'
                col = colour(t['piece'])
                cells.append(f'<td data-pillar="{p}" data-level="{lv}" data-kind="{item["kind"]}" '
                             f'data-track="{t["id"]}" style="background:{col};color:{ink_on(col)}" '
                             f'data-info="{p}, level {lv}: the {name(t["piece"])}, '
                             f'{item["kind"]} end ({word} {other})">'
                             f'{"S" if item["kind"] == "start" else "F"}</td>')
            else:
                col = colour(item['piece'])
                mark = {'holder_purple': 'W', 'funnel_lime': 'V', 'funnel_pink': 'V',
                        'cup_orange': 'U'}[item['piece']]
                cells.append(f'<td data-pillar="{p}" data-level="{lv}" data-kind="single" '
                             f'data-piece="{item["piece"]}" style="background:{col};'
                             f'color:{ink_on(col)}" data-info="{p}, level {lv}: the '
                             f'{name(item["piece"])}">{mark}</td>')
        rows.append('<tr>' + ''.join(cells) + '</tr>')
    return f'<table class="chart">{head}{"".join(rows)}</table>'


def pillar_lists():
    out = []
    for p, (_, _, b) in D.PILLARS.items():
        words = [f'{name(b)} (levels 1–{D.base_levels(p)})' if D.base_levels(p) > 1
                 else f'{name(b)} (level 1)']
        for lv in sorted(FULL[p]):
            item = FULL[p][lv]
            if item['kind'] == 'tube':
                words.append(f'tube ({lv})')
            elif item['kind'] in ('start', 'finish'):
                words.append(f'{name(item["piece"])} {item["kind"]} ({lv})')
            else:
                words.append(f'{name(item["piece"])} ({lv})')
        out.append(f'<li data-pillar="{p}">{pc(p)} {", ".join(words)}.</li>')
    return f'<ul class="pillars">{"".join(out)}</ul>'


def reference():
    return f'''<section class="stage" id="reference"><h2>Build chart</h2>
<p class="lede">Every pillar, level by level, from the table up. Tap a square to see what goes
there.</p>
<p class="quiet">S start end · F finish end · · tube · O steering wheel · W wheel holder · V funnel · U cup.
Colours are the pieces'.</p>
{chart()}
<p id="chart-info" class="quiet"></p>
<details><summary>Pillar by pillar, from the bottom up</summary>{pillar_lists()}</details>
<details><summary>What this assumes</summary><ul>
<li>The pieces in your photos of the set: names and colours are as they look there. The run
leaves out {", ".join(part for part, _ in D.NOT_IN_PHOTOS)}, which the manual lists but the
photos don't show.</li>
<li>Every track reaches between neighbouring pillars, with both ends at the same level, as the
manual's own model is built, but for six kinds of piece whose start ring stands a level above
the finish. Your build shows it for the grey arcs, the blue dishes, the red wheel tracks and the
tan double dish; the manual shows it for the orange swoops (steps 6 and 17) and the yellow spiral
(step 23), which you haven't built yet.</li>
<li>The base heights in the level check. If yours differ, the level check says what to do.</li>
<li>Sizes of the big pieces (the spiral, the dishes, the grey arcs' tails), judged from the
manual's drawings and your photos, which is how the layout keeps them clear of each other. If two pieces
touch, the tests will show it: nudge the curve, or swing the piece the other way round.</li>
</ul></details>
</section>'''


def plan_id():
    """A fingerprint of the layout: the page keeps ticks only for the layout they were made on,
    since a step's tick is keyed by its track's id and a new layout reuses the ids."""
    layout = [D.PILLARS, D.TRACKS, D.SINGLES, D.RAISED_START, D.STAGES]
    text = json.dumps(layout, sort_keys=True, default=str)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()[:12]


def header():
    tracks = len(D.TRACKS)
    box = sum(v[2] for v in D.TRACK_PIECES.values())
    longest = sum(1 for x in D.route(FULL, 'top:B') if x in D.TRACK_BY_ID)
    tests = sum(len(s['tests']) for s in D.plan())
    tubes = D.tube_count(FULL)
    stages = ''.join(f'<a href="#stage-{i}">Stage {i}</a>' for i in range(1, len(D.STAGES) + 1))
    return f'''<h1>The long way down</h1>
<p class="lede">A marble run for the 310-piece Electronic Marble Run, built without the lift:
a tower of nine pillars on a small table, with one long route past the spiral, a zigzag,
two wheels and the tan double dish, and five starts at Andrew's height. Built from the table up in seven stages; each stage ends with
marble tests, so a mistake shows up while it's still easy to fix.</p>
<p class="see3d"><a href="3d.html#stage-1">See it in 3D</a> <span class="quiet">Hard to picture
from the maps? Each stage builds up there level by level, and a marble rolls the tests.</span></p>
<ul class="facts">
<li><b data-fact="tracks">{tracks}</b>of your {box} tracks</li>
<li><b data-fact="long-way">{longest}</b>tracks on the long way down</li>
<li><b data-fact="starts">8</b>places to start</li>
<li><b data-fact="levels">{max(TOP.values())}</b>levels tall, about a tube each</li>
<li><b data-fact="tests">{tests}</b>marble tests on the way</li>
<li><b data-fact="tubes">{tubes}</b>tubes; the rest stay in the box</li>
</ul>
<nav class="toc"><a href="#stage-0">Get ready</a>{stages}<a href="#play">Play</a>
<a href="#reference">Build chart</a></nav>
<p class="quiet" id="ticks" data-plan="{plan_id()}">Tick things off as you go; this page
remembers them on this device.
<button class="reset" id="reset-ticks" type="button">Untick everything</button></p>
<p class="card" id="ticks-cleared" hidden>The plan has changed since you last ticked
things here, so the old ticks are cleared: they belonged to the old steps. Tick again what you
have built, checking it against the new steps as you go.</p>'''


def content():
    parts = [header(), get_ready()]
    parts += [stage_section(stage) for stage in D.plan()]
    parts += [play(), reference(),
              '<footer>Designed from the manual of the Smyths Electronic Marble Run (product '
              '242702) and photos of the set\'s pieces. The layout is checked by a script that '
              'rolls a marble from every '
              'start; the steps on this page are checked again, independently, by '
              'test_design.py. Source: the marbles folder of the Research repository.'
              '</footer>']
    return '\n'.join(parts)


def main():
    errors = D.check()
    if errors:
        raise SystemExit('design.py fails its checks:\n' + '\n'.join(errors))
    template = TEMPLATE.read_text(encoding='utf-8')
    if template.count(SLOT) != 1:
        raise SystemExit(f'template.html must contain {SLOT} exactly once')
    OUT.write_text(template.replace(SLOT, content()), encoding='utf-8')
    print(f'wrote {OUT.name}: {len(D.TRACKS)} tracks, {len(D.STAGES)} stages, '
          f'{sum(len(s["tests"]) for s in D.plan())} tests')
    import build_3d   # here, not at the top: build_3d imports this module
    build_3d.main()


if __name__ == '__main__':
    main()
