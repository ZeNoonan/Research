"""Check all three builds from model.json alone (nothing is imported from design.py).

Pieces must not overlap, every piece must click onto something when it is added, each moving
part must slide or lift out without hitting anything, and colours must stay within the box.
Run with --self-test to plant faults and see each one caught.
"""
import copy, json, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
OTHER = {('light grey', 1, 6): 2, ('light grey', 1, 2): 2}
PLATES = {('dark green', 2, 16): 1, ('cream', 4, 6): 1, ('black', 6, 8): 3}      # the 2x4 plates are all in the village
MOVES = {'drawer': (0, 0, -1), 'door': (0, 0, 1), 'roof': (0, 1, 0), 'cap': (0, 1, 0), 'rug': (1, 0, 0), 'throne': (0, 1, 0), 'house': (0, 1, 0), 'books': (0, 0, 1), 'exit': (1, 0, 0), 'carpet': (0, 0, 1)}
TURNED = {'castle': {'rug': (-1, 0, 0)}}      # the castle's rug comes out on the left
STUD = .6      # a stud stands just over half a plate high


SHAPES = {('frame', 'black', 4): 2, ('door', 'yellow', 4): 1, ('bars', 'light grey', 4): 1, ('window', 'red', 4): 2,
          ('window', 'white', 4): 1, ('arch', 'yellow', 6): 2, ('arch', 'white', 8): 3, ('slope', 'yellow', 4): 4,
          ('slope', 'dark pink', 4): 3, ('steep', 'red', 2): 8, ('steep', 'light grey', 2): 7, ('ice', 'ice blue', 16): 1,
          ('plant', 'green', 1): 4, ('plant', 'lime', 1): 1, ('dish', 'yellow', 4): 1, ('ladder', 'black', 7): 1, ('ladder', 'black', 8): 1}


def shape(p): return p[8] if len(p) > 8 else ''
def lying(p): return shape(p).startswith('side')      # a brick or plate on its side
def thin(p): return min(p[5], p[7])


def boxes(p):
    """The solid parts of a piece: arches and the ice wall have a way through."""
    if lying(p): return [[*p[:6], p[6] - STUD, p[7]]]      # on its side: no studs on top to catch
    if shape(p) == 'arch': return [[*p[:5], 1, *p[6:8]], [*p[:2], p[2] + p[5] - 1, *p[3:5], 1, *p[6:8]], [*p[:3], p[3] + p[6] - 2, p[4], p[5], 2, p[7]]]
    if shape(p) == 'ice': return [[*p[:5], 4, *p[6:8]], [*p[:2], p[2] + 12, *p[3:5], 4, *p[6:8]], [*p[:3], p[3] + 24, p[4], 16, 6, p[7]]]
    if shape(p) in ('door', 'bars', 'ladder'): return []       # these swing or lean, inside a frame or clear of the wall
    return [p]


def under(p):
    if shape(p) == 'arch': return {c for c in feet(p) if c[0] in (p[2], p[2] + p[5] - 1)}
    if shape(p) == 'dish': return {(p[2] + i, p[4] + j) for i in (1, 2) for j in (1, 2)}
    return feet(p)


def studs(p):
    s = shape(p)
    if s.startswith(('slope', 'steep')):
        ax, low = (0 if s[-1] == 'x' else 1), s[-2] == '-'
        v = [c[ax] for c in feet(p)]
        return {c for c in feet(p) if c[ax] == (max(v) if low else min(v))}
    return set() if s in ('dish', 'plant', 'ice', 'ladder', 'door', 'bars') else feet(p)


def feet(p): return set() if lying(p) else {(p[2] + i, p[4] + j) for i in range(p[5]) for j in range(p[7])}
def hit(a, b, up=0): return any(touch(p, q, up) for p in boxes(a) for q in boxes(b))
def touch(a, b, up=0):
    e = 1e-6
    return (a[2] + e < b[2] + b[5] and b[2] + e < a[2] + a[5] and a[4] + e < b[4] + b[7] and b[4] + e < a[4] + a[7]
            and a[3] + e < b[3] + b[6] + up and b[3] + e < a[3] + a[6] + up)
def grip(a, b):
    if abs(a[3] + a[6] - b[3]) < .01: return len(studs(a) & under(b))
    return len(studs(b) & under(a)) if abs(b[3] + b[6] - a[3]) < .01 else 0


