"""Recording, deterministic tool replay, execution diffing, and plugin adapter."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

from agentreplay.models import EventKind, ExecutionEvent, ExecutionStatus, TraceDocument
from agentreplay.storage import Redactor


class ReplayMismatchError(RuntimeError):
    """Raised during strict replay when tool name or inputs diverge from the recording."""


@dataclass(frozen=True, slots=True)
class TraceDifference:
    """Single divergence between two agent executions."""

    seq: int
    reason: str
    left: ExecutionEvent | None
    right: ExecutionEvent | None


@dataclass(frozen=True, slots=True)
class TraceDiff:
    """Comparison summary between two TraceDocuments."""

    run_a: str
    run_b: str
    identical: bool
    differences: tuple[TraceDifference, ...]


class Recorder:
    """Framework-independent recorder for agent reasoning and tool invocations."""

    def __init__(
        self,
        run_id: str,
        agent_name: str,
        *,
        redactor: Redactor | None = None,
    ) -> None:
        self.trace = TraceDocument(run_id=run_id, agent_name=agent_name)
        self._redactor = redactor or Redactor()
        self._seq = 0

    def record_reasoning(self, step_name: str, *, prompt: Any, thought: Any) -> ExecutionEvent:
        """Record a model reasoning step (distinct from tool execution)."""
        self._seq += 1
        ev = ExecutionEvent(
            seq=self._seq,
            kind=EventKind.MODEL_REASONING,
            name=step_name,
            inputs=self._redactor.sanitize({"prompt": prompt}),
            output=self._redactor.sanitize(thought),
            status=ExecutionStatus.OK,
        )
        self.trace.events.append(ev)
        return ev

    def call_tool(
        self,
        tool_name: str,
        fn: Callable[..., Any],
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        """Execute `fn(*args, **kwargs)` and record inputs, output, timing, and status."""
        self._seq += 1
        t0 = time.perf_counter()
        sanitized_inputs = self._redactor.sanitize({"args": list(args), "kwargs": kwargs})
        try:
            result = fn(*args, **kwargs)
            dur = (time.perf_counter() - t0) * 1000.0
            self.trace.events.append(
                ExecutionEvent(
                    seq=self._seq,
                    kind=EventKind.TOOL_CALL,
                    name=tool_name,
                    inputs=sanitized_inputs,
                    output=self._redactor.sanitize(result),
                    status=ExecutionStatus.OK,
                    duration_ms=round(dur, 3),
                )
            )
            return result
        except Exception as exc:
            dur = (time.perf_counter() - t0) * 1000.0
            self.trace.events.append(
                ExecutionEvent(
                    seq=self._seq,
                    kind=EventKind.TOOL_CALL,
                    name=tool_name,
                    inputs=sanitized_inputs,
                    output=None,
                    status=ExecutionStatus.ERROR,
                    duration_ms=round(dur, 3),
                    error=f"{type(exc).__name__}: {exc}",
                )
            )
            raise


class ReplayEngine:
    """Replays recorded tool responses deterministically without making live tool/API calls."""

    def __init__(self, trace: TraceDocument, *, strict_inputs: bool = True) -> None:
        self.trace = trace
        self.strict_inputs = strict_inputs
        self._tool_events = [e for e in trace.events if e.kind == EventKind.TOOL_CALL]
        self._cursor = 0

    @property
    def remaining(self) -> int:
        return len(self._tool_events) - self._cursor

    def replay_tool(self, tool_name: str, *args: Any, **kwargs: Any) -> Any:
        """Return the recorded output (or re-raise recorded error) without calling live tools."""
        if self._cursor >= len(self._tool_events):
            raise ReplayMismatchError(f"No recorded tool calls left for {tool_name!r}")
        ev = self._tool_events[self._cursor]
        if ev.name != tool_name:
            raise ReplayMismatchError(
                f"Expected recorded tool {ev.name!r} at index {self._cursor}, got {tool_name!r}"
            )
        if self.strict_inputs:
            expected = {"args": list(args), "kwargs": kwargs}
            if ev.inputs != expected:
                raise ReplayMismatchError(
                    f"Input mismatch for {tool_name!r}: expected {ev.inputs!r}, got {expected!r}"
                )
        self._cursor += 1
        if ev.status == ExecutionStatus.ERROR:
            raise RuntimeError(f"Replayed recorded failure: {ev.error}")
        return ev.output


def diff_traces(trace_a: TraceDocument, trace_b: TraceDocument) -> TraceDiff:
    """Compare two TraceDocuments to identify tool usage and flow divergences."""
    diffs: list[TraceDifference] = []
    max_len = max(len(trace_a.events), len(trace_b.events))
    for i in range(max_len):
        ea = trace_a.events[i] if i < len(trace_a.events) else None
        eb = trace_b.events[i] if i < len(trace_b.events) else None
        if ea is None or eb is None:
            diffs.append(TraceDifference(i + 1, "length_mismatch", ea, eb))
        elif ea.kind != eb.kind:
            diffs.append(TraceDifference(i + 1, "kind_mismatch", ea, eb))
        elif ea.name != eb.name:
            diffs.append(TraceDifference(i + 1, "name_mismatch", ea, eb))
        elif ea.status != eb.status:
            diffs.append(TraceDifference(i + 1, "status_mismatch", ea, eb))
        elif ea.output != eb.output:
            diffs.append(TraceDifference(i + 1, "output_mismatch", ea, eb))
    return TraceDiff(
        run_a=trace_a.run_id,
        run_b=trace_b.run_id,
        identical=len(diffs) == 0,
        differences=tuple(diffs),
    )


@runtime_checkable
class AgentAdapter(Protocol):
    """Plugin interface for integrating external agent frameworks."""

    def run(self, query: str, *, recorder: Recorder | None = None,
            replay: ReplayEngine | None = None) -> str:
        ...
