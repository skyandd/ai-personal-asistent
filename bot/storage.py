import json
import tempfile
import uuid
from pathlib import Path
from typing import Dict, List, Optional

from bot.config import TASKS_JSON_PATH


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
    store = _read_all()
    tasks = store.get(str(user_id), [])
    # Hide completed tasks from UI-level listing
    return [t for t in tasks if not t.get("done")]


def add_task(user_id: int, text: str, date: Optional[str]) -> dict:
    store = _read_all()
    tasks = store.setdefault(str(user_id), [])
    task = {"id": str(uuid.uuid4()), "text": text, "date": date, "done": False}
    tasks.append(task)
    _atomic_write(TASKS_JSON_PATH, store)
    return task


def delete_task(user_id: int, task_id: str) -> bool:
    store = _read_all()
    uid = str(user_id)
    if uid not in store:
        return False
    before = len(store[uid])
    store[uid] = [t for t in store[uid] if t.get("id") != task_id]
    after = len(store[uid])
    if before == after:
        return False
    _atomic_write(TASKS_JSON_PATH, store)
    return True


def get_task(user_id: int, task_id: str) -> Optional[dict]:
    store = _read_all()
    for t in store.get(str(user_id), []):
        if t.get("id") == task_id:
            return t
    return None


def complete_task(user_id: int, task_id: str, done: bool = True) -> bool:
    store = _read_all()
    uid = str(user_id)
    if uid not in store:
        return False
    updated = False
    for t in store[uid]:
        if t.get("id") == task_id:
            t["done"] = done
            updated = True
            break
    if not updated:
        return False
    _atomic_write(TASKS_JSON_PATH, store)
    return True


# NOTE: JSON storage is intentionally kept as-is for tasks themselves.
# Database is used for immutable logging of task actions/events.

