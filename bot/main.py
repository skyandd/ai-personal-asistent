import asyncio
import base64
import os
import httpx
import logging
import sys
import tempfile
from pathlib import Path
from datetime import datetime, date
from typing import Optional

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery

from openai import OpenAI

from bot.config import TELEGRAM_BOT_TOKEN, OPENAI_API_KEY, OPENAI_PROXY_URL
from bot.keyboards import MAIN_KB, ADD_KB, make_tasks_keyboard, make_task_actions_keyboard
from bot.storage import list_tasks, add_task, delete_task, get_task, complete_task
from bot.db import session_scope
from bot.logging_repo import log_task_event
# Google integration removed
from prompts.prompt import TaskList, build_prompt, now_iso8601


# Configure logging to stdout so Docker captures logs
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("task_assistant")


class AddTaskStates(StatesGroup):
    waiting_for_input = State()


# Words that should finish/cancel add mode (handle both cases)
FINISH_WORDS = {
    "Финиш", "финиш",
    "Закончить", "закончить",
    "Стоп", "стоп",
    "Отмена", "отмена",
    "/cancel",
    "Готово", "готово",
    "Завершить", "завершить",
}

def _get_openai_client() -> OpenAI:
    api_key = OPENAI_API_KEY or os.getenv("OPENAI_API_KEY", "")
    openai_proxy = OPENAI_PROXY_URL or os.getenv("OPENAI_PROXY_URL", "")
    if openai_proxy:
        logger.info("Using OpenAI proxy")
    return OpenAI(api_key=api_key, http_client=httpx.Client(proxy=openai_proxy) if openai_proxy else None)


async def _run_blocking(func, *args, **kwargs):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, lambda: func(*args, **kwargs))

def _format_date_short(date_str: str | None) -> str:
    if not date_str:
        return ""
    dt = datetime.fromisoformat(date_str)
    return dt.date().isoformat()

async def parse_tasks_with_gpt(user_text: str) -> Optional[TaskList]:
    client = _get_openai_client()
    prompt = build_prompt(user_text, now_iso8601())
    def _call():
        response = client.responses.parse(
            model="gpt-4o-2024-08-06",
            input=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": user_text},
            ],
            text_format=TaskList,
        )
        return response.output_parsed

    try:
        logger.info("Parsing tasks with GPT", extra={})
        result = await _run_blocking(_call)
        if result is None:
            logger.info("GPT parse returned None")
        else:
            tasks_count = len(getattr(result, "tasks", []) or [])
            logger.info("GPT parse succeeded: tasks_count=%d", tasks_count)
        return result
    except Exception:
        logger.exception("GPT parse failed")
        return None


async def transcribe_voice_to_text(file_path: Path) -> Optional[str]:
    client = _get_openai_client()

    def _call():
        with open(file_path, "rb") as f:
            tr = client.audio.transcriptions.create(
                model="whisper-1",
                file=f,
                # language="ru",
                # prompt="Это стенограмма задач и напоминаний.",
            )
        return tr.text if hasattr(tr, "text") else None

    try:
        logger.info("Transcribing voice: %s", str(file_path))
        text = await _run_blocking(_call)
        if text:
            logger.info("Transcription succeeded, %d chars", len(text))
        else:
            logger.info("Transcription returned empty text")
        return text
    except Exception:
        logger.exception("Transcription failed")
        return None


router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    logger.info("/start from user_id=%s", message.from_user.id if message.from_user else "?")
    await message.answer(
        "Привет! Выберите действие:",
        reply_markup=MAIN_KB,
    )


@router.message(F.text == "Добавить задачу")
async def add_task_start(message: Message, state: FSMContext):
    logger.info("Add task flow started by user_id=%s", message.from_user.id if message.from_user else "?")
    await state.set_state(AddTaskStates.waiting_for_input)
    await message.answer(
        "Режим добавления: отправляйте задачи (текстом или голосом). По завершению, нажмите «Закончить».",
        reply_markup=ADD_KB,
    )


