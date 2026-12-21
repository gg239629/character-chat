"""Account registration, sign-in, session state and password changes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from backend.app.accounts import accounts
from backend.app.core import services

router = APIRouter()


class AccountIn(BaseModel):
    username: str = Field(min_length=1, max_length=40)
    password: str = Field(min_length=1, max_length=128)
    invite_code: str = Field(default="", max_length=256)
    endpoint: str = Field(default="", max_length=3000)


def session_info(user, username):
    import hashlib

    return {
        "enabled": accounts.enabled(),
        "logged_in": bool(user),
        "username": username,
        "scope": hashlib.sha256(user.encode()).hexdigest()[:24] if user else "",
        "registration_mode": accounts.registration_mode(),
    }


@router.get("/api/auth/status")
def account_status(request: Request):
    user = accounts.identify(request.cookies.get("chat_session", "")) if accounts.enabled() else "owner"
    username = accounts.account_name(user) if user and accounts.enabled() else ""
    return JSONResponse(session_info(user, username), headers={"Cache-Control": "no-store"})


@router.post("/api/auth/register")
def register_account(body: AccountIn, request: Request):
    if not accounts.enabled():
        raise HTTPException(404, "账号功能尚未启用")
    services.api().auth_rate_limit(request)
    try:
        accounts.check_invite(body.invite_code)
        accounts.register(body.username, body.password)
    except ValueError as error:
        raise HTTPException(422, str(error))
    return {"ok": True}


@router.post("/api/auth/login")
def login_account(body: AccountIn, request: Request):
    if not accounts.enabled():
        raise HTTPException(404, "账号功能尚未启用")
    services.api().auth_rate_limit(request)
    if not accounts.allow_attempt("name:" + body.username.strip().lower(), 10):
        raise HTTPException(429, "尝试次数过多，请一分钟后重试")
    try:
        token, user, username = accounts.login_session(
            body.username,
            body.password,
            request.cookies.get("chat_session", ""),
            body.endpoint,
        )
    except ValueError as error:
        raise HTTPException(401, str(error))
    response = JSONResponse(
        {"ok": True, "session": session_info(user, username)}, headers={"Cache-Control": "no-store"}
    )
    response.set_cookie(
        "chat_session",
        token,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="strict",
        max_age=7 * 86400,
    )
    return response


def auth_rate_limit(request):
    if not accounts.allow_attempt("ip:" + str(request.client.host if request.client else "unknown"), 30):
        raise HTTPException(429, "操作过于频繁，请一分钟后重试")


class LogoutIn(BaseModel):
    endpoint: str = Field(default="", max_length=3000)


class PasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=10, max_length=128)
    endpoint: str = Field(default="", max_length=3000)


@router.post("/api/auth/password")
def change_account_password(body: PasswordIn, request: Request):
    if not accounts.enabled():
        raise HTTPException(404, "账号功能尚未启用")
    user = accounts.identify(request.cookies.get("chat_session", ""))
    if not user:
        raise HTTPException(401, "请先登录")
    services.api().auth_rate_limit(request)
    try:
        accounts.change_password(user, body.current_password, body.new_password, body.endpoint)
    except ValueError as error:
        raise HTTPException(422, str(error))
    response = JSONResponse({"ok": True})
    response.delete_cookie("chat_session")
    return response


@router.post("/api/auth/logout")
def logout_account(request: Request, body: LogoutIn | None = None):
    accounts.logout(request.cookies.get("chat_session", ""), body.endpoint if body else None)
    response = JSONResponse({"ok": True})
    response.delete_cookie("chat_session")
    return response
