# bot/handlers/start.py
# هندلر دستور /start و بررسی عضویت کانال

import logging

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.config import ADMIN_IDS, CHANNEL_ID, CHANNEL_LINK
from bot.database import db
from bot.keyboards.user_kb import channel_join_kb, main_menu_kb

logger = logging.getLogger(__name__)
router = Router(name="start")


async def _is_channel_member(bot, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(CHANNEL_ID, user_id)
        return member.status not in ("left", "kicked", "banned")
    except Exception:
        return True  # در صورت خطا اجازه می‌دهیم


async def _register_user(message: Message, referrer_id: int | None = None) -> None:
    """ثبت‌نام یا به‌روزرسانی اطلاعات کاربر"""
    user = message.from_user
    existing = await db.get_user(user.id)

    if existing:
        # به‌روزرسانی اطلاعات در هر ورود
        await db.create_user(user.id, user.username, user.full_name, existing["referrer_id"])
        return

    # کاربر جدید
    await db.create_user(user.id, user.username, user.full_name, referrer_id)

    # ثبت رفرال
    if referrer_id and referrer_id != user.id:
        referrer = await db.get_user(referrer_id)
        if referrer:
            await db.create_referral(referrer_id, user.id)
            logger.info(f"رفرال جدید: {referrer_id} → {user.id}")

            # اطلاع به کاربر دعوت‌کننده
            try:
                await message.bot.send_message(
                    referrer_id,
                    f"🎉 <b>دوست شما با لینک دعوت شما عضو شد!</b>\n"
                    f"👤 نام: {user.full_name}\n"
                    f"کد دعوت شما: /start",
                    parse_mode="HTML",
                )
            except Exception:
                pass


# ── /start ────────────────────────────────────────────────────────────────────
@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()  # پاکسازی state های قبلی

    args = message.text.split()
    referrer_id: int | None = None

    # پردازش لینک دعوت: /start ref_12345678
    if len(args) > 1 and args[1].startswith("ref_"):
        try:
            referrer_id = int(args[1][4:])
        except ValueError:
            pass

    await _register_user(message, referrer_id)

    user = message.from_user

    # ادمین بدون بررسی کانال
    if user.id in ADMIN_IDS:
        await message.answer(
            f"👋 خوش آمدید، {user.full_name}!\n\n"
            "⚙️ شما ادمین هستید. از دستور /admin برای پنل مدیریت استفاده کنید.",
            reply_markup=main_menu_kb(),
        )
        return

    # بررسی عضویت کانال
    if not await _is_channel_member(message.bot, user.id):
        await message.answer(
            "⚠️ <b>برای استفاده از ربات باید در کانال ما عضو شوید.</b>\n\n"
            "👇 روی دکمه زیر کلیک کنید، عضو شوید، سپس «بررسی عضویت» را بزنید.",
            reply_markup=channel_join_kb(CHANNEL_LINK),
            parse_mode="HTML",
        )
        return

    await message.answer(
        f"👋 سلام <b>{user.full_name}</b>!\n\n"
        "🌐 به ربات فروش V2Ray Config خوش آمدید.\n"
        "از منوی زیر گزینه مورد نظر را انتخاب کنید:",
        reply_markup=main_menu_kb(),
        parse_mode="HTML",
    )


# ── بررسی عضویت (callback) ────────────────────────────────────────────────────
@router.callback_query(F.data == "check_join")
async def check_join_cb(callback: CallbackQuery) -> None:
    user = callback.from_user

    if not await _is_channel_member(callback.bot, user.id):
        await callback.answer("❌ هنوز عضو کانال نشده‌اید!", show_alert=True)
        return

    await callback.message.delete()
    await callback.message.answer(
        f"✅ <b>عضویت تأیید شد!</b>\n\n"
        f"👋 سلام <b>{user.full_name}</b>!\n"
        "از منوی زیر گزینه مورد نظر را انتخاب کنید:",
        reply_markup=main_menu_kb(),
        parse_mode="HTML",
    )
    await callback.answer()


# ── بازگشت به منوی اصلی ──────────────────────────────────────────────────────
@router.callback_query(F.data == "back_main")
async def back_main_cb(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.delete()
    await callback.message.answer(
        "🏠 منوی اصلی:", reply_markup=main_menu_kb()
    )
    await callback.answer()
