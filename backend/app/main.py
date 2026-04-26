from contextlib import asynccontextmanager
from fastapi import FastAPI
from .assembler import AssemblerWorker
from .ingestion import router as ingestion_router
from .runs_api import router as runs_router
from .agents_api import router as agents_router

worker = AssemblerWorker()

@asynccontextmanager
async def lifespan(app: FastAPI):
    worker.start()
    yield
    worker.stop()

app = FastAPI(title="Agent Observability Backend", lifespan=lifespan)
app.include_router(ingestion_router)
app.include_router(runs_router)
app.include_router(agents_router)
