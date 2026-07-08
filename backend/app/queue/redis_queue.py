import json
from typing import Any

from app.core.config import Settings
from app.core.exceptions import QueueUnavailableError
from app.models.events import CostEvent


class RedisEventQueue:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.queue = None
        if not settings.enable_redis_queue:
            return
        try:
            from redis import Redis
            from rq import Queue
        except Exception as exc:  # pragma: no cover - optional dependency
            raise QueueUnavailableError(f"Redis queue dependencies are unavailable: {exc}") from exc

        redis_conn = Redis.from_url(settings.redis_url)
        self.queue = Queue(settings.queue_name, connection=redis_conn)

    def enqueue_event(self, event: CostEvent) -> str:
        if self.queue is None:
            raise QueueUnavailableError("Redis queue is disabled")
        job = self.queue.enqueue("app.queue.worker.process_event_job", json.dumps(event.model_dump(mode="json")))
        return job.id
