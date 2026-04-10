# bot/keyboards/admin_kb.py
# کیبوردهای پنل ادمین

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.utils.helpers import format_order_status, format_datetime, format_price


# ── منوی اصلی ادمین ───────────────────────────────────────────────────────────
def admin_main_kb(pending_count: int = 0) -> InlineKeyboardMarkup:
    pending_label = f"📋 مدیریت سفارشات" + (
        f" 🔴 {pending_count}" if pending_count > 0 else ""
    )
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📊 داشبورد", callback_data="adm_dashboard")],
            [InlineKeyboardButton(text=pending_label, callback_data="adm_orders")],
            [InlineKeyboardButton(text="👥 مدیریت کاربران", callback_data="adm_users")],
            [InlineKeyboardButton(text="📦 مدیریت پلن‌ها", callback_data="adm_plans")],
            [InlineKeyboardButton(text="🎟 کدهای تخفیف", callback_data="adm_discounts")],
            [InlineKeyboardButton(text="📢 پیام همگانی", callback_data="adm_broadcast")],
        ]
    )


# ── منوی سفارشات ──────────────────────────────────────────────────────────────
def admin_orders_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(
                text="⏳ سفارشات در انتظار تأیید",
                callback_data="adm_orders_pending"
            )],
            [InlineKeyboardButton(
                text="✅ سفارشات تأیید شده",
                callback_data="adm_orders_approved"
            )],
            [InlineKeyboardButton(
                text="❌ سفارشات رد شده",
                callback_data="adm_orders_rejected"
            )],
            [InlineKeyboardButton(
                text="🎉 سفارشات تکمیل شده",
                callback_data="adm_orders_completed"
            )],
            [InlineKeyboardButton(
                text="🔍 جستجوی سفارش",
                callback_data="adm_search_order"
            )],
            [InlineKeyboardButton(text="🔙 بازگشت", callback_data="adm_main")],
        ]
    )


# ── لیست سفارشات ──────────────────────────────────────────────────────────────
def orders_list_kb(orders: list, back_cb: str = "adm_orders") -> InlineKeyboardMarkup:
    buttons = []
    for o in orders[:15]:  # حداکثر ۱۵ سفارش نمایش داده می‌شود
        status_icon = {
            "pending_confirmation": "⏳",
            "receipt_approved": "✅",
            "rejected": "❌",
            "completed": "🎉",
        }.get(o["status"], "📋")
        text = f"{status_icon} #{o['id']} – {o['plan_name']} – {format_datetime(o['created_at'])}"
        buttons.append([InlineKeyboardButton(
            text=text, callback_data=f"adm_order_{o['id']}"
        )])
    buttons.append([InlineKeyboardButton(text="🔙 بازگشت", callback_data=back_cb)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ── جزئیات سفارش (ادمین) ──────────────────────────────────────────────────────
def order_detail_admin_kb(order_id: int, status: str) -> InlineKeyboardMarkup:
    buttons = []

    if status == "pending_confirmation":
        buttons += [
            [
                InlineKeyboardButton(
                    text="✅ تأیید رسید", callback_data=f"adm_approve_{order_id}"
                ),
                InlineKeyboardButton(
                    text="❌ رد رسید", callback_data=f"adm_reject_{order_id}"
                ),
            ]
        ]

    elif status == "receipt_approved":
        buttons.append([
            InlineKeyboardButton(
                text="📤 ارسال کانفیگ", callback_data=f"adm_send_config_{order_id}"
            )
        ])

    buttons.append([
        InlineKeyboardButton(text="🔙 بازگشت", callback_data="adm_orders")
    ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ── منوی کاربران ──────────────────────────────────────────────────────────────
def admin_users_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(
                text="📋 لیست کاربران", callback_data="adm_users_list"
            )],
            [InlineKeyboardButton(
                text="🔍 جستجوی کاربر", callback_data="adm_search_user"
            )],
            [InlineKeyboardButton(text="🔙 بازگشت", callback_data="adm_main")],
        ]
    )


# ── لیست کاربران ──────────────────────────────────────────────────────────────
def users_list_kb(users: list) -> InlineKeyboardMarkup:
    buttons = []
    for u in users[:15]:
        uname = f"@{u['username']}" if u.get("username") else u["full_name"]
        text = f"👤 {uname} | {format_datetime(u['joined_at'])}"
        buttons.append([InlineKeyboardButton(
            text=text, callback_data=f"adm_user_{u['telegram_id']}"
        )])
    buttons.append([InlineKeyboardButton(text="🔙 بازگشت", callback_data="adm_users")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ── جزئیات کاربر ──────────────────────────────────────────────────────────────
def user_detail_admin_kb(telegram_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(
                text="📦 سفارشات کاربر",
                callback_data=f"adm_user_orders_{telegram_id}"
            )],
            [InlineKeyboardButton(text="🔙 بازگشت", callback_data="adm_users")],
        ]
    )


# ── مدیریت پلن‌ها ──────────────────────────────────────────────────────────────
def admin_plans_kb(plans: list) -> InlineKeyboardMarkup:
    buttons = []
    for p in plans:
        status = "✅" if p["is_active"] else "❌"
        text = f"{status} {p['name']} – {format_price(p['price'])}"
        buttons.append([InlineKeyboardButton(
            text=text, callback_data=f"adm_plan_toggle_{p['id']}"
        )])
    buttons += [
        [InlineKeyboardButton(text="➕ افزودن پلن جدید", callback_data="adm_plan_add")],
        [InlineKeyboardButton(text="🔙 بازگشت", callback_data="adm_main")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ── کدهای تخفیف ───────────────────────────────────────────────────────────────
def admin_discounts_kb(codes: list) -> InlineKeyboardMarkup:
    buttons = []
    for c in codes[:10]:
        status = "✅ استفاده شده" if c["is_used"] else "🟢 فعال"
        text = f"{c['code']} – {c['discount_percent']}% – {status}"
        buttons.append([InlineKeyboardButton(
            text=text, callback_data=f"adm_discount_detail_{c['id']}"
        )])
    buttons += [
        [InlineKeyboardButton(text="➕ ایجاد کد تخفیف", callback_data="adm_discount_create")],
        [InlineKeyboardButton(text="🔙 بازگشت", callback_data="adm_main")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ── تأیید / لغو عملیات ───────────────────────────────────────────────────────
def confirm_action_kb(yes_cb: str, no_cb: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ بله", callback_data=yes_cb),
                InlineKeyboardButton(text="❌ خیر", callback_data=no_cb),
            ]
        ]
    )


def back_kb(cb: str = "adm_main") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="🔙 بازگشت", callback_data=cb)]]
    )
