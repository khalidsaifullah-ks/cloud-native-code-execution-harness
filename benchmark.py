import argparse
import asyncio
import os
import statistics
import subprocess
import sys
import time
import httpx

sys.path.insert(0, "backend")

from sandbox import acquire_sandbox, init_pool, release_sandbox, shutdown_pool
from sandbox._sandbox_setup import create_sandbox_container, destroy_sandbox_container


async def measure_cold_start(runs: int = 3) -> list[int]:
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        c = await create_sandbox_container()
        times.append(int((time.perf_counter() - t0) * 1000))
        await destroy_sandbox_container(c)
    return times


async def measure_warm_start(runs: int = 3) -> list[int]:
    await init_pool()
    times = []
    try:
        for _ in range(runs):
            t0 = time.perf_counter()
            c = await acquire_sandbox()
            times.append(int((time.perf_counter() - t0) * 1000))
            await release_sandbox(c)
            await asyncio.sleep(0.5)
    finally:
        await shutdown_pool()
    return times


async def _one_sse_run(client: httpx.AsyncClient, url: str, idx: int) -> bool:
    got_files = False
    async with client.stream("POST", url, json={"prompt": f"bench {idx}"}) as res:
        if res.status_code != 200:
            return False
        async for line in res.aiter_lines():
            if '"files_ready"' in line:
                got_files = True
            if '"error"' in line:
                return False
    return got_files


async def run_mock_llm_tiers(tiers: list[int]) -> None:
    env = os.environ.copy()
    env["MOCK_LLM"] = "1"
    env["PYTHONPATH"] = "backend"
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8011"],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        async with httpx.AsyncClient(timeout=120.0, trust_env=False) as client:
            for _ in range(40):
                try:
                    r = await client.get("http://127.0.0.1:8011/api/health")
                    if r.status_code == 200:
                        break
                except Exception:
                    pass
                await asyncio.sleep(0.5)

            for n in tiers:
                t0 = time.perf_counter()
                results = await asyncio.gather(
                    *[_one_sse_run(client, "http://127.0.0.1:8011/api/send_message", i) for i in range(n)]
                )
                ms = int((time.perf_counter() - t0) * 1000)
                ok = sum(1 for r in results if r)
                await asyncio.sleep(2.0)
                ps = subprocess.check_output(
                    ["docker", "ps", "-aq", "--filter", "ancestor=ai-harness-sandbox:latest"],
                    text=True,
                ).splitlines()
                print(f"Tier {n}: {ok}/{n} passed in {ms}ms | sandbox_containers={len(ps)}")
    finally:
        proc.terminate()
        proc.wait(timeout=15)


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mock-llm", action="store_true", help="Run concurrent HTTP E2E with MOCK_LLM=1")
    parser.add_argument("--tiers", nargs="+", type=int, default=[10, 20, 30])
    args = parser.parse_args()

    if args.mock_llm:
        await run_mock_llm_tiers(args.tiers)
        return

    cold = await measure_cold_start(3)
    warm = await measure_warm_start(3)
    print(f"Cold start (ms): {cold} | avg={int(statistics.mean(cold))}ms")
    print(f"Warm start (ms): {warm} | avg={int(statistics.mean(warm))}ms")


if __name__ == "__main__":
    asyncio.run(main())
