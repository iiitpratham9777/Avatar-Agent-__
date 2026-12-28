# CampusOps — Adaptive AI Avatar Interview Coach

CampusOps is not a talking chatbot. It is an **adaptive interview coach** with an avatar interface.

The avatar is the presentation layer. The Agent Engine is the decision-making layer. The State Machine is the source of truth.

## What it does

ASSESS → EVALUATE → WEAKNESS → TEACH → PRACTICE → RETEST → UPDATE SKILLS → ADAPT → REPEAT
text


The system:

1. Discovers role, time, and experience in 1–2 turns
2. Builds a time-aware preparation plan
3. Asks adaptive questions (difficulty, topic, project-specific)
4. Evaluates answers (structured, LLM + deterministic fallback)
5. Teaches missing concepts
6. Asks a practice question
7. Retests
8. Updates bounded skill estimates
9. Adapts the next question and plan
10. Produces a readiness summary

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure (optional — works without LLM via deterministic fallback)
cp .env.example .env
# Edit .env to add LLM_API_KEY

# 3. Run
uvicorn app.main:app --reload --port 8000

# 4. Open
# http://localhost:8000

Architecture
text

User/Browser
    ↓ WebSocket
Avatar UI (Canvas + TTS + STT + Interrupt)
    ↓
BrowserAvatarProvider (implements AvatarProvider ABC)
    ↓
Orchestrator (owns state machine)
    ├── Planner
    ├── Interviewer
    └── Evaluator (LLM + fallback)
    ↓
Tools (planning / questions / evaluation / skills / summary)
    ↓
State + Memory (in-memory SessionStore)

Key design decisions

    Deterministic orchestration. Python owns state. LLM returns actions that are validated before transition.

    Provider abstraction. AvatarProvider ABC — swap browser provider for a third-party API without changing the engine.

    Typed boundaries. Every cross-module boundary uses Pydantic models.

    Turn ownership. Every turn has a turn_id. Stale async results are discarded.

    Bounded skill updates. Estimates never swing unrealistically.

    Graceful degradation. LLM failure → deterministic evaluator. TTS failure → text fallback. STT failure → text input.

Controls

    Send / Enter — submit text

    🎤 — voice input (browser Web Speech API)

    Pause / Resume — pause session

    Interrupt — barge-in (cancels current avatar speech + turn)

    End — generate readiness summary

    Restart — new session

    Developer Mode — see state, skills, events, latencies

Tests
bash

pytest tests/ -v

All tests use mocked providers — no live external APIs required.
Project Structure
text

app/
├── main.py                 FastAPI + static frontend mount
├── config.py               Settings
├── api/                    REST + WebSocket
├── agents/                 Orchestrator, Planner, Interviewer, Evaluator
├── avatar/                 Provider abstraction + event helpers
├── state/                  Session state, machine, transitions
├── tools/                  Pure functions (planning, questions, skills, summary)
├── memory/                 Session store + compact context builder
├── models/                 Pydantic models
└── observability/          Structured event logger

frontend/
├── index.html
├── app.js                  WS client + TTS + STT + interrupt
├── avatar.js               Canvas avatar renderer (state → visuals)
└── styles.css

tests/                      14+ unit tests covering state, skills, eval, turns

Documentation

    docs/ARCHITECTURE.md

    docs/DEMO_SCRIPT.md

    FAILURES.md

    USER_TEST.md

Honest Limitations

See FAILURES.md for what was actually observed and fixed, and what remains limited:

    Canvas avatar is a procedural stand-in, not a 3D face. Lip sync is approximate (mouth opens while TTS speaks, driven by timing, not phonemes).

    STT uses browser Web Speech API — quality varies by browser and OS.

    TTS uses browser speechSynthesis — voice selection depends on installed system voices.

    LLM evaluation is bounded by prompt + validation. If no API key is set, falls back to deterministic heuristic evaluator.

    In-memory session store — restarting the server drops sessions. Production requires Redis.

Why this use case?

Interview preparation is conversational and hard to practice alone. A chatbot answers questions; CampusOps assesses, diagnoses, teaches, retests, and adapts.
text


---

## `docs/ARCHITECTURE.md`

```markdown
# CampusOps Architecture

## Full Diagram

```mermaid
flowchart TD
    U[User / Browser] -->|WebSocket| WS[FastAPI WebSocket]
    WS --> ORCH[Orchestrator]

    ORCH --> SM[State Machine]
    ORCH --> PLAN[Planner Agent]
    ORCH --> INT[Interviewer Agent]
    ORCH --> EVAL[Evaluator Agent]

    PLAN --> T_PLAN[tools/planning]
    INT --> T_Q[tools/questions]
    EVAL --> T_EVAL[tools/evaluation]
    ORCH --> T_SKILL[tools/skills]
    ORCH --> T_SUM[tools/summary]

    ORCH --> MEM[SessionStore + Context]
    ORCH --> LOG[EventLogger]

    ORCH --> AVA[AvatarProvider ABC]
    AVA --> BROWSER[BrowserAvatarProvider]
    BROWSER -->|events| WS
    WS -->|avatar.state/speak/expression| UI[Avatar UI]
    UI --> CANVAS[Canvas Renderer]
    UI --> TTS[Browser TTS]
    UI --> STT[Browser STT]

Layers
1. Frontend

    index.html, styles.css — layout

    avatar.js — procedural canvas renderer. Explicit state → visual mapping.

    app.js — WebSocket client, TTS via speechSynthesis, STT via webkitSpeechRecognition, interrupt logic, dev panel.

2. Avatar Layer

    AvatarProvider (ABC) — the only interface the engine knows.

    BrowserAvatarProvider — forwards events over WebSocket.

    Events: avatar.state, avatar.speak, avatar.stop, avatar.expression, avatar.gesture, avatar.ready, avatar.error.

