import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
OPENAI_PROXY_URL: str = os.getenv("OPENAI_PROXY_URL", "")

APP_ENV: str = os.getenv("APP_ENV", "prod").lower()

# Data directory separation by environment (prod/test/dev)
DEFAULT_DATA_DIR = Path.cwd() / ("data_test" if APP_ENV in ("test", "testing") else "data")
DATA_DIR = Path(os.getenv("DATA_DIR", DEFAULT_DATA_DIR))
DATA_DIR.mkdir(parents=True, exist_ok=True)

TASKS_JSON_PATH = Path(os.getenv("TASKS_JSON_PATH", DATA_DIR / "tasks.json"))

# Database
DATABASE_URL_TEST: str = os.getenv("DATABASE_URL_TEST", "postgresql+psycopg2://postgres:postgres@db:5432/postgres_test")
DATABASE_URL: str = os.getenv(
    "DATABASE_URL",
    DATABASE_URL_TEST if APP_ENV in ("test", "testing") else "postgresql+psycopg2://postgres:postgres@db:5432/postgres",
)
DB_POOL_SIZE: int = int(os.getenv("DB_POOL_SIZE", "5"))
DB_MAX_OVERFLOW: int = int(os.getenv("DB_MAX_OVERFLOW", "10"))
DB_ECHO: bool = os.getenv("DB_ECHO", "false").lower() == "true"

# Google OAuth config removed

