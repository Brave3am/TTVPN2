# bot/config.py
# تنظیمات اصلی ربات - تمام مقادیر از متغیرهای محیطی خوانده می‌شوند

import os
from dotenv import load_dotenv

# بارگذاری فایل .env در محیط development
load_dotenv()


def _get_admin_ids() -> list[int]:
    """تبدیل رشته آی‌دی ادمین‌ها به لیست عدد صحیح"""
    raw = os.getenv("ADMIN_IDS", "")
    if not raw:
        return []
    try:
        return [int(x.strip()) for x in raw.split(",") if x.strip()]
    except ValueError:
        return []


# ── اطلاعات ربات ──────────────────────────────────────────────────────────────
BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")

# ── ادمین‌ها ───────────────────────────────────────────────────────────────────
ADMIN_IDS: list[int] = _get_admin_ids()

# ── کانال اجباری ──────────────────────────────────────────────────────────────
CHANNEL_ID: str = os.getenv("CHANNEL_ID", "")          # @username یا -100xxxxx
CHANNEL_LINK: str = os.getenv("CHANNEL_LINK", "")      # لینک دعوت کانال

# ── پایگاه داده ───────────────────────────────────────────────────────────────
# Railway به صورت خودکار DATABASE_URL را تنظیم می‌کند
DATABASE_URL: str = os.getenv("DATABASE_URL", "")

# ── اطلاعات پرداخت ────────────────────────────────────────────────────────────
PAYMENT_INFO: str = os.getenv(
    "PAYMENT_INFO",
    "💳 شماره کارت تنظیم نشده است\nلطفاً متغیر PAYMENT_INFO را در Railway تنظیم کنید"
).replace("\\n", "\n")

# ── پشتیبانی ──────────────────────────────────────────────────────────────────
SUPPORT_USERNAME: str = os.getenv("SUPPORT_USERNAME", "admin")


def validate_config() -> bool:
    """بررسی اینکه تمام متغیرهای ضروری تنظیم شده‌اند"""
    required = {
        "BOT_TOKEN": BOT_TOKEN,
        "DATABASE_URL": DATABASE_URL,
        "CHANNEL_ID": CHANNEL_ID,
        "CHANNEL_LINK": CHANNEL_LINK,
    }
    missing = [k for k, v in required.items() if not v]
    if missing:
        raise EnvironmentError(
            f"متغیرهای محیطی ضروری تنظیم نشده‌اند: {', '.join(missing)}"
        )
    if not ADMIN_IDS:
        raise EnvironmentError("ADMIN_IDS باید حداقل یک آی‌دی داشته باشد")
    return True
