"""Unit and integration tests for AgentReplay."""

from pathlib import Path

import pytest

from agentreplay import (
    EventKind,
    Recorder,
    ReplayEngine,
    ReplayMismatchError,
    TraceStore,
    diff_traces,
)


def test_record_redact_persist_and_replay(tmp_path: Path) -> None:
    rec = Recorder("run-1", "agent-a")
    rec.record_reasoning("think", prompt="hello", thought="call fetch")

    live_calls = 0

    def fetch(url: str, *, api_key: str = "") -> dict[str, str]:
        nonlocal live_calls
        live_calls += 1
        return {"url": url, "status": "200"}

    res = rec.call_tool("fetch", fetch, "https://example.com", api_key="secret-123")
    assert res["status"] == "200"
    assert live_calls == 1

    store = TraceStore(tmp_path)
    store.save(rec.trace)
    loaded = store.load("run-1")
    assert loaded.events[0].kind == EventKind.MODEL_REASONING
    assert loaded.events[1].kind == EventKind.TOOL_CALL
    assert loaded.events[1].inputs["kwargs"]["api_key"] == "[REDACTED]"

    replay = ReplayEngine(loaded, strict_inputs=False)
    replayed = replay.replay_tool("fetch", "https://example.com")
    assert replayed == {"url": "https://example.com", "status": "200"}
    assert live_calls == 1  # No live call made during replay


def test_replay_mismatch_and_diff() -> None:
    r1 = Recorder("a", "agent")
    r1.call_tool("t1", lambda x: x + 1, 1)

    r2 = Recorder("b", "agent")
    r2.call_tool("t2", lambda x: x + 1, 1)

    diff = diff_traces(r1.trace, r2.trace)
    assert diff.identical is False
    assert diff.differences[0].reason == "name_mismatch"

    replay = ReplayEngine(r1.trace)
    with pytest.raises(ReplayMismatchError):
        replay.replay_tool("wrong_tool", 1)
