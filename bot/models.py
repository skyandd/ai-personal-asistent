from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, String, DateTime, Integer, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from bot.db import Base


class TaskLog(Base):
    __tablename__ = "task_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False)
    date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    task_text: Mapped[str] = mapped_column(String(length=2048), nullable=False)
    task_date: Mapped[Optional[str]] = mapped_column(String(length=64), nullable=True)
    status: Mapped[str] = mapped_column(String(length=32), nullable=False)



class TaskItem(Base):
    __tablename__ = "tasks"

    # Keep string UUID to be compatible with existing JSON-based IDs
    id: Mapped[str] = mapped_column(String(length=64), primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False)
    text: Mapped[str] = mapped_column(String(length=2048), nullable=False)
    date: Mapped[Optional[str]] = mapped_column(String(length=64), nullable=True)
    done: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