def joined(ps):
    seen, go = {0}, [0]
    while go:
        i = go.pop()
        for j in range(len(ps)):
            if j not in seen and grip(ps[i], ps[j]): seen.add(j); go.append(j)
    return len(seen) == len(ps)


def longest_join(ps):
    """The most layers any upright join between two bricks runs through without a brick crossing it."""
    owner = {(c, p[3]): i for i, p in enumerate(ps) if p[6] == 3 and not shape(p) for c in feet(p)}
    worst = 0
    for (x, z), y in owner:
        for q in ((x + 1, z), (x, z + 1)):
            split = lambda h: ((x, z), h) in owner and (q, h) in owner and owner[(x, z), h] != owner[q, h]
            if split(y) and not split(y - 3):
                n = 1
                while split(y + 3 * n): n += 1
                worst = max(worst, n)
    return worst


def tower_works(ps, groups):
    """The tower house's own tricks. A figure is 3.2 studs wide, 1 deep and 12.5 plates tall."""
    bad = []
    main = [p for p in ps if p[0] == 'main' and shape(p) != 'frame']
    def clear(what, boxes_, solid=main):
        for m in boxes_:
            q = next((q for q in solid if hit(['main', '', *m], q)), None)
            if q: bad.append(f'{what}: {q} is in the way'); return
    # the rug: one unbroken plank, lying on studs at both ends, its top just below the floor
    rug = sorted((p for p in groups['rug'] if p[5] == 1.2 and p[2] < 12), key=lambda p: p[2])
    for a, b in zip(rug, rug[1:]):
        if abs(a[2] + a[5] - b[2]) > .01 or a[3:5] != b[3:5]: bad.append('the rug is in two bits')
    lo, hi, y = rug[0][2], rug[-1][2] + 1.2, rug[0][3]
    if abs(hi - 12) > .01: bad.append('the rug does not reach the outside of the wall')
    studs_at = {c for p in main if p[3] + p[6] == 18 for c in studs(p) if lo <= c[0] and c[0] + 1 <= hi and 2 <= c[1] < 6}
    far, near = {c for c in studs_at if c[0] < 4}, {c for c in studs_at if c[0] >= 8}
    if len(far) < 4 or len(near) < 16: bad.append(f'the rug rests on {len(far)} and {len(near)} studs')
    if not 18 + .5 <= y or not 23 <= y + 5 <= 24: bad.append('the rug is at the wrong height')
    plate = [p for p in groups['rug'] if p[5] == .4]
    if not plate or not (plate[0][3] < 18 and plate[0][3] + plate[0][6] > 24): bad.append('the yellow plate does not cover the slot')
    # pulling it: the bench edge at x = 8 must stop a figure, and the pit beside it must be open all the way down
    edge = {z for p in main if p[3] == 24 for (x, z) in feet(p) if x == 8}
    if not {2, 3, 4, 5} <= edge: bad.append('nothing stops the figure sliding along with the rug')
    clear('standing on the rug', [(4.4, 24, z / 2, 3.2, 12.5, 1) for z in range(4, 11)])
    clear('the fall', [(4, h, 2, 4, 1, 4) for h in range(1, 24)], main + [p for p in groups['drawer'] if p[6] == 3 and p[4] + p[7] > 2])
    tray = [p for p in groups['drawer'] if p[3] == 0][0]
    if not {(x, z) for x in range(4, 8) for z in range(2, 6)} <= feet(tray): bad.append('the drop misses the tray')
    if 1 + STUD + 12.5 > 18: bad.append('a figure on the tray would stop the rug going back')
    # the ways out
    clear('out with the drawer', [(4.4, 1, 3.5 - t / 2, 3.2, 12.5, 1) for t in range(24)])
    clear('through the dungeon gate', [(4.4, 0, 4 + t / 2, 3.2, 12.5, 1) for t in range(10)])
    clear('out by the back door', [(4.4, 0, 8.5 + t / 2, 3.2, 12.5, 1) for t in range(24)])
    clear('down the hatch', [(4.2, h, 8.1, 3.6, 1, 1.8) for h in range(0, 24)])
    cover = {c for p in groups['throne'] if p[3] == 24 for c in feet(p)}
    if not {(x, z) for x in range(4, 8) for z in (8, 9)} <= cover: bad.append('the throne does not cover the hatch')
    # the two boxes: a small piece dropped from the roof must reach the ground outside each door
    clear('the murder hole', [(5, h, -.95, 2, 1, .9) for h in range(0, 54)])
    clear('the loo', [(5, h, 12.05, 2, 1, .9) for h in range(6, 54)])
    if not any(shape(p) == 'arch' and p[4] == -2 for p in main): bad.append('the murder hole has no front')
    n = longest_join([p for p in ps if p[0] == 'main'])
    if n > 3: bad.append(f'an upright join runs through {n} layers')
    if any(p[6] == 1 and sorted((p[5], p[7])) == [2, 4] for p in ps): bad.append('a 2x4 plate: those are all in the village')
    return bad


