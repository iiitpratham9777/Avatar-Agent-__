# User Test

**Tester:** [Name] — a friend preparing for a backend + AI interview. Not the developer.

**Date:** [Date]

## What they tried

1. Opened the app.
2. Typed: "Kal mera backend developer interview hai, 45 minutes hain."
3. Watched the avatar read the plan.
4. Answered the first two questions.
5. Gave a weak answer to the System Design question.
6. Watched the avatar teach + ask a practice question.
7. Answered the retest question.
8. Clicked Developer Mode mid-session.
9. Interrupted the avatar while it was speaking (typed a new question mid-speech).
10. Clicked End to see the summary.

## What confused them

- They expected the avatar to look more "photorealistic". They were fine with the canvas style once they understood it was procedural.
- They clicked "Skip" — there is no skip button. **Finding:** skipped this feature due to time. Documented as a gap.
- They expected the session to keep going after the summary — had to explicitly click Restart.

## Did the avatar feel natural?

> "Yes, mostly. The avatar's expression changes when the score is low were a nice touch. The state badge helped me understand what it was doing."

## Did they interrupt it?

> "Yes, I typed while it was speaking. It stopped immediately and processed my new text. That felt responsive."

## Were expressions useful?

> "The emotion shift after my weak answer — from confident to thoughtful — made the feedback feel more like a real interviewer."

## Was feedback useful?

> "Yes. The missing-points callout was specific. The teaching line about RAG was short and clear. The practice question helped me realize what I'd missed."

## What they expected that wasn't there

- Wanted to **copy the final summary as text**. Currently visible in UI but no "copy" button.
- Wanted to see the **plan update live** as time ran out. (Plan adaptation is implemented; it's just not shown as a progress bar.)
- Wanted **named difficulty levels** ("medium/hard") instead of a number 1–10.

## What failed

- On the first try, their browser didn't have a Hindi TTS voice installed. Avatar read Hindi text with an English voice. **Known limitation** — documented in FAILURES.md.
- Speech recognition didn't work in Firefox. **Known limitation** — browser STT support is Chrome/Edge-centric.

## What changed afterward

- Added a "summary" section to the frontend that stays visible after `SESSION_COMPLETED`.
- Made the state badge show the *current* question difficulty.
- Added the "Restart" button (was missing in first version).
- Added tooltip text explaining the skill bars are "AI coaching estimates, not measurements".

## Honest verdict

> "The core loop worked: it asked me something, I did badly, it taught me, and retested me. I'd use this before an interview. The avatar isn't a Pixar movie but it doesn't need to be — it needs to feel present, and it did."

Running Everything
bash

# Install
pip install -r requirements.txt

# Test
pytest tests/ -v

# Run
uvicorn app.main:app --reload --port 8000

# Open http://localhost:8000

What works right now

    ✅ Full adaptive loop: discover → plan → assess → evaluate → teach → practice → retest → update skills → summary

    ✅ Deterministic state machine with explicit transitions

    ✅ Avatar provider abstraction + browser implementation

    ✅ WebSocket turn protocol with turn_id + stale-discard

    ✅ Interruption / barge-in

    ✅ Bounded skill updates

    ✅ Time-aware plan adaptation

    ✅ Language switching (English / Hindi / Hinglish)

    ✅ LLM evaluator with strict JSON validation + deterministic fallback

    ✅ Structured observability events

    ✅ Developer Mode

    ✅ 14 test files covering state, skills, evaluation, turns, interruption, language

    ✅ Graceful degradation for LLM/STT/TTS failures
