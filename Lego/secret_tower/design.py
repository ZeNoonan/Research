"""Two builds from the box of 2x4 bricks. Writes model.json for the page.

Units: x and z in studs, y in plates (a brick is 3). The front is z=0.
A piece is [group, colour, x, y, z, wide, tall, deep], with a shape added when it is not a plain
brick or plate: arch, slope and steep (with the side they slope down to), window, frame, door, bars, ice,
plant, dish, ladder.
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

    def add(self, colour, x, y, z, w, d, h=3, group='main', shape=None):
        self.steps[-1]['put'].append([group, colour, x, y, z, w, h, d] + ([shape] if shape else []))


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


def castle():
    """The tower house on the left, a wing behind an ice gatehouse, and a second tower with no floor."""
    b = Build()
    W = lambda x, y, z, c=None, g='main': b.add(c, x, y, z, 4, 2, 3, g)
    D = lambda x, y, z, c=None, g='main': b.add(c, x, y, z, 2, 4, 3, g)

    def keep_low(kind, y, out=(), small=None):
        """Ground floor of the big tower: gaps at x 4-8 front and back, and at z 8-10 on the right."""
        if kind == 'A':
            for x in (0, 8): W(x, y, -1 if (0, x) in out else 0); W(x, y, 11 if (1, x) in out else 10)
            D(0, y, 2); D(0, y, 6); D(10, y, 2); W(2, y, 6); W(6, y, 6); W(10, y, 6)
        else:
            for z in (0, 4, 8): D(0, y, z)
            D(2, y, 0); D(8, y, 0); D(10, y, 0); D(2, y, 8); b.add(small, 8, y, 10, 2, 2)
            D(2, y, 4); W(4, y, 6); D(8, y, 4); W(10, y, 4); W(10, y, 6); W(10, y, 10)

    def wing_low(kind, y):
        """Wing and small tower: a gate at x 16-20, and a gap at z 6-10 on the far right."""
        if kind == 'A':
            for x in (12, 20, 24): W(x, y, 4)
            for x in (12, 16, 20, 24): W(x, y, 10)
            D(20, y, 6)
        else:
            D(14, y, 4); D(20, y, 4); W(22, y, 4); W(26, y, 4)
            for x in (14, 18, 22, 26): W(x, y, 10)

    names = ('First', 'Second', 'Third', 'Fourth', 'Fifth')
    keep = ('Straight on the table, with no base plate, because the secrets slide on it. Leave a gap 4 studs wide at the front and the back. On the right there is a gap 2 studs wide near the back: that is the secret passage.',
            'Keep all three gaps. One small 2x2 brick goes beside the back gap.',
            'The same as the first layer, but one brick at the front and one at the back stick out by 1 stud. They are decoys.',
            'The same as the second layer.', 'The same as the first layer again. This is the last one with gaps.')
    wing = ('This joins on to the right of the big tower. Leave a gate 4 studs wide at the front, and a gap 4 studs wide at the far right.',
            'The joins move along, so the wing locks on to the tower. The two bricks sticking out on the far right are feet that steady it.',
            'The same as the first.', 'The same as the second.', 'The same as the first again.')
    for n in range(5):
        k = 'AB'[n % 2]
        b.step(f'{names[n]} layer: big tower', keep[n], 'high')
        keep_low(k, 3 * n, {(0, 8), (1, 0)} if n == 2 else (), 'tan' if n == 1 else 'pink')
        b.step(f'{names[n]} layer: wing', wing[n], 'high')
        wing_low(k, 3 * n)
    b.step('The sliding bookcase', 'Stack five bricks and stand them loose in the wing, against the back wall, right in front of the secret passage. Use bright colours, like books. Put it in now, before the ceiling goes on.', 'high')
    for n, c in enumerate(('yellow', 'red', 'green', 'orange', 'white')): W(12, 3 * n, 8, c, 'books')
    b.step('Close the gaps: big tower', 'Go across every gap. The two middle front bricks sit 1 stud further in, and the middle inside brick sits 1 stud further forward. Each leaves a row of studs for the trapdoor to rest on.', 'high')
    W(2, 15, 1); W(6, 15, 1); W(2, 15, 10); W(6, 15, 10)
    for z in (0, 4, 8): D(0, 15, z)
    W(4, 15, 5); D(2, 15, 4); D(8, 15, 4)
    D(10, 15, 0); W(10, 15, 4); D(10, 15, 6); W(10, 15, 10)
    b.step('Close the gaps: wing', 'Go across the gate and the gap on the right.', 'high')
    for x in (14, 18, 22): W(x, 15, 4); W(x, 15, 10)
    D(20, 15, 6); D(26, 15, 4); D(26, 15, 8)
    b.step('The hall floor', 'Cover the big tower, except for a hole 4 studs by 4 just behind the front wall.', 'high')
    for x in (0, 4, 8): W(x, 18, 0); W(x, 18, 10)
    for z in (2, 4, 6, 8): W(0, 18, z); W(8, 18, z)
    D(4, 18, 6); D(6, 18, 6)
    b.step('The terrace', 'Eight bricks make the wing roof, each resting on a wall and meeting in the middle. The small tower gets a ring but no floor. That is trap number two.', 'high')
    for x in (12, 14, 16, 18): D(x, 18, 4); D(x, 18, 8)
    for x in (20, 24): W(x, 18, 4); W(x, 18, 10)
    D(20, 18, 6); D(26, 18, 6)
    b.step('The trapdoor and throne', 'Two bricks fill the hole, level with the floor. A red brick joins them and another makes the back of the throne. The throne is the handle.', 'high')
    D(4, 18, 2, 'dark grey', 'lid'); D(6, 18, 2, 'dark grey', 'lid')
    W(4, 21, 4, 'red', 'lid'); W(4, 24, 5, 'red', 'lid')
    b.step('The dungeon drawer', 'Make this on its own. A cream 4x6 plate is the tray. Stack four bricks on the front, with the second one sticking out 1 stud, then a 2x4 plate. Slide it into the front gap and test it now.', 'drawer')
    b.add('cream', 4, 0, 0, 4, 6, 1, 'drawer')
    for y, z in ((1, 0), (4, -1), (7, 0), (10, 0)): W(4, y, z, None, 'drawer')
    b.add('green', 4, 13, 0, 4, 2, 1, 'drawer')
    b.step('The secret back door', 'Four bricks, the second one sticking out 1 stud, and a 2x4 plate on top. It slides into the gap at the back.', 'back')
    for y, z in ((0, 10), (3, 11), (6, 10), (9, 10)): W(4, y, z, None, 'door')
    b.add('lime', 4, 12, 10, 4, 2, 1, 'door')
    b.step('The way out of the shaft', 'The same again, for the gap on the far right.', 'side')
    for y, x in ((0, 26), (3, 27), (6, 26), (9, 26)): D(x, y, 6, None, 'exit')
    b.add('bright yellow', 26, 12, 6, 2, 4, 1, 'exit')

    S = lambda what, colour, x, y, z, w, h, d, g='main': b.add(colour, x, y, z, w, d, h, g, what)

    def hall(kind, y, front=False, back=False, side=False, left=False, out=()):
        for z, opening, inward in ((0, front, 0), (10, back, 8)):
            if kind == 'A':
                for x in (0, 4, 8):
                    if x == 4 and opening: continue
                    W(x, y, z + ((-1 if z == 0 else 1) if (z, x) in out else 0))
            elif opening: D(2, y, inward); D(8, y, inward)
            else: W(2, y, z); W(6, y, z)
        for x, gap in ((0, left), (10, side)):
            if not gap:
                for z in ((2, 6) if kind == 'A' else (0, 4, 8)): D(x, y, z)
            elif kind == 'A': W(min(x, 8), y, 2); W(min(x, 8), y, 8)
            else: D(x, y, 0); D(x, y, 8)

    b.step('Hang the front door', 'Clip the yellow door into one of the empty black frames, so it swings. If the frame has glass in it, push the glass out first. Stand it at the front edge of the floor, right in front of the trapdoor.', 'front')
    S('frame', 'black', 4, 21, 0, 4, 18, 1); S('door', 'yellow', 4, 21, 0, 4, 18, 1, 'frontdoor')
    b.step('The hall walls', 'Build up round the door frame. Leave a doorway on the right, which leads to the terrace.', 'high')
    hall('B', 21, True, False, True)
    b.step('The back window', 'Leave a gap at the back and stand a red shutter window in it. One decoy brick sticks out beside it.', 'back')
    hall('A', 24, True, True, True, False, {(10, 8)}); S('window', 'red', 4, 24, 10, 4, 9, 2)
    b.step('The side window', 'Leave a gap on the left for the white window with yellow shutters.', 'left')
    hall('B', 27, True, True, True, True); S('window', 'white', 0, 27, 4, 2, 9, 4)
    b.step('Round both windows', 'Keep all four gaps.', 'high'); hall('A', 30, True, True, True, True)
    b.step('Over the back window', 'Go right across the back.', 'high'); hall('B', 33, True, False, True, True)
    b.step('Over the side window and terrace door', 'Go across the left and the right. Only the front door is still open at the top.', 'high'); hall('A', 36, True)
    b.step('Over the front door', 'A full ring. It clicks on to the top of the door frame.', 'front'); hall('B', 39)
    b.step('Lookout slits', 'Three bricks along the front and three along the back, but only one in the middle of each side. This keeps the roof easy to lift.', 'high')
    for x in (0, 4, 8): W(x, 42, 0); W(x, 42, 10)
    D(0, 42, 4); D(10, 42, 4)
    b.step('Yellow slopes', 'Four yellow slopes on the corners, sloping outwards.', 'front')
    for x in (0, 8): S('slope-z', 'yellow', x, 45, 0, 4, 3, 2); S('slope+z', 'yellow', x, 45, 10, 4, 3, 2)
    b.step('Yellow arches and red spikes', 'An arch bridges the gap at the front and another at the back. A steep red piece goes on each corner.', 'front')
    for z in (1, 10):
        S('arch', 'yellow', 3, 48, z, 6, 6, 1)
        S('steep-x', 'red', 0, 48, z, 2, 9, 1); S('steep+x', 'red', 10, 48, z, 2, 9, 1)

    b.step('The barred gate', 'Clip the grey barred gate into the other empty black frame. Stand it on the left edge of the small tower, facing the big one.', 'high')
    S('frame', 'black', 20, 21, 6, 1, 18, 4); S('bars', 'light grey', 20, 21, 6, 1, 18, 4, 'gate')
    b.step('Terrace wall, and small tower', 'A dark pink slope at the front and one at the back guard the terrace. Start the small tower round the barred gate.', 'high')
    S('slope-z', 'dark pink', 14, 21, 4, 4, 3, 2); S('slope+z', 'dark pink', 12, 21, 10, 4, 3, 2)

    def small(kind, y, window=False):
        if kind == 'A':
            for x in (20, 24): W(x, y, 4)
            if window: W(18, y, 10); D(26, y, 8)
            else: W(20, y, 10); W(24, y, 10); D(26, y, 6)
        else:
            for x in (18, 22):
                W(x, y, 4)
                if x == 18 or not window: W(x, y, 10)
            D(26, y, 4); D(26, y, 8)
    small('B', 21)
    b.step('Small tower, up one', 'Build round the gate.', 'high'); small('A', 24)
    b.step('Small tower window', 'Leave a gap at the back for the other red window.', 'back')
    small('B', 27, True); S('window', 'red', 22, 27, 10, 4, 9, 2)
    b.step('Round the window', 'A small slit is left on the far right.', 'back'); small('A', 30, True)
    b.step('Round the window again', 'The same as two layers below.', 'back'); small('B', 33, True)
    b.step('Over the window', 'Go right across the back.', 'high'); small('A', 36)
    b.step('Over the barred gate', 'A full ring. It clicks on to the top of the frame. Leave the top open, so you can drop things down the shaft.', 'high')
    D(20, 39, 4); D(20, 39, 8); W(22, 39, 4); W(22, 39, 10); D(26, 39, 4); D(26, 39, 8)
    b.step('White arches and grey spikes', 'A white arch goes across the front and another across the back. Two steep grey pieces go on each side.', 'front')
    for z in (4, 11): S('arch', 'white', 20, 42, z, 8, 6, 1)
    for z in (6, 9): S('steep-x', 'light grey', 20, 42, z, 2, 9, 1); S('steep+x', 'light grey', 26, 42, z, 2, 9, 1)

    b.step('The lift-off roof', 'Two black 6x8 plates side by side, between the slopes of the big tower.', 'high')
    b.add('black', 0, 45, 2, 6, 8, 1, 'roof'); b.add('black', 6, 45, 2, 6, 8, 1, 'roof')
    R = lambda f, x, y, z: f(x, y, z, None, 'roof')
    b.step('The hollow turret', 'Four bricks in a pinwheel, with a hole in the middle. It also joins the two roof plates.', 'high')
    R(W, 3, 46, 3); R(D, 7, 46, 3); R(W, 5, 46, 7); R(D, 3, 46, 5)
    b.step('Turn the pinwheel round', 'The other way round, so the joins do not line up. Hide something down the hole.', 'high')
    R(D, 3, 49, 3); R(W, 5, 49, 3); R(D, 7, 49, 5); R(W, 3, 49, 7)
    b.step('The loose cap', 'One brick over the hole, with the yellow dish on top.', 'front')
    W(4, 52, 5, 'red', 'cap'); S('dish', 'yellow', 4, 55, 4, 4, 3, 4, 'cap')
    b.step('The ice gatehouse', 'Stand the big ice wall in the space in front of the wing. It is not clipped on: just push it up close. It hides the wing gate and the bookcase behind it.', 'front')
    S('ice', 'ice blue', 12, 0, 0, 16, 30, 4, 'ice')
    b.step('The garden and the ladder', 'Lay the long green 2x16 plate in front of the ice wall and press the plants on to it. Lean the long black ladder up to the front door. Move the ladder when you want to pull the drawer.', 'front')
    b.add('dark green', 12, 0, -2, 16, 2, 1, 'garden')
    for x, c in ((13, 'green'), (15, 'lime'), (24, 'green'), (26, 'green')): S('plant', c, x, 1, -1, 1, 2, 1, 'garden')
    S('ladder', 'black', 5, 0, -7, 2, 21, 7, 'ladder')
    paint_castle(b)
    return b.steps


def paint_castle(b):
    rnd = random.Random(11)
    cap = 37
    big = [('black', 0), ('dark grey', 13), ('orange', 27), ('yellow', 38), ('white', 47)]
    side = [('black', -2), ('dark grey', 7), ('red', 17), ('clear blue', 29), ('white', 42)]
    used = Counter(p[1] for s in b.steps for p in s['put'] if p[1] and p[6] == 3)
    # the secret blocks choose first, so they match the wall round them
    todo = sorted((p for s in b.steps for p in s['put'] if not p[1]), key=lambda p: p[0] not in ('drawer', 'door', 'exit', 'roof'))
    for p in todo:
        y = p[3] + rnd.gauss(0, 2.4)
        hidden = p[0] == 'main' and 2 <= p[2] and p[2] + p[5] <= 10 and 2 <= p[4] and p[4] + p[7] <= 10
        moss = not hidden and p[3] < 15 and rnd.random() < .16
        order = [c for c, _ in sorted(side if p[2] >= 12 else big, key=lambda c: abs(c[1] - y))]
        names = (['green'] if moss or hidden else []) + order + ['green', 'clear blue', 'red']
        p[1] = next(c for c in names if used[c] < cap)
        used[p[1]] += 1


def model():
    return {'castle': castle(), 'tower': tower(), 'lantern': lantern()}


if __name__ == '__main__':
    m = model()
    json.dump(m, open(os.path.join(HERE, 'model.json'), 'w'), separators=(',', ':'))
    for k, s in m.items():
        c = Counter((p[1], f'{min(p[5], p[7])}x{max(p[5], p[7])}', p[6]) for t in s for p in t['put'])
        print(k, len(s), 'steps', sum(c.values()), 'pieces', dict(c))
