"""Two builds from the box of 2x4 bricks. Writes model.json for the page.

Units: x and z in studs, y in plates (a brick is 3). The front is z=0.
A piece is [group, colour, x, y, z, wide, tall, deep].
"""
import json, os, random
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
CAP = 36        # most of any one colour: the box holds about 40 of each


class Build:
    def __init__(self):
        self.steps = []

    def step(self, title, text, view='front'):
        self.steps.append(dict(title=title, text=text, view=view, put=[]))

    def add(self, colour, x, y, z, w, d, h=3, group='main'):
        self.steps[-1]['put'].append([group, colour, x, y, z, w, h, d])


def tower():
    b = Build()
    W = lambda x, y, z, c=None, g='main': b.add(c, x, y, z, 4, 2, 3, g)   # brick lying across
    D = lambda x, y, z, c=None, g='main': b.add(c, x, y, z, 2, 4, 3, g)   # brick lying front to back

    def ring(kind, y, front=False, back=False, out=()):
        """One layer of the 12x12 wall. front/back leave a 4-stud opening in the middle."""
        for z, opening, inward in ((0, front, 0), (10, back, 8)):
            if kind == 'A':
                for x in (0, 4, 8):
                    if x == 4 and opening: continue
                    push = (-1 if z == 0 else 1) if (z, x) in out else 0
                    W(x, y, z + push)
            elif opening:
                D(2, y, inward); D(8, y, inward)
            else:
                W(2, y, z); W(6, y, z)
        for x in (0, 10):
            for z in ((2, 6) if kind == 'A' else (0, 4, 8)):
                D(x, y, z)

    b.step('Start on the table', 'No base plate: the secret drawer has to slide on the table. Lay the first ring. Leave a gap 4 studs wide in the middle of the front and of the back. The two bricks across the inside make the dungeon wall.', 'high')
    ring('A', 0, True, True); W(2, 0, 6); W(6, 0, 6)
    b.step('Second layer', 'Keep both gaps. The bricks beside each gap point inwards.', 'high')
    ring('B', 3, True, True); W(4, 3, 6); D(2, 3, 4); D(8, 3, 4)
    b.step('Third layer', 'One brick at the front and one at the back stick out by 1 stud. They are decoys: the real secret bricks will stick out too.', 'high')
    ring('A', 6, True, True, {(0, 8), (10, 0)}); W(2, 6, 6); W(6, 6, 6)
    b.step('Fourth layer', 'The same as the second. The gaps have to be tall enough for a figure to stand up in.', 'high')
    ring('B', 9, True, True); W(4, 9, 6); D(2, 9, 4); D(8, 9, 4)
    b.step('Fifth layer', 'The last one with gaps.', 'high')
    ring('A', 12, True, True); W(2, 12, 6); W(6, 12, 6)
    b.step('Close the gaps, and make two ledges', 'Go right across the front and back. The two middle front bricks sit 1 stud further in, and the middle brick of the dungeon wall sits 1 stud further forward. Each leaves a row of studs showing: the trapdoor will rest on those.', 'high')
    W(2, 15, 1); W(6, 15, 1); W(2, 15, 10); W(6, 15, 10)
    for x in (0, 10):
        for z in (0, 4, 8): D(x, 15, z)
    W(4, 15, 5); D(2, 15, 4); D(8, 15, 4)
    b.step('The hall floor', 'Cover everything except a hole 4 studs by 4, just behind the front wall.', 'high')
    for x in (0, 4, 8): W(x, 18, 0); W(x, 18, 10)
    for z in (2, 4, 6, 8): W(0, 18, z); W(8, 18, z)
    D(4, 18, 6); D(6, 18, 6)
    b.step('The trapdoor', 'Two bricks fill the hole, level with the floor. A red brick joins them, and a second one makes the back of a throne. The throne is the handle.', 'high')
    D(4, 18, 2, 'dark grey', 'lid'); D(6, 18, 2, 'dark grey', 'lid')
    W(4, 21, 4, 'red', 'lid'); W(4, 24, 5, 'red', 'lid')
    b.step('Build the secret drawer', 'Make this on its own. A cream 4x6 plate is the tray. Stack four bricks on the front of it, with the second one sticking out 1 stud, then a green 2x4 plate. Slide it into the front gap.', 'drawer')
    b.add('cream', 4, 0, 0, 4, 6, 1, 'drawer')
    for y, z in ((1, 0), (4, -1), (7, 0), (10, 0)): W(4, y, z, None, 'drawer')
    b.add('green', 4, 13, 0, 4, 2, 1, 'drawer')
    b.step('Build the secret back door', 'Four bricks with the second one sticking out 1 stud, then a green and a lime 2x4 plate on top. It slides into the gap at the back.', 'back')
    for y, z in ((0, 10), (3, 11), (6, 10), (9, 10)): W(4, y, z, None, 'door')
    b.add('green', 4, 12, 10, 4, 2, 1, 'door'); b.add('lime', 4, 13, 10, 4, 2, 1, 'door')
    b.step('The hall walls', 'Leave a doorway 4 studs wide at the front, right in front of the trapdoor.', 'front')
    ring('B', 21, True)
    b.step('Up one more', 'Same doorway. One decoy sticks out at the back.', 'front')
    ring('A', 24, True, False, {(10, 8)})
    b.step('Start the back window', 'Now leave a gap at the back as well.', 'high')
    ring('B', 27, True, True)
    b.step('Finish the back window', 'Same again.', 'high')
    ring('A', 30, True, True)
    b.step('Over the window', 'Go right across the back. Keep the front doorway.', 'high')
    ring('B', 33, True)
    b.step('Top of the doorway', 'Last layer with a gap.', 'front')
    ring('A', 36, True)
    b.step('Over the door', 'A full ring, all the way round.', 'front')
    ring('B', 39)
    b.step('Four slits', 'Three bricks along the front and three along the back, but only one in the middle of each side. The gaps are lookout slits, and they keep the roof easy to lift.', 'high')
    for x in (0, 4, 8): W(x, 42, 0); W(x, 42, 10)
    D(0, 42, 4); D(10, 42, 4)
    b.step('Battlements', 'One brick on each corner.', 'front')
    for x in (0, 8): W(x, 45, 0); W(x, 45, 10)
    b.step('The lift-off roof', 'Two black 6x8 plates side by side. They sit between the battlements.', 'high')
    b.add('black', 0, 45, 2, 6, 8, 1, 'roof'); b.add('black', 6, 45, 2, 6, 8, 1, 'roof')
    b.step('The hollow turret', 'Four bricks in a pinwheel, with a hole 2 studs by 2 in the middle. It holds the two roof plates together.', 'high')
    pin = lambda x, y, z, flip: ([W(x, y, z, None, 'roof'), D(x + 4, y, z, None, 'roof'), W(x + 2, y, z + 4, None, 'roof'), D(x, y, z + 2, None, 'roof')] if not flip else
                                 [D(x, y, z, None, 'roof'), W(x + 2, y, z, None, 'roof'), D(x + 4, y, z + 2, None, 'roof'), W(x, y, z + 4, None, 'roof')])
    pin(3, 46, 3, False)
    b.step('Turn the pinwheel round', 'The other way round this time, so the joins do not line up.', 'high')
    pin(3, 49, 3, True)
    b.step('Third pinwheel', 'The same as the first. Hide something small down the hole.', 'high')
    pin(3, 52, 3, False)
    b.step('The loose cap', 'One brick over the hole. Lift it off to get the treasure back.', 'front')
    W(4, 55, 5, 'red', 'cap')
    paint(b)
    return b.steps


