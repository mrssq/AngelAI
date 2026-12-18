"""Single-origin local API. A new bearer capability is minted by each launch."""

import asyncio
import hmac
import json
import os
from pathlib import Path
from threading import Lock

from fastapi import FastAPI
from fastapi import Request as HTTP
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from . import language, offline, providers
from .catalog import Approval, Problem, Request, Step


def create_app(engine, token, port):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    dialogs = {}
    initial = getattr(engine.adapter, "initial", None)
    lock = Lock()
    host = f"127.0.0.1:{port}"

    @app.middleware("http")
    async def boundary(req: HTTP, call_next):
        if (
            req.headers.get("host") != host
            or req.headers.get("origin", f"http://{host}") != f"http://{host}"
        ):
            return JSONResponse({"code": "denied"}, 403)
        if req.url.path.startswith("/api"):
            if not hmac.compare_digest(
                req.headers.get("authorization", "").encode(),
                ("Bearer " + token).encode(),
            ):
                return JSONResponse({"code": "denied"}, 403)
            if int(req.headers.get("content-length", "0")) > 12000:
                return JSONResponse({"code": "invalid"}, 413)
        res = await call_next(req)
        res.headers.update(
            {
                "Cache-Control": "no-store",
                "Referrer-Policy": "no-referrer",
                "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data:",
            }
        )
        return res

    @app.exception_handler(Problem)
    async def problem(req, e):
        return JSONResponse({"code": e.code}, 409)

    @app.exception_handler(RequestValidationError)
    @app.exception_handler(ValidationError)
    async def invalid(req, e):
        return JSONResponse({"code": "invalid"}, 422)

    @app.get("/api/state")
    def state():
        nonlocal initial
        a = engine.adapter
        with lock:
            startup, initial = initial, None
        return dict(
            simulated=a.simulated,
            target=a.target,
            facts=engine.facts(startup) if startup is not None else engine.facts(),
            history=engine.history(),
            defaultProvider="offline"
            if offline.FROZEN and offline.runtime.installed
            else "local",
            providers={
                "offline": {
                    "model": offline.NAME,
                    "configured": offline.runtime.installed,
                },
                **{
                    k: {
                        "model": providers.model(k),
                        "configured": k == "ollama"
                        or bool(os.getenv(k.upper() + "_API_KEY")),
                    }
                    for k in providers.MODELS
                },
            },
        )

    @app.post("/api/plans")
    def preview(req: Request):
        with lock:
            if len(dialogs) >= 100 and req.conversation not in dialogs:
                dialogs.pop(next(iter(dialogs)))
            d = dialogs.setdefault(req.conversation, language.Dialogue())
            steps = language.plan(req, d)
            if isinstance(steps, dict):
                return steps
        return engine.preview(steps, req.provider)

    @app.post("/api/plans/{pid}/approve")
    def approve(pid: str, body: Approval):
        return engine.approve(pid, body)

    @app.post("/api/plans/{pid}/replan")
    def replan(pid: str):
        p = engine.get(pid)
        if p["status"] not in (
            "expired",
            "restart_required",
            "interrupted",
            "failed",
            "blocked",
        ):
            raise Problem("stale")
        return engine.preview(
            language.order([Step.model_validate(s) for s in p["steps"]]), p["provider"]
        )

    @app.post("/api/plans/{pid}/cancel")
    def cancel(pid: str):
        return engine.cancel(pid)

    @app.get("/api/plans/{pid}")
    def get(pid: str):
        return engine.get(pid)

    @app.get("/api/plans/{pid}/events")
    async def events(pid: str):
        engine.get(pid)

        async def stream():
            seen = 0
            while True:
                p = engine.get(pid)
                if len(p["events"]) > seen:
                    yield "data: " + json.dumps(p) + "\n\n"
                    seen = len(p["events"])
                if p["status"] != "running":
                    break
                await asyncio.sleep(0.25)

        return StreamingResponse(stream(), media_type="text/event-stream")

    dist = Path(__file__).resolve().parent.parent / "dist"
    if dist.exists():
        app.mount("/", StaticFiles(directory=dist, html=True))
    return app
