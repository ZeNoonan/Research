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
def lay(size, need, may, held, runs, rnd, fixed=(), wobble=.3):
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
                    offer(seams(False, False) + lean + extra + noise.setdefault(b, rnd.random() * wobble), status, b)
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


def castle(seed=0):
    """A fire tower and an ice tower with a gatehouse between them, and three traps worked from outside."""
    b = Build()
    W = lambda x, y, z, c=None, g='main': b.add(c, x, y, z, 4, 2, 3, g)
    D = lambda x, y, z, c=None, g='main': b.add(c, x, y, z, 2, 4, 3, g)
    S = lambda what, colour, x, y, z, w, h, d, g='main': b.add(colour, x, y, z, w, d, h, g, what)
    at = lambda xs, zs: {(x, z) for x in xs for z in zs}

    # the plan in 2x2 blocks, (across, back): fire tower 0-4, gatehouse 5-9, ice tower 10-13
    fire = {(x, z) for x in range(5) for z in range(6) if x in (0, 4) or z in (0, 5)}
    ice = {(x, z) for x in range(10, 14) for z in range(2, 6) if x in (10, 13) or z in (2, 5)}
    slide_out, back_door, passage, shaft_out = at([0], [1, 2]), at([1, 2], [5]), {(4, 4)}, at([13], [3, 4])
    between = at([1, 2, 3], [3])                    # wall between the slide and the hiding place
    low = (fire - slide_out - back_door - passage) | between | at([5, 6, 7], [2]) | (ice - shaft_out) | at([7, 8, 9], [5]) | {(7, 3)}
    spare = {(5, 3), (6, 3), (14, 2), (14, 5), (-1, 0), (-1, 3), (-1, 5), (7, 6), (10, 6), (11, 6), (13, 6)}      # out of sight, or a buttress outside
    arch_feet = {(7, 3), (10, 3)}
    arch_top = at([7, 8, 9, 10], [3])
    rug_slot, ledge = at([0], [1, 2]), at([3], [1, 2])
    door, terrace_door = at([1, 2], [0]), at([4], [2, 3])
    left_window, back_window = at([0], [2, 3]), at([1, 2], [5])
    barred, ice_window = at([10], [3, 4]), at([13], [3, 4])
    pier, terrace = at([6, 7], [2]), at([5, 6, 7], [2, 3, 4, 5])
    floor = at([1, 2, 3], [4])
    nooks = {(1, 4), (3, 4), (3, 1)}                # inside the hall, where a brick end does no harm
    beside = {(9, 5)}                               # the terrace's back wall, next to the ice tower

    plan = {}       # height: (need, may, other studs at the top of this layer, bricks that must be there)
    for y in (0, 3, 6): plan[y] = (low, spare, set(), [])
    plan[9] = (low - arch_feet, spare, set(), [])
    plan[12] = (low - arch_feet, spare, arch_top, [])
    plan[15] = (fire | between | ledge | at([5, 6, 7], [2, 5]) | ice, at([5, 6, 7], [3, 4]) | spare | {(3, 4), (-1, 4)}, set(), [((3, 1), (4, 1)), ((3, 2), (4, 2))])
    plan[18] = ((fire - rug_slot) | between | terrace | ice, floor | {(-1, 4), (-1, 5), (14, 2), (14, 5)}, set(), [])
    plan[21] = ((fire - rug_slot) | between | floor | pier | at([5, 6, 7, 8, 9], [5]) | (ice - barred), {(-1, 4), (-1, 5), (14, 2), (14, 5)}, barred, [])
    hall = fire - door - terrace_door
    tower = ice - barred
    plan[24] = (hall | (tower - {(10, 2)}) | pier, nooks | beside, door | barred | {(10, 2)}, [])
    plan[27] = ((hall - left_window) | (tower - ice_window) | pier, nooks | beside, door | barred | left_window | ice_window, [])
    plan[30] = plan[27]
    plan[33] = ((hall - left_window - back_window) | (tower - ice_window), nooks | beside, door | barred | left_window | ice_window | back_window, [])
    plan[36] = ((hall - back_window) | tower, nooks | beside, door | barred | back_window, [])
    plan[39] = ((fire - door - back_window) | ice, nooks, door | back_window, [])
    plan[42] = (fire, set(), set(), [((0, 0), (1, 0)), ((2, 0), (3, 0))])
    flip = lambda cells: {(z + 1, x + 1) for x, z in cells}
    def search(heights, held, runs, rnd, budget):
        """Lay the layers in turn, several ways each, and go back a layer when one cannot be laid."""
        if not heights: return {}
        y = heights[0]
        need, may, plus, fixed = plan[y]
        ways = {}
        for k in range(14):
            r = dict(runs)
            try: br = lay((8, 16), flip(need), flip(may), held, r, rnd, [tuple((z + 1, x + 1) for x, z in f) for f in fixed], .3 + 2 * k)
            except AssertionError: break
            if max(r.values()) <= 4: ways[tuple(br)] = r
        knobs = lambda br: sum(c not in flip(need) for p in br for c in p)
        for br, r in sorted(ways.items(), key=lambda w: sum(v ** 3 for v in w[1].values()) + 2 * knobs(w[0])):
            budget[0] -= 1
            if budget[0] < 0: return None
            rest = search(heights[1:], {c for p in br for c in p} | flip(plus), r, rnd, budget)
            if rest is not None: return {y: [tuple((x - 1, z - 1) for z, x in p) for p in br], **rest}
        budget[1] = max(budget[1], y)
        return None

    laid = search(list(plan), None, {}, random.Random(seed), [1500, 0])
    assert laid, 'no way to lay the castle'
    castle.laid = laid

    def put(y, side):
        """Add one side's share of a layer: the fire tower is everything that starts left of x = 10."""
        for p, q in laid[y]:
            if (p[0] < 5) == (side == 'fire'): (W if p[1] == q[1] else D)(2 * p[0], y, 2 * p[1])

    # ---- the ground floor
    fire_text = ('No base plate, because the secrets slide on the table. Leave a gap 4 studs wide on the left for the slide to come out of, one at the back for the secret door, and one 2 studs wide on the right near the back. That last one is a secret passage.',
                 'Keep all three gaps. A few bricks stick out on purpose. They look like the secret ones, to fool people.',
                 'Keep the same three gaps.', 'Keep going. The gaps have to be tall enough for a figure to stand up in.', 'The last one with gaps.')
    gate_text = ('This joins on to the right of the fire tower. Leave a gate 4 studs wide at the front, a gap 4 studs wide at the back beside the fire tower, and one on the far right.',
                 'Keep all three gaps.', 'The same gaps again.',
                 'Stand two white 1x8 arches side by side across the inside of the gate. Then build round them.', 'The last one with gaps. The arches are two bricks high, so build up to their tops.')
    for n, name in enumerate(('First', 'Second', 'Third', 'Fourth', 'Fifth')):
        b.step(f'{name} layer: fire tower', fire_text[n], 'high')
        put(3 * n, 'fire')
        b.step(f'{name} layer: gate and ice tower', gate_text[n], 'high')
        if n == 3:
            for z in (6, 7): S('arch', 'white', 14, 9, z, 8, 6, 1)
        put(3 * n, 'ice')
    b.step('The slide', 'Make this on its own. Five roof slopes go up like stairs, each one 1 stud further back, with bricks behind to hold them. It makes one long smooth slide. Push it in through the gap on the left, slopes facing out.', 'slide')
    for k in range(5): S('slope-x', 'dark pink' if k == 4 else 'yellow', k, 3 * k, 2, 2, 3, 4, 'slide')
    for x, y in ((2, 0), (4, 0), (3, 3), (5, 3), (4, 6), (6, 6), (5, 9), (6, 12)): D(x, y, 2, 'green', 'slide')
    b.step('Close the gaps: fire tower', 'Go across the three gaps. Two bricks reach in from the right, over the back of the slide. They are a ledge for the rug. Leave the rest of the middle open: that is the drop.', 'high')
    put(15, 'fire')
    b.step('Close the gaps: gate and ice tower', 'Go across the gap at the back and the one on the right. Leave the gate open at the front and the back, above the arches.', 'high')
    put(15, 'ice')
    b.step('The rug slot', 'Leave a slot 4 studs wide that goes out through the wall on the left. The rug will slide in it.', 'high')
    put(18, 'fire')
    b.step('The terrace', 'Roof over the space between the towers, but keep the strip 4 studs wide behind the gate open from front to back. The ice tower gets no floor at all. That is trap number three.', 'high')
    put(18, 'ice')
    b.step('The hall floor', 'Finish the floor at the back of the fire tower. Keep the slot open.', 'high')
    put(21, 'fire')
    b.step('Terrace walls and a kerb', 'Go across the open strip at the back. Then lay a grey 1x6 brick across it, in line with the inside edge of the gate. That kerb stops the portcullis sliding backwards.', 'high')
    put(21, 'ice')
    b.add('light grey', 15, 21, 6, 6, 1)

    # ---- the things that move
    b.step('Trap one: the rug', 'Make this on its own. Push seven bricks together in a tower, then lay it on its side. The long sides are smooth, so it slides. Press the yellow 4x6 plate on to the studs at the end, and a red brick on that as a handle. Slide it in from the left.', 'rugl')
    for k in range(7): S('side-x', 'yellow' if k % 2 else 'red', round(8 - 1.2 * (k + 1), 1), 18.6, 2, 1.2, 5, 4, 'rug')
    S('side-x', 'yellow', -.8, 13.6, 2, .4, 15, 4, 'rug'); S('side-x', 'red', -2, 18.6, 2, 1.2, 5, 4, 'rug')
    b.step('Trap two: the carpet', 'Make this the same way, in blue and white, with the cream 4x6 plate. Slide it in from the back until its end is level with the front of the gate. It is the floor of the terrace.', 'carpet')
    for k in range(7): S('side+z', 'white' if k % 2 else 'clear blue', 16, 15.6, round(4 + 1.2 * k, 1), 4, 5, 1.2, 'carpet')
    S('side+z', 'cream', 16, 10.6, 12.4, 4, 15, .4, 'carpet'); S('side+z', 'clear blue', 16, 15.6, 12.8, 4, 5, 1.2, 'carpet')
    b.step('The secret back door', 'Four bricks, with the second one sticking out 1 stud to pull it by. It stands loose in the gap at the back of the fire tower.', 'back')
    for y, z in ((0, 10), (3, 11), (6, 10), (9, 10)): W(2, y, z, None, 'door')
    b.step('The bookcase', 'This block is a bookcase on the inside and plain wall on the outside. It hides the secret passage. Slide it into the gap at the back, beside the fire tower. Pull it out and the passage is open.', 'back')
    W(10, 0, 8, 'red', 'books'); W(10, 0, 10, None, 'books')
    D(10, 3, 8, None, 'books'); D(12, 3, 8, None, 'books')
    W(10, 6, 8, 'yellow', 'books'); W(10, 6, 11, None, 'books')
    W(10, 9, 8, 'orange', 'books'); W(10, 9, 10, None, 'books')
    b.step('The way out of the ice tower', 'Four more bricks, loose in the gap on the far right. Anyone who falls down the ice tower comes out here.', 'side')
    for y, x in ((0, 26), (3, 27), (6, 26), (9, 26)): D(x, y, 6, None, 'exit')

    # ---- the fire tower
    b.step('Hang the front door', 'Clip the yellow door into one of the empty black frames, so it swings. If the frame has glass in it, push the glass out first. Stand it at the front edge of the fire tower.', 'front')
    S('frame', 'black', 2, 24, 0, 4, 18, 1); S('door', 'yellow', 2, 24, 0, 4, 18, 1, 'frontdoor')
    b.step('The hall walls', 'Go across the rug slot and build round the door. Leave a doorway 4 studs wide on the right, which leads to the terrace. Some bricks stick into the hall, to tie the walls together. Now test trap one: stand a figure on the rug facing the handle, so they go down feet first, and pull.', 'high')
    put(24, 'fire')
    b.step('The side window', 'Leave a gap on the left for the white window with yellow shutters.', 'left')
    put(27, 'fire'); S('window', 'white', 0, 27, 4, 2, 9, 4)
    b.step('Round the side window', 'Keep all three gaps.', 'high'); put(30, 'fire')
    b.step('The back window', 'Leave a gap at the back for a red shutter window.', 'back')
    put(33, 'fire'); S('window', 'red', 2, 33, 10, 4, 9, 2)
    b.step('Over the side window', 'Go across the left side.', 'high'); put(36, 'fire')
    b.step('Over the terrace doorway', 'Go across the right side. The front door and back window are still open at the top.', 'high'); put(39, 'fire')
    b.step('Over the front door', 'A full ring. It clicks on to the tops of the door frame and the back window.', 'front'); put(42, 'fire')
    b.step('The top of the fire tower', 'Two bricks at the front and two at the back, with a gap between them. One brick in the middle of each side: the roof rests on those two, so it is easy to lift.', 'high')
    for z in (0, 10): W(0, 45, z); W(6, 45, z)
    D(0, 45, 4); D(8, 45, 4)
    b.step('Flames', 'A yellow arch over each gap, and eight steep red pieces along the front and back.', 'front')
    for z in (0, 11): S('arch', 'yellow', 2, 48, z, 6, 6, 1)
    for z in (0, 1, 10, 11): S('steep-x', 'red', 0, 48, z, 2, 9, 1); S('steep+x', 'red', 8, 48, z, 2, 9, 1)
    b.step('The lift-off roof', 'Two black 6x8 plates side by side. They stick out 1 stud on the left and right.', 'high')
    b.add('black', -1, 48, 2, 6, 8, 1, 'roof'); b.add('black', 5, 48, 2, 6, 8, 1, 'roof')
    b.step('The hollow turret', 'Four bricks in a pinwheel, with a hole 2 studs by 2 in the middle. It joins the two roof plates. Hide some treasure down the hole.', 'high')
    for f, x, z in ((W, 2, 3), (D, 6, 3), (W, 4, 7), (D, 2, 5)): f(x, 49, z, None, 'roof')
    b.step('The loose lid', 'One brick over the hole, with the yellow dish on top.', 'front')
    W(3, 52, 5, 'red', 'cap'); S('dish', 'yellow', 3, 55, 4, 4, 3, 4, 'cap')

    # ---- the ice tower
    b.step('The barred gate', 'Clip the grey barred gate into the other empty black frame. Stand it in the left wall of the ice tower, facing the terrace, 1 stud in from the edge.', 'high')
    S('frame', 'black', 21, 21, 6, 1, 18, 4); S('bars', 'light grey', 21, 21, 6, 1, 18, 4, 'gate')
    b.step('Ice tower walls', 'Build round the barred gate. Two small grey 1x2 bricks fill the front left corner. One brick stands on its own to the left of the gate. It will guide the portcullis.', 'high')
    put(24, 'ice'); b.add('light grey', 20, 24, 4, 2, 1); b.add('light grey', 20, 24, 5, 2, 1)
    b.step('The ice window', 'Leave a gap on the far right for the other red window.', 'side')
    put(27, 'ice'); S('window', 'red', 26, 27, 6, 2, 9, 4)
    b.step('Round the ice window', 'The dark pink slope goes on top of the brick that stands on its own, as a little roof.', 'side')
    put(30, 'ice'); S('slope-z', 'dark pink', 12, 33, 4, 4, 3, 2)
    b.step('Round the ice window again', 'The same two gaps.', 'side'); put(33, 'ice')
    b.step('Over the ice window', 'Go across the right side.', 'high'); put(36, 'ice')
    b.step('Over the barred gate', 'A full ring. It clicks on to the top of the frame. Leave the top open, so you can look down the shaft.', 'high'); put(39, 'ice')
    b.step('Icicles', 'A white arch across the front, and three steep grey pieces down each side.', 'front')
    S('arch', 'white', 20, 42, 4, 8, 6, 1)
    for z in (6, 9, 11): S('steep-x', 'light grey', 20, 42, z, 2, 9, 1); S('steep+x', 'light grey', 26, 42, z, 2, 9, 1)

    b.step('The portcullis', 'Stack eight bricks in a straight column. Stand it on the front end of the carpet, right above the gate. Now try it: pull the carpet out from the back and the gate slams shut. To set it again, lift the portcullis and push the carpet back in.', 'front')
    for k in range(8): W(16, round(20.6 + 3 * k, 1), 4, 'black' if k % 2 else 'dark grey', 'slab')
    b.step('The ice gatehouse', 'Stand the big ice wall in the space in front of the gate. It is not clipped on: just push it up close. It also keeps the portcullis standing straight.', 'front')
    S('ice', 'ice blue', 10, 0, 0, 16, 30, 4, 'ice')
    b.step('Garden, moat and ladder', 'Lay the long green 2x16 plate in front of the ice wall and press the plants on to it. Put the last black 6x8 plate on the left, under the end of the slide, for a moat. Lean the long black ladder up to the front door.', 'front')
    b.add('dark green', 10, 0, -2, 16, 2, 1, 'garden')
    for x, c in ((11, 'green'), (12, 'lime'), (23, 'green'), (24, 'green')): S('plant', c, x, 1, -1, 1, 2, 1, 'garden')
    b.add('black', -7, 0, 0, 6, 8, 1, 'garden'); S('plant', 'green', -7, 1, 7, 1, 2, 1, 'garden')
    S('ladder', 'black', 3, 0, -8, 2, 24, 8, 'ladder')
    paint_castle(b)
    return b.steps


