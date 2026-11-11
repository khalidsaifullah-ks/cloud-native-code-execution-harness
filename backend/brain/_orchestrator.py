import asyncio
import os
import time
import uuid
from typing import AsyncGenerator
from DB import complete_run, create_run, fail_run, upload_archive
from harness import run_agent_loop
from sandbox import acquire_sandbox, export_workspace_tar, release_sandbox

MAX_CONCURRENT_RUNS = int(os.getenv("MAX_CONCURRENT_RUNS", "50"))
MAX_AGENT_ITERATIONS = int(os.getenv("MAX_AGENT_ITERATIONS", "25"))

_semaphore = asyncio.Semaphore(MAX_CONCURRENT_RUNS)


async def run_coding_task(
    prompt: str, llm_config: dict | None = None
) -> AsyncGenerator[dict, None]:
    run_id = str(uuid.uuid4())
    container = None
    steps_count = 0
    t_start = time.perf_counter()

    async with _semaphore:
        try:
            t_acq = time.perf_counter()
            container = await acquire_sandbox()
            startup_ms = int((time.perf_counter() - t_acq) * 1000)

            await create_run(run_id, prompt, startup_ms=startup_ms)
            yield {"type": "status", "run_id": run_id, "message": "Sandbox ready."}

            async for event in run_agent_loop(
                container,
                prompt,
                max_iterations=MAX_AGENT_ITERATIONS,
                llm_config=llm_config,
            ):
                if event.get("type") == "tool_call":
                    steps_count = event.get("step", steps_count + 1)
                yield event

            tar_bytes = await export_workspace_tar(container)
            archive_key = await upload_archive(run_id, tar_bytes)
            duration_ms = int((time.perf_counter() - t_start) * 1000)
            await complete_run(run_id, archive_key, steps_count, duration_ms)

            yield {
                "type": "files_ready",
                "run_id": run_id,
                "download_url": f"/api/projects/{run_id}/download",
            }
            yield {"type": "done", "run_id": run_id}
        except Exception as exc:
            duration_ms = int((time.perf_counter() - t_start) * 1000)
            try:
                await fail_run(run_id, steps_count, duration_ms)
            except Exception:
                pass
            yield {"type": "error", "run_id": run_id, "message": str(exc)}
            yield {"type": "done", "run_id": run_id}
        finally:
            # shield cleanup so client-disconnect CancelledError never aborts container removal
            try:
                await asyncio.shield(release_sandbox(container))
            except asyncio.CancelledError:
                pass
