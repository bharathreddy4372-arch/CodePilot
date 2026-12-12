import logging

from .celery_app import celery_app
from .database import SessionLocal
from .agents.orchestrator import orchestrator
from .services.events import publish_event

logger = logging.getLogger("CodePilot.Tasks")

# Registering this here (rather than in main.py) means it takes effect in whichever process
# imports backend.tasks — the Celery worker process, and also the API process when it imports
# this module to call .delay(). Either way, pipeline events reach Redis.
orchestrator.register_listener(publish_event)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=10)
def run_task_async(self, task_id: str):
    """Celery task wrapping AgentOrchestrator.run_task with its own DB session. Retries a
    limited number of times on transient failures (LLM timeout, Docker daemon hiccup); the
    orchestrator itself already persists status="failed" + error_message on the Task row
    before re-raising, so even an exhausted retry leaves a clear, queryable failure state
    instead of a task stuck forever in "in_progress"."""
    db = SessionLocal()
    try:
        orchestrator.run_task(db, task_id)
    except Exception as e:
        logger.error(f"run_task_async failed for task {task_id}: {e}")
        try:
            raise self.retry(exc=e)
        except self.MaxRetriesExceededError:
            logger.error(f"run_task_async: giving up on task {task_id} after max retries")
    finally:
        db.close()
