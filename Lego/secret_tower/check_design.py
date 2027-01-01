"""Check all three builds from model.json alone (nothing is imported from design.py).

Pieces must not overlap, every piece must click onto something when it is added, each moving
part must slide or lift out without hitting anything, and colours must stay within the box.
Run with --self-test to plant faults and see each one caught.
"""
import copy, json, os, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
OTHER = {('light grey', 1, 6): 2, ('tan', 2, 2): 1, ('pink', 2, 2): 1}
PLATES = {('bright yellow', 2, 4): 1, ('dark green', 2, 16): 1, ('cream', 4, 6): 1, ('green', 2, 4): 3, ('lime', 2, 4): 1, ('black', 6, 8): 3}
MOVES = {'drawer': (0, 0, -1), 'door': (0, 0, 1), 'lid': (0, 1, 0), 'roof': (0, 1, 0), 'cap': (0, 1, 0), 'rug': (1, 0, 0), 'throne': (0, 1, 0), 'house': (0, 1, 0), 'books': (1, 0, 0), 'exit': (1, 0, 0)}
FAR = {'books': 4}     # the bookcase only has to clear the passage; everything else comes right out
STUD = .6      # a stud stands just over half a plate high


SHAPES = {('frame', 'black', 4): 2, ('door', 'yellow', 4): 1, ('bars', 'light grey', 4): 1, ('window', 'red', 4): 2,
          ('window', 'white', 4): 1, ('arch', 'yellow', 6): 2, ('arch', 'white', 8): 2, ('slope', 'yellow', 4): 4,
          ('slope', 'dark pink', 4): 3, ('steep', 'red', 2): 8, ('steep', 'light grey', 2): 7, ('ice', 'ice blue', 16): 1,
          ('plant', 'green', 1): 4, ('plant', 'lime', 1): 1, ('dish', 'yellow', 4): 1, ('ladder', 'black', 7): 1, ('ladder', 'black', 8): 1}


def shape(p): return p[8] if len(p) > 8 else ''


def boxes(p):
    """The solid parts of a piece: arches and the ice wall have a way through."""
    if shape(p) == 'side+x': return [[*p[:6], p[6] - STUD, p[7]]]      # on its side: no studs on top to catch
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


def feet(p): return set() if shape(p) == 'side+x' else {(p[2] + i, p[4] + j) for i in range(p[5]) for j in range(p[7])}
def hit(a, b, up=0): return any(touch(p, q, up) for p in boxes(a) for q in boxes(b))
def touch(a, b, up=0):
    return (a[2] < b[2] + b[5] and b[2] < a[2] + a[5] and a[4] < b[4] + b[7] and b[4] < a[4] + a[7]
            and a[3] < b[3] + b[6] + up and b[3] < a[3] + a[6] + up)
def grip(a, b):
    if a[3] + a[6] == b[3]: return len(studs(a) & under(b))
    return len(studs(b) & under(a)) if b[3] + b[6] == a[3] else 0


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