def castle_works(ps, groups):
    """The castle's own tricks. A figure is 3.2 studs wide, 1 deep and 12.5 plates tall."""
    bad = []
    main = [p for p in ps if p[0] in ('main', 'ice') and shape(p) != 'frame']
    def clear(what, boxes_, solid=main):
        for m in boxes_:
            q = next((q for q in solid if hit(['main', '', *m], q)), None)
            if q: bad.append(f'{what}: {q} is in the way of {m}'); return
    tops = lambda y: {c for p in main if abs(p[3] + p[6] - y) < .01 for c in studs(p)}
    def plank(g, i, n):
        """A plank of bricks on their sides along axis i: its ends and its height, and whether it is unbroken."""
        part = sorted((p for p in groups[g] if thin(p) == 1.2), key=lambda p: p[i])
        part = part[1:] if g == 'rug' else part[:-1]      # the handle is beyond the plate
        if len(part) != n: bad.append(f'{g}: {len(part)} bricks')
        for a, c in zip(part, part[1:]):
            if abs(a[i] + 1.2 - c[i]) > .01 or a[3] != c[3]: bad.append(f'{g} is in two bits')
        return part[0][i], part[-1][i] + 1.2, part[0][3]

    # trap one. The rug lies on studs at both ends, and the wall over its slot stops whoever is on it
    lo, hi, y = plank('rug', 2, 7)
    under_rug = {c for c in tops(18) if 2 <= c[1] < 6 and lo <= c[0] and c[0] + 1 <= hi}
    if len({c for c in under_rug if c[0] < 2}) < 8 or len({c for c in under_rug if c[0] >= 6}) < 8: bad.append('the rug is not held at both ends')
    if y < 18 + STUD - .01 or y + 5 > 24: bad.append('the rug is at the wrong height')
    over = {z for p in main if p[3] == 24 for (x, z) in feet(p) if x == 1}
    if not {2, 3, 4, 5} <= over: bad.append('nothing stops the figure going with the rug')
    clear('in at the front door', [(2.4, 24, t / 2, 3.2, 12.5, 1) for t in range(0, 10)])
    clear('standing on the rug', [(2, 24, 2, 3.2, 12.5, 4)])
    clear('the drop', [(2, h, 2, 4, 1, 4) for h in range(15, 24)], main + groups['slide'])
    # the slide: smooth slopes one after another, all facing left, from under the drop down to the table
    run = sorted((p for p in groups['slide'] if shape(p)), key=lambda p: p[2])
    if [(p[2], p[3], p[4], p[7], shape(p)) for p in run] != [(k, 3 * k, 2, 4, 'slope-x') for k in range(5)]: bad.append('the slide is not one smooth run')
    for p in groups['slide']:
        if not shape(p) and any(p[2] < q[2] + 2 and p[3] + p[6] > q[3] + 3 for q in run): bad.append(f'{p} sticks up out of the slide')
    clear('down the slide', [(x / 2, max(1, 1.5 * x + 1.5) + .2, 2.1, .5, 7.5, 3.8) for x in range(-16, 7)], main + groups['garden'])

    # trap two. The carpet lies on the arches and on the back wall, and carries the portcullis on its front end
    lo, hi, y = plank('carpet', 4, 7)
    under_it = {c for c in tops(15) if 16 <= c[0] < 20 and lo <= c[1] and c[1] + 1 <= hi}
    if len({c for c in under_it if c[1] < 8}) < 8 or len({c for c in under_it if c[1] >= 10}) < 8: bad.append('the carpet is not held at both ends')
    if y < 15 + STUD - .01 or y + 5 > 21: bad.append('the carpet is at the wrong height')
    slab = sorted(groups['slab'], key=lambda p: p[3])
    foot = feet(slab[0])
    if any(feet(p) != foot for p in slab): bad.append('the portcullis is not a straight column')
    if abs(slab[0][3] - y - 5) > .01 or min(z for _, z in foot) < lo - .01: bad.append('the portcullis does not stand on the carpet')
    clear('the portcullis coming down', [(16, h, 4, 4, 1, 2) for h in range(0, 45)])
    tall = 3 * len(slab)
    if tall < 23: bad.append('the portcullis is too short to close the gate, or to take hold of afterwards')
    walls = {(c, p[3]) for p in main if p[6] == 3 and not shape(p) for c in feet(p)}
    for x in (15, 20):
        if not all(((x, z), h) in walls for z in (4, 5) for h in (21, 24, 27)) and x == 15: bad.append('nothing guides the portcullis on the left')
    if not all(((20, 4), h) in walls for h in (21, 24, 27, 30)): bad.append('nothing guides the portcullis on the right')
    if not {(x, 6) for x in range(16, 20)} <= {c for p in main if p[3] == 21 for c in feet(p)}: bad.append('no kerb behind the portcullis')
    if not {(x, 10) for x in range(16, 20)} <= {c for p in main if p[3] == 21 for c in feet(p)}: bad.append('nothing stops the figure going with the carpet')
    clear('in through the gate', [(16.4, 0, t / 2, 3.2, 12.5, 1) for t in range(-2, 19)])
    clear('the drop behind the gate', [(16, h, 8, 4, 1, 2) for h in range(0, 24)])
    # over the terrace: legs 2 wide, arms above the kerb
    def stroll(what, spots):
        clear(what, [(x, h, z - 1, 1, 5, 2) for x, h, z in spots]); clear(what, [(x, h + 5, z - 1.6, 1, 7.5, 3.2) for x, h, z in spots])
    stroll('from the hall to the terrace', [(5 + t / 2, 24, 6) for t in range(10)] + [(10.5, 21, 6 + t / 4) for t in range(10)])
    stroll('along the terrace', [(10.5 + t / 2, 21, 8.3) for t in range(21)])

    # trap three: through the barred gate and down
    clear('the ice tower', [(22, h, 6, 4, 1, 4) for h in range(0, 45)])
    stroll('through the barred gate', [(20 + t / 2, 21, 8) for t in range(7)])
    clear('out of the ice tower', [(23 + t / 2, 0, 6.4, 1, 12.5, 3.2) for t in range(16)])

    # from behind the gate, past the bookcase, along the passage and out at the back
    clear('the bookcase escape', [(16.4 - t / 2, 0, 8.5, 3.2, 12.5, 1) for t in range(29)] + [(2.4, 0, 8.5 + t / 2, 3.2, 12.5, 1) for t in range(20)])
    shut = {c for p in groups['books'] if p[3] == 0 for c in feet(p)}
    if not {(10, 8), (10, 9)} <= shut: bad.append('the bookcase does not hide the passage')
    n = longest_join([p for p in ps if p[0] == 'main'])
    if n > 4: bad.append(f'an upright join runs through {n} layers')
    return bad


