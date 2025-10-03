import asyncio
import base64
import os
import tempfile
from pathlib import Path
from typing import Optional

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery

from openai import OpenAI

from config import TELEGRAM_BOT_TOKEN, OPENAI_API_KEY
from keyboards import MAIN_KB, make_delete_keyboard
from storage import list_tasks, add_task, delete_task
from prompts.prompt import Task, build_prompt, now_iso8601


class AddTaskStates(StatesGroup):
    waiting_for_input = State()


def _get_openai_client() -> OpenAI:
    api_key = OPENAI_API_KEY or os.getenv("OPENAI_API_KEY", "")
    return OpenAI(api_key=api_key) if api_key else OpenAI()


async def _run_blocking(func, *args, **kwargs):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, lambda: func(*args, **kwargs))


async def parse_task_with_gpt(user_text: str) -> Optional[Task]:
    client = _get_openai_client()
    prompt = build_prompt(user_text, now_iso8601())
    def _call():
        response = client.responses.parse(
            model="gpt-4o-2024-08-06",
            input=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": user_text},
            ],
            text_format=Task,
        )
        return response.output_parsed

    try:
        return await _run_blocking(_call)
    except Exception:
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
        return await _run_blocking(_call)
    except Exception:
        return None


router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Выберите действие:",
        reply_markup=MAIN_KB,
    )


@router.message(F.text == "Добавить задачу")
async def add_task_start(message: Message, state: FSMContext):
    await state.set_state(AddTaskStates.waiting_for_input)
    await message.answer("Отправьте текст задачи или голосовое сообщение.")


@router.message(AddTaskStates.waiting_for_input, F.voice)
async def handle_voice(message: Message, state: FSMContext, bot: Bot):
    # Download voice to temp file
    voice = message.voice
    if voice is None:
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
        text = None

    if not text:
        await message.answer("Не удалось распознать голос. Отправьте текст или другое голосовое.")
        return

    task = await parse_task_with_gpt(text)
    if not task:
        await message.answer("Не удалось разобрать задачу. Попробуйте переформулировать.")
        return

    saved = add_task(message.from_user.id, task.text, task.date)
    await state.clear()
    pretty = f"Добавлено: {saved['text']}" + (f" — {saved['date']}" if saved.get('date') else "")
    await message.answer(pretty, reply_markup=MAIN_KB)


@router.message(AddTaskStates.waiting_for_input, F.text)
async def handle_text_task(message: Message, state: FSMContext):
    task = await parse_task_with_gpt(message.text)
    if not task:
        await message.answer("Не удалось разобрать задачу. Попробуйте переформулировать.")
        return
    saved = add_task(message.from_user.id, task.text, task.date)
    await state.clear()
    pretty = f"Добавлено: {saved['text']}" + (f" — {saved['date']}" if saved.get('date') else "")
    await message.answer(pretty, reply_markup=MAIN_KB)


@router.message(F.text == "Удалить задачу")
async def delete_task_start(message: Message):
    tasks = list_tasks(message.from_user.id)
    if not tasks:
        await message.answer("У вас нет задач.", reply_markup=MAIN_KB)
        return
    await message.answer("Выберите задачу для удаления:", reply_markup=make_delete_keyboard(tasks))


@router.message(F.text == "Список задач")
async def list_tasks_cmd(message: Message):
    tasks = list_tasks(message.from_user.id)
    if not tasks:
        await message.answer("У вас нет задач.", reply_markup=MAIN_KB)
        return
    # pretty list
    lines = []
    for idx, t in enumerate(tasks, start=1):
        date = f" — {t.get('date')}" if t.get('date') else ""
        lines.append(f"{idx}. {t.get('text', '(без названия)')}{date}")
    await message.answer("\n".join(lines), reply_markup=make_delete_keyboard(tasks))


@router.callback_query(F.data.startswith("del:"))
async def delete_task_cb(call: CallbackQuery):
    task_id = call.data.split(":", 1)[1]
    ok = delete_task(call.from_user.id, task_id)
    tasks = list_tasks(call.from_user.id)
    if ok:
        await call.message.edit_text("Задача удалена. Выберите остальные для удаления или закройте окно.", reply_markup=make_delete_keyboard(tasks))
    else:
        await call.answer("Не удалось удалить задачу.", show_alert=False)


async def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set")

    bot = Bot(token=TELEGRAM_BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

