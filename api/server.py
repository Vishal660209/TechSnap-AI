import os
import logging
import time
import secrets

from fastapi import Depends, Request, Security
from fastapi.security import APIKeyHeader
from api.middleware import request_logging_middleware
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from api.schemas import AskRequest, AskResponse
from rag.pipeline import ask_rag
from retrieval.backend import (
    get_document_count,
    LIGHTWEIGHT,
    BACKEND_NAME
)
from api.support import router as support_router
from api.agents import router as agents_router
logger = logging.getLogger(__name__)
demo_header = APIKeyHeader(
    name="X-Demo-Key",
    scheme_name="DemoAccess",
    auto_error=False
)


def verify_demo_access(
    request: Request,
    key: str | None = Security(demo_header)
):

    if request.url.path in ("/", "/health"):
        return

    expected = os.getenv("DEMO_ACCESS_KEY")

    if not expected:

        raise HTTPException(
            status_code=503,
            detail="Demo access is not configured"
        )

    if not key or not secrets.compare_digest(
        key.encode(),
        expected.encode()
    ):

        raise HTTPException(
            status_code=401,
            detail="Invalid demo credentials"
        )

app = FastAPI(
    title="TechSnap Support API",
    description=(
        "Context-aware AI customer support system "
        "with intelligent knowledge retrieval, "
        "conversation memory and human escalation."
    ),
    version="1.0.0",
    dependencies=[Depends(verify_demo_access)]
)
app.middleware("http")(request_logging_middleware)
if not LIGHTWEIGHT:

    from api.documents import router as documents_router
    from api.stats import router as stats_router

    app.include_router(documents_router)
    app.include_router(stats_router)

allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]

frontend_url = os.getenv("FRONTEND_URL")

if frontend_url:
    allowed_origins.append(
        frontend_url.rstrip("/")
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS"
    ],
    allow_headers=["*"],
    expose_headers=[
        "X-Request-ID",
        "X-Process-Time-MS"
    ]
)
app.include_router(support_router)
app.include_router(agents_router)
@app.get("/")
def root():

    return {
        "application": "TechSnap",
        "assistant": "TechSnap AI",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/health")
def health_check():

    try:

        count = get_document_count()

        return {
            "status": "healthy",
            "application": "TechSnap AI",
            "retrieval_backend": BACKEND_NAME,
            "lightweight_mode": LIGHTWEIGHT,
            "total_chunks": count
        }

    except Exception:

        logger.exception("Health check failed")

        raise HTTPException(
            status_code=503,
            detail="Retrieval service unavailable"
        )

@app.post("/ask", response_model=AskResponse)
def ask_question(request: AskRequest):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    start_time = time.perf_counter()

    try:

        result = ask_rag(
            question=question,
            top_k=request.top_k,
            min_similarity=request.min_similarity
        )

        elapsed_time = (
            time.perf_counter() - start_time
        ) * 1000

        return {
            "answer": result["answer"],
            "answer_origin": result.get("answer_origin", "no_match"),
            "sources": result["sources"],
            "response_time_ms": round(elapsed_time, 2),
            "confidence": result.get("confidence", 0.0),
            "grounded": result.get("grounded", False),
        }

    except Exception:
        logger.exception("RAG request failed")

        raise HTTPException(
            status_code=500,
            detail="Unable to process the question"
        )


# The prototype UI is served by the same origin as the API.  A separate client
# can still use the CORS configuration above.