@router.message(AddTaskStates.waiting_for_input, F.voice)
async def handle_voice(message: Message, state: FSMContext, bot: Bot):
    # Download voice to temp file
    voice = message.voice
    if voice is None:
        logger.info("Voice message missing from user_id=%s", message.from_user.id if message.from_user else "?")
        await message.answer("Не удалось получить голосовое сообщение.")
        return
    try:
        with tempfile.TemporaryDirectory() as td:
            tmp_path = Path(td) / f"{voice.file_unique_id}.ogg"
            # Try aiogram v3 style download
            try:
                file = await bot.get_file(voice.file_id)
                await bot.download_file(file.file_path, tmp_path)
            except Exception:
                # Fallback: try direct helper
                await bot.download(voice, destination=tmp_path)  # type: ignore

            text = await transcribe_voice_to_text(tmp_path)
    except Exception:
        logger.exception("Failed to download/transcribe voice")
        text = None

    if not text:
        logger.info("Voice transcription empty for user_id=%s", message.from_user.id if message.from_user else "?")
        await message.answer("Не удалось распознать голос. Отправьте текст или другое голосовое.")
        return

    parsed = await parse_tasks_with_gpt(text)
    if not parsed:
        logger.info("GPT failed to parse voice text for user_id=%s", message.from_user.id if message.from_user else "?")
        await message.answer("Не удалось разобрать задачу. Попробуйте переформулировать.")
        return

    tasks = getattr(parsed, "tasks", []) or []
    if not tasks:
        await message.answer(
            "Не удалось создать задачу. Попробуйте переформулировать текст.",
            reply_markup=ADD_KB,
        )
        return

    added = []
    for t in tasks:
        saved = add_task(message.from_user.id, t.text, t.date)
        try:
            with session_scope() as s:
                log_task_event(s, message.from_user.id, saved["text"], saved.get("date"), "added")
        except Exception:
            logger.exception("DB log failed for add (voice)")
        added.append(saved)
    logger.info("Tasks added from voice for user_id=%s count=%d", message.from_user.id if message.from_user else "?", len(added))
    lines = [
        (f"• {it['text']}" + (f" — {_format_date_short(it.get('date'))}" if it.get('date') else ""))
        for it in added
    ]
    summary = "Добавлено задач: " + str(len(added)) + "\n" + "\n".join(lines)
    # Ensure we remain in add mode for subsequent messages
    await state.set_state(AddTaskStates.waiting_for_input)
    await message.answer(summary + "\n\nМожете отправлять следующую задачу или нажмите «Закончить».", reply_markup=ADD_KB)


@router.message(AddTaskStates.waiting_for_input, F.text)
async def handle_text_task(message: Message, state: FSMContext):
    # If user presses another main menu button while waiting for task input,
    # do not treat it as a task. Route to the corresponding action instead.
    if message.text in ("Удалить задачу", "Список задач"):
        await state.clear()
        if message.text == "Удалить задачу":
            await delete_task_start(message)
        else:
            await list_tasks_cmd(message)
        return
    # Finish/cancel is handled by a dedicated global handler below
    if message.text == "Добавить задачу":
        # Already in add flow; gently remind the user
        await message.answer("Вы уже в режиме добавления. Отправьте текст задачи или голосовое сообщение, либо нажмите «Закончить».", reply_markup=ADD_KB)
        return
    logger.info("Text received from user_id=%s: %s", message.from_user.id if message.from_user else "?", message.text[:200])
    parsed = await parse_tasks_with_gpt(message.text)
    if not parsed:
        logger.info("GPT failed to parse text for user_id=%s", message.from_user.id if message.from_user else "?")
        await message.answer("Не удалось разобрать задачу. Попробуйте переформулировать.")
        return
    tasks = getattr(parsed, "tasks", []) or []
    if not tasks:
        await message.answer(
            "Не удалось создать задачу. Попробуйте переформулировать текст.",
            reply_markup=ADD_KB,
        )
        return
    added = []
    for t in tasks:
        saved = add_task(message.from_user.id, t.text, t.date)
        try:
            with session_scope() as s:
                log_task_event(s, message.from_user.id, saved["text"], saved.get("date"), "added")
        except Exception:
            logger.exception("DB log failed for add (text)")
        added.append(saved)
    logger.info("Tasks added from text for user_id=%s count=%d", message.from_user.id if message.from_user else "?", len(added))
    lines = [
        (f"• {it['text']}" + (f" — {_format_date_short(it.get('date'))}" if it.get('date') else ""))
        for it in added
    ]
    summary = "Добавлено задач: " + str(len(added)) + "\n" + "\n".join(lines)
    # Ensure we remain in add mode for subsequent messages
    await state.set_state(AddTaskStates.waiting_for_input)
    await message.answer(summary + "\n\nМожете отправлять следующую задачу или нажмите «Закончить».", reply_markup=ADD_KB)


