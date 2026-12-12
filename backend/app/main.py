"""beav API: creates the FastAPI app. Run from the backend folder:

    uvicorn app.main:app --reload

This file only wires things together (no business logic):
settings -> middleware -> error handlers -> routers -> Telegram bot.
"""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from .api.routers import (admin, auth, dev, forms, greeting, groups, health, insights, notifications,
                          organizations, submissions)
from .core.config import settings
from .core.database import init_db
from .core.errors import register_error_handlers
from .integrations import telegram_bot
from .monitoring.middleware import RequestMetricsMiddleware

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("beav")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    log.info("AI: %s", f"OpenRouter, model {settings.ai_model}" if settings.ai_enabled
             else "backup rules only (set OPENROUTER_API_KEY in backend/.env to use the AI model)")
    telegram_bot.start()
    yield
    telegram_bot.stop()


app = FastAPI(title="beav API", version="2.0.0", lifespan=lifespan,
              description="Volunteer registration platform: forms, applications, groups, analytics, AI and monitoring.")

app.add_middleware(RequestMetricsMiddleware)  # measures response time + status of every API request
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://127.0.0.1:5173", "http://localhost:5173"],
    allow_methods=["*"], allow_headers=["*"],
)
register_error_handlers(app)

API_PREFIX = "/api/v1"
for module in (auth, organizations, forms, submissions, groups, insights, notifications, admin, health):
    app.include_router(module.router, prefix=API_PREFIX)
if settings.dev_mode:
    app.include_router(dev.router, prefix=API_PREFIX)  # demo-only routes for the live alert demo
app.include_router(greeting.router)  # GET /api/v1/greeting (from the prototype)
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/api/v1/greeting")
