import asyncio
import html
import os
from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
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

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN environment variable topilmadi!")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


def open_app_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📊 Esabat — Mini App",
                    web_app=WebAppInfo(url=MINI_APP_URL),
                )
            ]
        ]
    )


@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    name = html.escape((message.from_user.first_name or "Dos").strip())
    text = (
        f"👋 Assalawma aleykum, <b>{name}</b>!\n\n"
        "<b>Esabat</b> — jeke qarjıńızdı ańsat hám tez basqaratuǵın járdemshi.\n"
        "Hámme ámeliyatlar tek ǵana <b>Mini App</b> ishinde orınlanadı.\n\n"
        "👇 Baslaw ushın tómendegi túymeni basıń:"
    )
    await message.answer(
        text,
        parse_mode="HTML",
        reply_markup=open_app_keyboard(),
    )


@dp.message(F.text)
async def handle_any_text(message: Message) -> None:
    text = (
        "📌 Kiritiw hám esaplaw tek ǵana <b>Esabat Mini App</b> ishinde isleydi.\n"
        "Ótinish, tómendegi silteme arqalı Mini App’ti ashıń:\n\n"
        "<i>Iltimos, hisob-kitob uchun quyidagi tugma orqali Mini App’ni oching:</i>"
    )
    await message.answer(
        text,
        parse_mode="HTML",
        reply_markup=open_app_keyboard(),
    )


async def on_startup() -> None:
    # Chat chap pastidagi ko'k "Esabat" (Menu Button) tugmasini avtomatik yoqadi
    await bot.set_chat_menu_button(
        menu_button=MenuButtonWebApp(
            text="Esabat",
            web_app=WebAppInfo(url=MINI_APP_URL),
        )
    )


async def handle_health(_request: web.Request) -> web.Response:
    return web.Response(text="Esabat bot is running!")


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
    try:
        await on_startup()
        await dp.start_polling(bot)
    finally:
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())