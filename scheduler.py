import asyncio
from aiogram import Bot
from config import BOT_TOKEN
from db import get_expiring_users

bot = Bot(token=BOT_TOKEN)

async def send_reminders():
    for days in [5, 1]:
        users = get_expiring_users(days)
        for user_data in users:
            try:
                text = f"👋 Привет, @{user_data['username'] or user_data['tg_id']}!\n" \
                       f"Твоя подписка закончится через {days} дней.\n" \
                       f"Не забудь продлить по QR или СБП.\n" \
                       f"Комментарий к оплате: <code>{user_data['pay_code']}</code>"

                await bot.send_message(user_data['tg_id'], text, parse_mode="HTML")
            except Exception as e:
                print(f"Не удалось отправить сообщение {user_data['tg_id']}: {e}")

async def reminder_loop():
    while True:
        try:
            await send_reminders()
            await asyncio.sleep(3600)  # Проверяем раз в час
        except Exception as e:
            print(f"Ошибка в reminder_loop: {e}")
            await asyncio.sleep(60)
