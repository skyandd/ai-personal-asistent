## Personal Assistant Telegram Bot

Simple aiogram bot to add/delete tasks. Voice uses Whisper; parsing uses GPT-4o with a strict JSON schema (`prompts/prompt.py`). Tasks are stored in a JSON file per user.

### Features
- Add task: send text or voice
- Delete task: choose from inline list
- JSON storage in `data/tasks.json`

### Requirements
- Python 3.10+
- Env vars: `TELEGRAM_BOT_TOKEN`, `OPENAI_API_KEY`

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
export TELEGRAM_BOT_TOKEN="<your_telegram_token>"
export OPENAI_API_KEY="<your_openai_key>"
```
4. Run bot
```bash
python -m bot.main
```

### Notes
- Default timezone: Europe/Amsterdam
- Parsed schema: `{ "text": string, "date": string | null }`

