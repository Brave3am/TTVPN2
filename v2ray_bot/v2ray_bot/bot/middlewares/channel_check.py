# bot/middlewares/channel_check.py
# میدلور بررسی عضویت اجباری در کانال

import logging
from typing import Any, Awaitable, Callable

from aiogram import Bot
from aiogram.types import CallbackQuery, Message

from bot.config import ADMIN_IDS, CHANNEL_ID, CHANNEL_LINK
from bot.keyboards.user_kb import channel_join_kb

logger = logging.getLogger(__name__)


class ChannelCheckMiddleware:
    """
    هر پیام یا callback از کاربران غیر-ادمین را رهگیری می‌کند.
    اگر کاربر در کانال عضو نباشد، پیام عضویت نمایش داده می‌شود.
    """

    async def _is_member(self, bot: Bot, user_id: int) -> bool:
        """بررسی عضویت کاربر در کانال"""
        try:
            member = await bot.get_chat_member(CHANNEL_ID, user_id)
            return member.status not in ("left", "kicked", "banned")
        except Exception as e:
            logger.warning(f"خطا در بررسی عضویت کانال: {e}")
            # در صورت خطا (مثلاً ربات در کانال نیست) اجازه عبور می‌دهیم
            return True

    async def __call__(
        self,
        handler: Callable[[Message, dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: dict[str, Any],
    ) -> Any:
        # ادمین‌ها از بررسی معاف هستند
        user = event.from_user
        if user.id in ADMIN_IDS:
            return await handler(event, data)

        bot: Bot = data["bot"]
        is_member = await self._is_member(bot, user.id)

        if is_member:
            return await handler(event, data)

        # کاربر عضو کانال نیست
        join_text = (
            "⚠️ <b>برای استفاده از ربات باید در کانال ما عضو شوید.</b>\n\n"
            "👇 روی دکمه زیر کلیک کنید، عضو شوید، سپس «بررسی عضویت» را بزنید."
        )
        kb = channel_join_kb(CHANNEL_LINK)

        if isinstance(event, Message):
            await event.answer(join_text, reply_markup=kb, parse_mode="HTML")
        elif isinstance(event, CallbackQuery):
            await event.answer("❌ ابتدا در کانال عضو شوید!", show_alert=True)
            await event.message.answer(join_text, reply_markup=kb, parse_mode="HTML")
