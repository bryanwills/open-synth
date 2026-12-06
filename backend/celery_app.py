from celery import Celery

app = Celery(
    "ai_video_studio",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0",
    include=["workers.video"],
)

app.conf.update(
    result_serializer="json",
    accept_content=["text/plain", "json"],
    task_serializer="json",
    imports=[],
    task_always_eager=False,
    result_backend="redis://localhost:6379/0",
    broker_url="redis://localhost:6379/0",
    result_extended=True,
    result_expires=3600,
    task_time_limit=300,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)