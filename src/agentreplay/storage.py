"""Sensitive-data redaction and local versioned trace storage."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from agentreplay.models import TraceDocument

_SENSITIVE_KEYS = frozenset({"api_key", "token", "secret", "password", "authorization"})
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


@dataclass(slots=True)
class Redactor:
    """Redacts sensitive keys and email patterns before trace persistence."""

    replacement: str = "[REDACTED]"

    def sanitize(self, value: Any) -> Any:
        if isinstance(value, str):
            return _EMAIL_RE.sub(self.replacement, value)
        if isinstance(value, list):
            return [self.sanitize(v) for v in value]
        if isinstance(value, tuple):
            return [self.sanitize(v) for v in value]
        if isinstance(value, Mapping):
            out: dict[str, Any] = {}
            for k, v in value.items():
                ks = str(k)
                out[ks] = (
                    self.replacement if ks.lower() in _SENSITIVE_KEYS else self.sanitize(v)
                )
            return out
        return value


class TraceStore:
    """Local JSON file storage for versioned TraceDocuments."""

    def __init__(self, root_dir: str | Path) -> None:
        self.root_dir = Path(root_dir)
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def save(self, trace: TraceDocument) -> Path:
        path = self.root_dir / f"{trace.run_id}.trace.json"
        path.write_text(json.dumps(trace.to_dict(), indent=2), encoding="utf-8")
        return path

    def load(self, run_id: str) -> TraceDocument:
        path = self.root_dir / f"{run_id}.trace.json"
        return TraceDocument.from_dict(json.loads(path.read_text(encoding="utf-8")))

    def list_runs(self) -> list[str]:
        return sorted(
            p.name.removesuffix(".trace.json") for p in self.root_dir.glob("*.trace.json")
        )