@router.message(F.text.in_(FINISH_WORDS))
async def add_task_finish(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Готово. Возвращаюсь в главное меню.", reply_markup=MAIN_KB)


@router.message(F.text == "Удалить задачу")
async def delete_task_start(message: Message):
    # Legacy entry point; show the same tasks list
    tasks = list_tasks(message.from_user.id)
    logger.info("Delete requested, user_id=%s tasks_count=%d", message.from_user.id if message.from_user else "?", len(tasks))
    if not tasks:
        await message.answer("У вас нет задач.", reply_markup=MAIN_KB)
        return
    await message.answer("Список задач:", reply_markup=make_tasks_keyboard(tasks))


@router.message(F.text == "Список задач")
async def list_tasks_cmd(message: Message):
    tasks = list_tasks(message.from_user.id)
    logger.info("List requested, user_id=%s tasks_count=%d", message.from_user.id if message.from_user else "?", len(tasks))
    if not tasks:
        await message.answer("У вас нет задач.", reply_markup=MAIN_KB)
        return
    await message.answer("Список задач:", reply_markup=make_tasks_keyboard(tasks))


## Removed Google calendar command


@router.callback_query(F.data.startswith("task:"))
async def select_task_cb(call: CallbackQuery):
    task_id = call.data.split(":", 1)[1]
    task = get_task(call.from_user.id, task_id)
    if not task:
        await call.answer("Задача не найдена", show_alert=False)
        return
    # If task is already completed, do not show it and return to list
    if task.get("done") is True:
        tasks = list_tasks(call.from_user.id)
        if not tasks:
            await call.message.edit_text("У вас нет задач.")
            return
        await call.message.edit_text("Список задач:", reply_markup=make_tasks_keyboard(tasks))
        return
    title = task.get("text", "(без названия)")
    date = task.get("date")
    done = task.get("done") is True
    status = "✅ Выполнено" if done else "⏳ В работе"
    text = f"Задача: {title}" + (f"\nДата: {date}" if date else "") + f"\nСтатус: {status}"
    await call.message.edit_text(text, reply_markup=make_task_actions_keyboard(task_id, done))


@router.callback_query(F.data.startswith("done:"))
async def complete_task_cb(call: CallbackQuery):
    task_id = call.data.split(":", 1)[1]
    task = get_task(call.from_user.id, task_id)
    if not task:
        await call.answer("Задача не найдена", show_alert=False)
        return
    # Always mark as completed; completed tasks should disappear from UI
    if task.get("done") is True:
        # Already completed — just return to list
        tasks = list_tasks(call.from_user.id)
        if not tasks:
            await call.message.edit_text("У вас нет задач.")
            return
        await call.message.edit_text("Список задач:", reply_markup=make_tasks_keyboard(tasks))
        return
    ok = complete_task(call.from_user.id, task_id, True)
    if not ok:
        await call.answer("Не удалось обновить задачу", show_alert=False)
        return
    try:
        with session_scope() as s:
            log_task_event(s, call.from_user.id, task.get("text", ""), task.get("date"), "completed")
    except Exception:
        logger.exception("DB log failed for complete")
    # After completion, go back to filtered list (completed tasks hidden)
    tasks = list_tasks(call.from_user.id)
    if not tasks:
        await call.message.edit_text("Задача выполнена. У вас нет задач.")
        return
    await call.message.edit_text("Задача выполнена. Список задач:", reply_markup=make_tasks_keyboard(tasks))
    await call.answer("Выполнено", show_alert=False)


@router.callback_query(F.data == "back:list")
async def back_to_list_cb(call: CallbackQuery):
    tasks = list_tasks(call.from_user.id)
    if not tasks:
        await call.message.edit_text("У вас нет задач.")
        return
    await call.message.edit_text("Список задач:", reply_markup=make_tasks_keyboard(tasks))


@router.callback_query(F.data.startswith("del:"))
async def delete_task_cb(call: CallbackQuery):
    task_id = call.data.split(":", 1)[1]
    to_delete = get_task(call.from_user.id, task_id)
    ok = delete_task(call.from_user.id, task_id)
    tasks = list_tasks(call.from_user.id)
    if ok:
        logger.info("Task deleted user_id=%s id=%s", call.from_user.id if call.from_user else "?", task_id)
        try:
            with session_scope() as s:
                log_task_event(s, call.from_user.id, (to_delete.get("text") if to_delete else ""), (to_delete.get("date") if to_delete else None), "deleted")
        except Exception:
            logger.exception("DB log failed for delete")
        if tasks:
            await call.message.edit_text("Список задач:", reply_markup=make_tasks_keyboard(tasks))
        else:
            await call.message.edit_text("Задача удалена. У вас нет задач.")
    else:
        logger.info("Task delete failed user_id=%s id=%s", call.from_user.id if call.from_user else "?", task_id)
        await call.answer("Не удалось удалить задачу.", show_alert=False)


async def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set")
    logger.info("Starting bot; token_length=%d", len(TELEGRAM_BOT_TOKEN))
    bot = Bot(token=TELEGRAM_BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    logger.info("Polling started")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

