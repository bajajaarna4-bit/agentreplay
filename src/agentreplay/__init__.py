"""AgentReplay: Framework-independent AI agent execution recording and replay."""

from agentreplay.engine import (
    AgentAdapter,
    Recorder,
    ReplayEngine,
    ReplayMismatchError,
    TraceDiff,
    TraceDifference,
    diff_traces,
)
from agentreplay.models import (
    TRACE_FORMAT_VERSION,
    EventKind,
    ExecutionEvent,
    ExecutionStatus,
    TraceDocument,
)
from agentreplay.storage import Redactor, TraceStore

__all__ = [
    "TRACE_FORMAT_VERSION",
    "AgentAdapter",
    "EventKind",
    "ExecutionEvent",
    "ExecutionStatus",
    "Recorder",
    "Redactor",
    "ReplayEngine",
    "ReplayMismatchError",
    "TraceDiff",
    "TraceDifference",
    "TraceDocument",
    "TraceStore",
    "diff_traces",
]

__version__ = "0.1.0"
