"""Three builds from the box of 2x4 bricks. Writes model.json for the page.

Units: x and z in studs, y in plates (a brick is 3). The front is z=0.
A piece is [group, colour, x, y, z, wide, tall, deep], with a shape added when it is not a plain
brick or plate: arch, slope and steep (with the side they slope down to), window, frame, door, bars, ice,
plant, dish, ladder, side+x (lying on its side with the studs facing the right-hand wall).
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


# ---- laying walls: the plan is a grid of 2x2 blocks and a 2x4 brick covers two of them
def lay(size, need, may, held, runs, rnd, fixed=()):
    """Cover every block in `need` (and any in `may` that help) with 2x4 bricks, no gaps and no halves.

    `held` is what has studs below. `runs` counts how many layers each upright join has already run
    for; the layout that breaks the longest joins wins. Returns the bricks as pairs of blocks.
    """
    nx, nz = size
    need, may = set(need), set(may)
    fixed = [tuple(sorted(f)) for f in fixed]
    taken = {c for f in fixed for c in f}
    cells = [(x, z) for z in range(nz) for x in range(nx)]
    cost_join = lambda p, q: (runs.get(frozenset((p, q)), 0) + 1) ** 3
    noise = {}
    memo = {}

    def go(i, row):
        # row: for the last nx blocks, 0 empty, 1 full, 2 full and joined to the next one right, 3 joined to the one behind
        if i == len(cells): return (0, ())
        if (i, row) in memo: return memo[i, row]
        x, z = c = cells[i]
        up, left = row[0], row[-1] if x else 0
        best = None

        def seams(joined_left, joined_up):
            k = 0
            if x and left and not joined_left: k += cost_join((x - 1, z), c)
            if z and up and not joined_up: k += cost_join((x, z - 1), c)
            return k

        def offer(k, status, brick=None):
            nonlocal best
            rest = go(i + 1, row[1:] + (status,))
            if rest is None: return
            t = (k + rest[0], ((brick,) if brick else ()) + rest[1])
            if best is None or t[0] < best[0]: best = t

        if up == 3 or left == 2:
            if up == 3 and left == 2: memo[i, row] = None; return None
            offer(seams(left == 2, up == 3), 1)
        else:
            if c not in need: offer(0, 0)
            if c in need or c in may:
                for d, status in ((1, 0), 2), ((0, 1), 3):
                    q = (x + d[0], z + d[1])
                    if q[0] >= nx or q[1] >= nz or not (q in need or q in may): continue
                    b = (c, q)
                    if (c in taken or q in taken) and b not in fixed: continue
                    if held is not None and not (c in held or q in held): continue
                    # a brick that leans on one block only is allowed, but costs a little
                    lean = 0 if held is None or (c in held and q in held) else .5
                    extra = .7 * ((c not in need) + (q not in need))
                    offer(seams(False, False) + lean + extra + noise.setdefault(b, rnd.random() * .3), status, b)
        memo[i, row] = best
        return best

    found = go(0, (0,) * nx)
    assert found, 'this layer cannot be laid with whole bricks'
    bricks = list(found[1])
    joined = {frozenset(b) for b in bricks}
    full = {c for b in bricks for c in b}
    seen = {}
    for (x, z) in full:
        for q in ((x + 1, z), (x, z + 1)):
            k = frozenset(((x, z), q))
            if q in full and k not in joined: seen[k] = runs.get(k, 0) + 1
    runs.clear(); runs.update(seen)
    return bricks


def tower():
    """A tower house: dungeon, hiding place and hall, with a rug that can be pulled out from outside."""
    b = Build()
    rnd = random.Random(4)
    W = lambda x, y, z, c=None, g='main': b.add(c, x, y, z, 4, 2, 3, g)   # brick lying across
    D = lambda x, y, z, c=None, g='main': b.add(c, x, y, z, 2, 4, 3, g)   # brick lying front to back
    S = lambda what, colour, x, y, z, w, h, d, g='main': b.add(colour, x, y, z, w, d, h, g, what)
    N = 6
    wall = {(x, z) for x in range(N) for z in range(N) if x in (0, 5) or z in (0, 5)}
    everything = {(x, z) for x in range(N) for z in range(N)}
    front, back = {(2, 0), (3, 0)}, {(2, 5), (3, 5)}
    runs, state = {}, {'held': None}

    def layer(y, need, may=(), plus=(), push=(), fixed=()):
        """Lay one layer; `plus` is what else has a stud top here (a window or a door frame)."""
        bricks = lay((N, N), need, may, state['held'], runs, rnd, fixed)
        for (p, q) in bricks:
            x, z = 2 * p[0], 2 * p[1]
            if p[1] == q[1]:
                out = next((d for (bx, bz, d) in push if bz == p[1] and bx in (p[0], q[0])), 0)
                W(x, y, z + out)
            else: D(x, y, z)
        state['held'] = {c for br in bricks for c in br} | set(plus)

    # ground floor: dungeon in front, hiding place behind, a barred gate between them
    low = (wall - front - back) | {(1, 3), (4, 3)}
    spare = {(1, 1), (1, 2), (4, 1), (4, 2), (1, 4), (4, 4)}
    b.step('Start on the table', 'No base plate, because the secret drawer has to slide on the table. Lay the first ring. Leave a gap 4 studs wide at the front for the drawer and one at the back for the secret door.', 'high')
    layer(0, low, spare)
    b.step('The dungeon gate', 'Clip the grey barred gate into an empty black frame (push the glass out first if it has any). Stand it in the middle, between the two bricks that point inwards. The dungeon is in front of it and the hiding place is behind.', 'high')
    S('frame', 'black', 4, 0, 6, 4, 18, 1); S('bars', 'light grey', 4, 0, 6, 4, 18, 1, 'gate')
    b.step('Second layer', 'Keep both gaps. The joins move along, so each layer locks the one below.', 'high')
    layer(3, low, spare)
    b.step('Third layer', 'One brick at the front and one at the back stick out by 1 stud. They are decoys: the real secret bricks will stick out too.', 'high')
    layer(6, low, spare, push=((4, 0, -1), (1, 5, 1)))
    b.step('Fourth layer', 'Keep going round. The gaps have to be tall enough for a figure to stand up in.', 'high')
    layer(9, low, spare)
    b.step('Fifth layer', 'The last one with gaps.', 'high')
    layer(12, low | {(1, 1), (4, 1)}, spare)        # the extra two hold up the ledges above
    ledge = {(1, 1), (1, 2), (4, 1), (4, 2)}
    b.step('Close the gaps, and make two ledges', 'Go right across the front and back. The bricks that reach inwards at the left and right are ledges for the rug to slide on. Leave the middle open: that is the drop into the dungeon.', 'high')
    layer(15, wall | ledge | {(1, 3), (4, 3)}, {(1, 4), (4, 4)}, plus={(2, 3), (3, 3)})
    slot = {(x, z) for x in range(1, 6) for z in (1, 2)}
    hatch = {(2, 4), (3, 4)}
    b.step('Leave a slot for the rug', 'Start the floor, but leave two holes. One is a long slot, 4 studs wide, that starts behind the front wall and goes right out through the wall on the right. The other is a small hatch near the back.', 'high')
    # two bricks reach from the sides on to the gate's frame, to tie the strip between the holes to the walls
    layer(18, (wall - slot) | {(1, 3), (2, 3), (3, 3), (4, 3)}, {(1, 4), (4, 4)}, fixed=[((1, 3), (2, 3)), ((3, 3), (4, 3))])
    b.step('Finish the slot', 'Fill in the rest of the floor, keeping the same two holes. The slot is now two bricks deep.', 'high')
    layer(21, everything - slot - hatch)

    # the hall
    b.step('Over the slot', 'Go across the slot on the right. The two bricks inside that wall make a stone bench. Its edge has a job: it stops people sliding along with the rug. Leave the front open for the door.', 'high')
    bench = [((4, 0), (4, 1)), ((4, 2), (4, 3)), ((5, 0), (5, 1)), ((5, 2), (5, 3))]
    layer(24, (wall - front) | {(4, 1), (4, 2), (4, 3)}, {(1, 1), (1, 4), (4, 4)}, fixed=bench)
    b.step('Make the rug', 'Make this on its own. Push eight bricks together in a tower, red and yellow in turn, then lay it on its side. The long sides are smooth, so it slides. Press the yellow 4x6 plate on to the studs at the end, and one red brick on to the plate as a handle. Slide it in through the slot on the right. If it sticks, push the eight bricks tighter together.', 'rug')
    for k in range(8):
        S('side+x', 'yellow' if k % 2 else 'red', round(12 - 1.2 * (k + 1), 1), 18.6, 2, 1.2, 5, 4, 'rug')
    S('side+x', 'yellow', 12, 13.6, 2, .4, 15, 4, 'rug'); S('side+x', 'red', 12.4, 18.6, 2, 1.2, 5, 4, 'rug')
    b.step('Make the dungeon drawer', 'Make this on its own too. A cream 4x6 plate is the tray. Stack four bricks on the front, with the second one sticking out 1 stud. Slide it into the front gap. Now test the trap: stand a figure on the rug and pull the yellow plate.', 'drawer')
    b.add('cream', 4, 0, 0, 4, 6, 1, 'drawer')
    for y, z in ((1, 0), (4, -1), (7, 0), (10, 0)): W(4, y, z, None, 'drawer')
    b.step('The secret back door', 'Four bricks, with the second one sticking out 1 stud. It stands loose in the gap at the back.', 'back')
    for y, z in ((0, 10), (3, 11), (6, 10), (9, 10)): W(4, y, z, None, 'door')
    b.step('The throne', 'Two red bricks side by side, one across the back of them for the seat, and two steep grey pieces behind it. It covers the hatch. Lift it off and there is a way down to the hiding place.', 'high')
    D(4, 24, 6, 'red', 'throne'); D(6, 24, 6, 'red', 'throne'); W(4, 27, 8, 'red', 'throne')
    S('steep-x', 'light grey', 4, 30, 9, 2, 9, 1, 'throne'); S('steep+x', 'light grey', 6, 30, 9, 2, 9, 1, 'throne')
    b.step('Hang the front door', 'Clip the yellow door into the other empty black frame, so it swings. Stand it at the front edge of the floor.', 'front')
    S('frame', 'black', 4, 24, 0, 4, 18, 1); S('door', 'yellow', 4, 24, 0, 4, 18, 1, 'frontdoor')
    left, right = {(0, 2), (0, 3)}, {(5, 2), (5, 3)}
    sides = {(1, 1), (4, 1), (1, 4), (4, 4)}
    b.step('Two side windows', 'Build up round the door frame. Leave a gap in the left wall for the white window and one in the right wall for a red window. The shutters open, so you can spy on the hall. One more decoy sticks out at the back.', 'left')
    layer(27, wall - front - left - right, sides, plus=left | right | front, push=((5, 5, 1),))
    S('window', 'white', 0, 27, 4, 2, 9, 4); S('window', 'red', 10, 27, 4, 2, 9, 4)
    b.step('Round the windows', 'Keep the same three gaps.', 'high')
    layer(30, wall - front - left - right, sides, plus=left | right | front)
    b.step('Round the windows again', 'The same again.', 'high')
    layer(33, wall - front - left - right, sides, plus=left | right | front)
    b.step('The back window', 'Go across the two side windows. Leave a gap at the back, above the throne, for the other red window.', 'back')
    layer(36, wall - front - back, sides, plus=front | back)
    S('window', 'red', 4, 36, 10, 4, 9, 2)
    b.step('Top of the doorway', 'Keep the gaps for the door and the back window.', 'high')
    layer(39, wall - front - back, sides, plus=front | back)
    b.step('Over the front door', 'Go across the front. Two bricks meet over the middle of the door and click on to the top of its frame.', 'front')
    layer(42, wall - back, sides, plus=back, fixed=[((1, 0), (2, 0)), ((3, 0), (4, 0))])

    # the top: two boxes hang out over the doors below
    b.step('Arms for the two boxes', 'At the front, two bricks reach out over the door. At the back, two more reach out over the secret door. Leave a gap in the middle of the left and right sides.', 'high')
    for z, out, mid in ((0, -2, 0), (10, 10, 10)):
        D(0, 45, 0 if z == 0 else 8, 'red'); D(10, 45, 0 if z == 0 else 8, 'red')
        D(2, 45, out, 'dark grey'); D(8, 45, out, 'dark grey'); W(4, 45, mid, 'red')
    b.step('The murder hole and the loo', 'Real tower houses had both. Four red bricks hold the arms down. A yellow arch across the front arms makes the murder hole: drop things through it on to anyone at the door. Two grey 1x6 bricks across the back arms make the loo. It works the same way, so mind your head at the back door.', 'front')
    for x in (0, 8): W(x, 48, 0, 'red'); W(x, 48, 10, 'red')
    S('arch', 'yellow', 3, 48, -2, 6, 6, 1)
    b.add('light grey', 3, 48, 13, 6, 1); b.add('light grey', 3, 51, 13, 6, 1)
    b.step('Spikes', 'Eight steep red pieces along the top.', 'front')
    for z in (0, 11):
        for x, d in ((0, 'steep-x'), (2, 'steep+x'), (8, 'steep-x'), (10, 'steep+x')): S(d, 'red', x, 51, z, 2, 9, 1)
    b.step('The lift-off roof', 'Two black 6x8 plates side by side, between the red walls.', 'high')
    b.add('black', 0, 48, 2, 6, 8, 1, 'roof'); b.add('black', 6, 48, 2, 6, 8, 1, 'roof')
    G = 'clear blue'
    b.step('The glass turret', 'Four clear blue bricks in a pinwheel, with a hole 2 studs by 2 in the middle. It joins the two roof plates.', 'high')
    W(3, 49, 3, G, 'roof'); D(7, 49, 3, G, 'roof'); W(5, 49, 7, G, 'roof'); D(3, 49, 5, G, 'roof')
    b.step('Turn the pinwheel round', 'The other way round, so the joins do not line up. Hide some treasure down the hole.', 'high')
    D(3, 52, 3, G, 'roof'); W(5, 52, 3, G, 'roof'); D(7, 52, 5, G, 'roof'); W(3, 52, 7, G, 'roof')
    b.step('The loose lid', 'One brick over the hole, with the yellow dish on top.', 'front')
    W(4, 55, 5, 'red', 'cap'); S('dish', 'yellow', 4, 58, 4, 4, 3, 4, 'cap')
    b.step('The garden and the ladder', 'Lay the long green 2x16 plate beside the tower with the plants on it. Lean the black ladder up to the front door. Move the ladder when you want to pull the drawer.', 'front')
    b.add('dark green', -3, 0, -2, 2, 16, 1, 'garden')
    for z, c in ((-1, 'green'), (3, 'lime'), (8, 'green'), (12, 'green')): S('plant', c, -2, 1, z, 1, 2, 1, 'garden')
    S('ladder', 'black', 5, 0, -8, 2, 24, 8, 'ladder')
    paint(b)
    return b.steps


def paint(b):
    """Dark stone below, a white hall with orange corners above. Bricks nobody sees are green."""
    rnd = random.Random(7)
    used = Counter(p[1] for s in b.steps for p in s['put'] if p[1] and (p[6] == 3 or len(p) > 8 and p[8] == 'side+x' and p[5] == 1.2))
    order = sorted((p for s in b.steps for p in s['put'] if not p[1]), key=lambda p: p[0] == 'main')
    for p in order:
        g, _, x, y, z, w, h, d = p[:8]
        inside = g == 'main' and x >= 2 and x + w <= 10 and z >= 2 and z + d <= 10
        corner = (x <= 0 or x + w >= 12) and (z <= 0 or z + d >= 12)
        stone = rnd.sample(['black', 'dark grey'], 2)
        names = ['green'] if inside else stone if y < 24 else ['orange', 'white'] if corner else ['white', 'orange']
        p[1] = next(c for c in names + stone + ['orange', 'white', 'yellow', 'green'] if used[c] < CAP)
        used[p[1]] += 1


# ---- the floating island: a loop of twelve 2x2 blocks round the waterfall, for the dragon to climb
LOOP = [(4, 2), (6, 2), (8, 2), (10, 2), (10, 4), (10, 6), (10, 8), (8, 8), (6, 8), (4, 8), (4, 6), (4, 4)]


def island():
    """Rock, lake and cottage on top of a waterfall 4 studs square, with a dragon wound round it."""
    b = Build()
    g = 'main'
    W = lambda x, y, z, c=None, g='main': b.add(c, x, y, z, 4, 2, 3, g)
    D = lambda x, y, z, c=None, g='main': b.add(c, x, y, z, 2, 4, 3, g)
    S = lambda what, colour, x, y, z, w, h, d, g='main': b.add(colour, x, y, z, w, d, h, g, what)
    fall = 'clear blue'

    b.step('The dark sea', 'Three black 6x8 plates in a row. The bricks that go on next will hold them together.', 'high')
    for x in (-1, 5, 11): b.add('black', x, 0, 2, 6, 8, 1)
    N = 12
    for n in range(N):
        y = 1 + 3 * n
        if n == 0:
            b.step('The waterfall lands', 'Two clear blue bricks in the middle. White bricks are the splash, and two of them join the plates on the right. The red bricks are the tail of something.', 'high')
            W(9, y, 2, 'white'); W(9, y, 8, 'white'); W(4, y, 8, 'white'); W(0, y, 4, 'red')
        elif n % 2 == 0:
            b.step(f'Up the waterfall, {n // 2}', 'Two more layers of water. Turn the blue bricks the other way each time. Each red brick goes half on the last one and half round the corner or along.', 'turn')
        if n % 2 == 0: W(6, y, 4, fall); W(6, y, 6, fall)
        else: D(6, y, 4, fall); D(8, y, 4, fall)
        (p, q), (r, t) = LOOP[(11 + n) % 12], LOOP[(12 + n) % 12]
        x, z = min(p, r), min(q, t)
        (W if q == t else D)(x, y, z, 'red')
    b.step('Spines', 'Steep grey pieces stand on the dragon, one on every other step of its back.', 'front')
    for n in (1, 3, 5, 7):
        x, z = LOOP[(11 + n) % 12]
        y = 4 + 3 * n
        S('steep+x', 'light grey', x, y, z, 2, 9, 1)

    y = 1 + 3 * N
    b.step('The bottom of the rock', 'Four bricks, each half on the water and half sticking out. Press the dragon on to them as well.', 'front')
    for x in (4, 8):
        for z in (4, 6): W(x, y, z)
    b.step('The rock spreads', 'Eight bricks the other way. From here on, keep one hand under the rock while you press down.', 'high')
    for x in (4, 6, 8, 10):
        for z in (2, 6): D(x, y + 3, z)
    b.step('Wider', 'Twelve bricks, reaching out 2 studs on the left and right.', 'high')
    for x in (2, 6, 10):
        for z in (2, 4, 6, 8): W(x, y + 6, z)
    b.step('Wider again, round a cave', 'Now reach out at the front and back. Leave the hole on the left empty: that is a secret cave. Two bricks fill the right half, to hold up the dragon.', 'high')
    for x in (2, 4, 6, 8, 10, 12):
        for z in (0, 8): D(x, y + 9, z)
    D(2, y + 9, 4); D(12, y + 9, 4); W(8, y + 9, 4); W(8, y + 9, 6)
    b.step('The top of the rock', 'Full width now. Two bricks lean 1 stud into the cave, one at the front and one at the back. The cottage will rest on those.', 'high')
    for z in range(0, 12, 2): W(0, y + 12, z); W(12, y + 12, z)
    for z in (0, 10): W(4, y + 12, z); W(8, y + 12, z)
    W(4, y + 12, 3); W(4, y + 12, 7); W(8, y + 12, 2); W(8, y + 12, 8); D(8, y + 12, 4); D(10, y + 12, 4)
    b.step('Grass and a lake', 'Green all over, with two clear blue bricks for the lake. Leave the hole over the cave.', 'high')
    t = y + 15
    for x in range(0, 16, 2):
        for z in (0, 8): D(x, t, z, 'green')
    for x in (0, 2, 12, 14): D(x, t, 4, 'green')
    W(8, t, 4, fall); W(8, t, 6, fall)

    t += 3
    pair = lambda x, y, c: (W(x, y, 4, c), W(x, y, 6, c))        # two bricks lying left to right
    post = lambda x, y, c: (D(x, y, 4, c), D(x + 2, y, 4, c))    # two bricks lying front to back
    b.step('Trees and a bridge', 'Plants round the edge, and a yellow arch at the front. These go on now because the wings will be above them.', 'front')
    for x, z, c in ((1, 1, 'green'), (1, 10, 'lime'), (14, 10, 'green'), (12, 1, 'green')): S('plant', c, x, t, z, 1, 2, 1)
    S('arch', 'yellow', 8, t, 2, 6, 6, 1)
    b.step('The dragon bursts out', 'Its neck comes up out of the lake, two bricks to a layer. Turn them the other way each time, with the middle layers 1 stud further right.', 'front')
    post(8, t, 'red'); pair(9, t + 3, 'red'); post(9, t + 6, 'red')
    b.step('Wing roots', 'Two bricks point forwards and two point backwards, each half on the neck. Then two red bricks on top clamp all four down. Press hard here.', 'front')
    for z in (2, 6): D(9, t + 9, z, 'orange'); D(11, t + 9, z, 'yellow')
    pair(9, t + 12, 'red')
    b.step('Wings', 'Build out and up like stairs, 2 studs further each time. Do one brick at the front, then one at the back, so it stays balanced.', 'front')
    for k in range(1, 5):
        for z in (2 - 2 * k, 6 + 2 * k):
            D(9, t + 9 + 3 * k, z, 'orange')
            if k < 4: D(11, t + 9 + 3 * k, z, 'yellow')
    h = t + 18
    b.step('Neck and jaws', 'The neck leans forward again. The lower jaw sticks out to the left, over the cottage.', 'front')
    post(9, h - 3, 'red'); pair(8, h, 'red')
    W(6, h + 3, 5, 'red'); pair(10, h + 3, 'red')
    b.step('Fire', 'Three bricks across make the back of the head. The fire starts on the lower jaw and climbs out to the left.', 'front')
    post(8, h + 6, 'red'); D(12, h + 6, 4, 'red'); W(4, h + 6, 5, 'orange'); W(2, h + 9, 5, 'yellow')
    b.step('Eyes and horns', 'Two red bricks make the top of the head. A yellow one across the back shows on both sides as eyes, with an orange crest behind it. The crest is there to balance the jaws. One more red brick ties the head together, and two steep red pieces are the horns.', 'front')
    pair(6, h + 9, 'red'); D(10, h + 9, 4, 'yellow'); D(12, h + 9, 4, 'orange'); W(7, h + 12, 5, 'red')
    for z in (4, 7): S('steep+x', 'red', 11, h + 12, z, 2, 9, 1)

    b.step('The cottage', 'Make this on its own. Two green bricks side by side, then a window at the front and one at the back, then two dark pink slopes for the roof. It fits into the hole and covers the cave. The dragon is in the way above, so slide it in from the front. Now look at the whole thing from table height.', 'high')
    D(4, t - 3, 4, 'green', 'house'); D(6, t - 3, 4, 'green', 'house')
    S('window', 'white', 4, t, 4, 4, 9, 2, 'house'); S('window', 'red', 4, t, 6, 4, 9, 2, 'house')
    S('slope-z', 'dark pink', 4, t + 9, 4, 4, 3, 2, 'house'); S('slope+z', 'dark pink', 4, t + 9, 6, 4, 3, 2, 'house')
    # rock: dark, a little moss, and never more of one colour than the box holds
    rnd = random.Random(5)
    used = Counter(p[1] for s in b.steps for p in s['put'] if p[1] and p[6] == 3)
    for s in b.steps:
        for p in s['put']:
            if p[1]: continue
            order = rnd.sample(['black', 'dark grey'], 2)
            p[1] = next(c for c in order if used[c] < CAP)
            used[p[1]] += 1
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
    return {'castle': castle(), 'tower': tower(), 'island': island()}


if __name__ == '__main__':
    m = model()
    json.dump(m, open(os.path.join(HERE, 'model.json'), 'w'), separators=(',', ':'))
    for k, s in m.items():
        c = Counter((p[1], f'{min(p[5], p[7])}x{max(p[5], p[7])}', p[6]) for t in s for p in t['put'])
        print(k, len(s), 'steps', sum(c.values()), 'pieces', dict(c))
