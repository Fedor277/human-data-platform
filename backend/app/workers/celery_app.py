from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Callable

from app.core.config import settings

try:
    from celery import Celery
except ImportError:  # Allows unit tests and API docs generation without the worker extra installed.
    class _LocalTask:
        def __init__(self, fn: Callable[..., Any], bind: bool) -> None:
            self.fn = fn
            self.bind = bind
            self.request = SimpleNamespace(id="local-test-task")

        def __call__(self, *args: Any, **kwargs: Any) -> Any:
            if self.bind:
                return self.fn(self, *args, **kwargs)
            return self.fn(*args, **kwargs)

        def delay(self, *args: Any, **kwargs: Any) -> SimpleNamespace:
            # In production Celery is installed and this path is never used.
            return SimpleNamespace(id="local-test-task")

    class _LocalConf:
        def update(self, **_: Any) -> None:
            return None

    class Celery:  # type: ignore[no-redef]
        def __init__(self, *_: Any, **__: Any) -> None:
            self.conf = _LocalConf()

        def task(self, *args: Any, **kwargs: Any):
            bind = bool(kwargs.get("bind"))
            def decorator(fn: Callable[..., Any]) -> _LocalTask:
                return _LocalTask(fn, bind)
            return decorator

        def autodiscover_tasks(self, *_: Any, **__: Any) -> None:
            return None


celery = Celery("human_data", broker=settings.celery_broker_url, backend=settings.celery_result_backend)
celery.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    broker_transport_options={"visibility_timeout": 3600},
    task_routes={"app.workers.tasks.process_document": {"queue": "documents"}},
)
celery.autodiscover_tasks(["app.workers"])
