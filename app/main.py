"""Application entry: probes, security headers, language cookie, routers."""

import logging
from pathlib import Path
from urllib.parse import quote, urlsplit

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import auth
from app.db import get_engine
from app.i18n import STRINGS
from app.models import User
from app.routes import dashboard, projects, public, requirements, runs, sprints, tests
from app.web import render

log = logging.getLogger("traceboard")

app = FastAPI(title="TraceBoard", docs_url=None, redoc_url=None, openapi_url=None)


# Probes stay free of auth and database session dependencies.
@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/readyz")
def readyz():
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception as exc:  # any failure means "not ready"
        log.warning("readyz: database unreachable (%s)", type(exc).__name__)
        return JSONResponse({"status": "unavailable"}, status_code=503)
    return {"status": "ok"}


def cross_site(request: Request) -> bool:
    """Reject state-changing requests sent by another website (CSRF, incl. /login, /logout)."""
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return False
    fetch_site = request.headers.get("sec-fetch-site")
    if fetch_site:
        return fetch_site not in ("same-origin", "none")
    origin = request.headers.get("origin")
    return bool(origin) and urlsplit(origin).netloc != request.headers.get("host")


PUBLIC_PATHS = {"/", "/login", "/healthz", "/readyz"}


def public_path(path: str) -> bool:
    return path in PUBLIC_PATHS or path.startswith("/static/")


def load_user(request: Request) -> User | None:
    user_id = auth.user_id_from_request(request)
    if user_id is None:
        return None
    with Session(get_engine()) as session:
        return session.get(User, user_id)


@app.middleware("http")
async def security(request: Request, call_next):
    if cross_site(request):
        return PlainTextResponse("Cross-site request rejected", status_code=403)
    request.state.user = load_user(request)
    if request.state.user is None and not public_path(request.url.path):
        if request.headers.get("hx-request"):
            return PlainTextResponse("Unauthorized", status_code=401)
        next_path = request.url.path
        if request.url.query:
            next_path += "?" + request.url.query
        return RedirectResponse(f"/login?next={quote(next_path)}", status_code=303)
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    lang = request.query_params.get("lang")
    if lang in STRINGS:
        response.set_cookie("lang", lang, max_age=31536000, samesite="lax", httponly=True)
    return response


def error_page(request: Request, status_code: int):
    key = f"error.{status_code}"
    if key not in STRINGS["tr"]:
        key = "error.422"
    return render(request, "error.html", status_code=status_code, message_key=key)


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    return error_page(request, exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, _: RequestValidationError):
    return error_page(request, 422)


app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
app.include_router(public.router)
app.include_router(dashboard.router)
app.include_router(projects.router)
app.include_router(requirements.router)
app.include_router(tests.router)
app.include_router(sprints.router)
app.include_router(runs.router)
