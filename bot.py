# pip install aiogram aiohttp
import os
import asyncio
from aiohttp import web
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

# ==== НАСТРОЙКИ ====
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
WEBHOOK_HOST = os.getenv("RENDER_EXTERNAL_URL")
WEBHOOK_PATH = "/webhook"
WEBHOOK_URL = f"{WEBHOOK_HOST}{WEBHOOK_PATH}"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

reports = {}

@dp.message(Command("start"))
async def start(msg: types.Message):
    await msg.answer(
        "Пришли /report @username причина\n"
        "Или список: /report @user1, @user2, @user3 причина"
    )

@dp.message(Command("report"))
async def report(msg: types.Message):
    args = msg.text.split(maxsplit=2)
    if len(args) < 3:
        await msg.answer("Формат: /report @user1, @user2 причина")
        return

    targets_str = args[1]
    reason = args[2]
    
    targets = [t.strip() for t in targets_str.replace(',', ' ').split() if t.strip()]
    
    if not targets:
        await msg.answer("Не найдены юзернеймы.")
        return

    await msg.answer(f"⏳ Начинаю отправку жалоб на {len(targets)} целей...")

    user_id = msg.from_user.id
    success_count = 0

    for target in targets:
        reports.setdefault(target, []).append({
            "from": user_id,
            "reason": reason
        })
        
        try:
            await bot.send_message(
                ADMIN_ID,
                f"🚨 Новая жалоба\nЦель: {target}\nОт: {user_id}\nПричина: {reason}\nВсего: {len(reports[target])}"
            )
            success_count += 1
        except Exception as e:
            await msg.answer(f"❌ Ошибка по {target}: {e}")
        
        await asyncio.sleep(1.5)

    await msg.answer(f"✅ Готово! Отправлено жалоб на {success_count} из {len(targets)}.")

@dp.message(Command("stats"))
async def stats(msg: types.Message):
    if msg.from_user.id != ADMIN_ID:
        return
    if not reports:
        await msg.answer("Жалоб нет")
        return
    text = "\n".join(f"{k}: {len(v)}" for k, v in reports.items())
    await msg.answer(f"📊 Статистика:\n{text}")

async def on_startup(app):
    await bot.set_webhook(WEBHOOK_URL)
    print(f"Webhook set to {WEBHOOK_URL}")

async def on_shutdown(app):
    await bot.delete_webhook()

def main():
    app = web.Application()
    app.on_startup.append(on_startup)
    app.on_shutdown.append(on_shutdown)

    handler = SimpleRequestHandler(dispatcher=dp, bot=bot)
    handler.register(app, path=WEBHOOK_PATH)

    setup_application(app, dp, bot=bot)

    port = int(os.getenv("PORT", 8080))
    web.run_app(app, host="0.0.0.0", port=port)

if __name__ == "__main__":
    main()
