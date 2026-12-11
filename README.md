# AgentReplay

**Framework-independent execution recording, deterministic tool replay, and run diffing for AI agents.**

> **PyPI Name Notice**: `agentreplay` already exists on PyPI; this repository is an independent implementation of the AgentReplay specification.

## Key Features

- **Model Reasoning vs. Tool Calls**: Separates `EventKind.MODEL_REASONING` from `EventKind.TOOL_CALL`.
- **Deterministic Offline Replay**: `ReplayEngine` replays recorded tool responses without making live API calls.
- **Execution Diffing**: `diff_traces(run_a, run_b)` pinpoints tool-name, status, or output divergences.
- **Versioned Storage & Redaction**: `TraceStore` saves `1.0` JSON traces with `Redactor` stripping sensitive keys/emails.

## Installation

```bash
pip install -e ".[dev]"
```

## Quickstart

```python
from agentreplay import Recorder, ReplayEngine

rec = Recorder("run-1", "support-agent")
rec.record_reasoning("plan", prompt="status?", thought="call check_api")
res = rec.call_tool("check_api", lambda s: f"ok:{s}", "prod")

replay = ReplayEngine(rec.trace)
assert replay.replay_tool("check_api", "prod") == "ok:prod"
```

## License

MIT — see [LICENSE](LICENSE).
