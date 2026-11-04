import asyncio
import base64
import posixpath
import shlex
from docker.models.containers import Container

WORKSPACE_ROOT = "/workspace"
MAX_READ_CHARS = 12_000
MAX_CMD_CHARS = 8_000


def _safe_path(path: str) -> str:
    raw = path.strip() or WORKSPACE_ROOT
    if not raw.startswith("/"):
        raw = posixpath.join(WORKSPACE_ROOT, raw)
    norm = posixpath.normpath(raw)
    if norm != WORKSPACE_ROOT and not norm.startswith(WORKSPACE_ROOT + "/"):
        raise ValueError(f"Path escapes {WORKSPACE_ROOT}: {path}")
    return norm


def _exec_sync(container: Container, cmd: str) -> tuple[int, str]:
    res = container.exec_run(["bash", "-lc", cmd], workdir=WORKSPACE_ROOT)
    out = res.output.decode("utf-8", errors="replace") if res.output else ""
    return res.exit_code, out


async def create_file(container: Container, path: str, content: str) -> dict:
    safe = _safe_path(path)
    parent = posixpath.dirname(safe)
    b64 = base64.b64encode(content.encode("utf-8")).decode("ascii")
    # resolve symlinks inside the container so writes cannot escape /workspace
    cmd = (
        f"mkdir -p {shlex.quote(parent)} && "
        f'real=$(readlink -f {shlex.quote(safe)}) && '
        f'case "$real" in /workspace/*) echo {shlex.quote(b64)} | base64 -d > "$real";; '
        f'*) echo "Path escapes /workspace" >&2; exit 1;; esac'
    )
    code, out = await asyncio.to_thread(_exec_sync, container, cmd)
    if code != 0:
        return {"exit_code": code, "output": {"error": out.strip()}}
    return {"exit_code": 0, "output": {"path": safe}}


async def read_file(container: Container, path: str) -> dict:
    safe = _safe_path(path)
    cmd = (
        f'real=$(readlink -f {shlex.quote(safe)}) && '
        f'case "$real" in /workspace|/workspace/*) cat "$real";; '
        f'*) echo "Path escapes /workspace" >&2; exit 1;; esac'
    )
    code, out = await asyncio.to_thread(_exec_sync, container, cmd)
    if code != 0:
        return {"exit_code": code, "output": {"error": out.strip()}}
    if len(out) > MAX_READ_CHARS:
        out = out[:MAX_READ_CHARS] + "\n...[truncated]"
    return {"exit_code": 0, "output": {"path": safe, "content": out}}


async def list_files(container: Container, path: str = WORKSPACE_ROOT) -> dict:
    safe = _safe_path(path)
    cmd = (
        f'real=$(readlink -f {shlex.quote(safe)}) && '
        f'case "$real" in /workspace|/workspace/*) find "$real" -maxdepth 4 -not -path "*/.*" | sort;; '
        f'*) echo "Path escapes /workspace" >&2; exit 1;; esac'
    )
    code, out = await asyncio.to_thread(_exec_sync, container, cmd)
    if code != 0:
        return {"exit_code": code, "output": {"error": out.strip()}}
    files = [line for line in out.splitlines() if line.strip()]
    return {"exit_code": 0, "output": {"files": files}}


async def run_command(container: Container, command: str) -> dict:
    wrapped = f"timeout 30s bash -lc {shlex.quote(command)}"
    code, out = await asyncio.to_thread(_exec_sync, container, wrapped)
    # cap output so a noisy build doesn't blow up the context window
    if len(out) > MAX_CMD_CHARS:
        out = out[:MAX_CMD_CHARS] + "\n...[truncated]"
    return {"exit_code": code, "output": {"output": out}}


def _get_archive_sync(container: Container) -> bytes:
    # Docker's get_archive() skips tmpfs mounts, so run tar inside the container
    res = container.exec_run(["tar", "-cf", "-", "-C", "/", "workspace"])
    if res.exit_code != 0:
        raise RuntimeError("Failed to archive /workspace")
    return res.output


async def export_workspace_tar(container: Container) -> bytes:
    # tmpfs vanishes on destroy, so grab the tar archive first
    return await asyncio.to_thread(_get_archive_sync, container)