def paint(b):
    """Dark at the bottom, light at the top, mixed at the joins so the secret bricks do not stand out."""
    rnd = random.Random(7)
    bands = [('black', 0), ('dark grey', 13), ('orange', 27), ('yellow', 39), ('white', 51)]
    used = Counter(p[1] for s in b.steps for p in s['put'] if p[1] and p[6] == 3)
    for s in b.steps:
        for p in s['put']:
            if p[1]: continue
            inside = p[0] == 'main' and p[2] >= 2 and p[2] + p[5] <= 10 and p[4] >= 2 and p[4] + p[7] <= 10
            moss = not inside and p[3] < 18 and rnd.random() < .16
            y = p[3] + rnd.gauss(0, 3)
            order = sorted(bands, key=lambda c: abs(c[1] - y))
            names = (['green'] if moss or inside else []) + [c for c, _ in order] + ['green']
            p[1] = next(c for c in names if used[c] < (CAP if c != 'green' else 30))
            used[p[1]] += 1


# ---- the glowing tower: an 8x8 wall is a loop of twelve 2x2 blocks, and a brick covers two
LOOP = [(0, 0), (2, 0), (4, 0), (6, 0), (6, 2), (6, 4), (6, 6), (4, 6), (2, 6), (0, 6), (0, 4), (0, 2)]
STAIR = [(i, d) for i, d in ((0, 'f'), (1, 'f'), (2, 'f'), (3, 'f'), (3, 'r'), (4, 'r'), (5, 'r'), (6, 'r'), (6, 'b'), (7, 'b'), (8, 'b'), (9, 'b'), (9, 'l'), (10, 'l'), (11, 'l'), (0, 'l'))]


def block_pair(i, j):
    (a, b), (c, d) = LOOP[i % 12], LOOP[j % 12]
    x, z = min(a, c), min(b, d)
    return (x, z, 4, 2) if b == d else (x, z, 2, 4)


