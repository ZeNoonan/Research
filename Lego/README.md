# Lego: a build for Anna

Work out what Anna could build from the Lego already in the house, then give her
step-by-step instructions in 3D for the one she picks.

**First build: [the honey shop](https://zenoonan.github.io/Research/Lego/honey_shop/)**, 61 pieces
in 27 steps, about an hour, easy to medium. Built with the real bricks on 24 December 2026.
**Extra: [the duck pond](https://zenoonan.github.io/Research/Lego/honey_shop/#pond)** behind the shop,
11 pieces in 7 more steps. Then
[the restaurant](https://zenoonan.github.io/Research/Lego/honey_shop/#restaurant) on a second base
beside it, 17 pieces in 10 steps, and
[the water slide](https://zenoonan.github.io/Research/Lego/honey_shop/#slide), 7 pieces in 6 steps. Last,
[Santa's landing pad](https://zenoonan.github.io/Research/Lego/honey_shop/#santa) on a third base:
a sleigh, a tree, a horse and two elves, 37 pieces in 19 steps.
Then [the bedrooms](https://zenoonan.github.io/Research/Lego/honey_shop/#bedrooms): six rooms on four
6x12 plates along the back of all three bases, 47 pieces in 17 steps.
Last, [the gate](https://zenoonan.github.io/Research/Lego/honey_shop/#gate): walls and fences that leave
the honey shop as the only way in, 16 pieces in 11 steps. The check walks a figure through it. The page works on a phone or tablet: one step at a
time, the pieces for that step, and a model to turn round. It goes live when merged to the
default branch.

## The honey shop

An open-backed shop on the green 16x16 base: orange door, two yellow windows, purple tiled roof
with a beehive, a counter with a honey pot, and a garden with the honey sign.

- `honey_shop/index.html` is the whole thing. The design (every piece, its place and its step) is
  the JSON block with id `model`; there is no build step.
- Extras are more steps in the same `model`. A step with a `part` starts a new part, with its own
  step count, piece list and link (`#pond`).
- `honey_shop/check_design.py` reads the design off the page and checks it against `pieces.csv`:
  no piece we don't have, no two in the same space, every piece clicked onto one below it and
  not blocked from above, and room for the door to open. Run it after any change, then
  `check_design.py --self-test`, which must catch every planted fault.
- Sizes and colours come from the photo of the pieces on the floor. The foot of the honey sign,
  and whether some 2x2s are bricks or plates, were the least certain.

## The plan

1. **Photos**: pictures of the Lego we have (see below).
2. **Piece list**: every piece that can be made out goes into `pieces.csv`, and
   the counts are checked against the real pile.
3. **Options**: a few models that the piece list can make, in the table below.
4. **Anna picks one.**
5. **3D instructions**: a page to follow on a phone or tablet, one step at a time,
   showing the pieces needed for each step and a model that can be turned round.
   It gets an independent check that no step uses a piece we don't have, that no
   two pieces overlap, and that every piece is attached to something.

## Taking the photos

- Spread the pieces out in one layer on a plain sheet or table, not in a heap.
- Sort roughly first: bricks, flat plates, slopes, wheels, and odd bits. By colour
  within each if there's patience for it.
- Take each group from straight above, in good light, with a few dozen pieces per
  photo. Several close photos beat one of everything.
- Put one ordinary 2x4 brick in each photo, for scale.
- Photograph unusual pieces (hinges, windows, Technic, figures) close up.
- If there are sets with a box or booklet, the set number on it is worth more than
  a photo: it gives the full piece list.

The photos are sent in the chat and are not kept here, because this repo is public.

## The piece list

`pieces.csv` has one row per piece type and colour:

| Column | Meaning |
|---|---|
| `part` | Lego part number where known, such as 3001 for a 2x4 brick |
| `name` | Plain name, such as "brick 2x4" |
| `colour` | Colour as you'd say it |
| `count` | How many we have |
| `confidence` | `sure`, `likely` or `guess`, from how clearly the photo shows it |
| `photo` | Which photo it was counted from |
| `notes` | Anything else |

Models are designed from the `sure` and `likely` rows only.

## Other ideas

Ice palace, treehouse with a slide, dragon with a chain tail, castle with a drawbridge, marble
maze, a toilet with a lid that lifts, a working crane, and a treasure box with a secret drawer.

## Castle and towers

A big castle with a slide and a gate that slams, a smaller tower house with a rug that pulls out from under people, and a floating island with a dragon, in
[`secret_tower/`](secret_tower/README.md) ([page](https://zenoonan.github.io/Research/Lego/secret_tower/)).
