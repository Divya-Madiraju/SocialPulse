"""Non-blocking background job runner with bounded retries and status tracking."""

import threading
import uuid
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass(slots=True)
class BackgroundTaskState:
    task_id: str
    name: str
    status: str = "pending"
    attempts: int = 0
    result: Any = None
    error: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None


class BackgroundJobRunner:
    """ThreadPool-backed async task dispatcher avoiding blocking API threads."""

    def __init__(self, max_workers: int = 2) -> None:
        self._executor = ThreadPoolExecutor(max_workers=max_workers)
        self._tasks: dict[str, BackgroundTaskState] = {}
        self._lock = threading.Lock()

    def submit(
        self,
        name: str,
        fn: Callable[..., Any],
        *args: Any,
        max_retries: int = 2,
        **kwargs: Any,
    ) -> BackgroundTaskState:
        task_id = str(uuid.uuid4())
        state = BackgroundTaskState(task_id=task_id, name=name, status="pending")
        with self._lock:
            self._tasks[task_id] = state

        def _wrapped() -> Any:
            state.status = "running"
            last_exc: Exception | None = None
            for attempt in range(1, max_retries + 2):
                state.attempts = attempt
                try:
                    res = fn(*args, **kwargs)
                    state.result = res
                    state.status = "completed"
                    state.completed_at = datetime.now(UTC)
                    return res
                except Exception as exc:
                    last_exc = exc
            state.status = "failed"
            state.error = str(last_exc)
            state.completed_at = datetime.now(UTC)
            return None

        future: Future[Any] = self._executor.submit(_wrapped)
        _ = future
        return state

    def get(self, task_id: str) -> BackgroundTaskState | None:
        with self._lock:
            return self._tasks.get(task_id)

    def list_tasks(self) -> list[dict[str, Any]]:
        with self._lock:
            items = list(self._tasks.values())
        return [
            {
                "task_id": t.task_id,
                "name": t.name,
                "status": t.status,
                "attempts": t.attempts,
                "error": t.error,
                "created_at": t.created_at.isoformat(),
                "completed_at": t.completed_at.isoformat() if t.completed_at else None,
            }
            for t in sorted(items, key=lambda x: x.created_at, reverse=True)[:50]
        ]


job_runner = BackgroundJobRunner()
