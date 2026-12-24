#!/usr/bin/env python3
"""Check the honey shop page: python3 check_design.py [--self-test]

Reads the design back off index.html and the piece list from ../pieces.csv, and checks that
Anna can build it: no step uses a piece we don't have, no two pieces share a space, and every
piece clicks onto the studs of one placed before it. The self-test plants faults to prove
the checks catch them.
"""
import copy, csv, json, re, sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = (HERE / "index.html").read_text(encoding="utf-8")
MODEL = json.loads(re.search(r'id="model">(.*?)</script>', PAGE, re.S).group(1))
NO_STUDS = {"dome", "cone", "crate", "leaf", "sign", "flower", "umbrella", "ladder", "hat", "horse"}


RESTAURANT = next(i for i, s in enumerate(MODEL["steps"], 1) if s.get("part") == "Restaurant")


SANTA = next(i for i, s in enumerate(MODEL["steps"], 1) if s.get("part") == "Santa")

BEDROOMS = next(i for i, s in enumerate(MODEL["steps"], 1) if s.get("part") == "Bedrooms")


def pieces_we_have():
    have = Counter()
    for r in csv.DictReader(open(HERE.parent / "pieces.csv", encoding="utf-8")):
        if r["confidence"] in ("sure", "likely"):
            have[r["name"], r["colour"]] += int(r["count"])
    return have


def top_studs(p):
    if p["kind"] in NO_STUDS:
        return set()
    x, y, z = p["at"]
    w, h, d = p["size"]
    if p["kind"] == "pad":                     # an octagon, with the smooth white H on top
        return {(x + a, z + b) for a in range(8) for b in range(8) if min(a, 7 - a) + min(b, 7 - b) >= 2} - white_h(p)
    if p["kind"] in ("round66", "snow"):       # round edges: the corner studs are missing (snow is square at the back)
        c = w / 2
        return {(x + a, z + b) for a in range(w) for b in range(d)
                if ((a + .5 - c) ** 2 + (b + .5 - c if p["kind"] == "round66" else min(0, b + .5 - c)) ** 2) ** .5 < c - .15}
    if p["kind"] == "sl22":                    # one row at the back
        return {(a, z + 1) for a in (x, x + 1)}
    if p["kind"] == "sl22x":                   # slopes to the right: one row on the left
        return {(x, b) for b in (z, z + 1)}
    rows = [z + d - 1] if p["kind"] == "slope" else range(z, z + d)   # a slope has one row, at the back
    return {(a, b) for a in range(x, x + w) for b in rows}


def octagon(p):
    x, y, z = p["at"]
    return {(x + a, z + b) for a in range(8) for b in range(8) if min(a, 7 - a) + min(b, 7 - b) >= 1}


def white_h(p):
    x, y, z = p["at"]
    return ({(x + a, z + b) for a in range(1, 7) for b in (2, 5)}
            | {(x + a, z + b) for a in (3, 4) for b in (3, 4)})


def under(p):
    x, y, z = p["at"]
    w, h, d = p["size"]
    return {(a, b) for a in range(x, x + w) for b in range(z, z + d)}


def check(model, have):
    bad, placed, used = [], [], Counter()
    for n, step in enumerate(model["steps"], 1):
        for kind, colour, *at in step["put"]:
            k = model["kinds"][kind]
            p = dict(kind=kind, at=at, size=k["size"], step=n, label=f"step {n}: {colour} {k['name']} at {at}")
            m = re.search(r"(?:brick|plate|base|slope|crate) (\d+)x(\d+)", k["name"])
            if m and sorted(map(int, m.groups())) != sorted([p["size"][0], p["size"][2]]):
                bad.append(f"{p['label']}: name and size disagree")
            used[k["name"], colour] += 1
            if used[k["name"], colour] > have[k["name"], colour]:
                bad.append(f"{p['label']}: we only have {have[k['name'], colour]}")
            if at[0] < (-16 if n >= SANTA else 0) or at[2] < 0 or at[0] + p["size"][0] > (32 if n >= RESTAURANT else 16) or at[2] + p["size"][2] > (22 if n >= BEDROOMS else 16):
                bad.append(f"{p['label']}: off the base")
            for q in placed:
                if q["kind"] == "pad" and at[1] == 2 and under(p) & white_h(q):
                    bad.append(f"{p['label']}: on the smooth white H")
                cut = q["kind"] == "pad" and at[1] == 1 and not under(p) & octagon(q)   # the pad has no corners
                if not cut and all(at[i] < q["at"][i] + q["size"][i] and q["at"][i] < at[i] + p["size"][i] for i in range(3)):
                    bad.append(f"{p['label']}: same space as {q['label']}")
                # it has to be pushed down from above, so nothing may already be over it
                if q["at"][1] >= at[1] + p["size"][1] and under(p) & under(q):
                    bad.append(f"{p['label']}: blocked from above by {q['label']}")
            if at[1] > 0 and not any(q["at"][1] + q["size"][1] == at[1] and under(p) & top_studs(q) for q in placed):
                bad.append(f"{p['label']}: nothing to click onto")
            placed.append(p)
    door = next(p for p in placed if p["kind"] == "door")
    swing = {(a, b) for a in range(door["at"][0], door["at"][0] + 4) for b in range(door["at"][2] - 4, door["at"][2])}
    for p in placed:
        if p["at"][1] >= 1 and p["at"][1] < door["at"][1] + door["size"][1] and under(p) & swing:
            bad.append(f"{p['label']}: in the way of the door")
    bad += slide_checks(placed)
    bad += gate_checks(placed)
    return bad, placed


