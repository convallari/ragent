from celery import Celery

from backend.config.settings import get_settings

settings = get_settings()

celery_app = Celery(
    "ragent",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["celery_worker.tasks"],
)

celery_app.conf.task_routes = {
    "celery_worker.tasks.rebuild_index": {"queue": "rag-admin"},
    "celery_worker.tasks.run_offline_evaluation": {"queue": "rag-eval"},
}
