from celery import Celery
from app.core.config import settings

# Dev fallback: run tasks inline (no Redis broker) when REDIS_URL=eager
_eager = settings.REDIS_URL == "eager"
_broker = "memory://" if _eager else settings.REDIS_URL

celery = Celery("call_analysis", broker=_broker, backend="cache+memory://" if _eager else settings.REDIS_URL)
celery.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_always_eager=_eager,
    task_eager_propagates=_eager,
)
celery.autodiscover_tasks(["app.workers"])

import app.workers.tasks  # noqa: E402,F401  (register tasks)
