from __future__ import annotations
from app.state.models import AgentState

# Allowed deterministic transitions.
ALLOWED_TRANSITIONS: dict[AgentState, set[AgentState]] = {
    AgentState.IDLE: {AgentState.DISCOVERY, AgentState.ERROR},
    AgentState.DISCOVERY: {AgentState.PLANNING, AgentState.DISCOVERY, AgentState.ERROR},
    AgentState.PLANNING: {AgentState.READY, AgentState.ERROR},
    AgentState.READY: {AgentState.INTERVIEWING, AgentState.SUMMARY, AgentState.ERROR},
    AgentState.INTERVIEWING: {
        AgentState.EVALUATING,
        AgentState.INTERVIEWING,
        AgentState.SUMMARY,
        AgentState.PAUSED,
        AgentState.ERROR,
    },
    AgentState.EVALUATING: {
        AgentState.INTERVIEWING,
        AgentState.TEACHING,
        AgentState.PRACTICING,
        AgentState.RETESTING,
        AgentState.SUMMARY,
        AgentState.ERROR,
    },
    AgentState.TEACHING: {AgentState.PRACTICING, AgentState.INTERVIEWING, AgentState.SUMMARY, AgentState.ERROR},
    AgentState.PRACTICING: {AgentState.RETESTING, AgentState.EVALUATING, AgentState.SUMMARY, AgentState.ERROR},
    AgentState.RETESTING: {AgentState.EVALUATING, AgentState.INTERVIEWING, AgentState.SUMMARY, AgentState.ERROR},
    AgentState.SUMMARY: {AgentState.IDLE, AgentState.ERROR},
    AgentState.PAUSED: {AgentState.INTERVIEWING, AgentState.READY, AgentState.SUMMARY, AgentState.ERROR},
    AgentState.ERROR: {AgentState.IDLE, AgentState.INTERVIEWING},
}


class InvalidTransition(Exception):
    pass


def can_transition(current: AgentState, target: AgentState) -> bool:
    return target in ALLOWED_TRANSITIONS.get(current, set())
