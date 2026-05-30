"""Телеграм-бот записи на услуги.

Простой бот для записи клиентов: выбор услуги, даты и времени,
сохранение заявки в SQLite. Написан на aiogram 3.x с FSM.

Запуск:
    1. Создайте бота у @BotFather, получите токен
    2. Скопируйте .env.example в .env и впишите BOT_TOKEN
    3. pip install -r requirements.txt
    4. python bot.py
"""

import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from dotenv import load_dotenv

import db

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")

SERVICES = {
    "haircut": ("Стрижка", 60),
    "color": ("Окрашивание", 120),
    "styling": ("Укладка", 45),
}
TIME_SLOTS = ["10:00", "12:00", "14:00", "16:00", "18:00"]


class Booking(StatesGroup):
    """Шаги записи: услуга → время → имя → телефон."""
    service = State()
    slot = State()
    name = State()
    phone = State()


def services_kb() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"{title} ({mins} мин)", callback_data=f"svc:{key}")]
        for key, (title, mins) in SERVICES.items()
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def slots_kb() -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=t, callback_data=f"slot:{t}")] for t in TIME_SLOTS]
    return InlineKeyboardMarkup(inline_keyboard=rows)


dp = Dispatcher()


@dp.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "Здравствуйте! Это бот записи салона «Образ».\n"
        "Выберите услугу:",
        reply_markup=services_kb(),
    )
    await state.set_state(Booking.service)


@dp.message(Command("my"))
async def cmd_my(message: Message):
    """Показать активные записи пользователя."""
    rows = await db.list_bookings(message.from_user.id)
    if not rows:
        await message.answer("У вас пока нет записей. Нажмите /start, чтобы записаться.")
        return
    text = "Ваши записи:\n\n" + "\n".join(
        f"• {svc} — {slot} (№{bid})" for bid, svc, slot in rows
    )
    await message.answer(text)


@dp.callback_query(Booking.service, F.data.startswith("svc:"))
async def pick_service(call: CallbackQuery, state: FSMContext):
    key = call.data.split(":", 1)[1]
    title, _ = SERVICES[key]
    await state.update_data(service=title)
    await call.message.edit_text(f"Услуга: {title}\nВыберите время:", reply_markup=slots_kb())
    await state.set_state(Booking.slot)
    await call.answer()


@dp.callback_query(Booking.slot, F.data.startswith("slot:"))
async def pick_slot(call: CallbackQuery, state: FSMContext):
    slot = call.data.split(":", 1)[1]
    await state.update_data(slot=slot)
    await call.message.edit_text(f"Время: {slot}\nКак вас зовут?")
    await state.set_state(Booking.name)
    await call.answer()


@dp.message(Booking.name, F.text)
async def get_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if len(name) < 2:
        await message.answer("Имя слишком короткое, попробуйте ещё раз.")
        return
    await state.update_data(name=name)
    await message.answer("Оставьте номер телефона для подтверждения:")
    await state.set_state(Booking.phone)


@dp.message(Booking.phone, F.text)
async def get_phone(message: Message, state: FSMContext):
    phone = message.text.strip()
    digits = "".join(c for c in phone if c.isdigit())
    if len(digits) < 10:
        await message.answer("Похоже, номер неполный. Введите телефон ещё раз.")
        return

    data = await state.get_data()
    booking_id = await db.add_booking(
        user_id=message.from_user.id,
        service=data["service"],
        slot=data["slot"],
        name=data["name"],
        phone=phone,
    )
    await message.answer(
        f"Готово! Вы записаны:\n\n"
        f"Услуга: {data['service']}\n"
        f"Время: {data['slot']}\n"
        f"Имя: {data['name']}\n\n"
        f"Номер записи: №{booking_id}. Ждём вас!"
    )
    await state.clear()


async def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN не задан. Скопируйте .env.example в .env и впишите токен.")
    await db.init_db()
    bot = Bot(BOT_TOKEN)
    logger.info("Бот запущен")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
