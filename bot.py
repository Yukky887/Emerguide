import asyncio
import datetime
import io
import qrcode
from aiogram.types import FSInputFile
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message
from config import BOT_TOKEN
from db import add_user, init_db, SessionLocal, User
from scheduler import reminder_loop
from aiogram import Router, F
from aiogram.types import LabeledPrice, Message, PreCheckoutQuery
from aiogram.types import SuccessfulPayment
from datetime import datetime, timezone, timedelta

router = Router()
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
    prices = [LabeledPrice(label="Подписка на 1 месяц", amount=1000)]

    await msg.answer_invoice(
        title="Подписка на VPN",
        description="Оформление подписки на 30 дней",
        payload="subscription_1m",
        provider_token="",
        currency="XTR",
        prices=prices,
        start_parameter="subscription"
    )


@dp.message(Command("test_pay"))
async def test_pay_cmd(msg: Message):
    keyboard = types.InlineKeyboardMarkup(
        inline_keyboard=[
            [types.InlineKeyboardButton(text="✅ Подтвердить тестовую оплату", callback_data="confirm_test_payment")]
        ]
    )

    await msg.answer(
        "🧪 <b>Тестовая оплата</b>\n\n"
        "Это имитация оплаты без использования реальных средств.\n"
        "Нажмите кнопку ниже чтобы подтвердить тестовую оплату и активировать подписку.",
        reply_markup=keyboard,
        parse_mode="HTML"
    )


@dp.callback_query(F.data == "confirm_test_payment")
async def confirm_test_payment(callback: types.CallbackQuery):
    user_id = callback.from_user.id

    session = SessionLocal()
    user = session.query(User).filter_by(tg_id=user_id).first()

    if user:
        # Исправление: используем современный способ получения времени
        user.sub_expire = datetime.now(timezone.utc) + timedelta(days=30)
        session.commit()

        # Исправление: правильное редактирование сообщения
        try:
            await callback.message.edit_text(
                "✅ <b>Тестовая оплата прошла успешно!</b>\n\n"
                f"📅 Ваша подписка активна до: {user.sub_expire.strftime('%d.%m.%Y %H:%M')}\n"
                "🎉 Теперь у вас есть полный доступ к VPN сервису!",
                parse_mode="HTML"
            )
        except Exception as e:
            print(f"Ошибка редактирования сообщения: {e}")
            await callback.answer("Оплата подтверждена!")

    else:
        try:
            await callback.message.edit_text(
                "❌ Ошибка: пользователь не найден. Напишите /start для регистрации."
            )
        except Exception as e:
            print(f"Ошибка редактирования сообщения: {e}")
            await callback.answer("Ошибка: пользователь не найден")

    session.close()
    await callback.answer()


@dp.pre_checkout_query()
async def pre_checkout(pre_checkout_query: PreCheckoutQuery):
    await pre_checkout_query.answer(ok=True)


@dp.message(F.successful_payment)
async def successful_payment(msg: Message):
    session = SessionLocal()
    user = session.query(User).filter_by(tg_id=msg.from_user.id).first()

    if user:
        current_time = datetime.now(timezone.utc)

        if user.sub_expire and user.sub_expire > current_time:
            new_expire = user.sub_expire + timedelta(days=30)
        else:
            new_expire = current_time + timedelta(days=30)

        user.sub_expire = new_expire
        session.commit()

        await msg.answer(
            f"✅ Оплата прошла успешно! Подписка продлена до {new_expire.strftime('%d.%m.%Y %H:%M')}"
        )
    else:
        await msg.answer("❌ Ошибка: пользователь не найден. Напишите /start для регистрации.")

    session.close()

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
