# Castle and towers

Three builds for the box of 320 2x4 bricks (HOTUT, eight colours) plus a few plates from the leftovers.

- **Big castle** (324 pieces, 45 steps): the tower house grown, with a wing and a second tower, dressed with
  41 pieces from the leftovers: the ice wall as a gatehouse, a yellow door and a barred gate hung in black
  door frames, shutter windows, arches, slopes, steep spikes, plants. Adds a sliding bookcase over a
  passage into the hiding place, a terrace, a tower with no floor, and a loose wall at its foot.
- **Tower house** (194 pieces, 24 steps): a front door that opens onto a trapdoor, a dungeon whose
  floor is a drawer in the wall, a hiding place with a loose back wall, a lift-off roof and a hollow turret.
- **Floating island** (187 pieces, 22 steps): a rock held up by its own waterfall, 4 studs square. A sea dragon
  winds round the water, goes through the rock and bursts out of the lake with its wings open. The cottage
  slides out to show a cave. (It replaced a glowing stair tower, which is still in the git history.)

The secrets slide or lift. They need no hinges: a few hinge bricks show in the photos, but not clearly
enough to tell whether their halves fit.

`design.py` holds the designs and `shapes.js` draws the pieces that are not plain bricks. After any change to
either or to `template.html`:

    python3 build.py
    python3 check_design.py
    python3 check_design.py --self-test

The check reads `model.json` and never imports `design.py`. It tests that nothing overlaps, every piece
clicks on, each moving part comes out without hitting anything, the drop is clear, the light shaft is
open, and the island balances: at every joint of the waterfall and the neck, the weight above sits over the
studs that hold it. It also walks a standing figure through
every gap. No colour goes over 36 bricks (37 in the castle); about 40 of each is a guess from 320 / 8.

None of them has been built with real bricks yet. The black 6x8 and cream 4x6 plates were counted off a photo. The special pieces were
measured off the photos of the pile: the ice wall (16 wide, 4 deep, 10 bricks tall), the 1x8 white arches
and the door frames (1x4x6) are the ones to try first.
