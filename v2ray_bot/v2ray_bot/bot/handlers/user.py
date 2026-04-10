# bot/handlers/user.py
# هندلرهای منوی کاربر

import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.config import SUPPORT_USERNAME
from bot.database import db
from bot.keyboards.user_kb import main_menu_kb, order_detail_kb
from bot.utils.helpers import format_datetime, format_order_status, format_price

logger = logging.getLogger(__name__)
router = Router(name="user")


# ── پشتیبانی ──────────────────────────────────────────────────────────────────
@router.message(F.text == "🆘 پشتیبانی")
async def support_handler(message: Message) -> None:
    await message.answer(
        "🆘 <b>پشتیبانی</b>\n\n"
        f"برای ارتباط با پشتیبانی به آیدی زیر مراجعه کنید:\n"
        f"👤 @{SUPPORT_USERNAME}\n\n"
        "⏰ ساعات پاسخگویی: ۹ صبح تا ۱۲ شب",
        parse_mode="HTML",
    )


# ── سفارشات من ────────────────────────────────────────────────────────────────
@router.message(F.text == "📦 سفارشات من")
@router.callback_query(F.data == "my_orders")
async def my_orders_handler(event: Message | CallbackQuery) -> None:
    if isinstance(event, CallbackQuery):
        user_id = event.from_user.id
        send = event.message.answer
        await event.answer()
    else:
        user_id = event.from_user.id
        send = event.answer

    orders = await db.get_user_orders(user_id)
    if not orders:
        await send(
            "📭 شما هنوز سفارشی ثبت نکرده‌اید.\n"
            "برای خرید، گزینه «🛒 خرید کانفیگ» را انتخاب کنید.",
            reply_markup=main_menu_kb(),
        )
        return

    text = "📦 <b>سفارشات من</b>\n\n"
    for o in orders[:10]:
        status_icon = {
            "pending_payment":      "⏳",
            "pending_confirmation": "🔍",
            "receipt_approved":     "✅",
            "rejected":             "❌",
            "completed":            "🎉",
        }.get(o["status"], "📋")

        text += (
            f"{status_icon} <b>سفارش #{o['id']}</b>\n"
            f"   📦 پلن: {o['plan_name']}\n"
            f"   💰 مبلغ: {format_price(o['final_price'])}\n"
            f"   📊 وضعیت: {format_order_status(o['status'])}\n"
            f"   🕐 تاریخ: {format_datetime(o['created_at'])}\n"
            "   ─────────────\n"
        )

    await send(text, parse_mode="HTML")


# ── دعوت از دوستان ────────────────────────────────────────────────────────────
@router.message(F.text == "👥 دعوت از دوستان")
async def referral_handler(message: Message) -> None:
    user_id = message.from_user.id
    bot_info = await message.bot.get_me()
    ref_link = f"https://t.me/{bot_info.username}?start=ref_{user_id}"

    ref_count = await db.get_referral_count(user_id)

    await message.answer(
        "👥 <b>سیستم دعوت از دوستان</b>\n\n"
        f"🔗 لینک اختصاصی شما:\n<code>{ref_link}</code>\n\n"
        f"👤 تعداد دوستان دعوت‌شده: <b>{ref_count}</b>\n\n"
        "هر بار که دوستی با لینک شما عضو شود، به شما اطلاع می‌دهیم. "
        "ادمین ممکن است برای دعوت‌های موفق جایزه در نظر بگیرد! 🎁",
        parse_mode="HTML",
    )
