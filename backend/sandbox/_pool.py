import asyncio
import os
import time
from docker.models.containers import Container
from ._sandbox_setup import create_sandbox_container, destroy_sandbox_container

POOL_SIZE = int(os.getenv("SANDBOX_WARM_POOL_SIZE", "3"))

_pool: asyncio.Queue[Container] = asyncio.Queue()
_refill_tasks: set[asyncio.Task] = set()
_shutting_down = False


def _spawn_refill() -> None:
    if _shutting_down or _pool.qsize() + len(_refill_tasks) >= POOL_SIZE:
        return
    task = asyncio.create_task(_refill_one())
    _refill_tasks.add(task)
    task.add_done_callback(_refill_tasks.discard)


async def _refill_one() -> None:
    try:
        container = await create_sandbox_container()
        if _shutting_down:
            await destroy_sandbox_container(container)
            return
        await _pool.put(container)
    except Exception as exc:
        print(f"[sandbox] warm pool refill failed: {exc}")


async def init_pool() -> None:
    global _shutting_down
    _shutting_down = False
    t0 = time.perf_counter()
    tasks = [asyncio.create_task(_refill_one()) for _ in range(POOL_SIZE)]
    await asyncio.gather(*tasks, return_exceptions=True)
    ms = int((time.perf_counter() - t0) * 1000)
    print(f"[sandbox] warm pool ready ({_pool.qsize()}/{POOL_SIZE}) in {ms}ms")


async def acquire_sandbox() -> Container:
    try:
        container = _pool.get_nowait()
        _spawn_refill()
        return container
    except asyncio.QueueEmpty:
        _spawn_refill()
        return await create_sandbox_container()


async def release_sandbox(container: Container | None) -> None:
    if container is None:
        return
    await destroy_sandbox_container(container)
    _spawn_refill()


async def shutdown_pool() -> None:
    global _shutting_down
    _shutting_down = True
    for task in list(_refill_tasks):
        task.cancel()
    while not _pool.empty():
        container = _pool.get_nowait()
        await destroy_sandbox_container(container)
