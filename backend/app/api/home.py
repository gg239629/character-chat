"""Workspace preferences, background jobs and conversation reset."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.app.core.context import chat_world
from backend.app.infrastructure import (
    storage,
    task_health,
)

router = APIRouter()


class HomeSettingsIn(BaseModel):
    initiative_enabled: bool


@router.get("/api/home/settings")
def home_settings():
    from backend.app.runtime import initiative_control

    return {
        "initiative_enabled": initiative_control.enabled(storage.scope.get()[0], chat_world.get()["id"])
    }


@router.get("/api/home/task-health")
def background_health():
    return {"failures": task_health.report(storage.scope.get()[0], chat_world.get()["id"])}


@router.post("/api/home/tasks/{stage}/{identity}/retry")
def retry_background_task(stage: str, identity: str):
    try:
        return task_health.retry(storage.scope.get()[0], chat_world.get()["id"], stage, identity)
    except PermissionError:
        raise HTTPException(404, "Task unavailable")
    except ValueError as error:
        raise HTTPException(409, str(error))


@router.put("/api/home/settings")
def update_home_settings(body: HomeSettingsIn):
    from backend.app.runtime import initiative_control

    value = initiative_control.set_enabled(
        storage.scope.get()[0], chat_world.get()["id"], body.initiative_enabled
    )
    return {"initiative_enabled": value}


class ResetStoryIn(BaseModel):
    confirm: bool = False


@router.post("/api/home/reset")
def reset_from_home(body: ResetStoryIn):
    if not body.confirm:
        raise HTTPException(422, "请确认删除聊天记录与记忆")
    from backend.app.world import story_reset

    try:
        return story_reset.reset_story(storage.scope.get()[0], chat_world.get()["id"], backup=False)
    except RuntimeError as exc:
        raise HTTPException(409, str(exc))
