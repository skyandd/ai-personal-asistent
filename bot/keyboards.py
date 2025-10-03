from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)


MAIN_KB = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="Добавить задачу"), KeyboardButton(text="Удалить задачу")],
              [KeyboardButton(text="Список задач")]],
    resize_keyboard=True,
    one_time_keyboard=False,
)


def make_delete_keyboard(tasks: list[dict]) -> InlineKeyboardMarkup:
    buttons = []
    for t in tasks:
        title = t.get("text", "(без названия)")
        date = t.get("date")
        label = f"{title[:32]}" + (f" — {date}" if date else "")
        buttons.append([InlineKeyboardButton(text=label, callback_data=f"del:{t['id']}")])
    if not buttons:
        buttons = [[InlineKeyboardButton(text="Нет задач", callback_data="noop")]]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

