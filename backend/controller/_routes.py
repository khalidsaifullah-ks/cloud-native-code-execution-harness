from contextlib import aclosing
import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response, StreamingResponse
from brain import get_project_archive, run_coding_task
from ._schemas import SendMessageRequest

router = APIRouter(prefix="/api")


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.post("/send_message")
async def send_message(body: SendMessageRequest):
    llm_cfg = body.llm_config.model_dump(exclude_none=True) if body.llm_config else None

    async def event_stream():
        async with aclosing(run_coding_task(body.prompt, llm_config=llm_cfg)) as events:
            async for event in events:
                yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/projects/{run_id}/download")
async def download_project(run_id: str):
    tar_bytes = await get_project_archive(run_id)
    if tar_bytes is None:
        raise HTTPException(status_code=404, detail="Project archive not found")
    return Response(
        content=tar_bytes,
        media_type="application/x-tar",
        headers={"Content-Disposition": f'attachment; filename="workspace-{run_id}.tar"'},
    )
