import pytest
from app.state.models import SessionState, AgentState
from app.state.machine import StateMachine
from app.state.transitions import can_transition, InvalidTransition


def make_session():
    return SessionState(session_id="test-1")


def test_valid_transition():
    s = make_session()
    sm = StateMachine(s)
    sm.transition(AgentState.DISCOVERY)
    assert s.state == AgentState.DISCOVERY


def test_invalid_transition_raises():
    s = make_session()
    sm = StateMachine(s)
    with pytest.raises(InvalidTransition):
        sm.transition(AgentState.SUMMARY)


def test_state_version_increments():
    s = make_session()
    sm = StateMachine(s)
    v0 = s.state_version
    sm.transition(AgentState.DISCOVERY)
    assert s.state_version == v0 + 1


def test_idle_to_discovery_allowed():
    assert can_transition(AgentState.IDLE, AgentState.DISCOVERY)


def test_summary_to_interviewing_blocked():
    assert not can_transition(AgentState.SUMMARY, AgentState.INTERVIEWING)
