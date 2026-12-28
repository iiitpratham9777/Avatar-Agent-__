# Failures Log

Real issues observed during development and how they were addressed.

## 1. Stale avatar responses after interruption

**What happened:** When the user interrupted mid-speech, the in-flight `avatar.speak` message would still arrive at the browser and get spoken after the interruption.

**Initial assumption:** Cancelling the browser TTS would be enough.

**Root cause:** Async orchestration — the LLM/evaluator call returns *after* the interrupt, and the orchestrator was still emitting `avatar.speak` events.

**Fix:**
- Added `turn_id` to every turn.
- Orchestrator checks `is_turn_current(turn_id)` before every `speak`.
- Browser client also discards `avatar.speak` if `turn_id !== activeTurnId`.
- `cancel_turn()` sets `active_turn_id = None`.

**Remaining limitation:** If the LLM call is already in flight when interrupted, it still completes (costs tokens) but its result is discarded.

## 2. LLM returned malformed JSON

**What happened:** Early evaluator prompt returned markdown code fences around JSON, causing `json.loads` to fail.

**Root cause:** Prompt did not explicitly forbid markdown; model added them by habit.

**Fix:**
- Use `response_format: {"type": "json_object"}` on the API call.
- Prompt explicitly says "Return ONLY valid JSON (no markdown, no explanation)".
- Retry policy: up to `max_llm_retries` (default 2).
- Deterministic fallback (`fallback_evaluation`) if all attempts fail.

**Remaining limitation:** Fallback evaluation is heuristic (length-based) — not semantically meaningful.

## 3. Skill estimates swung too much on single answers

**What happened:** A single strong or weak answer moved skill scores by ±0.3, which was unrealistic.

**Root cause:** Unbounded update formula.

**Fix:**
- Bounded delta: `MAX_DELTA = 0.12`.
- Confidence decay: `1 / (1 + 0.25 * observations)` — later observations have less impact.
- Formula centered at score 5.5 (neutral) so mid scores don't move much.

**Remaining limitation:** Still heuristic. With real data you'd fit a proper IRT model.

## 4. Speech recognition fired on silence

**What happened:** Web Speech API sometimes returned empty transcripts.

**Root cause:** Browser STT behavior varies.

**Fix:**
- `app.js` checks `text.trim()` before sending.
- Orchestrator also rejects empty `user.text`.

## 5. State machine allowed illegal transitions during testing

**What happened:** An early orchestrator tried to jump from `SUMMARY` back to `INTERVIEWING` on "restart" without going through `IDLE`.

**Fix:**
- `ALLOWED_TRANSITIONS` is explicit. Illegal transitions raise `InvalidTransition`.
- "Restart" creates a **new session** with fresh state rather than mutating the old one.
- Tests (`test_state_machine.py`) lock this behavior in.

## 6. Avatar spoke before TTS was ready

**What happened:** On some browsers, `speechSynthesis.speak()` is queued; visual "speaking" started before audio.

**Fix:**
- Avatar speaking state is driven by `utter.onstart` (not by the message receipt).
- `avatar.setSpeaking(true)` only fires when audio actually begins.

**Remaining limitation:** Still approximate on some systems. True lip-sync would need phoneme timing from a TTS provider that exposes word/phone boundaries.

## 7. WebSocket reconnect lost in-flight turns

**What happened:** On disconnect, the in-flight turn state was lost.

**Fix:**
- Client auto-reconnects with same `session_id`.
- Server looks up existing session from `SessionStore` by `session_id`.
- `active_turn_id` is reset on reconnect (user can continue from current state).

**Remaining limitation:** If the server restarted, in-memory state is gone. Production requires Redis.

## 8. Hinglish handling

**What happened:** The evaluator prompt received Hinglish answers and sometimes responded in formal English.

**Fix:**
- `detectLang()` in frontend picks `hi-IN` vs `en-IN` for TTS.
- `current_language` in state is respected in prompts.
- Language switch is detected from user text (`"in english"`, `"hindi mein"`).

**Remaining limitation:** TTS voice quality for Hinglish depends entirely on installed voices. The system does not translate; it only preserves style where the underlying provider supports it.
