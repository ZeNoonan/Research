# Two towers

Two builds for the box of 320 2x4 bricks (HOTUT, eight colours) plus a few plates from the leftovers.

- **Tower house** (194 pieces, 24 steps): a front door that opens onto a trapdoor, a dungeon whose
  floor is a drawer in the wall, a hiding place with a loose back wall, a lift-off roof and a hollow turret.
- **Glowing tower** (149 pieces, 27 steps): a stair winding round a hollow shaft up to a clear blue room.
  It has no base, so it stands over a light.

The secrets slide or lift. They need no hinges: a few hinge bricks show in the photos, but not clearly
enough to tell whether their halves fit.

`design.py` holds both designs. After any change to it or `template.html`:

    python3 build.py
    python3 check_design.py
    python3 check_design.py --self-test

The check reads `model.json` and never imports `design.py`. It tests that nothing overlaps, every piece
clicks on, each moving part comes out without hitting anything, the drop is clear, the light shaft is
open and no stair is loose. No colour goes over 36 bricks; about 40 of each is a guess from 320 / 8.

Neither tower has been built with real bricks yet. The black 6x8 and cream 4x6 plates were counted off a photo.
