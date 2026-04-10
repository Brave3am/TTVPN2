# bot/keyboards/user_kb.py
# کیبوردهای کاربر

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

# ── منوی اصلی ─────────────────────────────────────────────────────────────────
def main_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="🛒 خرید کانفیگ"),
                KeyboardButton(text="🔄 تمدید اشتراک"),
            ],
            [
                KeyboardButton(text="📦 سفارشات من"),
                KeyboardButton(text="👥 دعوت از دوستان"),
            ],
            [KeyboardButton(text="🆘 پشتیبانی")],
        ],
        resize_keyboard=True,
    )


def remove_kb() -> ReplyKeyboardRemove:
    return ReplyKeyboardRemove()


# ── کانال اجباری ──────────────────────────────────────────────────────────────
def channel_join_kb(channel_link: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📢 عضویت در کانال", url=channel_link)],
            [InlineKeyboardButton(text="✅ بررسی عضویت", callback_data="check_join")],
        ]
    )


# ── پلن‌ها ────────────────────────────────────────────────────────────────────
def plans_kb(plans: list, order_type: str = "new") -> InlineKeyboardMarkup:
    """ساخت کیبورد پلن‌ها به صورت داینامیک"""
    buttons = []
    for plan in plans:
        price_text = f"{plan['price']:,} تومان"
        text = f"{plan['name']} – {plan['duration_days']} روز – {price_text}"
        buttons.append(
            [InlineKeyboardButton(
                text=text,
                callback_data=f"plan_{plan['id']}_{order_type}"
            )]
        )
    buttons.append([InlineKeyboardButton(text="🔙 بازگشت", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ── کد تخفیف ──────────────────────────────────────────────────────────────────
def discount_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⏭ رد کردن", callback_data="skip_discount")],
            [InlineKeyboardButton(text="🔙 بازگشت", callback_data="back_plans")],
        ]
    )


# ── تأیید رسید ────────────────────────────────────────────────────────────────
def confirm_receipt_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="❌ انصراف", callback_data="cancel_order")],
        ]
    )


# ── سفارش کاربر ───────────────────────────────────────────────────────────────
def order_detail_kb(order_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(
                text="🔙 بازگشت به لیست",
                callback_data="my_orders"
            )],
        ]
    )
