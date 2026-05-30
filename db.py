"""Слой работы с базой. SQLite через aiosqlite — без лишних зависимостей."""

import aiosqlite

DB_PATH = "bookings.db"


async def init_db() -> None:
    """Создаёт таблицу записей, если её ещё нет."""
    async with aiosqlite.connect(DB_PATH) as conn:
        await conn.execute(
            """
            CREATE TABLE IF NOT EXISTS bookings (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                service TEXT    NOT NULL,
                slot    TEXT    NOT NULL,
                name    TEXT    NOT NULL,
                phone   TEXT    NOT NULL,
                created TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        await conn.commit()


async def add_booking(user_id: int, service: str, slot: str, name: str, phone: str) -> int:
    """Сохраняет запись и возвращает её номер."""
    async with aiosqlite.connect(DB_PATH) as conn:
        cur = await conn.execute(
            "INSERT INTO bookings (user_id, service, slot, name, phone) VALUES (?, ?, ?, ?, ?)",
            (user_id, service, slot, name, phone),
        )
        await conn.commit()
        return cur.lastrowid


async def list_bookings(user_id: int):
    """Возвращает записи пользователя: [(id, service, slot), ...]."""
    async with aiosqlite.connect(DB_PATH) as conn:
        cur = await conn.execute(
            "SELECT id, service, slot FROM bookings WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        )
        return await cur.fetchall()
