# Lego: a build for Anna

Work out what Anna could build from the Lego already in the house, then give her
step-by-step instructions in 3D for the one she picks.

**Status: waiting for photos of the Lego.** Nothing has been designed yet.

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

## The options

To be filled in once the piece list is done.

| Model | Pieces | Steps | Time | Difficulty | Pieces we're short of |
|---|---|---|---|---|---|

Steps, time and difficulty are estimates until a model is fully designed.
**Difficulty** is easy (stacking bricks), medium (some small pieces or overhangs) or
hard (moving parts, or building sideways).
