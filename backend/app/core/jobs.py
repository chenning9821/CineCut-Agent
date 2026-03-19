"""In-memory job runtime state for progress and logs."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import Lock
from typing import Any


@dataclass
class JobRuntime:
    """Runtime state for a single async editing job."""

    job_id: str
    status: str = "queued"
    logs: list[str] = field(default_factory=list)
    result: dict[str, Any] = field(default_factory=dict)
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class RuntimeJobStore:
    """Thread-safe in-memory state store."""

    def __init__(self) -> None:
        self._jobs: dict[str, JobRuntime] = {}
        self._lock = Lock()

    def create(self, job_id: str) -> JobRuntime:
        with self._lock:
            runtime = JobRuntime(job_id=job_id)
            self._jobs[job_id] = runtime
            return runtime

    def get(self, job_id: str) -> JobRuntime | None:
        with self._lock:
            return self._jobs.get(job_id)

    def log(self, job_id: str, message: str) -> None:
        with self._lock:
            runtime = self._jobs[job_id]
            runtime.logs.append(message)
            runtime.updated_at = datetime.now(timezone.utc).isoformat()

    def set_status(self, job_id: str, status: str) -> None:
        with self._lock:
            runtime = self._jobs[job_id]
            runtime.status = status
            runtime.updated_at = datetime.now(timezone.utc).isoformat()

    def set_result(self, job_id: str, result: dict[str, Any]) -> None:
        with self._lock:
            runtime = self._jobs[job_id]
            runtime.result = result
            runtime.updated_at = datetime.now(timezone.utc).isoformat()


runtime_jobs = RuntimeJobStore()
