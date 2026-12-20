
import time
import uuid

from fastapi import Request

from utils.logger import logger


async def request_logging_middleware(
    request: Request,
    call_next
):

    request_id = uuid.uuid4().hex

    start_time = time.perf_counter()

    request.state.request_id = request_id

    try:

        response = await call_next(request)

    except Exception:

        logger.exception(
            "request_id=%s | method=%s | path=%s | status=500",
            request_id,
            request.method,
            request.url.path
        )

        raise

    elapsed_time = (
        time.perf_counter() - start_time
    ) * 1000

    response.headers["X-Request-ID"] = request_id

    response.headers["X-Process-Time-MS"] = str(
        round(elapsed_time, 2)
    )

    logger.info(
        "request_id=%s | method=%s | path=%s | "
        "status=%s | latency_ms=%.2f",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        elapsed_time
    )

    return response
