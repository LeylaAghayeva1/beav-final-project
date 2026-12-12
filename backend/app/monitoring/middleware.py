"""Measure every API request: how long it took and its status code.

A plain ASGI middleware (no extra libraries). It feeds metrics.record_request(),
which powers the "API response time (p95)" and "API server error rate" metrics.
"""
import time

from . import metrics


class RequestMetricsMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        # Only measure our API (not static files or the docs page)
        if scope["type"] != "http" or not scope["path"].startswith("/api/"):
            await self.app(scope, receive, send)
            return

        start = time.perf_counter()
        status = {"code": 500}  # if the app crashes before answering, it is a 500

        async def send_and_remember_status(message):
            if message["type"] == "http.response.start":
                status["code"] = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, send_and_remember_status)
        finally:
            metrics.record_request((time.perf_counter() - start) * 1000, status["code"])
