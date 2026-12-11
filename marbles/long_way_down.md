# The Long Way Down: build guide

A marble run for the Smyths **Electronic Marble Run, 310 pieces** (product 242702), built
without the motor lift. One marble starts at the top of a four-pillar tower and goes round
and round it, through every special piece in the set, before landing in a catch dish:

> paddle wheel and funnel → yellow spiral → blue dish → jump chute and funnel →
> figure-8 → brown squiggles → tan double dish → second blue dish → two red paddle wheels →
> catch dish

That is 24 pieces in a row and roughly six laps of the tower. Next to it stands a
little tower, with its own paddle wheel, built from most of what's left. Between the
two towers they use about 76 of the roughly 80 tubes and all but 11 of the other pieces.
The spare pieces go in a free-play box (see the end).

You build from the **bottom up**, in 9 stages. After each stage you drop a marble in at the
top of what you've built, and it has to run all the way down to the catch dish. If it
doesn't, the problem is in the part you just built, so it's easy to find.

---

## Before you start: three ideas that make everything else easy

**1. Levels.** Every pillar is a stack of things, one on top of another. Each tube is one
level, and so is the ring at the end of a track piece, which stacks into the pillar like a
tube. So "A: 2 tubes, then the start end of the orange straight" means: on pillar A, stack
2 tubes, then slot the orange straight's ring on top of them.

