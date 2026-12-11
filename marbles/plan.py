"""Height and tube calculator for the long way down marble run.

Prints, for each build stage, what goes on each pillar from the bottom up, and
the tube count. The guide (long_way_down.md) was written from this output; run
it again after changing a route to get the new counts.

Model (a guess, checked by the Stage 1 test in the guide):
- every tube and every track end ring is one "level" tall;
- a track arrives at the same level it leaves from;
- on each pillar the marble arrives at level L and leaves at L - 1,
  so a new arrival ring sits straight on top of the departure ring;
- a "detour" (paddle holder or jump chute dropping into a funnel on a white
  two-cup track) comes back into the same pillar 3 levels lower.
"""

from collections import defaultdict

# (piece, from pillar, to pillar, kind). Marble's order, top to bottom.
# Main tower: A back-left, B back-right, E front-right, D front-left.
MAIN = [
    ("Purple paddle holder 1 + wheel -> lilac flower funnel 1 on white two-cup 1", "A", "A", "detour"),
    ("Yellow spiral", "A", "B", "level"),
    ("Orange straight 1", "B", "E", "level"),
    ("Light blue dish 1 + orange spoke ring", "E", "D", "level"),
    ("Dark blue S 1", "D", "A", "level"),
    ("Red straight 1", "A", "B", "level"),
    ("Purple curl 1", "B", "E", "level"),
    ("Purple jump chute -> lilac flower funnel 2 on white two-cup 2", "E", "E", "detour"),
    ("Lime S 1", "E", "D", "level"),
    ("Light blue figure-8 1", "D", "A", "level"),
    ("Green comb 1", "A", "B", "level"),
    ("Brown squiggle 1", "B", "E", "level"),
    ("Yellow S 1", "E", "D", "level"),
    ("Pink half-circle 1", "D", "A", "level"),
    ("Tan double dish", "A", "B", "level"),
    ("Dark blue S 2", "B", "E", "level"),
    ("Light blue dish 2 + orange spoke ring", "E", "D", "level"),
    ("Green crank 1", "D", "A", "level"),
    ("Red straight 2", "A", "B", "level"),
    ("Brown squiggle 2", "B", "E", "level"),
    ("Red paddle track 1 + wheel", "E", "D", "level"),
    ("Lime S 2", "D", "A", "level"),
    ("Orange straight 2", "A", "B", "level"),
    ("Red paddle track 2 + wheel", "B", "E", "level"),
]
MAIN_STAGES = [(23, 24), (19, 22), (15, 18), (11, 14), (8, 10), (3, 7), (1, 2)]

# The little tower: G back-left, H back-right, J front-right, K front-left.
LITTLE = [
    ("Purple paddle holder 2 + wheel -> lime cone funnel 2 on white two-cup 3", "G", "G", "detour"),
    ("Light blue figure-8 2", "G", "H", "level"),
    ("Dark blue S 3", "H", "J", "level"),
    ("Pink half-circle 2", "J", "K", "level"),
    ("Green comb 2", "K", "G", "level"),
    ("Yellow S 2", "G", "H", "level"),
    ("Purple curl 2", "H", "J", "level"),
]
LITTLE_STAGES = [(4, 7), (1, 3)]

DROP = {"level": 0, "detour": 3}


def simulate(route):
    """Return (steps, rings per pillar). Lowest ring sits on one tube."""
    level, cur, steps = 0, route[0][1], []
    for i, (piece, a, b, kind) in enumerate(route, 1):
        assert a == cur, f"step {i} leaves {a} but the marble is on {cur}"
        arr = level - DROP[kind]
        steps.append([i, piece, a, b, kind, level, arr])
        cur, level = b, arr - 1
    shift = 2 - min(s[6] for s in steps)
    rings = defaultdict(list)
    for s in steps:
        s[5] += shift
        s[6] += shift
        rings[s[2]].append((s[5], s[0], "start"))
        rings[s[3]].append((s[6], s[0], "finish"))
    for p in rings:
        levels = [r[0] for r in rings[p]]
        assert len(levels) == len(set(levels)), f"two rings at one level on {p}"
    return steps, rings, cur


def stage_plan(route, stages):
    steps, rings, finish = simulate(route)
    built = {p: 0 for p in rings}
    total = 0
    for lo, hi in stages:
        part = [s for s in steps if lo <= s[0] <= hi]
        print(f"\nStage: steps {lo}-{hi}")
        tops = defaultdict(int)
        for s in part:
            tops[s[2]] = max(tops[s[2]], s[5])
            tops[s[3]] = max(tops[s[3]], s[6])
        for p in sorted(tops):
            items, lev = [], built[p]
            for l, i, end in sorted(r for r in rings[p] if built[p] < r[0] <= tops[p]):
                if l - lev - 1:
                    items.append(f"{l - lev - 1} tube(s)")
                    total += l - lev - 1
                items.append(f"step {i} {end} end (level {l})")
                lev = l
            built[p] = lev
            print(f"  {p}: " + ", ".join(items))
        print(f"  Test: drop a marble into the top of {part[0][2]} (level {part[0][5]})")
        print(f"  Tubes used so far: {total}")
    print(f"Marble finishes down pillar {finish}.")
    return total


if __name__ == "__main__":
    print("MAIN TOWER")
    main = stage_plan(MAIN, MAIN_STAGES)
    print("\nLITTLE TOWER")
    little = stage_plan(LITTLE, LITTLE_STAGES)
    print(f"\nTubes: main {main} + little {little} = {main + little} (set has about 80)")
