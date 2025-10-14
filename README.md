## Персональный Telegram-бот помощник

aiogram-бот для добавления/удаления задач. Текст и голос поддерживаются: голос распознаётся Whisper, парсинг задач делает GPT‑4o по строгой JSON‑схеме (`prompts/prompt.py`). Задачи хранятся в JSON на пользователя, события действий — в Postgres (`task_logs`).

### Возможности
- Добавление задач: текстом или голосом
- Удаление задач: из inline-списка
- Локальное хранение задач в `data/` (или `data_test/` для тестов)
- Логи действий в БД (таблица `task_logs`)

### Стек
- aiogram 3, OpenAI SDK, SQLAlchemy 2, Alembic, Docker, Postgres

### Переменные окружения
- `TELEGRAM_BOT_TOKEN` — токен Telegram-бота (обязательно)
- `OPENAI_API_KEY` — ключ OpenAI (обязательно)
- `OPENAI_PROXY_URL` — опционально, HTTP(S) прокси для OpenAI
- `APP_ENV` — окружение: `prod` (по умолчанию) или `test`
- `DATA_DIR` — каталог данных; по умолчанию:
  - `./data` при `APP_ENV=prod`
  - `./data_test` при `APP_ENV=test`
- `TASKS_JSON_PATH` — путь к JSON-файлу задач (по умолчанию `<DATA_DIR>/tasks.json`)
- `DATABASE_URL` — строка подключения к прод-БД
- `DATABASE_URL_TEST` — строка подключения к тест-БД (по умолчанию Postgres контейнера)
- `DB_POOL_SIZE` (по умолчанию `5`), `DB_MAX_OVERFLOW` (по умолчанию `10`), `DB_ECHO` (`true/false`)

— Контейнер запускается в UTC. При необходимости задайте `TZ` в Docker.

---

### Быстрый старт (локально)
Требования: Python 3.12+

1) Создайте окружение и установите зависимости
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

2) Установите переменные окружения (или создайте `.env`)
```bash
export TELEGRAM_BOT_TOKEN=... 
export OPENAI_API_KEY=...
# при необходимости:
# export APP_ENV=prod            # по умолчанию prod
# export OPENAI_PROXY_URL=...
# export DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/postgres
# export DB_ECHO=false
```

3) (Опционально) База данных и миграции
Если хотите логировать события в Postgres, поднимите БД и примените миграции:
```bash
export DATABASE_URL="postgresql+psycopg2://postgres:postgres@localhost:5432/postgres"
alembic upgrade head
```

4) Запуск бота
```bash
python -m bot.main
```

— Для тестового запуска локально задайте `APP_ENV=test`. В этом случае данные пойдут в `./data_test`, а БД по умолчанию — `DATABASE_URL_TEST`.

---

### Запуск в Docker
Требования: Docker (и опционально Make для удобных команд).

1) Создайте `.env` в корне проекта:
```bash
TELEGRAM_BOT_TOKEN=<ваш_телеграм_токен>
OPENAI_API_KEY=<ваш_openai_api_key>
# Опционально:
# OPENAI_PROXY_URL=
# APP_ENV=prod                  # для прод-сервиса не обязательно
# DATABASE_URL=postgresql+psycopg2://postgres:postgres@db:5432/postgres
# DATABASE_URL_TEST=postgresql+psycopg2://postgres:postgres@db:5432/postgres_test
# DB_POOL_SIZE=5
# DB_MAX_OVERFLOW=10
# DB_ECHO=false
# DATA_DIR=/app/data
# TASKS_JSON_PATH=/app/data/tasks.json
```

2) Сборка образа
```bash
docker build -t personal-assistant-bot:latest .
```

3) Прод-режим (приложение + Postgres)
— Явно указывайте сервисы, чтобы не запускать тестовый бот параллельно:
```bash
docker compose up -d --build db bot
```
Миграции выполняются автоматически при старте бота (`alembic upgrade head` заложен в команду контейнера).

4) Тестовый режим
— Поднимите отдельный бот с `APP_ENV=test` и тестовой БД (создаётся автоматически при старте `db`):
```bash
docker compose up -d --build db bot_test
```
В тестовом режиме данные сохраняются в `./data_test` (в контейнере — `/app/data_test`).

5) Полезные команды
```bash
docker compose logs -f bot         # логи прод-бота
docker compose logs -f bot_test    # логи тест-бота
docker compose restart bot         # рестарт прод-бота
docker compose down -v             # остановить и удалить контейнеры и volume БД
```

— Makefile доступен для части операций (`make build`, `make logs`, `make restart`, `make down`), но `make up` поднимет все сервисы. Для предотвращения одновременного запуска двух ботов используйте явные команды `docker compose up ... db bot` или `db bot_test`.

---

### База данных и миграции (детали)
- Таблица `task_logs`: `user_id`, `date`, `task_text`, `task_date`, `status`.
- Alembic окружение автоматически выбирает URL в зависимости от `APP_ENV`.
- Ручной прогон миграций в контейнере (по необходимости):
```bash
docker compose run --rm bot alembic upgrade head
```

---

### Хранение данных
- Прод: задачи в `./data/tasks.json` (примонтировано как `/app/data`).
- Тест: задачи в `./data_test/tasks.json`.
- Переопределить путь можно через `DATA_DIR`/`TASKS_JSON_PATH`.

### Примечания
- Не запускайте одновременно `bot` и `bot_test` с одним и тем же `TELEGRAM_BOT_TOKEN`.
- Контейнеры работают в UTC. При необходимости пробросьте переменную `TZ`.
- Схема результата парсинга: `{ "text": string, "date": string | null }`.