**2. Start end and finish end.** Every track has a ring at each end. The marble drops down
inside a pillar until it hits a track's **start end**, which turns it out sideways along
the track. At the far end it drops through the **finish end** into the next pillar and
falls until it hits the next start end below. Look into the two rings of a track: the
start end has a floor or ramp inside it, and the finish end is open all the way through.
*(This is my reading of the manual's arrows. Check it on the first piece in Stage 1.)*

**3. On every pillar, the finish end sits directly on top of the start end it feeds.** The
marble arrives, drops one level, and leaves again. That's why the stacks below go "start
end, finish end, start end, finish end" with a couple of tubes in between.

### Guesses (check these as you go)

- **One level = one tube = one track ring.** If track rings turn out thinner than tubes,
  the first sign is a track that tilts in Stage 1. If that happens, stop and ask Claude to
  recalculate. The counts all come from `plan.py` in this folder.
- **Every track piece reaches between two neighbouring pillars**, so the four pillars stay
  in the same square all the way up. The manual uses the same gaps for straights, S pieces,
  curves and dishes, but if a piece doesn't reach, nudge the pillar until it does.
- **The yellow spiral and the blue dishes hang out to the side** of the pillar they sit on,
  and a neighbouring pillar may need nudging out a little to clear them.
- **The orange caps**, as in the manual's last picture, are places to drop marbles in.

---

## Stage 0: sort the pieces and lay out the bases

**Put away (not used):** the motor box (tan block with the red gear), the red gear, the 84
chain links, the 14 red chain buckets, the green arch (manual step 31), and the lilac track
with the red flower (step 28).

**Count the tubes.** You need **76** (61 for the big tower, 15 for the little one). Colours don't
matter. If you have fewer than 76, build the big tower first, and the little tower can lose
its top stage.

**Lay out the bases** on the table. Each tower is a square of four pillars:

```
                 BACK OF TABLE

     A  dark blue cone ──── B  dark blue cone        G  orange block ──── H  red disc
            │                     │                        │                  │
     D  green disc  ─────── E  TAN CATCH DISH        K  pink legs ─────── J  TAN CATCH DISH
                                (finish)                                     (finish)

                 FRONT (the side you build from)
         BIG TOWER (left half)                       LITTLE TOWER (right half)
```

- The two tan sunburst dishes are the catch dishes. Their socket is at the edge, so turn
  each dish so the bowl sticks **out to the front**, where you can see marbles land.
- Put the two dark blue cones (the widest bases) under A and B. They're the tallest pillars.
- Don't fix the spacing yet. Stage 1 sets it, because the track pieces decide how far apart
  the pillars go.
- Leave about a hand's width of space around the big tower. The spiral, dishes and jump
  chute all stick out.
- The pink legs are two halves that clip together into one stand (manual step 3).

**Which way pieces curve.** The marble goes round the tower **clockwise** when you look
down from above: A → B → E → D → A. When a piece bulges or loops (figure-8, brown
squiggle, pink half-circle, purple curl), point the bulge **outwards**, away from the
middle of the square, so it can't hit the pieces above and below.

---

## Stage 1: the bottom lap and the catch dish (big tower)

**New pieces** (numbered in the order the marble meets them, #1 at the very top):

| # | Piece | Start end on | Finish end on |
|---|---|---|---|
| 23 | Orange straight 2 | A | B |
| 24 | Red paddle track 1 + yellow paddle wheel (wheel clicks into the middle, manual step 3) | B | E |

**Stack, bottom to top:**

- **A:** 2 tubes → #23 start end
- **B:** 1 tube → #24 start end → #23 finish end
- **E** (tan dish): 1 tube → #24 finish end

**Test 1.** Drop a marble into the top of **A**.
It should roll along the orange straight into B, drop one level, roll through the red
paddle track (the wheel spins), drop into E and roll out into the catch dish.

If it doesn't:
- **The marble falls straight through A to the base.** #23 is the wrong way round: swap it
  end for end. This also tells you which ring is the start end on every piece.
- **The orange straight tilts.** The ring-equals-a-tube guess is off. Stop and ask Claude to
  recalculate before building higher.
- **The marble stops in B.** #24 is the wrong way round.
- **The marble stops at the bottom of E.** The tube on the tan dish isn't pushed fully into
  the socket, or the dish is turned so its opening faces away.
- **The wheel doesn't spin.** Flick it with a finger. It should turn freely in its slot.

Tubes used so far: **4**.

---

## Stage 2: second lap, first paddle wheel (big tower)

| # | Piece | Start end on | Finish end on |
|---|---|---|---|
| 19 | Red straight 2 | A | B |
| 20 | Brown squiggle 2 | B | E |
| 21 | Red paddle track 2 + yellow paddle wheel | E | D |
| 22 | Lime S 2 | D | A |

**Stack, carrying on up each pillar:**

- **A:** #22 finish end → 2 tubes → #19 start end
- **B:** 2 tubes → #20 start end → #19 finish end
- **D** (green disc, first time used): 3 tubes → #22 start end → #21 finish end
- **E:** 2 tubes → #21 start end → #20 finish end

**Test 2.** Drop a marble into the top of **A**.
Red straight → brown squiggle (it wiggles) → red paddle wheel spins → lime S → back into A
→ the whole of lap 1 → catch dish. You've now seen both paddle wheels.

If it doesn't:
- **The marble goes into a pillar and comes out at the wrong track.** Count the levels on
  that pillar again. One extra tube moves everything above it up by one.
- **The marble stops on the brown squiggle.** It needs to sit level. Press both rings fully
  down, and check that its bulge points outwards.
- **The marble drops into D but doesn't come out onto the lime S.** #22 is the wrong way round.

Tubes used so far: **13**.

---

## Stage 3: tan double dish and blue dish 2 (big tower)

| # | Piece | Start end on | Finish end on |
|---|---|---|---|
| 15 | Tan double dish | A | B |
| 16 | Dark blue S 2 | B | E |
| 17 | Light blue dish 2 + orange spoke ring | E (the ring on the dish's arm) | D (the hole in the middle) |
| 18 | Green crank 1 | D | A |

- **Blue dish:** clip the orange spoke ring onto the dish first (manual step 13 inset). The
  arm ring goes on E and the hole in the middle sits on top of D, so the dish hangs out
  over the **front-left** corner.
- **Tan double dish:** the two saucers hang out over the **back**, between A and B. *(Guess:
  I can't tell from the manual which saucer the marble enters first. If it stops, turn the
  piece round.)*

**Stack:**

- **A:** #18 finish end → 2 tubes → #15 start end
- **B:** 2 tubes → #16 start end → #15 finish end
- **D:** 2 tubes → #18 start end → #17 finish end (the dish's middle)
- **E:** 2 tubes → #17 start end (the dish's arm) → #16 finish end

**Test 3.** Drop a marble into the top of **A**.
It should circle the tan saucers, cross on the dark blue S, swirl round the blue dish and
drop through its middle into D, then take the green crank and run the two laps below.

If it doesn't:
- **The marble sits in the blue dish and won't go down.** The dish is tilted. Check that both
  its rings are pushed fully home, and that the middle hole is right over D.
- **The marble flies off the dish.** It's coming in too fast or the spoke ring is loose.
  Reseat the spoke ring.
- **The marble stays in the tan double dish.** Turn the double dish end for end.
- **The dish hits pillar A.** Slide D a little further out to the front.

Tubes used so far: **21**.

---

## Stage 4: the zigzag lap (big tower)

| # | Piece | Start end on | Finish end on |
|---|---|---|---|
| 11 | Green comb 1 (bumpy ramp) | A | B |
| 12 | Brown squiggle 1 | B | E |
| 13 | Yellow S 1 | E | D |
| 14 | Pink half-circle 1 | D | A |

**Stack:**

- **A:** #14 finish end → 2 tubes → #11 start end
- **B:** 2 tubes → #12 start end → #11 finish end
- **D:** 2 tubes → #14 start end → #13 finish end
- **E:** 2 tubes → #13 start end → #12 finish end

**Test 4.** Drop a marble into the top of **A**.
It should rattle down the bumpy green comb, wiggle through the brown squiggle, take the
yellow S, swing round the pink half-circle, and carry on through everything below. Now's a
good time to time it with a phone stopwatch, and again at the end.

If it doesn't:
- **The marble stops on the green comb.** The bumps slow it down a lot. Make sure the comb's
  start end is on A, and that the comb isn't sloping uphill.
- **The pink half-circle hits the blue dish below.** Point the pink curve outwards, to the
  left of the tower.

Tubes used so far: **29**.

---

## Stage 5: figure-8 and the jump chute (big tower)

| # | Piece | Start end on | Finish end on |
|---|---|---|---|
| 8 | Purple jump chute → lilac flower funnel 2 on white two-cup track 2 | E (chute) | E (white track's ring) |
| 9 | Lime S 1 | E | D |
| 10 | Light blue figure-8 1 | D | A |

**The jump:** the jump chute's ring goes on E. It throws the marble out to the **front** of
E, and the marble lands in a lilac flower funnel. The funnel sits on the cup end of a white
two-cup track, and the white track's other end (its ring) goes on E **3 levels lower**. So
the marble flies out of E and comes back into E further down. This is the manual's ski jump
(step 22), and its inset shows how to aim it.

**Stack:**

- **A:** #10 finish end
- **D:** 2 tubes → #10 start end → #9 finish end
- **E:** 2 tubes → #9 start end → white two-cup 2's ring (cup and lilac funnel pointing out
  to the front) → 2 tubes → jump chute ring (chute pointing out to the front, over the funnel)

**Test 5.** Drop a marble into the top of **E**.
It should shoot off the jump chute, land in the lilac funnel, roll along the white track
back into E, take the lime S to D, loop through the figure-8 into A, and carry on down.

If it doesn't:
- **The marble overshoots the funnel.** Turn the chute a little to one side, or turn the
  white track round on E so the funnel sits further out. Line them up like the manual's
  ✓ picture in step 22.
- **The marble falls short.** Move the funnel closer in by turning the white track on E.
- **The marble comes out of the funnel but stops on the white track.** The white track's ring
  is the finish end here, so the cup end is the start. Turn the track over if it's upside down.
- **The marble takes the figure-8 the wrong way and stops.** Swap the figure-8 end for end.

Tubes used so far: **35**.

---

## Stage 6: blue dish 1 and the long climb (big tower)

This stage needs the most tubes, because pillars A, B and D have to climb past the jump
chute.

| # | Piece | Start end on | Finish end on |
|---|---|---|---|
| 3 | Orange straight 1 | B | E |
| 4 | Light blue dish 1 + orange spoke ring | E (arm) | D (middle) |
| 5 | Dark blue S 1 | D | A |
| 6 | Red straight 1 | A | B |
| 7 | Purple curl 1 | B | E |

**Stack:**

- **A:** 6 tubes → #6 start end → #5 finish end
- **B:** 6 tubes → #7 start end → #6 finish end → 2 tubes → #3 start end
- **D:** 6 tubes → #5 start end → #4 finish end (dish's middle, **top of D**, nothing more
  goes on D)
- **E:** #7 finish end → 2 tubes → #4 start end (dish's arm) → #3 finish end (**top of E**)

Blue dish 1 hangs out over the front-left, like blue dish 2 below it.

**Test 6.** Drop a marble into the top of **B**.
Orange straight → blue dish 1 swirls and drops into D → dark blue S → red straight → purple
curl → the jump → and all the way down.

If it doesn't:
- **The purple curl dumps the marble.** The curl's loop should point outwards (to the
  right of the tower), and its start end goes on B. Try it the other way round.
- **The tower wobbles.** Press every ring down firmly. If it still rocks, check that the
  four bases sit flat and the pillars are straight up.

Tubes used so far: **57**.

---

## Stage 7: the top: paddle wheel, funnel and yellow spiral (big tower)

| # | Piece | Start end on | Finish end on |
|---|---|---|---|
| 1 | Purple paddle holder 1 + yellow paddle wheel → lilac flower funnel 1 on white two-cup track 1 | A (holder) | A (white track's ring) |
| 2 | Yellow spiral | A (ring on the spiral's outer arm) | B (ring in the middle) |
| — | Lime cone funnel 1 (the start) | on top of A | |

**How the top works** (manual step 23 shows the same pairing): the marble drops out of the
lime funnel into the paddle holder. It spins the wheel and falls off the end into a lilac
flower funnel, which sits on the cup of a white two-cup track. The white track brings it
back into A, and A feeds the spiral. Point the paddle holder and the funnel **out to the
left** of A, so they stay clear of the spiral, which hangs out over the back-right around B.

**Stack:**

- **A:** 2 tubes → #2 start end (spiral's outer arm) → white two-cup 1's ring (cup and lilac
  funnel pointing left) → 2 tubes → paddle holder ring (holder pointing left, over the
  funnel) → lime cone funnel on top
- **B:** #2 finish end (the spiral's middle, **top of B**)

**Test 7: the full run.** Drop a marble into the lime funnel on top of **A**.
It should go: paddle wheel → lilac funnel → spiral (round and round) → orange straight →
blue dish → … → jump → … → tan double dish → blue dish 2 → … → two red paddle wheels →
catch dish.

If it doesn't:
- **The marble misses the lilac funnel.** Turn the white track on A until the funnel is right
  under the end of the paddle holder.
- **The spiral catches on pillar E.** E is one gap away from the spiral's middle, so nudge E
  slightly forward. Every piece between B and E has a little give.
- **The marble leaves the spiral early.** The spiral is tilted. Make sure both of its rings
  are fully down, and that its middle sits square on B.

Tubes used so far: **61**. **Time it!** Then try to make it slower (ideas at the end).

---

## The little tower (Stages 8 and 9)

A small four-pillar tower on the right half of the table. It's short enough for small hands to
reach, and has its own paddle wheel and catch dish. The marble goes round it clockwise:
G → H → J → K → G.

### Stage 8: the bottom of the little tower

| # | Piece | Start end on | Finish end on |
|---|---|---|---|
| 4 | Pink half-circle 2 | J | K |
| 5 | Green comb 2 | K | G |
| 6 | Yellow S 2 | G | H |
| 7 | Purple curl 2 | H | J |

**Stack:**

- **G** (orange block): 2 tubes → #6 start end → #5 finish end
- **H** (red disc): 1 tube → #7 start end → #6 finish end
- **J** (tan dish 2, the finish): 1 tube → #7 finish end → 2 tubes → #4 start end
- **K** (pink legs): 3 tubes → #5 start end → #4 finish end → **orange cap on top** (the short
  start)

*(Guess: the pink-leg stand may be taller than one tube. If #5 tilts, take a tube out of K.)*

**Test 8.** Drop a marble into the top of **J**, then into the orange cap on **K**.
Both should run round to the tan dish at J.

### Stage 9: the top of the little tower

| # | Piece | Start end on | Finish end on |
|---|---|---|---|
| 1 | Purple paddle holder 2 + yellow paddle wheel → lime cone funnel 2 on white two-cup track 3 | G (holder) | G (white track's ring) |
| 2 | Light blue figure-8 2 | G | H |
| 3 | Dark blue S 3 | H | J |

**Stack:**

- **G:** 2 tubes → #2 start end → white two-cup 3's ring (cup pointing out the back, lime
  cone funnel on the cup) → 2 tubes → paddle holder ring (pointing out the back, over the
  funnel) → **orange cap on top** (the long start)
- **H:** 2 tubes → #3 start end → #2 finish end
- **J:** #3 finish end

*(Guess: the lime cone funnel may need a short tube under it to fit the white track's cup,
as it sits on an orange tube in manual step 27. If you use one, take one tube out of G
between the white track and the paddle holder.)*

**Test 9.** Drop a marble into the orange cap on top of **G**.
Paddle wheel → lime funnel → figure-8 → dark blue S → pink half-circle → green comb → yellow
S → purple curl → tan dish.

Tubes used: **15** (76 in total).

---

## The free-play box (the spare pieces)

These didn't fit, because each piece in the run costs one level of height, and the tubes
run out. They're good for building your own bits with:

- orange swoops × 3, grey arcs × 2 (the drop pieces), and the orange leg stand. The manual's
  step 6 shows the swoop going from the orange legs down to a catch dish.
- green crank 2, lime S 3, red straight 3, orange straight 3, pink half-circle 3
- any tubes left over (about 4)

If you find more tubes than 80, Claude can extend either tower with these.

## Making it slower

- Swap a straight for a green comb (the bumps slow the marble down).
- Use a heavier marble. The glass ones roll differently from the plastic ones.
- Time each stage's test as you go, so you can see which pieces add the most time.

## Pillar cheat sheet (big tower, bottom to top)

Each line is a pillar from the table upwards. "T" is a tube, "#n s" is the start end of
piece n, and "#n f" is its finish end.

- **A** (blue cone): T T #23s #22f T T #19s #18f T T #15s #14f T T #11s #10f T T T T T T #6s #5f T T #2s #1f(white track) T T #1s(holder) + lime funnel
- **B** (blue cone): T #24s #23f T T #20s #19f T T #16s #15f T T #12s #11f T T T T T T #7s #6f T T #3s #2f(spiral middle)
- **D** (green disc): T T T #22s #21f T T #18s #17f(dish 2) T T #14s #13f T T #10s #9f T T T T T T #5s #4f(dish 1)
- **E** (tan dish): T #24f T T #21s #20f T T #17s(dish 2 arm) #16f T T #13s #12f T T #9s #8f(white track) T T #8s(jump chute) #7f T T #4s(dish 1 arm) #3f

Source: the set's picture manual (12 pages, 32 steps). The counts come from `plan.py`.
