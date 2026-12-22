import asyncio
import datetime
import html
import json
import os
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MenuButtonWebApp,
    Message,
    WebAppInfo,
)

# Tokenni Render / server "Environment Variables" bo'limidan oladi (kodga yozmang!)
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
MINI_APP_URL = "https://kannazarovkamil27-hub.github.io/esabat/"
REMINDERS_FILE = "reminders.json"
UZ_TZ = datetime.timezone(datetime.timedelta(hours=5))  # Nukus / Toshkent (UTC+5)
REMINDER_HOUR = 20
REMINDER_MINUTE = 0

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN environment variable topilmadi!")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


def load_subscribers() -> set[int]:
    try:
        if os.path.exists(REMINDERS_FILE):
            with open(REMINDERS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return set(int(x) for x in data if str(x).isdigit())
    except Exception:
        pass
    return set()


def save_subscribers(subs: set[int]) -> None:
    try:
        with open(REMINDERS_FILE, "w", encoding="utf-8") as f:
            json.dump(sorted(subs), f)
    except Exception:
        pass


subscribers: set[int] = load_subscribers()


def open_app_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📊 Esapshi — Mini App",
                    web_app=WebAppInfo(url=MINI_APP_URL),
                )
            ]
        ]
    )


@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    if message.from_user:
        subscribers.add(message.from_user.id)
        save_subscribers(subscribers)
    name = html.escape((message.from_user.first_name or "Dos").strip())
    text = (
        f"👋 Assalawma aleykum, <b>{name}</b>!\n\n"
        "<b>Esapshi</b> — jeke qarjıńızdı ańsat hám tez basqaratuǵın járdemshi.\n"
        "Hámme ámeliyatlar tek ǵana <b>Mini App</b> ishinde orınlanadı.\n"
        "🔔 Kúnlik esletpe qosılǵan (hár kúni <b>20:00</b>). Óshiriw/qosıw: /esletpe\n\n"
        "👇 Baslaw ushın tómendegi túymeni basıń:"
    )
    await message.answer(
        text,
        parse_mode="HTML",
        reply_markup=open_app_keyboard(),
    )


@dp.message(Command("esletpe"))
async def cmd_toggle_reminder(message: Message) -> None:
    if not message.from_user:
        return
    uid = message.from_user.id
    if uid in subscribers:
        subscribers.remove(uid)
        save_subscribers(subscribers)
        await message.answer(
            "🔕 Kúnlik esletpe <b>óshirildi</b>.\nQayta qosıw ushın /esletpe jazıń.",
            parse_mode="HTML",
        )
    else:
        subscribers.add(uid)
        save_subscribers(subscribers)
        await message.answer(
            "🔔 Kúnlik esletpe <b>qosıldı</b>!\nHár kúni saat <b>20:00</b> da (Nukus waqtı) esletpe alasız.",
            parse_mode="HTML",
        )


@dp.message(F.text)
async def handle_any_text(message: Message) -> None:
    text = (
        "📌 Kiritiw hám esaplaw tek ǵana <b>Esapshi Mini App</b> ishinde isleydi.\n"
        "Ótinish, tómendegi silteme arqalı Mini App’ti ashıń:\n\n"
        "<i>Iltimos, hisob-kitob uchun quyidagi tugma orqali Mini App’ni oching:</i>"
    )
    await message.answer(
        text,
        parse_mode="HTML",
        reply_markup=open_app_keyboard(),
    )


async def daily_reminder_loop() -> None:
    last_sent_date: str | None = None
    while True:
        try:
            now = datetime.datetime.now(UZ_TZ)
            today_str = now.strftime("%Y-%m-%d")
            if (
                now.hour == REMINDER_HOUR
                and now.minute == REMINDER_MINUTE
                and last_sent_date != today_str
            ):
                last_sent_date = today_str
                reminder_text = (
                    "🌙 <b>Kúnlik esletpe!</b>\n\n"
                    "Búgingi kiris hám shıǵıslarıńızdı jazıp qoyıwdı umıtpań ✍️\n"
                    "<i>Bugungi daromad va xarajatlaringizni kiritib qo‘ying.</i>"
                )
                for uid in list(subscribers):
                    try:
                        await bot.send_message(
                            uid,
                            reminder_text,
                            parse_mode="HTML",
                            reply_markup=open_app_keyboard(),
                        )
                    except Exception:
                        # Foydalanuvchi botni bloklagan bo'lsa, o'chirib tashlaymiz
                        pass
        except Exception:
            pass
        await asyncio.sleep(25)


async def on_startup() -> None:
    await bot.set_chat_menu_button(
        menu_button=MenuButtonWebApp(
            text="Esapshi",
            web_app=WebAppInfo(url=MINI_APP_URL),
        )
    )


async def handle_health(_request: web.Request) -> web.Response:
    return web.Response(text="Esapshi bot is running!")


async def start_health_server() -> web.AppRunner:
    # Render Free Web Service ochiq PORT talab qiladi
    app = web.Application()
    app.router.add_get("/", handle_health)
    app.router.add_get("/health", handle_health)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", "10000"))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    return runner


async def main() -> None:
    runner = await start_health_server()
    reminder_task = asyncio.create_task(daily_reminder_loop())
    try:
        await on_startup()
        await dp.start_polling(bot)
    finally:
        reminder_task.cancel()
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())