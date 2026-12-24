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
NO_STUDS = {"dome", "cone", "crate", "leaf", "sign", "flower"}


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
    rows = [z + d - 1] if p["kind"] == "slope" else range(z, z + d)   # a slope has one row, at the back
    return {(a, b) for a in range(x, x + w) for b in rows}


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
            if at[0] < 0 or at[2] < 0 or at[0] + p["size"][0] > 16 or at[2] + p["size"][2] > 16:
                bad.append(f"{p['label']}: off the base")
            for q in placed:
                if all(at[i] < q["at"][i] + q["size"][i] and q["at"][i] < at[i] + p["size"][i] for i in range(3)):
                    bad.append(f"{p['label']}: same space as {q['label']}")
                # it has to be pushed down from above, so nothing may already be over it
                if q["at"][1] >= at[1] + p["size"][1] and under(p) & under(q):
                    bad.append(f"{p['label']}: blocked from above by {q['label']}")
            if placed and not any(q["at"][1] + q["size"][1] == at[1] and under(p) & top_studs(q) for q in placed):
                bad.append(f"{p['label']}: nothing to click onto")
            placed.append(p)
    door = next(p for p in placed if p["kind"] == "door")
    swing = {(a, b) for a in range(door["at"][0], door["at"][0] + 4) for b in range(door["at"][2] - 4, door["at"][2])}
    for p in placed:
        if p["at"][1] >= 1 and p["at"][1] < door["at"][1] + door["size"][1] and under(p) & swing:
            bad.append(f"{p['label']}: in the way of the door")
    return bad, placed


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
