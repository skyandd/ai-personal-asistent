## Personal Assistant Telegram Bot

Simple aiogram bot to add/delete tasks. Voice uses Whisper; parsing uses GPT-4o with a strict JSON schema (`prompts/prompt.py`). Tasks are stored in a JSON file per user.

### Features
- Add task: send text or voice
- Delete task: choose from inline list
- JSON storage in `data/tasks.json`
- Task action logs in Postgres (`task_logs`)

### Requirements
- Python 3.10+
- Env vars: `TELEGRAM_BOT_TOKEN`, `OPENAI_API_KEY`, optional: `DATABASE_URL`

### Setup
1. Create and activate venv
```bash
python3 -m venv .venv && source .venv/bin/activate
```
2. Install deps
```bash
pip install -r requirements.txt
```
3. Set env
```bash
export TELEGRAM_BOT_TOKEN=<your_telegram_token>
export OPENAI_API_KEY=<your_openai_key>
```
4. Run bot
```bash
python -m bot.main
```

### Notes
- Default timezone: Europe/Amsterdam
- Parsed schema: `{ "text": string, "date": string | null }`

### База данных и миграции (Alembic)

- Таблица `task_logs`: `user_id`, `date`, `task_text`, `task_date`, `status`.
- SQLAlchemy 2.0; Alembic для миграций. Пример запуска локально:
```bash
export DATABASE_URL="postgresql+psycopg2://postgres:postgres@localhost:5432/postgres"
alembic upgrade head
```


### Запуск в Docker

Требования: установлен Docker (и опционально Make, если хотите использовать `Makefile`).

1. Создайте `.env` с переменными окружения
   ```bash
   TELEGRAM_BOT_TOKEN=<ваш_телеграм_токен>
   OPENAI_API_KEY=<ваш_openai_api_key>
   # Необязательно для БД:
   # DATABASE_URL=postgresql+psycopg2://postgres:postgres@db:5432/postgres
   # DB_POOL_SIZE=5
   # DB_MAX_OVERFLOW=10
   # DB_ECHO=false
   # Необязательно:
   # DATA_DIR указывает каталог данных внутри контейнера (по умолчанию /app/data)
   # TASKS_JSON_PATH путь к файлу задач внутри контейнера (по умолчанию /app/data/tasks.json)
   # DATA_DIR="/app/data"
   # TASKS_JSON_PATH="/app/data/tasks.json"
   ```

2. Соберите образ
   - Через Makefile (образ по умолчанию: `personal-assistant-bot:latest`):
     ```bash
     make build
     ```
   - Или напрямую Docker:
     ```bash
     docker build --no-cache --platform=linux/arm64 -t personal-assistant-bot:latest .
     ```

3. Запустите контейнеры (бот + Postgres)
   ```bash
   docker compose up -d --build
   ```
   Полезные команды:
   ```bash
   make logs     # смотреть логи
   make restart  # перезапустить контейнеры
   make down     # остановить и удалить контейнеры
   make clean    # удалить образ
   ```

4. Где хранится состояние
- Все данные (файл задач) по умолчанию сохраняются в каталоге контейнера `/app/data`.
   - Благодаря монтированию `-v $(pwd)/data:/app/data` они будут лежать у вас на хосте в `./data/`.
   - Путь к файлу можно переопределить переменной `TASKS_JSON_PATH`.

5. Обновление конфигурации
   - Изменили `.env`? Перезапустите контейнер: `make restart` или `docker rm -f personal-assistant-bot &&` запустите снова.

