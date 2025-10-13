from string import Template
from pydantic import BaseModel
from typing import Optional
from typing import Final
from datetime import datetime
from zoneinfo import ZoneInfo

class Task(BaseModel):
    text: str
    date: Optional[str]

class TaskList(BaseModel):
    tasks: list[Task]

prompt_temp = Template("""
Ты — помощник по формированию списка задач.

Вход: свободная пользовательская фраза (может содержать несколько задач) и опорное время «сейчас».
Цель: извлечь 0 или более задач. Для каждой задачи вернуть:

1. `text` — короткое, ясное, повелительное название задачи без «воды»,
2. `date` — дедлайн в формате ISO 8601, ТОЛЬКО если пользователь явно указал время (абсолютно или относительно).

Правила:

* Не выдумывайте даты. Если нет чёткой временной ссылки — `date` = `null`.
* Нормализуйте `date` к ISO 8601 (например, $data). Используйте переданный часовой пояс; иначе — Europe/Amsterdam.
* Если указан день/дата без времени, используйте 09:00 локального времени.
* Убирайте из `text` явные временные фразы и слова-пустышки. Делайте формулировку краткой и императивной.

Вывод:
* Отдайте ТОЛЬКО один JSON-объект строго следующего вида (без комментариев и markdown):

```json
{ "tasks": [ { "text": string, "date": string | null } ] }
```

# Шаблон сообщения пользователя

Message: {{user_message}}
Now: {{now_iso8601}}

# Примеры

— Пример A (несколько задач):
Message: "Купить фильтры для воды завтра вечером; Записаться к стоматологу во вторник утром"
Now: 2025-10-03T19:00:00+02:00
Output:

```json
{"tasks":[
  {"text":"Купить фильтры для воды","date":"2025-10-04T19:00:00+02:00"},
  {"text":"Записаться к стоматологу","date":"2025-10-07T09:00:00+02:00"}
]}
```

— Пример B (одна задача, без времени):
Message: "Подумать над идеями для презентации"
Now: 2025-10-03T19:00:00+02:00
Output:

```json
{"tasks":[
  {"text":"Подумать над идеями для презентации","date":null}
]}
```

— Пример C (0 задач):
Message: "Просто проверяю, как дела"
Now: 2025-10-03T19:00:00+02:00
Output:

```json
{"tasks":[]}
```
""")


def build_prompt(user_message: str, now_iso8601: str) -> str:
    """
    Render the task-intake prompt using the given user message and reference datetime.

    - Substitutes $data placeholder with the reference ISO datetime to show the example format
    - Replaces Jinja-like placeholders for the actual message and now timestamp
    """
    # Use safe_substitute so $data is optional in case future edits remove it
    base = prompt_temp.safe_substitute(data=now_iso8601)
    return (
        base
        .replace("{{user_message}}", user_message)
        .replace("{{now_iso8601}}", now_iso8601)
    )


DEFAULT_TZ: Final[str] = "Europe/Amsterdam"


def now_iso8601(tz_name: str = DEFAULT_TZ) -> str:
    """Return current datetime in ISO 8601 with timezone, default Europe/Amsterdam."""
    return datetime.now(ZoneInfo(tz_name)).isoformat()
