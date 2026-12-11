"""Runnable demo: simulated AI agent with reproducible failure and offline replay."""

from __future__ import annotations

import tempfile

from agentreplay import Recorder, ReplayEngine, TraceStore, diff_traces


def simulated_search(query: str) -> str:
    if "fail" in query:
        raise ConnectionError("Simulated upstream 503")
    return f"search_result:{query}"


def main() -> None:
    rec_ok = Recorder("run-ok", "demo-agent")
    rec_ok.record_reasoning("plan", prompt="find docs", thought="search")
    out = rec_ok.call_tool("search", simulated_search, "python")
    print("Live run-ok:", out)

    rec_fail = Recorder("run-fail", "demo-agent")
    rec_fail.record_reasoning("plan", prompt="find docs", thought="search")
    try:
        rec_fail.call_tool("search", simulated_search, "fail")
    except ConnectionError as exc:
        print("Captured failure:", exc)

    with tempfile.TemporaryDirectory() as tmp:
        store = TraceStore(tmp)
        store.save(rec_ok.trace)
        loaded = store.load("run-ok")
        replay = ReplayEngine(loaded)
        print("Replayed offline:", replay.replay_tool("search", "python"))

    diff = diff_traces(rec_ok.trace, rec_fail.trace)
    print("Diff identical:", diff.identical, "Reason:", diff.differences[0].reason)


if __name__ == "__main__":
    main()
