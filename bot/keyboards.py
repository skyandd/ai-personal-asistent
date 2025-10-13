from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)


MAIN_KB = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="Добавить задачу"), KeyboardButton(text="Список задач")]],
    resize_keyboard=True,
    one_time_keyboard=False,
)


ADD_KB = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="Закончить")], [KeyboardButton(text="Список задач")]],
    resize_keyboard=True,
    one_time_keyboard=False,
)


def make_tasks_keyboard(tasks: list[dict]) -> InlineKeyboardMarkup:
    buttons = []
    for t in tasks:
        title = t.get("text", "(без названия)")
        date = t.get("date")
        done = t.get("done") is True
        mark = "✅ " if done else ""
        label = f"{mark}{title[:32]}" + (f" — {date}" if date else "")
        buttons.append([InlineKeyboardButton(text=label, callback_data=f"task:{t['id']}")])
    if not buttons:
        buttons = [[InlineKeyboardButton(text="Нет задач", callback_data="noop")]]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def make_task_actions_keyboard(task_id: str, is_done: bool) -> InlineKeyboardMarkup:
    actions_row = [
        InlineKeyboardButton(text=("✅ Выполнено" if is_done else "✅ Выполнить"), callback_data=f"done:{task_id}"),
        InlineKeyboardButton(text="🗑 Удалить", callback_data=f"del:{task_id}"),
    ]
    back_row = [InlineKeyboardButton(text="⬅️ Назад", callback_data="back:list")]
    return InlineKeyboardMarkup(inline_keyboard=[actions_row, back_row])


# Google integration was removed

