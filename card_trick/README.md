# The 21 card trick

An eight-step picture guide to the three-pile card trick, made for a child to follow on a phone.
Tap a card, press Next, and watch it move to 11th place over three deals.

Open: <https://zenoonan.github.io/Research/card_trick/>

`index.html` is the whole page: no build step and nothing loaded from elsewhere.

**Why it works:** counting places from 0, a card at place `p` is at place `p // 3` in its pile.
With 7 cards stacked above that pile, it moves to `7 + p // 3`. Three rounds of that take every
place from 0 to 20 to place 10, which is the 11th card.
