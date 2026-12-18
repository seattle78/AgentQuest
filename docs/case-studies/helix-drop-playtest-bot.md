# Case study: tuning a game with playtest bots before it ships

**Output:** Helix Drop — a rotating-tower drop game built 2026-12-15 as one
self-contained HTML file (22 KB, no external assets or fonts; everything drawn
in code on canvas, all sound synthesized with WebAudio). The itch.io package
(zip + 1920×1080 cover) is ready; the upload itself is still pending, so this
is a build log, not a launch announcement.

The interesting part of this build is not the game. It is that the first
playable version was unfair in a way no amount of code review would catch —
and a bot found it.

## The fairness problem a bot caught

The mechanic: the ball bounces in place at the front of a tower, and the
player rotates the tower to line up gaps. Fall through 3+ rings without
bouncing and the ball ignites into a fireball that smashes the next ring.

Playtesting bots showed the first physics pass killed even skilled play: the
ball left a gap at full bounce speed and reached the next ring in ~90 ms —
too fast for a human to correct. The game was, in effect, decided by luck at
the exact moment it should reward timing.

The fix was measured, not vibes-based. Gravity, fall cap, ring spacing (80),
red-segment density, and key rotation speed were retuned until a
two-ring-lookahead bot — bounce, line up the drop, break fast falls on safe
segments — beat level 1 on 5/5 seeds. Two fairness rules came out of the same
loop: every 6th ring is a breather with no red segments, and red segments
never spawn inside a gap.

## The review gate

The simulation core is DOM-free with a seeded RNG, exposed for tests; the UI
layer only feeds input and renders. That separation is what makes the gate
possible:

- **Logic tests:** 4,931 checks — generation invariants, bounce/death/gap/
  fireball/finish, menu stability, a 60-second fuzz run with no NaN, and the
  skilled-bot level-1 wins. All passing (re-run 2026-12-17).
- **Render tests:** ~1,000 frames with keyboard and pointer input, failing on
  any exception or NaN canvas call. Passing.
- **Review rule:** the same one AgentQuest's Approval Gate applies to tool
  calls — Blocking / Critical / Major issues must be zero before anything
  ships; Minor issues may pass. Helix Drop cleared that bar on 2026-12-15.

## Why this is the AgentQuest pattern

An agent that writes a game in one pass produces something that runs. Whether
it is *fair*, *stable*, and *shippable* is a different question, and it is
answered the same way AgentQuest answers it for tool calls: put a gate
between intent and the irreversible step, make the gate check things a human
would check, and let the cheap, reversible work (rendering, simulating,
retuning) run freely behind it.

The bot did not make the game good. It made "good" a number the build had to
hit before a human ever saw it.
