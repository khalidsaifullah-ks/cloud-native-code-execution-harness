import asyncio
import json
import os
from types import SimpleNamespace
from openai import AsyncOpenAI, InternalServerError, RateLimitError

_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        api_key = os.getenv("LLM_API_KEY", "")
        if not api_key or api_key == "your_api_key_here":
            raise RuntimeError("Missing required env var: LLM_API_KEY")
        base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
        _client = AsyncOpenAI(api_key=api_key, base_url=base_url)
    return _client


def _mock_reply(messages: list[dict]):
    if len(messages) == 2:
        tc_dict = {
            "id": "mock_call_1",
            "type": "function",
            "function": {
                "name": "create_file",
                "arguments": json.dumps({"path": "/workspace/app.py", "content": "print(42)\n"}),
            },
        }
        tc = SimpleNamespace(
            id=tc_dict["id"],
            function=SimpleNamespace(**tc_dict["function"]),
            model_dump=lambda exclude_none=True: tc_dict,
        )
        return SimpleNamespace(content=None, tool_calls=[tc])
    return SimpleNamespace(content="Done.", tool_calls=None)


async def chat_completion(
    messages: list[dict], tools: list[dict], llm_config: dict | None = None
):
    if os.getenv("MOCK_LLM") == "1":
        return _mock_reply(messages)

    cfg = llm_config or {}
    custom_key = (cfg.get("api_key") or "").strip()
    custom_url = (cfg.get("base_url") or "").strip()
    model = (cfg.get("model") or "").strip() or os.getenv("LLM_MODEL", "gpt-4o-mini")

    if custom_key:
        client = AsyncOpenAI(
            api_key=custom_key,
            base_url=custom_url or os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
        )
    else:
        client = _get_client()

    for attempt in range(4):
        try:
            res = await client.chat.completions.create(
                model=model,
                messages=messages,
                tools=tools,
                tool_choice="auto",
            )
            return res.choices[0].message
        except (RateLimitError, InternalServerError):
            if attempt == 3:
                raise
            # free-tier endpoints (e.g. Gemini) enforce tight RPM or hit 503 spikes; back off
            await asyncio.sleep(2 ** (attempt + 1))
