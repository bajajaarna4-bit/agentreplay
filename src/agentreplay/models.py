"""Versioned trace models clearly separating model reasoning from tool calls."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

TRACE_FORMAT_VERSION = "1.0"


class EventKind(StrEnum):
    """Distinguishes model reasoning steps from external tool calls."""

    MODEL_REASONING = "model_reasoning"
    TOOL_CALL = "tool_call"
    ERROR = "error"


class ExecutionStatus(StrEnum):
    OK = "ok"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class ExecutionEvent:
    """Single recorded step in an AI agent execution."""

    seq: int
    kind: EventKind
    name: str
    inputs: dict[str, Any]
    output: Any
    status: ExecutionStatus
    timestamp_utc: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
    duration_ms: float = 0.0
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "seq": self.seq,
            "kind": self.kind.value,
            "name": self.name,
            "inputs": self.inputs,
            "output": self.output,
            "status": self.status.value,
            "timestamp_utc": self.timestamp_utc,
            "duration_ms": self.duration_ms,
            "error": self.error,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ExecutionEvent:
        return cls(
            seq=int(data["seq"]),
            kind=EventKind(data["kind"]),
            name=str(data["name"]),
            inputs=dict(data.get("inputs", {})),
            output=data.get("output"),
            status=ExecutionStatus(data["status"]),
            timestamp_utc=str(data.get("timestamp_utc", "")),
            duration_ms=float(data.get("duration_ms", 0.0)),
            error=data.get("error"),
        )


@dataclass(slots=True)
class TraceDocument:
    """Versioned, framework-independent agent execution trace."""

    run_id: str
    agent_name: str
    format_version: str = TRACE_FORMAT_VERSION
    events: list[ExecutionEvent] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "format_version": self.format_version,
            "run_id": self.run_id,
            "agent_name": self.agent_name,
            "metadata": self.metadata,
            "events": [e.to_dict() for e in self.events],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TraceDocument:
        return cls(
            run_id=str(data["run_id"]),
            agent_name=str(data["agent_name"]),
            format_version=str(data.get("format_version", TRACE_FORMAT_VERSION)),
            metadata=dict(data.get("metadata", {})),
            events=[ExecutionEvent.from_dict(e) for e in data.get("events", ())],
        )
