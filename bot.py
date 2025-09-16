import asyncio
import io
import qrcode
from aiogram.types import FSInputFile
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message
from config import BOT_TOKEN
from db import add_user, init_db, SessionLocal, User
from scheduler import reminder_loop

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Инициализация базы при старте
init_db()

print(qrcode.__file__)
print(dir(qrcode))

@dp.message(Command("start"))
async def start_cmd(msg: types.Message):
    user, created = add_user(msg.from_user.id, msg.from_user.username)
    if created:
        await msg.answer(f"Привет, {msg.from_user.username or 'друг'}! 🚀\n"
                         f"Ты добавлен в систему, твоя подписка активна 30 дней.\n"
                         f"Чтобы продлить её — используй /pay")
    else:
        await msg.answer("Ты уже есть в системе! Используй /pay для оплаты.")

@dp.message(Command("pay"))
async def pay_cmd(msg: Message):
    session = SessionLocal()
    user = session.query(User).filter_by(tg_id=msg.from_user.id).first()
    session.close()

    if not user:
        await msg.answer("❌ Ты ещё не зарегистрирован! Напиши /start")
        return

    tinkoff_link = f"https://www.tinkoff.ru/rm/r_dNXArGKODi.fyTixkamdp/X488T59509"

    text = (
        f"💳 Оплата подписки\n\n"
        f"📅 Подписка активна до: `{user.sub_expire}`\n"
        f"💳 Для продления:\n"
        f"1. Перейди по ссылке: `{tinkoff_link}`\n"
        f"3. Сумма: {"120"} руб.\n"
        f"4. В комментарии укажи: {user.pay_code}\n\n"
        f"После оплаты доступ будет продлен автоматически!"
    )
    await msg.answer(text, parse_mode="None")

@dp.message(Command("status"))
async def status_cmd(msg: types.Message):
    from db import SessionLocal, User
    session = SessionLocal()
    user = session.query(User).filter_by(tg_id=msg.from_user.id).first()
    if not user:
        await msg.answer("❌ Ты не зарегистрирован. Напиши /start")
    else:
        await msg.answer(
            f"📅 Подписка активна до: {user.sub_expire.date()}\n"
            f"💳 Твой код оплаты: `{user.pay_code}`",
            parse_mode="None"
        )
    session.close()

async def main():
    # Запускаем планировщик в фоне
    asyncio.create_task(reminder_loop())
    print("Планировщик напоминаний запущен")

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