def check(name, steps):
    bad, ps = [], []
    for n, s in enumerate(steps, 1):
        new = s['put']
        if not new: bad.append(f'step {n} is empty')
        for k, p in enumerate(new):
            for q in ps + new[:k]:
                if hit(p, q): bad.append(f'step {n}: {p} is inside {q}')
        for p in new:
            if shape(p) in ('door', 'bars') or lying(p): continue
            if p[0] == 'slab' and any(q[0] == 'carpet' and abs(q[3] + q[6] - p[3]) < .01 for q in ps): continue      # it stands on the carpet
            if p[3] and not any(grip(p, q) and q[3] < p[3] for q in ps + new):
                bad.append(f'step {n}: {p} has nothing under it')
            if any(boxes(q) and q[3] >= p[3] + p[6] and feet(p) & feet(q) and q[0] == p[0] for q in ps):
                bad.append(f'step {n}: {p} is blocked from above')
        ps += new
    groups = {}
    for p in ps: groups.setdefault(p[0], []).append(p)
    for g, part in groups.items():
        if g not in ('garden', 'rug', 'carpet') and not joined(part): bad.append(f'{g} is not all joined together')
    for g, way in MOVES.items():
        if g not in groups: continue
        dx, dy, dz = TURNED.get(name, {}).get(g, way)
        rest = [p for h, part in groups.items() if h != g and not (g == 'throne' and h in ('roof', 'cap')) and not (g == 'carpet' and h == 'slab') and not (g == 'roof' and h == 'cap') for p in part]
        for t in range(0, 61):
            t = t / 2
            moved = [[p[0], p[1], p[2] + dx * t, p[3] + dy * t, p[4] + dz * t, *p[5:]] for p in groups[g]]
            if g == 'house' and t > 4:       # the dragon's head is above: up a little, then out to the front
                moved = [[p[0], p[1], p[2], p[3] + 4, p[4] - (t - 4), *p[5:]] for p in groups[g]]
            hits = [(p, q) for p in moved for q in rest if hit(p, q, STUD if not dy else 0)]
            if hits: bad.append(f'{g} hits {hits[0][1]} after moving {t}'); break
        if dy:
            n = sum(grip(p, q) for p in groups[g] for q in rest if q[3] < p[3])
            if not 2 <= n <= 16: bad.append(f'{g} is held by {n} studs')
    if name == 'tower': bad += tower_works(ps, groups)
    if name == 'castle': bad += castle_works(ps, groups)
    if name == 'island':
        # balance: at every joint of the waterfall, the weight above must sit well inside the 4x4 column,
        # leaving the dragon's grip out of it; and the whole thing must sit well inside the base plates
        def centre(part):
            w = [(p[5] * p[7] * p[6] * (.35 if shape(p) else 1), p[2] + p[5] / 2, p[4] + p[7] / 2) for p in part]
            m = sum(q[0] for q in w)
            return sum(q[0] * q[1] for q in w) / m, sum(q[0] * q[2] for q in w) / m
        fall = lambda p: p[1] == 'clear blue' and p[3] < 37
        for y in range(1, 38, 3):
            cx, cz = centre([p for p in ps if p[3] >= y and (p[3] >= 37 or fall(p))])
            if abs(cx - 8) > 1 or abs(cz - 6) > 1: bad.append(f'lopsided at {y}: weight at {cx:.1f}, {cz:.1f}')
        water = sorted((p for p in ps if fall(p)), key=lambda p: p[3])
        if len(water) != 24: bad.append(f'{len(water)} bricks in the waterfall')
        neck = [p for p in ps if p[1] in ('red', 'orange', 'yellow') and p[3] >= 55 and shape(p) != 'arch' and p[0] == 'main']
        # at every layer of the neck, the weight above must sit over the studs that hold it
        for y in sorted({p[3] for p in neck if p[3] <= 76 and p[4] >= 4 and p[4] + p[7] <= 8}):
            # above the wing roots the wings are a branch of their own, not carried by the neck
            over = [p for p in neck if p[3] >= y and (y <= 64 or 4 <= p[4] and p[4] + p[7] <= 8)]
            core = {c for p in over if p[3] == y for q in ps if q[3] + q[6] == y and q[3] >= 52 for c in studs(q) & under(p) if 4 <= c[1] < 8 and c[0] >= 6}
            cx, cz = centre(over)
            if not core or not (min(x for x, _ in core) + .5 < cx < max(x for x, _ in core) + .5 and 5 < cz < 7): bad.append(f'the neck leans too far at {y}: {cx:.1f}, {cz:.1f}')
        for p in neck:
            if sum(grip(p, q) for q in ps) < 4 and not shape(p): bad.append(f'{p} is barely held')
        body = sorted((p for p in ps if p[1] == 'red' and p[3] < 37 and not shape(p) and feet(p) & {(x, z) for x in range(4, 12) for z in range(2, 10)}), key=lambda p: p[3])
        for lo, up in zip(body, body[1:]):
            if grip(lo, up) < 4: bad.append(f'the dragon comes apart at {up}')
        if len(body) != 12: bad.append('part of the dragon is missing')
    for c, n in Counter(p[1] for p in ps if p[6] == 3 and not shape(p) or lying(p) and thin(p) == 1.2).items():
        if n > (37 if name == 'castle' else 36): bad.append(f'{n} {c} bricks')
    if name == 'castle' and sum(p[6] == 3 and not shape(p) and p[5] * p[7] == 8 or lying(p) and thin(p) == 1.2 for p in ps) > 296: bad.append('too many 2x4s for the box')
    for c, n in Counter(p[1] for p in ps if lying(p) and thin(p) == .4).items():
        if n > 1 or c not in ('yellow', 'cream'): bad.append(f'{n} {c} 4x6 plates')
    odd = Counter((p[1], *sorted((p[5], p[7]))) for p in ps if p[6] == 3 and not shape(p) and p[5] * p[7] != 8)
    for k, n in odd.items():
        if n > OTHER.get(k, 0): bad.append(f'{n} bricks {k}')
    for k, n in Counter((p[1], *sorted((p[5], p[7]))) for p in ps if p[6] == 1 and not shape(p)).items():
        if n > PLATES.get(k, 0): bad.append(f'{n} plates {k}')
    for k, n in Counter((shape(p).rstrip('xz+-'), p[1], max(p[5], p[7])) for p in ps if shape(p) and not lying(p)).items():
        if n > SHAPES.get(k, 0): bad.append(f'{n} of {k}')
    for p in ps:
        if shape(p) == 'arch' and not all(any(q[3] + q[6] == p[3] and c in studs(q) for q in ps) for c in under(p)): bad.append(f'one end of {p} stands on nothing')
    for f in (p for p in ps if shape(p) == 'frame'):
        n = [sum(grip(f, q) for q in ps if (q[3] > f[3]) == up) for up in (True, False)]
        if n[0] < 2 or (f[3] and n[1] < 2) or not any(shape(q) in ('door', 'bars') and q[2:8] == f[2:8] for q in ps): bad.append(f'a door frame is loose: {n}')
    return bad


