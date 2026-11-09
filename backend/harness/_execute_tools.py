from docker.models.containers import Container
from sandbox import create_file, list_files, read_file, run_command


async def execute_tool(container: Container, name: str, args: dict) -> dict:
    try:
        if name == "create_file":
            return await create_file(container, args["path"], args["content"])
        if name == "read_file":
            return await read_file(container, args["path"])
        if name == "list_files":
            return await list_files(container, args.get("path", "/workspace"))
        if name == "run_command":
            return await run_command(container, args["command"])
        return {"exit_code": 1, "output": {"error": f"Unknown tool: {name}"}}
    except Exception as exc:
        return {"exit_code": 1, "output": {"error": str(exc)}}
