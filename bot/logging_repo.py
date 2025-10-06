from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from bot.models import TaskLog


def log_task_event(session: Session, user_id: int, task_text: str, task_date: str | None, status: str) -> None:
    event = TaskLog(
        user_id=user_id,
        date=datetime.now(timezone.utc),
        task_text=task_text,
        task_date=task_date,
        status=status,
    )
    session.add(event)


