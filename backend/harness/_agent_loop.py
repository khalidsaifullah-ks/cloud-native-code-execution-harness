import json
from typing import AsyncGenerator
from docker.models.containers import Container
from ._LLM_client import chat_completion
from ._execute_tools import execute_tool
from ._tools import TOOLS

SYSTEM_PROMPT = (
    "You are an autonomous coding agent operating inside an isolated, offline Linux sandbox "
    "(network_mode=none, no internet access). Your working directory is /workspace. "
    "Available tools/runtimes: python3 (not python), pytest, node, npm (offline only), git, bash. "
    "Never run pip install or npm install for external packages because there is no internet. "
    "Use the provided tools to inspect files, write code, and run commands to verify your work. Keep responses concise."
)


async def run_agent_loop(
    container: Container,
    user_prompt: str,
    max_iterations: int = 25,
    llm_config: dict | None = None,
) -> AsyncGenerator[dict, None]:
    messages: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]
    step = 0

    for _ in range(max_iterations):
        msg = await chat_completion(messages, TOOLS, llm_config=llm_config)
        assistant_entry: dict = {"role": "assistant", "content": msg.content}
        if msg.tool_calls:
            # model_dump preserves provider fields like Gemini 3.x thought_signature
            assistant_entry["tool_calls"] = [
                tc.model_dump(exclude_none=True) for tc in msg.tool_calls
            ]
        messages.append(assistant_entry)

        if not msg.tool_calls:
            yield {"type": "assistant_message", "content": msg.content or ""}
            return

        for tc in msg.tool_calls:
            step += 1
            name = tc.function.name
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}

            yield {"type": "tool_call", "step": step, "name": name, "args": args}
            res = await execute_tool(container, name, args)
            yield {
                "type": "tool_result",
                "step": step,
                "name": name,
                "exit_code": res["exit_code"],
                "output": res["output"],
            }
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(res),
                }
            )

    yield {"type": "assistant_message", "content": "Reached maximum iterations."}
