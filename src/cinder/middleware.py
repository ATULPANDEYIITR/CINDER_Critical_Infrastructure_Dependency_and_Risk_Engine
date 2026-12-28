"""ASGI request guards and correlation IDs."""
from __future__ import annotations

import logging
import re
import time
import uuid
from typing import Any, Awaitable, Callable

from starlette.responses import JSONResponse

from .observability import PROCESS_METRICS

logger = logging.getLogger("cinder.http")
_REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
_BODY_METHODS = {"POST", "PUT", "PATCH"}


class RequestGuardMiddleware:
    """Bound request bodies and attach a validated correlation ID to each response."""

    def __init__(self, app: Callable[..., Awaitable[None]], max_body_bytes: int = 1_048_576):
        if max_body_bytes < 1:
            raise ValueError("max_body_bytes must be positive")
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(self, scope: dict[str, Any], receive: Callable[..., Any],
                       send: Callable[..., Awaitable[None]]) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        started = time.perf_counter()
        request_headers = dict(scope.get("headers", []))
        supplied_id = request_headers.get(b"x-request-id", b"").decode(
            "ascii", errors="ignore"
        )
        request_id = supplied_id if _REQUEST_ID_PATTERN.fullmatch(supplied_id) else uuid.uuid4().hex
        scope.setdefault("state", {})["request_id"] = request_id
        status_code = 500

        async def send_with_request_id(message: dict[str, Any]) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                headers = [
                    (key, value) for key, value in message.get("headers", [])
                    if key.lower() != b"x-request-id"
                ]
                headers.append((b"x-request-id", request_id.encode("ascii")))
                message = {**message, "headers": headers}
            await send(message)

        replay_receive = receive
        if scope.get("method", "GET").upper() in _BODY_METHODS:
            messages: list[dict[str, Any]] = []
            received_bytes = 0
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                if message["type"] != "http.request":
                    continue
                received_bytes += len(message.get("body", b""))
                if received_bytes > self.max_body_bytes:
                    response = JSONResponse(
                        status_code=413,
                        content={"detail": "Request body exceeds the configured size limit"},
                        headers={
                            "X-Content-Type-Options": "nosniff",
                            "X-Frame-Options": "DENY",
                            "Referrer-Policy": "no-referrer",
                            "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
                            "Content-Security-Policy": (
                                "default-src 'self'; script-src 'self'; style-src 'self'; "
                                "img-src 'self' data:; connect-src 'self'; font-src 'self'; "
                                "object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
                            ),
                        },
                    )
                    await response(scope, receive, send_with_request_id)
                    PROCESS_METRICS.observe(status_code, time.perf_counter() - started)
                    logger.warning(
                        "request_rejected request_id=%s method=%s path=%s reason=body_too_large",
                        request_id, scope.get("method"), scope.get("path"),
                    )
                    return
                messages.append(message)
                if not message.get("more_body", False):
                    break

            message_index = 0

            async def replay_buffered_body() -> dict[str, Any]:
                nonlocal message_index
                if message_index < len(messages):
                    message = messages[message_index]
                    message_index += 1
                    return message
                return await receive()

            replay_receive = replay_buffered_body

        try:
            await self.app(scope, replay_receive, send_with_request_id)
        except Exception:
            logger.exception(
                "request_failed request_id=%s method=%s path=%s",
                request_id, scope.get("method"), scope.get("path"),
            )
            raise
        finally:
            elapsed = time.perf_counter() - started
            PROCESS_METRICS.observe(status_code, elapsed)
            logger.info(
                "http_request request_id=%s method=%s path=%s status=%s duration_ms=%.2f",
                request_id, scope.get("method"), scope.get("path"), status_code,
                elapsed * 1000,
            )
