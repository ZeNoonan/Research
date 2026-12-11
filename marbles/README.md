# marbles

Builds for the Smyths **Electronic Marble Run, 310 pieces** (product 242702), made for
building with a young child on a small, low table about 60 cm across.

- **[long_way_down.md](long_way_down.md)**: the Long Way Down build guide. It's one route
  through every special piece in the set, round a four-pillar tower, plus a small tower
  beside it. You build it in 9 stages, with a marble test after each one.
- **[plan.py](plan.py)**: the height and tube calculator behind the guide. Run
  `python3 plan.py` to print each stage's pillar stacks and the tube count. Change `MAIN` or
  `LITTLE` and run it again to redesign.

## Rules for every build here

- No motor lift: the motor box, red gear, chain links, chain buckets, green arch and lilac
  lift track stay in the box.
- Every route ends in a catch dish (the tan sunburst dishes).
- Sturdy and reachable: wide bases under the tall pillars, plus a low start small hands can reach.

## Main guess

The calculator assumes that a track's end ring is the same height as a tube, so that each
counts as one level. The Stage 1 test in the guide checks this. If a track tilts there,
change the model in `plan.py` before going further.

The set's manual (a 12-page picture PDF) isn't kept here. Piece names in the guide describe
the colours and shapes it shows.
