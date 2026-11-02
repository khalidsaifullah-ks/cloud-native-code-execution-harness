import asyncio
import os
import docker
from docker.models.containers import Container

SANDBOX_IMAGE = os.getenv("SANDBOX_IMAGE", "ai-harness-sandbox:latest")

_client: docker.DockerClient | None = None


def _get_client() -> docker.DockerClient:
    global _client
    if _client is None:
        _client = docker.from_env()
    return _client


def _create_container_sync() -> Container:
    client = _get_client()
    return client.containers.run(
        image=SANDBOX_IMAGE,
        command="sleep infinity",
        detach=True,
        working_dir="/workspace",
        network_mode="none",
        mem_limit="512m",
        nano_cpus=500_000_000,
        pids_limit=64,
        cap_drop=["ALL"],
        security_opt=["no-new-privileges"],
        tmpfs={"/workspace": "rw,nosuid,size=64m,uid=1000,gid=1000"},
    )


def _destroy_container_sync(container: Container) -> None:
    try:
        container.remove(force=True)
    except Exception:
        pass


async def create_sandbox_container() -> Container:
    return await asyncio.to_thread(_create_container_sync)


async def destroy_sandbox_container(container: Container) -> None:
    await asyncio.to_thread(_destroy_container_sync, container)