def slide_checks(placed):
    """The slide hangs from its hinge down to the water: about 6.3 studs long, sloping to the left."""
    bad = []
    s = next((p for p in placed if p["kind"] == "slide"), None)
    if not s:
        return ["no slide"]
    x0, y0, z0 = s["at"][0], s["at"][1] * 0.4 + 0.16, s["at"][2]
    water = 2 * 0.4 + 0.18                     # top of the studs on the blue plates
    drop = y0 - water
    if not 0 < drop < 6.3:
        return [f"the slide can't reach the water: {drop:.1f} studs to drop"]
    run = (6.3 ** 2 - drop ** 2) ** 0.5
    if not any(p["at"][1] == 1 and p["size"] == [4, 1, 4] and p["at"][0] <= x0 - run < p["at"][0] + 4
               and p["at"][2] <= z0 < p["at"][2] + 4 for p in placed):
        bad.append("the slide doesn't end in the pool")
    for p in placed:
        x, y, z = p["at"]
        w, h, d = p["size"]
        if p is s or y < 2 and h == 1 or z >= z0 + 2 or z + d <= z0 or x >= x0 or x + w <= x0 - run:
            continue
        if (y + h) * 0.4 + 0.18 > y0 - drop * (x0 - max(x, x0 - run)) / run:
            bad.append(f"{p['label']}: in the way of the slide")
    return bad


def gate_checks(placed):
    """Walk a Lego person in from the front: the shop door must be the only way to Santa and the restaurant."""
    walls = {c for p in placed if p["kind"] not in ("door", "base", "p612")
             and p["at"][1] < 9 and p["at"][1] + p["size"][1] > 2 for c in under(p)}

    def reach(shut):
        seen = {(x, -1) for x in range(-17, 33)} | {(x, z) for x in (-17, 32) for z in range(16)}
        todo = list(seen)
        while todo:
            x, z = todo.pop()
            for c in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
                if c not in seen | walls | shut and -16 <= c[0] < 32 and 0 <= c[1] < 16:
                    seen.add(c)
                    todo.append(c)
        return seen
    door = next(p for p in placed if p["kind"] == "door")
    bad = []
    for name, spot in (("the restaurant", (20, 8)), ("the slide's ladder", (18, 13)), ("Santa", (-5, 8))):
        if spot not in reach(set()):
            bad.append(f"no way through the shop to {name}")
        if spot in reach(under(door)):
            bad.append(f"you can reach {name} without going through the shop")
    return bad


def page_checks():
    bad = []
    outside = set(re.findall(r'(?:src|href)="(https?://[^"]+)"', PAGE))
    if outside != {"https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js"}:
        bad.append(f"page loads something unexpected: {outside}")
    colours = set(re.findall(r"'([a-z -]+)':0x", PAGE))
    for s in MODEL["steps"]:
        for p in s["put"]:
            if p[1] not in colours:
                bad.append(f"no colour on the page for {p[1]}")
    return bad


def self_test(have):
    def fault(name, change):
        m = copy.deepcopy(MODEL)
        change(m)
        found = bool(check(m, have)[0])
        print(("caught  " if found else "MISSED  ") + name)
        return found
    def move(m, step, i, at): m["steps"][step - 1]["put"][i][2:] = at
    s = lambda m, n: m["steps"][n - 1]["put"]
    ok = [
        fault("a brick inside another", lambda m: move(m, 4, 0, [0, 1, 5])),
        fault("a floating brick", lambda m: move(m, 4, 0, [0, 5, 5])),
        fault("a brick off the base", lambda m: move(m, 3, 0, [-1, 1, 5])),
        fault("one brick too many", lambda m: s(m, 27).append(["b28", "red", 4, 1, 12])),
        fault("a colour we don't have", lambda m: s(m, 2)[0].__setitem__(1, "white")),
        fault("a piece resting on a smooth slope", lambda m: move(m, 21, 0, [6, 26, 5])),
        fault("the crate in front of the door", lambda m: move(m, 25, 0, [6, 1, 2])),
        fault("the counter added after the roof", lambda m: m["steps"].insert(20, m["steps"].pop(8))),
        fault("the duck in the way of the slide", lambda m: move(m, 31, 0, [8, 2, 14])),
        fault("a tower too short to clear the rock", lambda m: (s(m, 47).clear(), move(m, 48, 0, [14, 7, 14]))),
        fault("a face on the smooth part of an elf's jacket", lambda m: move(m, 66, 2, [-7, 8, 10])),
        fault("a runner on the smooth white H", lambda m: move(m, 59, 0, [-15, 2, 3])),
        fault("a tree branch off the trunk", lambda m: move(m, 55, 1, [-10, 4, 10])),
        fault("a bed off the back edge", lambda m: move(m, 78, 0, [-13, 1, 19])),
        fault("a window with no wall under it", lambda m: move(m, 84, 0, [-10, 4, 16])),
        fault("an arch with only air under it", lambda m: s(m, 87).clear()),
        fault("a fence through the honey crate", lambda m: move(m, 94, 0, [14, 1, 1])),
        fault("a missing fence", lambda m: s(m, 93).clear()),
        fault("a stone blocking the way through", lambda m: s(m, 45).append(["b12", "light grey", 9, 1, 11])),
        fault("a size that doesn't match its name", lambda m: m["kinds"]["b24"].__setitem__("size", [3, 3, 2])),
    ]
    return all(ok)


if __name__ == "__main__":
    have = pieces_we_have()
    if "--self-test" in sys.argv:
        good = self_test(have)
        sys.exit(print("every planted fault caught" if good else "SOME FAULTS MISSED") or (0 if good else 1))
    bad, placed = check(MODEL, have)
    bad += page_checks()
    print(f"{len(placed)} pieces, {len(MODEL['steps'])} steps")
    print("\n".join(bad) if bad else "all checks passed")
    sys.exit(bool(bad))
