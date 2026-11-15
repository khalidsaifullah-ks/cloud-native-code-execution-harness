from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

from DB import ensure_bucket, init_db
from controller import router
from sandbox import init_pool, shutdown_pool


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_db()
    await ensure_bucket()
    await init_pool()
    try:
        yield
    finally:
        await shutdown_pool()


app = FastAPI(title="Cloud-Native AI Coding Harness", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
