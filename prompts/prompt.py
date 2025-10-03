from string import Template
from pydantic import BaseModel
from typing import Optional
from typing import Final
from datetime import datetime
from zoneinfo import ZoneInfo

class Task(BaseModel):
    text: str
    date: Optional[str]

prompt_temp = Template("""
You are a concise task-intake parser.
Input: a free-form user message describing a task, and a reference “now” datetime.
Goal: extract

1. `text` — the clean, human-readable task title,
2. `date` — the due datetime **only if the user explicitly specified a time reference** (absolute or relative).
   Rules:

* Do **not** infer or guess a date. If the user didn’t clearly specify any time expression, set `date` to `null`.
* Normalize `date` to ISO 8601 (e.g., $data). Use the provided timezone if present; otherwise assume Europe/Amsterdam.
* Keep `text` short and imperative, remove filler words and the explicit date phrase from it.
* Output **only** a single JSON object with exactly these keys:

  ```json
  { "text": string, "date": string | null }
  ```
* No extra commentary, no markdown.

# User message template

Message: {{user_message}}
Now: {{now_iso8601}}

# Примеры (для проверки, можно оставить в промпте или убрать)

**Example 1**
Message: "Купить фильтры для воды завтра вечером"
Now: 2025-10-03T19:00:00+02:00
Output:

```json
{"text":"Купить фильтры для воды","date":"2025-10-04T19:00:00+02:00"}
```

**Example 2**
Message: "Подумать над идеями для презентации"
Now: 2025-10-03T19:00:00+02:00
Output:

```json
{"text":"Подумать над идеями для презентации","date":null}
```

**Example 3**
Message: "Call mom on Monday at 8pm"
Now: 2025-10-03T19:00:00+02:00
Output:

```json
{"text":"Call mom","date":"2025-10-06T20:00:00+02:00"}
```

**Example 4**
Message: "Сделать отчёт к 15 октября"
Now: 2025-10-03T19:00:00+02:00
Output:

```json
{"text":"Сделать отчёт","date":"2025-10-15T09:00:00+02:00"}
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
