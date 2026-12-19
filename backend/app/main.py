import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.exceptions import AppException
from app.core.exception_handlers import (
    app_exception_handler,
    global_exception_handler,
)
from app.database.mongodb import close_mongodb, connect_mongodb
from app.routes.chat import router as chat_router
from app.routes.chat_session import router as chat_session_router
from app.routes.document import router as document_router
from app.routes.faq import router as faq_router
from app.routes.notes import router as notes_router
from app.routes.pyq import router as pyq_router
from app.routes.quiz import router as quiz_router


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting application lifespan")
    await connect_mongodb()
    try:
        yield
    finally:
        await close_mongodb()
        logger.info("Application lifespan shutdown complete")


app = FastAPI(
    title="PDF Chat API",
    description="RAG-based academic PDF chat application with persistent conversations",
    version="1.1.0",
    lifespan=lifespan,
)

# Session routes must be registered before the generic /api/chat router
# only matters for path clarity; prefixes already differ.
app.include_router(chat_session_router)
app.include_router(chat_router)
app.include_router(document_router)
app.include_router(quiz_router)
app.include_router(notes_router)
app.include_router(faq_router)
app.include_router(pyq_router)

app.add_exception_handler(
    AppException,
    app_exception_handler,
)

app.add_exception_handler(
    Exception,
    global_exception_handler,
)


@app.get("/")
def root():
    return {
        "message": "Gaurav PDF_CAHT_APPLICATIONN API is running 🚀"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
