"""Public pages: landing (/), login, logout."""

from fastapi import APIRouter, Depends, Form, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import clear_session_cookie, set_session_cookie, verify_password
from app.db import get_session
from app.models import User
from app.seed import DEMO_USERS
from app.web import clean, redirect, render, safe_next

router = APIRouter()

DEMO_ACCOUNTS = [(email, role) for email, _, role in DEMO_USERS]


@router.get("/")
def landing(request: Request):
    return render(request, "landing.html")


@router.get("/login")
def login_form(request: Request, next: str = ""):
    return render(request, "login.html", next=next, email="", error=False, demo=DEMO_ACCOUNTS)


@router.post("/login")
def login(
    request: Request,
    email: str = Form(""),
    password: str = Form(""),
    next: str = Form(""),
    session: Session = Depends(get_session),
):
    email = clean(email, 255)
    user = session.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(password, user.password_hash):
        return render(
            request,
            "login.html",
            status_code=401,
            next=next,
            email=email,
            error=True,
            demo=DEMO_ACCOUNTS,
        )
    response = redirect(safe_next(next))
    set_session_cookie(response, request, user.id)
    return response


@router.post("/logout")
def logout(request: Request):
    response = redirect("/")
    clear_session_cookie(response)
    return response
