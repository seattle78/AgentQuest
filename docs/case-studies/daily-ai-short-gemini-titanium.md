# Case study: shipping a daily AI Short through a review gate

**Output:** ["Gemini Titanium: 100+ Zero-Days in 48 Hours"](https://youtube.com/shorts/8XT36vPZ-jU) — published 2026-12-17 on Daily AI Pulse, 43.5 seconds, 1080×1920.

This is one day of a two-Shorts-a-day publishing cadence (a morning AI-news Short and an evening AI-tool Short). The point of the workflow is not that an agent can render a video — it is that nothing ships until it passes the same checks a human editor would run.

## The pipeline

1. **Reference research by views, not subscribers.** The day's format was modeled on the 24 trending AI Shorts tracked that morning (median ~313K views/day, median length ~37s): biggest number first in the opening seconds, huge centered type, fast cuts, voice-synced captions, a loop-back ending.
2. **Topic verification before scripting.** The story — Google DeepMind's Gemini Titanium, 100+ zero-days found by five researchers in 48 hours of early testing, 140 previously unknown Chromium flaws in Chrome's own tests — was checked against two independent sources (9to5Google and WSJ, both Dec 16) before a single line was written. Every number in the script traces to a source linked in the video description.
3. **Script, narration, render.** Five segments, conclusion first, ending on the loop-back line. Narration durations were measured per segment (4.68 / 9.20 / 9.82 / 8.78 / 11.04s) so captions stay voice-synced instead of drifting.
4. **Frame review gate.** Frames from all five segments were eye-checked before upload: hero type fully on-screen, headlines and captions inside margins, no leaked code or filter text, no black frames, audio stream present. The rule is the same one AgentQuest's Approval Gate applies to tool calls — **Blocking / Critical / Major issues must be zero** before anything ships; Minor issues may pass.
5. **Publish checks.** Channel identity verified before upload, title kept under 60 characters, sources and links in the description, copyright and community-guidelines checks clean.

## Why this is the AgentQuest pattern

AgentQuest exists to put a gate between an agent's intent and an irreversible action: safe reads pass silently, releases ask first, credential reads and pipe-to-shell are denied outright (see the demo in the README). A daily publishing cadence is the same shape at a different layer — research and rendering are cheap and reversible, so they run freely; publishing is public and hard to undo, so it waits behind verification and review.

The result is boring in the best way: the video that went out is the video that was checked, with its numbers sourced and its frames inspected — every day, twice a day.
