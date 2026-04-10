# bot/utils/helpers.py
# توابع کمکی مورد استفاده در سراسر ربات

from datetime import datetime
from typing import Optional


# ── نگاشت وضعیت‌ها به متن فارسی ──────────────────────────────────────────────
ORDER_STATUS_FA = {
    "pending_payment":      "⏳ در انتظار پرداخت",
    "pending_confirmation": "🔍 در انتظار تأیید ادمین",
    "receipt_approved":     "✅ رسید تأیید شد – در انتظار کانفیگ",
    "rejected":             "❌ رد شده",
    "completed":            "🎉 تکمیل شده",
}

ORDER_TYPE_FA = {
    "new":   "خرید جدید",
    "renew": "تمدید",
}


def format_price(price: int) -> str:
    """فرمت‌بندی قیمت با جداکننده هزارگان"""
    return f"{price:,} تومان"


def format_order_status(status: str) -> str:
    return ORDER_STATUS_FA.get(status, status)


def format_order_type(order_type: str) -> str:
    return ORDER_TYPE_FA.get(order_type, order_type)


def format_datetime(dt: Optional[datetime]) -> str:
    """تبدیل datetime به فرمت خوانا"""
    if not dt:
        return "—"
    return dt.strftime("%Y/%m/%d – %H:%M")


def format_order_detail(order: dict, user: Optional[dict] = None) -> str:
    """ساخت پیام جزئیات سفارش برای ادمین"""
    discount_line = ""
    if order.get("discount_code"):
        discount_line = (
            f"\n🎟 کد تخفیف: <code>{order['discount_code']}</code>"
            f"\n💸 مبلغ تخفیف: {format_price(order['discount_amount'])}"
        )

    user_line = ""
    if user:
        uname = f"@{user['username']}" if user.get("username") else "—"
        user_line = (
            f"👤 کاربر: {user['full_name']}\n"
            f"🆔 آی‌دی: <code>{user['telegram_id']}</code>\n"
            f"📎 یوزرنیم: {uname}\n"
        )

    reject_line = ""
    if order.get("reject_reason"):
        reject_line = f"\n📝 دلیل رد: {order['reject_reason']}"

    return (
        f"📋 <b>جزئیات سفارش #{order['id']}</b>\n"
        f"{'─' * 30}\n"
        f"{user_line}"
        f"📦 پلن: {order['plan_name']}\n"
        f"💰 قیمت اصلی: {format_price(order['plan_price'])}\n"
        f"{discount_line}"
        f"💵 مبلغ نهایی: {format_price(order['final_price'])}\n"
        f"🔄 نوع: {format_order_type(order['order_type'])}\n"
        f"📊 وضعیت: {format_order_status(order['status'])}\n"
        f"🕐 تاریخ: {format_datetime(order['created_at'])}"
        f"{reject_line}"
    )


def format_user_detail(user: dict, referral_count: int, orders_count: int) -> str:
    """ساخت پیام جزئیات کاربر برای ادمین"""
    uname = f"@{user['username']}" if user.get("username") else "—"
    blocked = "🚫 مسدود" if user.get("is_blocked") else "✅ فعال"
    return (
        f"👤 <b>اطلاعات کاربر</b>\n"
        f"{'─' * 30}\n"
        f"📛 نام: {user['full_name']}\n"
        f"🆔 آی‌دی: <code>{user['telegram_id']}</code>\n"
        f"📎 یوزرنیم: {uname}\n"
        f"📅 تاریخ عضویت: {format_datetime(user['joined_at'])}\n"
        f"👥 تعداد دعوت‌شدگان: {referral_count}\n"
        f"📦 تعداد سفارشات: {orders_count}\n"
        f"🔒 وضعیت: {blocked}"
    )
