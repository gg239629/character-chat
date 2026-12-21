"""Account-only journal and saved excerpts. Neither is part of a conversation."""

from datetime import date
from time import time
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import Float, String, Text, delete, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, Session, mapped_column

from backend.app.infrastructure import storage

router = APIRouter(prefix="/api/notebook")


class Day(storage.Base):
    __tablename__ = "notebook_days"
    owner: Mapped[str] = mapped_column(String(128), primary_key=True)
    day: Mapped[str] = mapped_column(String(10), primary_key=True)
    mood: Mapped[str] = mapped_column(String(10))
    text: Mapped[str] = mapped_column(Text)
    version: Mapped[int]


class Quote(storage.Base):
    __tablename__ = "notebook_quotes"
    owner: Mapped[str] = mapped_column(String(128), primary_key=True)
    message: Mapped[str] = mapped_column(String(64), primary_key=True)
    author: Mapped[str] = mapped_column(String(80))
    text: Mapped[str] = mapped_column(Text)
    saved: Mapped[float] = mapped_column(Float)


class Entry(BaseModel):
    mood: Literal["开心", "平静", "疲惫", "烦躁", "低落", ""] = ""
    text: str = Field(default="", max_length=4000)
    version: int = Field(ge=0)


class Excerpt(BaseModel):
    message: str = Field(pattern=r"^[a-zA-Z0-9_:-]{1,64}$")
    author: str = Field(min_length=1, max_length=80)
    text: str = Field(min_length=1, max_length=32000)


class Search(BaseModel):
    query: str = Field(default="", max_length=100)
    offset: int = Field(default=0, ge=0)


@router.get("/days")
def month_entries(month: str = Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")):
    user = storage.scope.get()[0]
    with Session(storage.get_store().engine) as db:
        rows = db.scalars(select(Day).where(Day.owner == user, Day.day.startswith(month + "-")))
        return {row.day: {"mood": row.mood, "text": row.text, "version": row.version} for row in rows}


def conflict():
    return HTTPException(409, "这天的日记已在别处修改。请先复制草稿，再重新打开。")


@router.put("/days/{day}")
def save_day(day: date, entry: Entry):
    user = storage.scope.get()[0]
    key = day.isoformat()
    if not entry.mood and not entry.text.strip():
        raise HTTPException(422, "选一个心情，或写下一句话。")
    content = dict(mood=entry.mood, text=entry.text.strip(), version=entry.version + 1)
    with Session(storage.get_store().engine) as db:
        if entry.version == 0:
            db.add(Day(owner=user, day=key, **content))
        else:
            result = db.execute(
                update(Day)
                .where(
                    Day.owner == user,
                    Day.day == key,
                    Day.version == entry.version,
                )
                .values(**content)
            )
            if not result.rowcount:
                raise conflict()
        try:
            db.commit()
        except IntegrityError:
            raise conflict()
    return content


@router.delete("/days/{day}")
def remove_day(day: date, version: int):
    with Session(storage.get_store().engine) as db:
        result = db.execute(
            delete(Day).where(
                Day.owner == storage.scope.get()[0],
                Day.day == day.isoformat(),
                Day.version == version,
            )
        )
        if not result.rowcount:
            raise conflict()
        db.commit()
    return {"ok": True}


@router.post("/quotes")
def save_quote(item: Excerpt):
    # Store the user-selected copy only. Never resolve a client-supplied ID into private history.
    key = (storage.scope.get()[0], item.message)
    with Session(storage.get_store().engine) as db:
        db.add(Quote(owner=key[0], message=key[1], text=item.text, author=item.author, saved=time()))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            if not db.get(Quote, key):
                raise
    return {"ok": True}


@router.post("/quotes/marks")
def saved_marks(messages: list[str]):
    if len(messages) > 200 or any(len(mid) > 64 for mid in messages):
        raise HTTPException(422, "一次最多读取 200 个书签。")
    with Session(storage.get_store().engine) as db:
        return list(
            db.scalars(
                select(Quote.message).where(
                    Quote.owner == storage.scope.get()[0],
                    Quote.message.in_(messages),
                )
            )
        )


@router.post("/quotes/search")
def quotes(search: Search):
    stmt = select(Quote).where(Quote.owner == storage.scope.get()[0])
    term = search.query.strip()
    if term:
        stmt = stmt.where(
            or_(Quote.text.contains(term, autoescape=True), Quote.author.contains(term, autoescape=True))
        )
    with Session(storage.get_store().engine) as db:
        rows = list(
            db.scalars(stmt.order_by(Quote.saved.desc(), Quote.message).offset(search.offset).limit(31))
        )
        return {
            "more": len(rows) > 30,
            "items": [
                {"message": q.message, "text": q.text, "author": q.author, "saved": q.saved}
                for q in rows[:30]
            ],
        }


@router.delete("/quotes/{message}")
def unpin(message: str):
    with Session(storage.get_store().engine) as db:
        db.execute(delete(Quote).where(Quote.owner == storage.scope.get()[0], Quote.message == message))
        db.commit()
    return {"ok": True}
