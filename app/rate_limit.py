"""Bound the HTTP body before multipart parsing, including streamed requests."""

import asyncio
import json
import logging
from collections import deque
from tempfile import SpooledTemporaryFile
from time import monotonic
from uuid import uuid4

from starlette.concurrency import run_in_threadpool
from starlette.datastructures import Headers
from starlette.responses import JSONResponse


class Guard:
    def __init__(self, app, cfg):
        self.app, self.cfg = app, cfg
        self.times: deque[float] = deque()
        self.slots = asyncio.Semaphore(8)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        rid = uuid4().hex
        scope.setdefault("state", {})["request_id"] = rid
        headers = Headers(scope=scope)

        async def outgoing(msg):
            if msg["type"] == "http.response.start":
                msg["headers"] = list(msg["headers"]) + [
                    (b"x-request-id", rid.encode()),
                    (b"x-content-type-options", b"nosniff"),
                ]
                if scope["path"] in ("/docs", "/redoc"):
                    msg["headers"].append(
                        (
                            b"content-security-policy",
                            b"default-src 'self'; script-src 'self' 'unsafe-inline'; "
                            b"style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                            b"font-src 'self' data:; worker-src 'self' blob:; "
                            b"object-src 'none'; frame-ancestors 'none'",
                        )
                    )
                logging.getLogger("uvicorn.error").info(
                    json.dumps(
                        {
                            "request_id": rid,
                            "method": scope["method"],
                            "status": msg["status"],
                        }
                    )
                )
            await send(msg)

        async def reject(code, msg):
            await JSONResponse({"error": msg, "request_id": rid}, status_code=code)(
                scope, receive, outgoing
            )

        origin = headers.get("origin")
        if origin and origin != f"{scope['scheme']}://{headers.get('host')}":
            return await reject(403, "Cross-origin request rejected")
        if scope["method"] not in ("POST", "DELETE"):
            return await self.app(scope, receive, outgoing)
        now = monotonic()
        while self.times and self.times[0] <= now - 60:
            self.times.popleft()
        if len(self.times) >= self.cfg.rate:
            return await reject(429, "Request limit reached")
        self.times.append(now)
        if self.slots.locked():
            return await reject(503, "Server busy")
        async with self.slots:
            limit = self.cfg.upload_bytes + 16384 if scope["path"] == "/upload" else 16384
            count = 0
            with SpooledTemporaryFile(max_size=65536) as spool:
                try:
                    async with asyncio.timeout(60):
                        while True:
                            msg = await receive()
                            if msg["type"] == "http.disconnect":
                                return
                            block = msg.get("body", b"")
                            count += len(block)
                            if count > limit:
                                return await reject(413, "Request body too large")
                            await run_in_threadpool(spool.write, block)
                            if not msg.get("more_body"):
                                break
                except TimeoutError:
                    return await reject(408, "Request body timed out")
                spool.seek(0)

                async def replay():
                    block = await run_in_threadpool(spool.read, 65536)
                    return {
                        "type": "http.request",
                        "body": block,
                        "more_body": spool.tell() < count,
                    }

                await self.app(scope, replay, outgoing)
