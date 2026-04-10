# bot/main.py
# نقطه ورود اصلی ربات – راه‌اندازی، رجیستر هندلرها و اجرا

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from bot.config import BOT_TOKEN, validate_config
from bot.database.db import close_db, init_db
from bot.handlers import admin, order, start, user
from bot.middlewares.channel_check import ChannelCheckMiddleware

# ── تنظیم لاگ ─────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


async def main() -> None:
    # بررسی متغیرهای محیطی
    try:
        validate_config()
    except EnvironmentError as e:
        logger.critical(f"❌ خطای پیکربندی: {e}")
        sys.exit(1)

    # راه‌اندازی پایگاه داده
    logger.info("🗄 در حال اتصال به پایگاه داده...")
    await init_db()

    # ساخت ربات
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    # ساخت Dispatcher با MemoryStorage
    # برای محیط‌های چند-نمونه‌ای، RedisStorage توصیه می‌شود
    dp = Dispatcher(storage=MemoryStorage())

    # ── ثبت Middlewareها ──────────────────────────────────────────────────────
    channel_mw = ChannelCheckMiddleware()
    dp.message.middleware(channel_mw)
    dp.callback_query.middleware(channel_mw)

    # ── ثبت روترها (ترتیب مهم است) ────────────────────────────────────────────
    dp.include_router(admin.router)   # ادمین اول تا override نشود
    dp.include_router(start.router)
    dp.include_router(order.router)
    dp.include_router(user.router)

    # ── هوک‌های راه‌اندازی و خاموشی ──────────────────────────────────────────
    @dp.startup()
    async def on_startup() -> None:
        me = await bot.get_me()
        logger.info(f"✅ ربات @{me.username} راه‌اندازی شد!")

    @dp.shutdown()
    async def on_shutdown() -> None:
        await close_db()
        logger.info("🔴 ربات متوقف شد.")

    # ── شروع polling ──────────────────────────────────────────────────────────
    logger.info("🚀 در حال شروع polling...")
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())