def check(name, steps):
    bad, ps = [], []
    for n, s in enumerate(steps, 1):
        new = s['put']
        if not new: bad.append(f'step {n} is empty')
        for k, p in enumerate(new):
            for q in ps + new[:k]:
                if hit(p, q): bad.append(f'step {n}: {p} is inside {q}')
        for p in new:
            if shape(p) in ('door', 'bars', 'side+x'): continue
            if p[3] and not any(grip(p, q) and q[3] < p[3] for q in ps + new):
                bad.append(f'step {n}: {p} has nothing under it')
            if any(boxes(q) and q[3] >= p[3] + p[6] and feet(p) & feet(q) and q[0] == p[0] for q in ps):
                bad.append(f'step {n}: {p} is blocked from above')
        ps += new
    groups = {}
    for p in ps: groups.setdefault(p[0], []).append(p)
    for g, part in groups.items():
        if g not in ('garden', 'rug') and not joined(part): bad.append(f'{g} is not all joined together')
    for g, (dx, dy, dz) in MOVES.items():
        if g not in groups: continue
        rest = [p for h, part in groups.items() if h != g and not (g in ('lid', 'throne') and h in ('roof', 'cap')) and not (g == 'roof' and h == 'cap') for p in part]
        for t in range(0, 2 * FAR.get(g, 30) + 1):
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
    if name == 'castle':
        # the drop: with the lid off, 4 wide and 2 deep must be clear from the hall to the tray
        for p in ps:
            if p[0] not in ('lid', 'roof', 'cap') and p[3] + p[6] > 1 and p[3] < 21 and feet(p) & {(x, z) for x in range(4, 8) for z in (3, 4)}:
                bad.append(f'the drop is blocked by {p}')
        tray = [p for p in groups['drawer'] if p[3] == 0]
        if not all({(x, z) for x in range(4, 8) for z in (3, 4)} <= feet(p) for p in tray): bad.append('the drop misses the tray')
        # a standing figure (4 studs with elbow room, 12.5 plates tall) must fit out through both gaps
        solid = [p for p in ps if p[0] == 'main']
        for what, y, z, dz in (('drawer', 1, 3.5, -1), ('back door', 0, 8.5, 1)):
            for t in range(0, 24):
                man = ['man', '', 4.4, y, z + dz * t / 2, 3.2, 12.5, 1]
                if any(hit(man, q) for q in solid): bad.append(f'a standing figure cannot get out by the {what}'); break
    if name == 'castle':
        solid = [p for p in ps if p[0] in ('main', 'ice') and shape(p) != 'frame']
        # a figure sidles from the hiding place, through the passage, to where the bookcase stood
        def walk(what, boxes):
            for m in boxes:
                if any(hit(['main', '', *m], q) for q in solid): bad.append(f'a figure cannot get through {what} at {m}'); return
        walk('the passage', [(4.4 + t / 2, 0, 8.5, 3.2, 12.5, 1) for t in range(17)])
        walk('the wing gate', [(16.4, 0, z / 2, 3.2, 12.5, 1) for z in range(-4, 15)])
        walk('the way out of the shaft', [(23 + t / 2, 0, 6.4, 1, 12.5, 3.2) for t in range(16)])
        walk('the terrace', [(7.5 + t / 2, 21, 4.4, 1, 12.5, 3.2) for t in range(11)] + [(12.5, 21, 4.4 + t / 2, 1, 12.5, 3.2) for t in range(5)] + [(12.5 + t / 2, 21, 6.4, 1, 12.5, 3.2) for t in range(23)])
        for p in solid:
            if feet(p) & {(x, z) for x in range(22, 26) for z in range(6, 10)}: bad.append(f'the shaft is blocked by {p}')
        seen = {p[2] for p in ps if p[0] == 'books'}
        if seen != {12}: bad.append('the bookcase does not hide the passage')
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
    for c, n in Counter(p[1] for p in ps if p[6] == 3 and not shape(p) or shape(p) == 'side+x' and p[5] == 1.2).items():
        if n > (37 if name == 'castle' else 36): bad.append(f'{n} {c} bricks')
    if name == 'castle' and sum(p[6] == 3 and not shape(p) and p[5] * p[7] == 8 for p in ps) > 305: bad.append('too many 2x4s for the box')
    odd = Counter((p[1], *sorted((p[5], p[7]))) for p in ps if p[6] == 3 and not shape(p) and p[5] * p[7] != 8)
    for k, n in odd.items():
        if n > OTHER.get(k, 0): bad.append(f'{n} bricks {k}')
    for k, n in Counter((p[1], *sorted((p[5], p[7]))) for p in ps if p[6] == 1 and not shape(p)).items():
        if n > PLATES.get(k, 0): bad.append(f'{n} plates {k}')
    for k, n in Counter((shape(p).rstrip('xz+-'), p[1], max(p[5], p[7])) for p in ps if shape(p) and shape(p) != 'side+x').items():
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
            ('a blocked passage', 'castle', lambda t: t[4]['put'].append(['main', 'black', 10, 6, 8, 4, 3, 2])),
            ('a brick in the shaft', 'castle', lambda t: t[13]['put'].append(['main', 'black', 22, 18, 7, 4, 3, 2])),
            ('a blocked gate', 'castle', lambda t: t[9]['put'].append(['main', 'red', 16, 12, 4, 4, 3, 2])),
            ('a stuck bookcase', 'castle', lambda t: t[1]['put'].append(['main', 'red', 18, 0, 8, 2, 3, 4])),
            ('a blocked terrace door', 'castle', lambda t: t[20]['put'].append(['main', 'red', 10, 24, 4, 2, 3, 4])),
            ('an arch with nothing under one end', 'castle', lambda t: next(p for s in t for p in s['put'] if p[-1] == 'arch').__setitem__(2, 4)),
            ('a third red window', 'castle', lambda t: next(p for s in t for p in s['put'] if p[-1] == 'window' and p[1] == 'white').__setitem__(1, 'red')),
            ('an ice wall in the wrong place', 'castle', lambda t: next(p for s in t for p in s['put'] if p[-1] == 'ice').__setitem__(2, 10)),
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