def path(start, gap):
    """The 11 blocks after `start`, in pairs, with one 2x2 gap (gap is even)."""
    out, k = [], 1
    while k < 12:
        if k - 1 == gap: k += 1; continue
        out.append((start + k, start + k + 1)); k += 2
    return out


def lantern():
    b = Build()
    rnd = random.Random(3)
    SH = 18
    prev, prevgap = None, None
    for n in range(SH + 5):
        y = 3 * n
        if n < SH:
            i, side = STAIR[(n - 1) % 16] if n else (None, None)
        else:
            i, side = STAIR[(SH - 1) % 16][0], None      # the doorway at the top of the stairs
        if n in (SH + 4,):
            i = None
        if n == 0: b.step('First ring', 'Six bricks in a square, straight on the table. Leave the middle open: the light goes in there.', 'high')
        elif n == 1: b.step('The first stair', 'One orange brick points outwards: half in the wall, half out. That is a stair. The clear blue brick will glow. The small gap is a window.', 'high')
        elif n < SH: b.step(f'Stair {n}', ('A corner: this stair sits right above the last one, but points out from the next side.' if (n - 1) % 16 in (4, 8, 12, 0) else 'The next stair moves along by 2 studs. Turn the tower as you climb.') if n > 2 else 'Each new stair goes 2 studs further round and one brick higher.', 'turn')
        elif n == SH: b.step('The lantern room', 'Mostly clear blue from here. Keep a gap at the top of the stairs: that is the way in.', 'turn')
        elif n < SH + 4: b.step(f'Lantern room, layer {n - SH + 1}', 'Keep the same gap for the doorway.', 'turn')
        else: b.step('Close over the doorway', 'A full ring again.', 'turn')
        if i is None:
            opts = [[(k + s, k + s + 1) for k in range(0, 12, 2)] for s in (0, 1)]
        else:
            opts = [path(i, g) for g in (2, 4, 6, 8)]   # no window right beside a stair: the next one needs the support
        def score(o):
            if prev is None: return 0
            same = len({frozenset((a % 12, c % 12)) for a, c in o} & prev)
            gaps = set(range(12)) - {q % 12 for pr in o for q in pr} - {i}
            return same * 10 + 6 * len(gaps & (prevgap or set())) + rnd.random()
        o = min(opts, key=score)
        prev = {frozenset((a % 12, c % 12)) for a, c in o}
        prevgap = set(range(12)) - {q % 12 for pr in o for q in pr} - {i}
        if n and n < SH:
            x, z = LOOP[i]
            b.add('orange', *{'f': (x, y, z - 2, 2, 4), 'b': (x, y, z, 2, 4), 'l': (x - 2, y, z, 4, 2), 'r': (x, y, z, 4, 2)}[side])
        glow = set()
        if 0 < n < SH:
            glow = {min(range(len(o)), key=lambda k: abs(((o[k][0] - i - 6) + 6) % 12 - 6))}
        elif SH <= n < SH + 4:
            ks = sorted(range(len(o)), key=lambda k: (o[k][0] + n) % 12)
            glow = set(ks[:4])
        for k, (a, c) in enumerate(o):
            x, z, w, d = block_pair(a, c)
            shade = 'black' if n + rnd.gauss(0, 2) < 7 else 'dark grey' if n + rnd.gauss(0, 2) < 14 else 'white'
            b.add('clear blue' if k in glow else shade, x, y, z, w, d)
    y = 3 * (SH + 5)
    b.step('The roof', 'Eight bricks cover the whole square.', 'turn')
    for x in (0, 2, 4, 6):
        for z in (0, 4): b.add('red', x, y, z, 2, 4)
    b.step('Smaller', 'Four bricks in a pinwheel, 1 stud in from every edge.', 'turn')
    for x, z, w, d in ((1, 1, 4, 2), (5, 1, 2, 4), (3, 5, 4, 2), (1, 3, 2, 4)): b.add('orange', x, y + 3, z, w, d)
    b.step('Smaller again', 'Two bricks side by side.', 'turn')
    b.add('yellow', 2, y + 6, 2, 4, 2); b.add('yellow', 2, y + 6, 4, 4, 2)
    b.step('The tip', 'One last brick across the join. Now stand the tower over a light.', 'turn')
    b.add('clear blue', 3, y + 9, 2, 2, 4)
    return b.steps


def model():
    return {'tower': tower(), 'lantern': lantern()}


if __name__ == '__main__':
    m = model()
    json.dump(m, open(os.path.join(HERE, 'model.json'), 'w'), separators=(',', ':'))
    for k, s in m.items():
        c = Counter((p[1], f'{min(p[5], p[7])}x{max(p[5], p[7])}', p[6]) for t in s for p in t['put'])
        print(k, len(s), 'steps', sum(c.values()), 'pieces', dict(c))
