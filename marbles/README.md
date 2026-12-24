# marbles: the long way down

**The build page: <https://zenoonan.github.io/Research/marbles/>** (live once this folder is
merged to the default branch). It is made to be followed on a phone at the table.

**The same build in 3D: <https://zenoonan.github.io/Research/marbles/3d.html>**, for when the
flat maps are hard to picture (see [In 3D](#in-3d)).

A marble run for the Smyths **Electronic Marble Run** (310 pieces, product 242702), built
**without the motor lift** on a small, low kids' table about 60 cm square, with Andrew (3).
It uses **all 41 tracks in the photos of the set**: one long route past the yellow spiral, a
zigzag, two yellow paddle wheels and the tan double dish, plus seven shorter ways in, five of
them at Andrew's height. Every marble ends in one of the two tan catch dishes.

The pieces are the ones in the user's photos of their set (December 2026), named and coloured
as they look there. Four pieces in the manual's parts boxes weren't in the photos: the pink
legs, a second pink funnel, a second dark-green bone and a second steering wheel. The run
doesn't use them (`NOT_IN_PHOTOS` in `design.py`).

The page takes you through it from the table up in **seven stages**. Each stage ends with
**marble tests**: drop a marble where the test says and check it takes every track the test
lists, in order, and lands in the dish it names. A test that goes wrong points at the track
just built, while it's still easy to fix. There are 25 tests in all.

## The run

Nine pillars in a 3 × 3 square, each one track's length from the next, except that I
stands a little wide of H (nothing solid joins them). The back row is A B C,
the middle row D E F, the front row (Andrew's side) G H I.

| Pillar | Base | | Pillar | Base | | Pillar | Base |
|---|---|---|---|---|---|---|---|
| A | red disc | | B | orange legs | | C | yellow block |
| D | blue cone | | E | teal disc | | F | blue cone |
| G | tan dish (catches) | | H | none: its first tube stands on the table | | I | tan dish (catches) |

The tallest pillar is 24 levels (a level is one tube-height). Tracks are stacked tight: each
one sits straight under the track that feeds it. It uses 53 of the 80 or so tubes.

| Way in | Tracks | Ends in |
|---|---|---|
| **The long way down**: the lime funnel on top of B | 13 | front-right dish (I) |
| Back-right: the lime funnel on top of C | 14 | front-right dish (I) |
| The tan dishes: the top of E | 6 | front-right dish (I) |
| Andrew's left cup: the orange cup on top of G | 6 | front-left dish (G) |
| Andrew's middle funnel: the pink funnel on top of H | 5 | front-right dish (I) |
| Andrew's front cup, over the jump: the white two-cup's cup in front of I | 7 | front-right dish (I) |
| Andrew's right cup, over the jump: the orange cup to the right of F | 8 | front-right dish (I) |
| Andrew's low cup: the white two-cup's cup to the left of D | 6 | front-left dish (G) |

The long way down, in order: the open blue dish at the very top, orange straight, yellow
spiral, orange straight (under a yellow paddle wheel), red straight, dark-green bone, brown
squiggle, tan double dish, red wheel track, orange swoop, grey arc, dark-blue S, yellow bumpy
track. Andrew's left cup: pink horseshoe, red straight, lime roundabout, orange straight, blue
dish (with the steering wheel), pink horseshoe.

**Left in the box:** the lift (motor box, 84 chain links, 14 red buckets, the green arch, the
lilac track with the red flower) and about 27 tubes. Every track, topper, wheel holder and
paddle wheel in the photos is used, and the one steering wheel.

## The stages

| Stage | Levels | What goes on | Tests |
|---|---|---|---|
| Get ready | | Lift away, sort, the orange legs, the floor test, the level check, place the bases | |
| 1 | 1–3 | The bases (H has none) and the last tracks into both catch dishes, including the blue dish with the steering wheel and the first grey arc | 3 |
| 2 | 4–6 | A brown squiggle, the first wheel track, an orange straight, two lime roundabouts, the second grey arc | 4 |
| 3 | 7–9 | A red straight from D to A, a curl, a swoop, the cup to the left of D, the pink funnel on H | 5 |
| 4 | 10–12 | The second wheel track, the tan double dish straight above it, the figure-8, the jump, the cup on G | 4 |
| 5 | 13–15 | The second squiggle, the dark-green bone, two swoops, the cups in front of I and to the right of F | 4 |
| 6 | 16–20 | The zigzag between A and B, the second wheel holder, the yellow spiral, the last four tracks of the right-hand route | 2 |
| 7 | 21–24 | The second blue dish at the very top, an open bowl, with a lime funnel beside it and another on C | 2 |

Each level has its own map, seen from above with the front at the bottom: an arrow for each
track, pointing the way the marble rolls, and finished pillars greyed out. Steps and tests tick
off, and the page remembers the ticks on that device, for the layout they were made on: the
page carries a fingerprint of the layout, and a change of layout clears the old ticks (they are
keyed by track ids, which a new layout reuses) and says so. At the end, **Play** has the table
of ways in, a stopwatch that keeps your times (by start point), and games: time the long way
down, race B against C, slow it down with the wheels, guess the time. The **build chart** shows every
level of every pillar; tap a square to see what goes there.

## In 3D

`3d.html` shows each stage as a model you can turn round and zoom. It steps through a stage the
way the build page does, one level at a time, and each level's pieces drop into place in their
colours, with the earlier pieces paler. Under the picture are that level's 2D map and its
steps, word for word as on the build page, so the map and the model can be read side by side.
**Look from above** turns the model to match the map, front at the bottom. The picture has no
labels unless **Show labels** is pressed (the pillar letters, and the new pieces' names): the
user found them crowding the view of what comes next. After the last
level, each of the stage's tests can be rolled: a red marble with a ring round it runs the
route, lighting up each track as it goes, while the test's lines light up below.

Each stage on the build page links to its view (*See Stage N in 3D*). The shapes are drawn
simply, after the photos of the pieces and at the estimated sizes the design uses
(`GEOMETRY`): the bumpy yellow track's dotted diamond, the lime roundabout's bowl, the
dark-green bone's bulges, the green ribs, the white two-cup's zigzag, the stepped blue cones,
the orange arch, the yellow block with its tray behind C, and the tan dishes in front of their
pillars, which stand in the dishes' collars. A ring on the table marks where H's first tube
stands. The page draws with three.js 0.128.0, loaded from jsDelivr, so it needs
an internet connection and WebGL; without them it says so, and the maps and steps still work.

Two checks before building, both on the page under *Get ready*:

- **The floor test.** Drop a marble into each end of a track held level: the start end has a
  floor and the marble rolls off along the track; at the finish end it falls through. A track
  on backwards is the easiest mistake to make.
- **The level check.** The steps count levels up from the table, and the bases fill the first
  one or two (H has no base). With tubes on each base, and two on the table for H, as the page
  says, all nine should stand the same height; if one doesn't, the page says how to make it
  up.

## Files

| File | What it is |
|---|---|
| `design.py` | The design: pillars, bases, every track and topper with its level, the stages. Checks every rule below and plans each stage's tests |
| `build_site.py` | Writes `index.html` from the design: steps, level maps, tests, build chart |
| `template.html` | The page's style and script (ticks, stopwatch, chart); `build_site.py` fills its content slot |
| `index.html` | The build page. Generated: don't edit by hand |
| `build_3d.py` | Writes `3d.html` from the design and `build_site.py`'s steps and maps; `build_site.py` runs it |
| `template_3d.html` | The 3D page's style and its three.js drawing; `build_3d.py` fills its content slot |
| `3d.html` | Each stage in 3D. Generated: don't edit by hand |
| `test_design.py` | The independent check of both pages (below) |

## Rebuild and check

After any change to `design.py`, `build_site.py`, `build_3d.py`, `template.html` or
`template_3d.html`:

```bash
python3 design.py
```

```bash
python3 build_site.py
```

```bash
python3 test_design.py
```

```bash
python3 test_design.py --self-test
```

`design.py` prints the build chart and the route from every starting point and exits 1 if a
rule fails; `build_site.py` refuses to build from a design that fails, and writes `3d.html`
straight after `index.html`. `test_design.py` must
end "all checks passed", and `--self-test` must catch every planted fault. Standard library
only.

## How the design is checked

`design.py` checks:

- every pillar level holds exactly one thing, from the top of its base up, with tubes filling
  any gap;
- every track joins neighbouring pillars with both rings at one level, but for the six
  kinds of piece whose start ring stands a level above the finish (`RAISED_START`): the grey
  arc, blue dish, red wheel track, orange swoop, tan double dish and yellow spiral. The step
  comes on the finish ring's level, last, so the raised
  ring goes on top of that level's ring;
- toppers sit on top of their pillars;
- a pillar with no base is tied to a neighbour by a track by level 2;
- a blue dish is a bowl with a bare hole in the middle, so no tube may stand on it: the steering
  wheel, clipped to the rim, holds the pillar up over the lower bowl (its hub fills a level),
  and the bowl without a wheel is the top of its pillar;
- each wheel holder sits right above the start of the track its arm points along;
- nothing pokes up into the spiral, which spreads a track's length round A;
- the jump lands in a funnel at least two levels below its ring;
- the side cups stick out where no pillar stands;
- no two pieces touch, using footprints sized from the manual's drawings (`GEOMETRY`);
- a marble from the top of every pillar, and from each side cup, ends in a catch dish, and
  every track is on some route;
- nothing is used more often than the photos show it;
- each stage's tests run every track that stage adds and pass every topper and wheel holder
  it adds.

`test_design.py` reads the steps back off `index.html` and does it all again with its own
parser, its own stacking, its own marble and its own clearance check. It **never imports**
`design.py` or `build_site.py`: a check that reuses the design's code repeats the design's
mistakes. It also follows the steps in the order the page gives them and checks each ring and
tube goes on top of what is already there, re-rolls every test on the part of the run built by
then, and checks the words (each step names its piece and its pillars, start first, a grey
arc's or blue dish's step the level of its raised ring, and a squiggle's step its curl end,
its window end and the side it swings out to first, worked out afresh), the maps, the build
chart and every figure at the top of the page.

It then checks `3d.html` against the build page, with the same independence (it never imports
`build_3d.py` either): the page is `template_3d.html` with only the stages written in and loads
nothing but the pinned three.js; its scene stands the same pillars in the same places on the
same bases and places every track, topper, holder and tube at the same level as the build
page's steps, in the parts list's names and colours and at the test's own size estimates; its
tests start, run and end where the build page's do, and its own marble rolls them again; each
level shows the build page's map and steps word for word; and each stage on the build page
links to its own 3D view.

`--self-test` plants 47 faults in copies of the pages (a track on backwards, a missing tube, a
wheel holder moved, a test removed, a track across a grey arc's tail, a grey arc beside the lower bowl, a grey arc or a blue
dish with both rings at one level, the same for the other four stepped pieces, a tube inside the
orange legs, a grey arc fitted before the ring under its end ring, a pillar with no base
standing loose, a second steering wheel, a squiggle step swinging out the wrong way, a 3D
squiggle drawn the other way out, a 3D track a level out, a 3D map drawn differently, a
stage linked to the wrong 3D view, and more); each must be caught by the check meant for it.

## What comes from the manual, and what is estimated

The manual is the one in the box (*Manual for Marble Run Electronic 310 Piece Game*; it is not
kept here). The page quotes its step numbers for every piece, so each can be found in its
drawings. From it:

- how the pieces join: pillars are stacks; every track has a ring at each end; the start ring
  has a floor, the finish ring is open and the marble falls down the pillar to the next start
  ring;
- how the bases compare, from pillars the manual lines up: a blue cone stands as tall as the
  teal disc (step 1). The design takes the cones, discs and tan dishes as 1 level. Step 6
  stands the orange legs beside a tan dish plus a tube, under a swoop whose end ring is a level
  up, so the legs are 3 levels (first read as 2), as the user's build confirms;
- the orange swoop's end ring (steps 6, 17 and 25) and the yellow spiral's outer ring (step 23)
  stand a level above their other ring. Neither has been built yet, so check these two first
  if a step doesn't fit;
- the parts list, checked against the photos: the run uses only what the photos show.

From the photos:

- what each piece looks like and its colour;
- the yellow block's height: 2 levels, as the user's half-built run shows (the dark-blue S's
  ring sits straight on it, level with the third tube on its neighbours). The loose block had
  looked about half the orange legs' height, so the design first took it as 1; the manual's
  step 3, with the pink legs as tall as the block plus a tube, had suggested 2;
- the tan dishes: the pillar stands in a collar at the dish's edge, so the dish sits beside
  it, turned to the front;
- the grey arc: its end ring stands a level above its middle ring, so the arc won't stand flat
  on the table (the manual's step 12 builds it that way too), and its tail rises about a level
  past the middle ring, to about its end ring's height;
- the blue dish: its bowl sits on top of its middle ring, its rim level with the spout, so the
  spout ring stands a level above the middle ring (the user's half-built run shows it);
- the red wheel track and the tan double dish: each has a high end a level above its low end,
  and the marble goes in at the high end. Every other track, but for the swoop and the spiral
  above, has both rings at one level;
- the orange legs' 3 levels, measured with the same photos of the run built to level 7: a
  camera was fitted to pillars F and I, whose levels are known, and B, C, E and H read against
  it, each to within about a tenth of a level;
- the brown squiggle: a big S, not a gentle wiggle. The marble comes in at the curl end, where
  the track curls into the top of the ring, and leaves through a slot in the side of the
  window end. Both end rings are the same height, so it sits level. Its middle line was traced
  off a photo of the user's two squiggles lying on a table (`squiggle_path` in `GEOMETRY`,
  `SIZE['squiggle']` in the test): from the curl end it swings out to the left of the way the
  marble goes, about two thirds of a track length, round its bigger loop, then crosses to the
  right, round a smaller loop about half a track length out, and into the window end. The
  clearance check and the 3D page use that line, and each squiggle step says which end goes on
  which pillar and which way it swings out first.

Estimated, and checked by building:

- the base heights themselves, and the red disc's (taken as the teal disc's): the level check
  on the page catches a base a tube out;
- the pillar with no base: H's first tube stands on the table, and a track ties it to G at
  level 2;
- piece sizes for the clearance check (`GEOMETRY` in `design.py`, `SIZE` in the test): judged
  from the drawings, so the tests are what really confirm nothing touches;
- the side cups: a white two-cup held by one ring, its floored cup sticking out level (manual
  step 19 shows one like it);
- the wheel holders: the wheel clipped near the pillar so its paddles hang over the start of
  the track below.

The page's tips, after each stage's tests, cover what to do when one of these turns out
different: a pillar a tube out, a wheel that stops the marble, the jump missing the funnel, a
drooping side cup.

## How the design got here

- The first sketch passed its own checker with the grey arc's tail rising into the blue dish
  above it. The bottom of the long way down was reworked (brown squiggle into G, the blue dish
  from G to H, the grey arc last), and the clearance check was added to both `design.py` and
  the test.
- The orange legs were first taken as 3 levels; the manual's steps 6 and 12 show 2. B gained a
  tube at level 3.
- A wheel holder under a blue dish, and a blue dish against G's funnel, were too close to call:
  the green crank now goes A to D at level 11 and the second blue dish D to A at level 8.
- The third clear two-cup became a second side cup (with an orange cup moved off C), so the
  only track left over is one orange swoop.
- Each stage's tests were made to pass the toppers and wheel holders that stage adds, as well
  as its tracks. That added stage 5's test from G's funnel, the only one past G's wheel holder.
- The flat maps proved hard to picture, so `3d.html` was added: the same steps, maps and tests,
  with each stage built up in 3D beside them.
- The user's photos of their set showed every piece but four: the pink legs, a second pink
  funnel, a second dark-green bone (the manual's step 8 piece, first called the green crank)
  and a second steering wheel (first called the orange spoke ring). The run was rebuilt round
  them. A moved onto the red disc and E onto the teal disc. H has no base: its first tube
  stands on the table, tied to G at level 2. The dark-blue S at R4 replaced the missing bone
  at R9, and the spare orange swoop took R4, its spoon behind C. The side cup in front of I
  goes without a funnel, and the one steering wheel goes on the blue dish at H. Pieces were
  renamed and recoloured as the photos show them: the yellow and lime "S-bends" are straight
  tracks, a bumpy one and one with a round bowl; the "purple" curl is magenta; the two-cup is
  white; the "orange" block is yellow and fills 1 level, not 2. The 3D shapes were redrawn to
  match.
- The grey arc had been drawn with both rings at one level and a tail 2.5 levels tall. The
  user's arc won't stand flat: its end ring sits a level up, and its tail is low. Two swaps
  made room without moving anything else. The arc and a pink horseshoe changed places at the
  bottom of the long way down and of the back-right route: the arc now runs F to I, its
  middle ring on I at level 3, its end ring on F at 4. The arc and an orange swoop changed
  places on Andrew's middle route: the arc runs D to G (middle ring on G at 5, end ring on D at
  6), the swoop E to D at 7. Stage 1 gained a test, from the top of F, and stage 2 one from
  the top of D. The test learned the rule for itself, and to follow the build order: an arc's
  end ring goes on only after the ring under it.
- The user's half-built run (photos of stage 1 and a little more, December 2026) showed two
  things the plan had wrong. The yellow block fills 2 levels, not 1, so the plan's tube on C at
  level 2 had nowhere to go. And the blue dish's spout ring stands a level above its middle
  ring, since the bowl sits on top of the middle ring, so the plan's brown squiggle from D to G
  at level 4 met the dish's spout on G. The user had put an orange straight from D to G at
  level 5 and a lime roundabout from A to D at 6 instead. The run was re-planned from what they
  had built: levels 1 to 3 as built, their two tracks kept, and the routes above reworked so
  all 41 tracks are still used. Andrew's left funnel now takes both blue dishes; the long way
  down and the back-right route end in the front-right dish, down the dark-blue S and the
  bumpy track; the red straight and a pink horseshoe moved to the top of C and F. The page's
  ticks are now kept for the layout they were made on, since the new layout reused the old
  track ids, and the 3D page's labels are off unless asked for.
- The first squiggle, from B to C at level 4, didn't fit as built: the user's photos showed its
  curl end on C, raised on a green tube and an orange straight they had added from B to bridge
  the gap. The step had called it a track with a start end and a finish end, and the 3D page
  had drawn it as a gentle wiggle between its rings, so nothing showed which end was which or
  how far it swings out. The layout didn't change: the squiggle's shape was traced off the
  user's photo, the steps now name its curl end and window end, the 3D page draws the S and
  the window, and the user was sent marked-up pictures of the fix (take off the straight and
  the green tube; curl end on B's tube, window end straight on the dark-blue S's ring on C).
  That fix was half wrong: the green tube on C was needed (next entry).
- Stuck at the tan double dish (December 2026, built to level 7), the user sent photos that
  showed more wrong heights. The orange legs fill 3 levels, not 2, so the user had needed the
  green tube on C to get the squiggle level. The red wheel track steps down a level: on the
  plan's flat heights it only went on backwards, high end on B, so a marble couldn't run from E
  to B. The double dish steps down a level too, and pillars H and I had drifted a third too far
  apart. Checking every piece against the photos and the manual found two more that step down:
  the orange swoop and the yellow spiral. The run was re-planned round what was standing. The
  wheel track turns round, and E, H and I gain tubes; everything else stays, including the lime
  roundabout the user had put from F to I at level 6 (a yellow bumpy track takes its place from
  B to C at level 9). The tower grew from 18 levels to 23. The
  page gained *Square it up*: a loose red straight is a ruler for the gaps between pillars.
- The user then asked whether the second blue dish was being bypassed (December 2026). It was
  worse: the plan stood a tube on the bowl's open hole, so a marble would have circled and stuck.
  The same photos show how the lower bowl works, with the steering wheel on its rim carrying the
  pillar clear of the hole; the steps had wrongly put a tube in that bowl too. There is one
  wheel, so the second bowl needs nothing above it. It swapped places with a red straight: the
  bowl opens the long way down at the very top (24 levels), and the straight runs D to A at
  level 7. Both checks now hold the open-hole rule.
- The tan double dish still wouldn't reach from H to I (24 December 2026). The new photos showed
  why: the lower grey arc's channel runs past its middle ring on the right of the marble's way,
  not through it, and presses on the lower bowl's rim. The orange swoop is alike. Both pages and
  the test now draw and check the real shape. Moving the arc first looked like the fix, but it
  meant taking half the run apart to make one piece reach. Instead nothing solid joins H and I
  any more: I stands a little wide (`STANDS` in both `design.py` and the test), and the jump
  crosses the gap from I into the pink funnel on H. The double dish moved to E and D, straight
  above a red wheel track that already holds them a track's length apart. Everything built up to
  level 9 stays but the double dish and one tube on D (24 levels).