def paint_castle(b):
    """Dark stone at the foot. The left tower goes red, orange, yellow like a fire; the right one blue, then white."""
    rnd = random.Random(3)
    cap = 37
    pieces = [p for s in b.steps for p in s['put']]
    brick = lambda p: p[6] == 3 and len(p) == 8 and p[5] * p[7] == 8 or len(p) > 8 and p[8].startswith('side') and min(p[5], p[7]) == 1.2
    left = {c: cap for c in ('black', 'dark grey', 'green', 'red', 'orange', 'yellow', 'clear blue', 'white')}
    for p in pieces:
        if p[1] and brick(p): left[p[1]] -= 1
    def give(p, *names):
        p[1] = next(c for c in names if left[c] > 0); left[p[1]] -= 1
    inside = lambda p: (2 <= p[2] and p[2] + p[5] <= 8 and 2 <= p[4] and p[4] + p[7] <= 10 and p[3] < 45      # in the fire tower
                        or 10 <= p[2] and p[2] + p[5] <= 20 and (4 <= p[4] and p[4] + p[7] <= 12 and p[3] == 18 or 6 <= p[4] and p[4] + p[7] <= 10))
    todo = [p for p in pieces if not p[1]]
    for p in todo:
        if p[0] in ('door', 'books', 'exit'): give(p, *rnd.sample(['black', 'dark grey'], 2))
    todo = [p for p in todo if not p[1]]
    for p in [p for p in todo if p[0] == 'main' and inside(p)]: give(p, 'green', 'white', 'black')
    todo = [p for p in todo if not p[1]]
    sides = [[p for p in todo if (p[2] < 10) == fire] for fire in (True, False)]
    hot = [c for c in ('red', 'orange', 'yellow') for _ in range(left[c])]
    cold = [c for c in ('clear blue', 'white') for _ in range(left[c])]
    stone = left['black'] + left['dark grey'] + left['green']        # green left over is moss
    # share the stone so that both towers change colour at about the same height
    spare = stone + len(hot) + len(cold) - len(todo)
    assert spare >= 0, f'{-spare} bricks too many'
    short = [max(0, len(s) - len(c)) for s, c in zip(sides, (hot, cold))]
    extra = stone - sum(short)
    foot = [short[0] + extra // 2, short[1] + extra - extra // 2]
    rocks = [c for c in ('black', 'dark grey', 'green') for _ in range(left[c])]
    rnd.shuffle(rocks)
    for s, colours, n in zip(sides, (hot, cold), foot):
        s.sort(key=lambda p: p[3] + rnd.gauss(0, 2))
        rest = len(s) - n
        drop = len(colours) - rest
        keep = colours if not drop else [c for k, c in enumerate(colours) if (k * drop) // len(colours) == ((k + 1) * drop) // len(colours)]
        for p in s[:n]: give(p, rocks.pop(), 'black', 'dark grey', 'green')
        for p, c in zip(s[n:], keep): give(p, c, *colours, 'green')


def model():
    return {'castle': castle(), 'tower': tower(), 'island': island()}


if __name__ == '__main__':
    m = model()
    json.dump(m, open(os.path.join(HERE, 'model.json'), 'w'), separators=(',', ':'))
    for k, s in m.items():
        c = Counter((p[1], f'{min(p[5], p[7])}x{max(p[5], p[7])}', p[6]) for t in s for p in t['put'])
        print(k, len(s), 'steps', sum(c.values()), 'pieces', dict(c))
