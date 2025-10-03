import json
import tempfile
import uuid
from pathlib import Path
from typing import Dict, List, Optional

from config import TASKS_JSON_PATH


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
    return store.get(str(user_id), [])


def add_task(user_id: int, text: str, date: Optional[str]) -> dict:
    store = _read_all()
    tasks = store.setdefault(str(user_id), [])
    task = {"id": str(uuid.uuid4()), "text": text, "date": date}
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

