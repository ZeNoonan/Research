# Castle and towers

Three builds for the box of 320 2x4 bricks (HOTUT, eight colours) plus a few plates from the leftovers.

- **Big castle** (343 pieces, 46 steps): a fire tower and an ice tower with a gatehouse between them. Trap one:
  pull the rug out through the wall and the visitor drops on to a slide made of five roof slopes and comes out
  at the moat. Trap two: the terrace is a striped carpet, and the portcullis stands on the end of it, so one
  pull from the back drops both. Trap three: the barred gate leads into a tower with no floor. A bookcase, in one
  piece with the wall behind it, hides a passage to the fire tower's back door. (Redesigned on 1 January 2027;
  the version before, 324 pieces, is in the git history.) It uses nothing that is in the village.
- **Tower house** (232 pieces, 29 steps): the hall's striped rug is eight bricks pushed together and laid on
  their side, so it slides. Pull the plate on the outside wall, a stone bench stops the visitor going with
  it, and they drop into a dungeon whose floor is a drawer. The throne lifts off a hatch down to a hiding
  place, with a barred gate and a secret back door. Over the front door is a murder hole, over the back a loo.
  (Redesigned on 1 January 2027; the first version, 194 pieces, is in the git history.) It uses nothing
  that is in the village either.
- **Floating island** (187 pieces, 22 steps): a rock held up by its own waterfall, 4 studs square. A sea dragon
  winds round the water, goes through the rock and bursts out of the lake with its wings open. The cottage
  slides out to show a cave. (It replaced a glowing stair tower, which is still in the git history.)

The secrets slide or lift. Only the doors and gates turn, in their own frames: a few hinge bricks show in
the photos, but not clearly enough to tell whether their halves fit.

`design.py` holds the designs and `shapes.js` draws the pieces that are not plain bricks. After any change to
either or to `template.html`:

    python3 build.py
    python3 check_design.py
    python3 check_design.py --self-test

The check reads `model.json` and never imports `design.py`. It tests that nothing overlaps, every piece
clicks on, and each moving part comes out without hitting anything. It also walks a standing figure through
every door, passage and gate. For the tower house it pulls the rug, checks that the bench stops a figure and
the pit is clear, follows the king through the hatch and out of the back, drops something down both boxes,
and fails if an upright join runs more than three layers up a wall. For the castle it pulls the rug and
follows the slide out to the moat, checks that the carpet carries the portcullis and that both drop cleanly,
looks down the ice tower, and takes the bookcase escape; no join may run more than four layers. For the
island, at every joint of the waterfall and the neck, the weight above sits over the studs that hold it. No
colour goes over 36 bricks (37 in the castle); about 40 of each is a guess from 320 / 8.

None of them has been built with real bricks yet. The black 6x8 and cream 4x6 plates were counted off a
photo. The special pieces were measured off the photos of the pile: the ice wall (16 wide, 4 deep, 10 bricks
tall), the 1x8 white arches and the door frames (1x4x6) are the ones to try first.