def page_matches(m):
    f = os.path.join(HERE, 'index.html')
    return not os.path.exists(f) or json.dumps(m, separators=(',', ':')) in open(f).read()


if __name__ == '__main__':
    m = json.load(open(os.path.join(HERE, 'model.json')))
    if '--self-test' in sys.argv:
        at = lambda t, word: next(s['put'] for s in t if word in s['title'])
        faults = [
            ('a drawer too tall', 'tower', lambda t: at(t, 'dungeon drawer').append(['drawer', 'green', 4, 13, 0, 4, 3, 2])),
            ('a brick in the way of the back door', 'tower', lambda t: at(t, 'back door').append(['main', 'black', 4, 0, 13, 4, 3, 2])),
            ('a brick across the drop', 'tower', lambda t: at(t, 'Fourth').append(['main', 'green', 2, 9, 2, 4, 3, 2])),
            ('a gap too low for a figure', 'tower', lambda t: at(t, 'Fifth').append(['main', 'black', 4, 12, 0, 4, 3, 2])),
            ('a brick inside another', 'tower', lambda t: at(t, 'on the table').append(['main', 'black', 1, 0, 0, 4, 3, 2])),
            ('a floating brick', 'tower', lambda t: at(t, 'Fourth').append(['main', 'black', 20, 9, 2, 4, 3, 2])),
            ('a roof held too tightly', 'tower', lambda t: at(t, 'Arms').append(['main', 'black', 10, 45, 4, 2, 3, 4])),
            ('a short rug', 'tower', lambda t: at(t, 'Make the rug').remove(min(at(t, 'Make the rug'), key=lambda p: p[2]))),
            ('a brick in the rug\'s slot', 'tower', lambda t: at(t, 'Finish the slot').append(['main', 'green', 2, 21, 2, 2, 3, 4])),
            ('no bench edge to stop the figure', 'tower', lambda t: [at(t, 'Over the slot').remove(p) for p in list(at(t, 'Over the slot')) if p[2] == 8 and p[4] == 4]),
            ('a blocked hatch', 'tower', lambda t: at(t, 'Leave a slot').append(['main', 'green', 4, 18, 8, 4, 3, 2])),
            ('a throne that leaves the hatch open', 'tower', lambda t: [p.__setitem__(4, p[4] - 2) for p in at(t, 'The throne')]),
            ('a blocked murder hole', 'tower', lambda t: at(t, 'murder hole').append(['main', 'red', 4, 48, -1, 4, 3, 2])),
            ('a wall of stacked columns', 'tower', lambda t: at(t, 'Third').__setitem__(slice(None), [[*p[:3], 6, *p[4:]] for p in at(t, 'Second')]) or at(t, 'Fourth').__setitem__(slice(None), [[*p[:3], 9, *p[4:]] for p in at(t, 'Second')])),
            ('a plate from the village', 'tower', lambda t: at(t, 'dungeon drawer').append(['drawer', 'green', 4, 13, 0, 4, 1, 2])),
            ('a brick in the rug slot', 'castle', lambda t: at(t, 'The hall floor').append(['main', 'green', 4, 21, 2, 2, 3, 4])),
            ('no ledge at the far end of the rug', 'castle', lambda t: [at(t, 'Close the gaps: fire').remove(p) for p in list(at(t, 'Close the gaps: fire')) if p[2] == 6 and p[4] in (2, 4)]),
            ('a slide with a step in it', 'castle', lambda t: at(t, 'The slide').__getitem__(2).__setitem__(2, 3)),
            ('a slope the wrong way round', 'castle', lambda t: at(t, 'The slide').__getitem__(1).__setitem__(8, 'slope+x')),
            ('a brick across the end of the slide', 'castle', lambda t: at(t, 'Third layer: fire').append(['main', 'black', 0, 6, 2, 2, 3, 4])),
            ('a carpet too short for the portcullis', 'castle', lambda t: at(t, 'the carpet').pop(0)),
            ('a brick under the portcullis', 'castle', lambda t: at(t, 'Third layer: gate').append(['main', 'black', 16, 6, 4, 4, 3, 2])),
            ('a short portcullis', 'castle', lambda t: at(t, 'The portcullis').pop()),
            ('no kerb', 'castle', lambda t: at(t, 'a kerb').pop()),
            ('a brick where the visitor lands', 'castle', lambda t: at(t, 'Second layer: gate').append(['main', 'black', 16, 3, 8, 4, 3, 2])),
            ('a blocked passage', 'castle', lambda t: at(t, 'Third layer: fire').append(['main', 'black', 8, 6, 8, 2, 3, 4])),
            ('a bookcase that does not reach the passage', 'castle', lambda t: [p.__setitem__(4, p[4] + 2) for p in at(t, 'The bookcase')]),
            ('a stuck bookcase', 'castle', lambda t: at(t, 'First layer: gate').append(['main', 'black', 10, 0, 12, 4, 3, 2])),
            ('a brick in the shaft', 'castle', lambda t: at(t, 'The terrace').append(['main', 'black', 22, 18, 7, 4, 3, 2])),
            ('a blocked gate', 'castle', lambda t: at(t, 'Fifth layer: gate').append(['main', 'red', 16, 12, 4, 4, 3, 2])),
            ('a blocked terrace door', 'castle', lambda t: at(t, 'The hall walls').append(['main', 'red', 8, 24, 4, 2, 3, 4])),
            ('an arch with nothing under one end', 'castle', lambda t: next(p for s in t for p in s['put'] if p[-1] == 'arch').__setitem__(2, 11)),
            ('a third red window', 'castle', lambda t: next(p for s in t for p in s['put'] if p[-1] == 'window' and p[1] == 'white').__setitem__(1, 'red')),
            ('an ice wall in the wrong place', 'castle', lambda t: next(p for s in t for p in s['put'] if p[-1] == 'ice').__setitem__(2, 14)),
            ('a plate from the village', 'castle', lambda t: at(t, 'back door').append(['door', 'lime', 2, 12, 10, 4, 1, 2])),
            ('a heavy overhang', 'island', lambda t: t[-1]['put'].extend(['main', 'white', 12, 58 + 3 * k, 0, 4, 3, 2] for k in range(14))),
            ('a missing bit of dragon', 'island', lambda t: t[3]['put'].pop(2)),
            ('a head too far forward', 'island', lambda t: [p.__setitem__(2, p[2] - 5) for s in t[-7:-2] for p in s['put'] if p[1] in ('red', 'orange', 'yellow')]),
            ('too many of one colour', 'island', lambda t: [p.__setitem__(1, 'white') for s in t for p in s['put']]),
        ]
        ok = not any(check(k, m[k]) for k in m)      # a fault only counts as caught if the design was clean before it
        if not ok: print('the design itself fails: fix that first')
        for what, k, f in faults:
            t = copy.deepcopy(m[k]); f(t); c = bool(check(k, t)); ok &= c
            print('caught ' if c else 'MISSED ', what)
        print('every planted fault caught' if ok else 'SOME FAULTS MISSED'); sys.exit(not ok)
    bad = [f'{k}: {b}' for k in m for b in check(k, m[k])]
    if not page_matches(m): bad.append('index.html is out of date: run build.py')
    print('\n'.join(bad[:25]) or 'all checks passed'); sys.exit(bool(bad))
