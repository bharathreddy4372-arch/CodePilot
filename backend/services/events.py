import json
import logging
from typing import AsyncGenerator, Dict, Any

from ..config import settings

logger = logging.getLogger("CodePilot.Events")

_sync_client = None


def _get_sync_client():
    """Lazily-created sync Redis client used by publish_event (called from the orchestrator,
    which may be running inside a synchronous Celery worker)."""
    global _sync_client
    if _sync_client is None:
        import redis
        _sync_client = redis.Redis.from_url(settings.REDIS_URL, socket_connect_timeout=2)
    return _sync_client


def is_redis_reachable() -> bool:
    """Fast, short-timeout reachability check. Celery's own producer-side connection retry
    behavior can hang for a long time on an unreachable broker rather than failing fast, so
    callers (main.py's create_task route) check this first and skip straight to the
    BackgroundTasks fallback instead of ever calling .delay() against a dead broker."""
    try:
        import redis
        client = redis.Redis.from_url(settings.REDIS_URL, socket_connect_timeout=1, socket_timeout=1)
        return bool(client.ping())
    except Exception:
        return False


def publish_event(payload: Dict[str, Any]):
    """Registered as an orchestrator listener. Publishes to a per-task Redis channel so the
    API process's WebSocket handler can relay it to the browser — this replaces the old
    same-process asyncio.run_coroutine_threadsafe bridge, which only worked because the
    orchestrator and the FastAPI event loop shared a process. Failures here are logged and
    swallowed (not fatal to the pipeline) — if Redis isn't running, the in-process
    ConnectionManager broadcast used by the BackgroundTasks fallback path still works."""
    task_id = payload.get("data", {}).get("task_id")
    if not task_id:
        return
    try:
        client = _get_sync_client()
        client.publish(f"task:{task_id}:events", json.dumps(payload))
    except Exception as e:
        logger.debug(f"Redis publish skipped ({e}) — no Redis broker reachable.")


async def subscribe_task_events(task_id: str) -> AsyncGenerator[Dict[str, Any], None]:
    import redis.asyncio as aioredis

    client = aioredis.from_url(settings.REDIS_URL, socket_connect_timeout=2)
    pubsub = client.pubsub()
    channel = f"task:{task_id}:events"
    await pubsub.subscribe(channel)
    try:
        async for message in pubsub.listen():
            if message.get("type") != "message":
                continue
            try:
                yield json.loads(message["data"])
            except (json.JSONDecodeError, TypeError):
                continue
    finally:
        try:
            await pubsub.unsubscribe(channel)
            await pubsub.close()
        finally:
            await client.close()
