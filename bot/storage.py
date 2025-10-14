import json
import tempfile
import uuid
from pathlib import Path
from typing import Dict, List, Optional

from bot.config import TASKS_JSON_PATH
from bot.db import session_scope
from bot.models import TaskItem
import uuid


def _ensure_file(path: Path) -> None:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({}, ensure_ascii=False, indent=2), encoding="utf-8")


def _read_all() -> Dict[str, List[dict]]:
    _ensure_file(TASKS_JSON_PATH)
    try:
        return json.loads(TASKS_JSON_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def _atomic_write(path: Path, data: dict) -> None:
    with tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8", dir=str(path.parent)) as tmp:
        json.dump(data, tmp, ensure_ascii=False, indent=2)
        tmp_path = Path(tmp.name)
    tmp_path.replace(path)


def list_tasks(user_id: int) -> List[dict]:
    # Prefer DB as source of truth. Fall back to JSON if table is empty
    with session_scope() as s:
        rows = (
            s.query(TaskItem)
            .filter(TaskItem.user_id == user_id, TaskItem.done.is_(False))
            .order_by(TaskItem.created_at.asc())
            .all()
        )
        if rows:
            return [
                {"id": r.id, "text": r.text, "date": r.date, "done": r.done}
                for r in rows
            ]
    # Legacy JSON fallback
    store = _read_all()
    tasks = store.get(str(user_id), [])
    return [t for t in tasks if not t.get("done")]


def add_task(user_id: int, text: str, date: Optional[str]) -> dict:
    new_id = str(uuid.uuid4())
    with session_scope() as s:
        s.add(TaskItem(id=new_id, user_id=user_id, text=text, date=date, done=False))
    return {"id": new_id, "text": text, "date": date, "done": False}


def delete_task(user_id: int, task_id: str) -> bool:
    with session_scope() as s:
        row = s.get(TaskItem, task_id)
        if not row or row.user_id != user_id:
            return False
        s.delete(row)
        return True


def get_task(user_id: int, task_id: str) -> Optional[dict]:
    with session_scope() as s:
        row = s.get(TaskItem, task_id)
        if row and row.user_id == user_id:
            return {"id": row.id, "text": row.text, "date": row.date, "done": row.done}
    store = _read_all()
    for t in store.get(str(user_id), []):
        if t.get("id") == task_id:
            return t
    return None


def complete_task(user_id: int, task_id: str, done: bool = True) -> bool:
    with session_scope() as s:
        row = s.get(TaskItem, task_id)
        if not row or row.user_id != user_id:
            return False
        row.done = done
        return True


# NOTE: Legacy JSON storage is kept for backward compatibility / migration.
# Primary source of truth is the database.