3. Interaction Layer

    WebSocket route (app/api/websocket.py).

    Message types: user.text, user.interrupt, user.pause, user.resume, user.end, user.restart, dev.get_state, dev.get_events.

    Turn ownership: turn_id per user input; stale responses discarded.

4. Orchestrator

    The only component that mutates state.

    Routes by current state.

    Calls agents, validates results, applies bounded updates.

    Emits observability events + avatar events.

5. State Machine

    AgentState enum, ALLOWED_TRANSITIONS dict.

    StateMachine.transition() raises InvalidTransition on illegal moves.

    state_version incremented on every transition.

6. Agents

    Planner — deterministic plan generation + time-aware adaptation.

    Interviewer — adaptive topic/difficulty selection, project-aware questions.

    Evaluator — LLM with strict JSON validation + deterministic fallback.

7. Tools

Pure functions. No side effects. Easy to test.

    planning — plan generation

    questions — topic selection, difficulty, curated bank

    evaluation — validation + fallback

    skills — bounded updates + classification

    summary — readiness report

8. Memory

    SessionStore — in-memory dict with TTL.

    build_context() — compact structured context (never dumps whole resume).

    Two levels: short-term (current Q/A) + session (skills, weak topics, history).

9. Observability

    EventLogger — append-only structured events per session.

    19 event types covering the full lifecycle.

    Developer Mode exposes state, skills, latencies, event count.

Failure handling
Component	Failure	Behavior
LLM	Timeout / invalid JSON	Deterministic fallback evaluator
STT	Browser unsupported	Show message, text input available
TTS	Browser unsupported	Text response only (still visible)
Avatar	WebSocket disconnect	Auto-reconnect with backoff
Session	Server restart	In-memory store lost (documented)
Scaling to 1,000 concurrent users

The demo uses in-memory state + single-process WebSocket. For production:
text

Load Balancer
    ↓
Stateless API instances (N pods)
    ↓
WebSocket Gateway (sticky sessions or pub/sub)
    ↓
Redis (session store + pub/sub)
    ↓
Agent Orchestrator (stateless workers)
    ↓
LLM / STT / TTS / Avatar providers

Key considerations:

    Session persistence: move SessionStore to Redis. TTL 1 hour.

    WebSocket fan-out: Redis pub/sub or a dedicated WS gateway (e.g. Socket.IO with Redis adapter).

    Orchestrator statelessness: state lives in Redis, not in process memory. Any worker can handle any turn.

    Provider rate limits: queue LLM calls, add retry/backoff, cache evaluator responses by (question, answer) hash.

    Reconnection: client reconnects with same session_id, reloads state from store.

    Backpressure: bounded queues per session; reject new turns if queue full.

    Cost: only call LLM when needed; deterministic fallbacks for common paths.

    Observability: structured logs → OpenTelemetry → central collector.

text


---

## `docs/DEMO_SCRIPT.md`

```markdown
# CampusOps Demo Script (3–5 minutes)

## 0:00–0:30 — Hook

Open http://localhost:8000.

> "CampusOps is an adaptive AI interview coach. Not a chatbot. It assesses, teaches, retests, and adapts."

Point to the avatar + state badge. It's in IDLE. The avatar is breathing.

## 0:30–1:00 — Discovery

Wait for the avatar to greet. Type:

> "Mera kal AI Engineer interview hai aur mere paas 60 minutes hain."

Avatar parses role + time. Transitions IDLE → DISCOVERY → PLANNING → READY.

## 1:00–1:30 — Personalized Plan

Avatar speaks the plan:

> "Here's your 60-minute plan. 10 minutes on System Design. 10 minutes on LLMs…"

Skill bars appear in the right panel.

## 1:30–2:00 — Project-Specific Question

Avatar asks:

> "Your project 'AI Video Assistant' uses RAG. Why did you choose this approach?"

## 2:00–2:20 — Weak Answer

Type a deliberately shallow answer:

> "I used RAG because it's good."

State badge → EVALUATING. Avatar emotion shifts to THOUGHTFUL → SUPPORTIVE.

## 2:20–2:40 — Evaluator Diagnoses

Avatar responds:

> "Good: you identified the technique. Could improve: you didn't explain retrieval quality."

State → TEACHING. Avatar state badge changes color.

## 2:40–3:00 — Teaching

Avatar speaks the key concept:

> "RAG retrieves relevant chunks, then augments the prompt, then generates."

## 3:00–3:20 — Practice

Avatar asks a practice question (easier). State → PRACTICING.

## 3:20–3:40 — Retest

Type a better answer. State → EVALUATING → INTERVIEWING.

Watch the skill bar for RAG update — you can see the bounded delta in Developer Mode.

## 3:40–4:10 — Adaptive Plan

Click Developer Mode (top right). See:
- `state` — INTERVIEWING
- `state_version` — incremented
- `skills` — updated
- `avg_turn_latency_ms` — real measured number
- `events` — full timeline of what happened

## 4:10–4:30 — Interruption

While the avatar is speaking, click **Interrupt** (or start typing). TTS stops immediately. Turn is cancelled. State is not corrupted.

## 4:30–5:00 — Honest Close

> "The hardest part was synchronizing async avatar events with deterministic state while supporting interruption and adaptive evaluation."

> "Two real limitations: the canvas avatar is procedural, not photorealistic — lip sync is approximate. And the session store is in-memory; production needs Redis."

> "With another week I'd add: real-time streaming TTS, phoneme-level lip sync, persistent sessions, and LLM-driven plan refinement with validation."

## Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Open `http://127.0.0.1:8000`.

The project runs without an LLM API key by using the deterministic evaluator fallback. Browser speech recognition/speech synthesis are optional; text input always remains available.
