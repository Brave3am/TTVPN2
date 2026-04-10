# bot/handlers/admin.py
# پنل کامل مدیریت ادمین

import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.config import ADMIN_IDS
from bot.database import db
from bot.keyboards.admin_kb import (
    admin_discounts_kb,
    admin_main_kb,
    admin_orders_kb,
    admin_plans_kb,
    admin_users_kb,
    back_kb,
    order_detail_admin_kb,
    orders_list_kb,
    user_detail_admin_kb,
    users_list_kb,
)
from bot.keyboards.user_kb import main_menu_kb
from bot.utils.helpers import (
    format_datetime,
    format_order_detail,
    format_price,
    format_user_detail,
)
from bot.utils.states import (
    AdminBroadcastStates,
    AdminDiscountStates,
    AdminOrderStates,
    AdminPlanStates,
    AdminSearchStates,
)

logger = logging.getLogger(__name__)
router = Router(name="admin")


# ── فیلتر ادمین ──────────────────────────────────────────────────────────────
def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


# ══════════════════════════════════════════════════════════════════════════════
# منوی اصلی ادمین
# ══════════════════════════════════════════════════════════════════════════════

@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):
        await message.answer("⛔ شما دسترسی به پنل ادمین ندارید.")
        return
    await state.clear()
    pending = await db.get_pending_count()
    await message.answer(
        "⚙️ <b>پنل مدیریت ربات V2Ray</b>\n\n"
        "یکی از گزینه‌های زیر را انتخاب کنید:",
        reply_markup=admin_main_kb(pending),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "adm_main")
async def adm_main_cb(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ دسترسی ندارید", show_alert=True)
        return
    await state.clear()
    pending = await db.get_pending_count()
    await callback.message.edit_text(
        "⚙️ <b>پنل مدیریت ربات V2Ray</b>\n\n"
        "یکی از گزینه‌های زیر را انتخاب کنید:",
        reply_markup=admin_main_kb(pending),
        parse_mode="HTML",
    )
    await callback.answer()


# ══════════════════════════════════════════════════════════════════════════════
# داشبورد آمار
# ══════════════════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "adm_dashboard")
async def adm_dashboard(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        return

    total_users = await db.get_user_count()
    total_orders = await db.get_total_orders()
    pending = await db.get_pending_count()
    completed = await db.get_completed_orders()

    text = (
        "📊 <b>داشبورد آمار</b>\n"
        f"{'─' * 30}\n"
        f"👥 تعداد کاربران: <b>{total_users:,}</b>\n"
        f"📦 کل سفارشات: <b>{total_orders:,}</b>\n"
        f"⏳ در انتظار تأیید: <b>{pending:,}</b>\n"
        f"🎉 تکمیل شده: <b>{completed:,}</b>\n"
    )
    await callback.message.edit_text(
        text,
        reply_markup=back_kb("adm_main"),
        parse_mode="HTML",
    )
    await callback.answer()


# ══════════════════════════════════════════════════════════════════════════════
# مدیریت سفارشات
# ══════════════════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "adm_orders")
async def adm_orders(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        return
    await callback.message.edit_text(
        "📋 <b>مدیریت سفارشات</b>\n\nیک دسته را انتخاب کنید:",
        reply_markup=admin_orders_kb(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_orders_"))
async def adm_orders_by_status(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        return

    status_map = {
        "adm_orders_pending":   "pending_confirmation",
        "adm_orders_approved":  "receipt_approved",
        "adm_orders_rejected":  "rejected",
        "adm_orders_completed": "completed",
    }
    status_label = {
        "adm_orders_pending":   "⏳ در انتظار تأیید",
        "adm_orders_approved":  "✅ تأیید شده",
        "adm_orders_rejected":  "❌ رد شده",
        "adm_orders_completed": "🎉 تکمیل شده",
    }

    status = status_map.get(callback.data)
    if not status:
        await callback.answer()
        return

    orders = await db.get_orders_by_status(status)
    title = status_label.get(callback.data, "سفارشات")

    if not orders:
        await callback.message.edit_text(
            f"{title}\n\n📭 سفارشی در این دسته وجود ندارد.",
            reply_markup=back_kb("adm_orders"),
        )
        await callback.answer()
        return

    await callback.message.edit_text(
        f"{title}\n\n{len(orders)} سفارش یافت شد. یکی را انتخاب کنید:",
        reply_markup=orders_list_kb(orders, back_cb="adm_orders"),
        parse_mode="HTML",
    )
    await callback.answer()


# ── جزئیات سفارش ─────────────────────────────────────────────────────────────
@router.callback_query(F.data.startswith("adm_order_"))
async def adm_order_detail(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        return

    # جلوگیری از برخورد با adm_orders_ و adm_order_search
    if "_" not in callback.data[10:]:
        await callback.answer()
        return

    try:
        order_id = int(callback.data.split("adm_order_")[1])
    except (ValueError, IndexError):
        await callback.answer()
        return

    order = await db.get_order(order_id)
    if not order:
        await callback.answer("❌ سفارش یافت نشد!", show_alert=True)
        return

    user = await db.get_user(order["user_id"])
    text = format_order_detail(dict(order), dict(user) if user else None)

    await callback.message.edit_text(
        text,
        reply_markup=order_detail_admin_kb(order_id, order["status"]),
        parse_mode="HTML",
    )

    # نمایش رسید اگر موجود باشد
    if order["receipt_file_id"] and order["status"] != "completed":
        await callback.message.answer_photo(
            photo=order["receipt_file_id"],
            caption=f"🧾 رسید سفارش #{order_id}",
        )

    await callback.answer()


# ── تأیید رسید ───────────────────────────────────────────────────────────────
@router.callback_query(F.data.startswith("adm_approve_"))
async def adm_approve_receipt(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        return

    order_id = int(callback.data.split("adm_approve_")[1])
    order = await db.get_order(order_id)
    if not order:
        await callback.answer("❌ سفارش یافت نشد!", show_alert=True)
        return

    await db.approve_order(order_id)

    # اطلاع به کاربر
    try:
        await callback.bot.send_message(
            order["user_id"],
            f"✅ <b>رسید پرداخت شما تأیید شد!</b>\n\n"
            f"🔢 سفارش #{order_id}\n"
            "در حال آماده‌سازی کانفیگ برای شما هستیم.\n"
            "به زودی کانفیگ ارسال می‌شود ⏳",
            parse_mode="HTML",
        )
    except Exception as e:
        logger.warning(f"خطا در ارسال اعلان به کاربر {order['user_id']}: {e}")

    await callback.message.edit_text(
        f"✅ رسید سفارش #{order_id} تأیید شد.\n\n"
        "برای ارسال کانفیگ از دکمه «📤 ارسال کانفیگ» استفاده کنید.",
        reply_markup=order_detail_admin_kb(order_id, "receipt_approved"),
        parse_mode="HTML",
    )
    await callback.answer("✅ رسید تأیید شد", show_alert=True)


# ── رد رسید ──────────────────────────────────────────────────────────────────
@router.callback_query(F.data.startswith("adm_reject_"))
async def adm_reject_receipt(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        return

    order_id = int(callback.data.split("adm_reject_")[1])
    await state.set_state(AdminOrderStates.waiting_for_reject_reason)
    await state.update_data(order_id=order_id)

    await callback.message.answer(
        f"❌ رد کردن سفارش #{order_id}\n\n"
        "دلیل رد را بنویسید (برای کاربر ارسال می‌شود):",
        reply_markup=back_kb("adm_orders"),
    )
    await callback.answer()


@router.message(AdminOrderStates.waiting_for_reject_reason)
async def process_reject_reason(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):
        return

    data = await state.get_data()
    order_id = data["order_id"]
    reason = message.text.strip()

    await db.reject_order(order_id, reason)
    await state.clear()

    order = await db.get_order(order_id)

    # اطلاع به کاربر
    try:
        await message.bot.send_message(
            order["user_id"],
            f"❌ <b>رسید پرداخت شما رد شد.</b>\n\n"
            f"🔢 سفارش #{order_id}\n"
            f"📝 دلیل: {reason}\n\n"
            "در صورت نیاز با پشتیبانی تماس بگیرید.",
            parse_mode="HTML",
        )
    except Exception as e:
        logger.warning(f"خطا در ارسال اعلان رد به کاربر: {e}")

    await message.answer(
        f"✅ سفارش #{order_id} با دلیل «{reason}» رد شد.",
        reply_markup=admin_main_kb(await db.get_pending_count()),
    )


# ── ارسال کانفیگ ──────────────────────────────────────────────────────────────
@router.callback_query(F.data.startswith("adm_send_config_"))
async def adm_send_config_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        return

    order_id = int(callback.data.split("adm_send_config_")[1])
    order = await db.get_order(order_id)
    if not order:
        await callback.answer("❌ سفارش یافت نشد!", show_alert=True)
        return

    if order["status"] != "receipt_approved":
        await callback.answer("⚠️ این سفارش در وضعیت ارسال کانفیگ نیست!", show_alert=True)
        return

    await state.set_state(AdminOrderStates.waiting_for_config)
    await state.update_data(order_id=order_id, user_id=order["user_id"])

    await callback.message.answer(
        f"📤 <b>ارسال کانفیگ برای سفارش #{order_id}</b>\n\n"
        "کانفیگ V2Ray را وارد کنید (مثال: vless://... یا vmess://...):\n\n"
        "⚠️ این پیام مستقیماً به کاربر ارسال می‌شود.",
        reply_markup=back_kb("adm_orders"),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(AdminOrderStates.waiting_for_config)
async def process_config_delivery(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):
        return

    data = await state.get_data()
    order_id = data["order_id"]
    user_id = data["user_id"]
    config_text = message.text.strip()

    if not config_text:
        await message.answer("⚠️ کانفیگ نمی‌تواند خالی باشد.")
        return

    # ذخیره کانفیگ و تکمیل سفارش
    await db.complete_order(order_id, config_text)
    await state.clear()

    # ارسال کانفیگ به کاربر
    order = await db.get_order(order_id)
    try:
        await message.bot.send_message(
            user_id,
            f"🎉 <b>کانفیگ V2Ray شما آماده است!</b>\n\n"
            f"🔢 سفارش #{order_id} – {order['plan_name']}\n\n"
            "─────────────────────\n"
            f"<code>{config_text}</code>\n"
            "─────────────────────\n\n"
            "✅ کانفیگ را کپی کنید و در اپ V2Ray وارد کنید.\n"
            "🆘 برای راهنمایی با پشتیبانی تماس بگیرید.",
            parse_mode="HTML",
        )
        await message.answer(
            f"✅ کانفیگ با موفقیت به کاربر {user_id} ارسال شد!\n"
            f"سفارش #{order_id} تکمیل شد. 🎉",
            reply_markup=admin_main_kb(await db.get_pending_count()),
        )
    except Exception as e:
        logger.error(f"خطا در ارسال کانفیگ به کاربر {user_id}: {e}")
        await message.answer(
            f"❌ خطا در ارسال کانفیگ به کاربر {user_id}!\n"
            f"خطا: {e}\n\n"
            "کانفیگ در پایگاه داده ذخیره شد. لطفاً به صورت دستی ارسال کنید.",
        )


# ══════════════════════════════════════════════════════════════════════════════
# مدیریت کاربران
# ══════════════════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "adm_users")
async def adm_users(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        return
    await callback.message.edit_text(
        "👥 <b>مدیریت کاربران</b>",
        reply_markup=admin_users_kb(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "adm_users_list")
async def adm_users_list(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        return

    users = await db.get_all_users()
    if not users:
        await callback.message.edit_text(
            "📭 هنوز هیچ کاربری ثبت‌نام نکرده است.",
            reply_markup=back_kb("adm_users"),
        )
        await callback.answer()
        return

    await callback.message.edit_text(
        f"👥 <b>لیست کاربران</b> – {len(users)} نفر\n\nیک کاربر را انتخاب کنید:",
        reply_markup=users_list_kb(users),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_user_") & ~F.data.startswith("adm_user_orders_"))
async def adm_user_detail(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        return

    try:
        telegram_id = int(callback.data.split("adm_user_")[1])
    except (ValueError, IndexError):
        await callback.answer()
        return

    user = await db.get_user(telegram_id)
    if not user:
        await callback.answer("❌ کاربر یافت نشد!", show_alert=True)
        return

    ref_count = await db.get_referral_count(telegram_id)
    orders = await db.get_user_orders(telegram_id)
    text = format_user_detail(dict(user), ref_count, len(orders))

    await callback.message.edit_text(
        text,
        reply_markup=user_detail_admin_kb(telegram_id),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_user_orders_"))
async def adm_user_orders(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        return

    telegram_id = int(callback.data.split("adm_user_orders_")[1])
    orders = await db.get_user_orders(telegram_id)

    if not orders:
        await callback.message.edit_text(
            "📭 این کاربر هیچ سفارشی ندارد.",
            reply_markup=back_kb(f"adm_user_{telegram_id}"),
        )
        await callback.answer()
        return

    await callback.message.edit_text(
        f"📦 سفارشات کاربر {telegram_id} – {len(orders)} سفارش:",
        reply_markup=orders_list_kb(orders, back_cb=f"adm_user_{telegram_id}"),
        parse_mode="HTML",
    )
    await callback.answer()


# ── جستجوی کاربر ─────────────────────────────────────────────────────────────
@router.callback_query(F.data == "adm_search_user")
async def adm_search_user_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        return
    await state.set_state(AdminSearchStates.search_user)
    await callback.message.answer(
        "🔍 آی‌دی عددی، یوزرنیم یا نام کاربر را وارد کنید:",
        reply_markup=back_kb("adm_users"),
    )
    await callback.answer()


@router.message(AdminSearchStates.search_user)
async def process_user_search(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):
        return
    await state.clear()
    results = await db.search_users_by_username(message.text.strip())
    if not results:
        await message.answer("❌ کاربری یافت نشد.", reply_markup=back_kb("adm_users"))
        return
    await message.answer(
        f"🔍 {len(results)} کاربر یافت شد:",
        reply_markup=users_list_kb(results),
    )


# ── جستجوی سفارش ─────────────────────────────────────────────────────────────
@router.callback_query(F.data == "adm_search_order")
async def adm_search_order_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        return
    await state.set_state(AdminSearchStates.search_order)
    await callback.message.answer(
        "🔍 آی‌دی، یوزرنیم یا نام کاربر صاحب سفارش را وارد کنید:",
        reply_markup=back_kb("adm_orders"),
    )
    await callback.answer()


@router.message(AdminSearchStates.search_order)
async def process_order_search(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):
        return
    await state.clear()
    results = await db.search_orders_by_user(message.text.strip())
    if not results:
        await message.answer("❌ سفارشی یافت نشد.", reply_markup=back_kb("adm_orders"))
        return
    await message.answer(
        f"🔍 {len(results)} سفارش یافت شد:",
        reply_markup=orders_list_kb(results, back_cb="adm_orders"),
    )


# ══════════════════════════════════════════════════════════════════════════════
# مدیریت پلن‌ها
# ══════════════════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "adm_plans")
async def adm_plans(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        return
    plans = await db.get_all_plans()
    await callback.message.edit_text(
        "📦 <b>مدیریت پلن‌ها</b>\n\n"
        "روی هر پلن کلیک کنید تا وضعیت آن تغییر کند (✅ فعال / ❌ غیرفعال):",
        reply_markup=admin_plans_kb(plans),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_plan_toggle_"))
async def adm_plan_toggle(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        return
    plan_id = int(callback.data.split("adm_plan_toggle_")[1])
    plan = await db.toggle_plan(plan_id)
    status = "✅ فعال" if plan["is_active"] else "❌ غیرفعال"
    await callback.answer(f"پلن «{plan['name']}» → {status}", show_alert=True)

    plans = await db.get_all_plans()
    await callback.message.edit_reply_markup(reply_markup=admin_plans_kb(plans))


@router.callback_query(F.data == "adm_plan_add")
async def adm_plan_add(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        return
    await state.set_state(AdminPlanStates.waiting_for_name)
    await callback.message.answer(
        "➕ <b>افزودن پلن جدید</b>\n\nنام پلن را وارد کنید (مثال: یک ماهه 🌙):",
        reply_markup=back_kb("adm_plans"),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(AdminPlanStates.waiting_for_name)
async def adm_plan_name(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):
        return
    await state.update_data(plan_name=message.text.strip())
    await state.set_state(AdminPlanStates.waiting_for_price)
    await message.answer("💰 قیمت پلن را به تومان وارد کنید (فقط عدد، مثال: 150000):")


@router.message(AdminPlanStates.waiting_for_price)
async def adm_plan_price(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):
        return
    try:
        price = int(message.text.strip().replace(",", ""))
    except ValueError:
        await message.answer("❌ لطفاً فقط عدد وارد کنید:")
        return
    await state.update_data(plan_price=price)
    await state.set_state(AdminPlanStates.waiting_for_duration)
    await message.answer("📅 مدت زمان پلن را به روز وارد کنید (مثال: 30):")


@router.message(AdminPlanStates.waiting_for_duration)
async def adm_plan_duration(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):
        return
    try:
        duration = int(message.text.strip())
    except ValueError:
        await message.answer("❌ لطفاً فقط عدد وارد کنید:")
        return
    await state.update_data(plan_duration=duration)
    await state.set_state(AdminPlanStates.waiting_for_description)
    await message.answer(
        "📝 توضیحات پلن را وارد کنید (یا «—» بزنید تا خالی بماند):"
    )


@router.message(AdminPlanStates.waiting_for_description)
async def adm_plan_description(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):
        return
    data = await state.get_data()
    desc = "" if message.text.strip() == "—" else message.text.strip()

    plan = await db.create_plan(
        name=data["plan_name"],
        duration_days=data["plan_duration"],
        price=data["plan_price"],
        description=desc,
    )
    await state.clear()

    await message.answer(
        f"✅ <b>پلن جدید ایجاد شد!</b>\n\n"
        f"📦 نام: {plan['name']}\n"
        f"💰 قیمت: {format_price(plan['price'])}\n"
        f"📅 مدت: {plan['duration_days']} روز\n"
        f"📝 توضیح: {plan['description'] or '—'}",
        parse_mode="HTML",
        reply_markup=back_kb("adm_plans"),
    )


# ══════════════════════════════════════════════════════════════════════════════
# کدهای تخفیف
# ══════════════════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "adm_discounts")
async def adm_discounts(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        return
    codes = await db.get_all_discount_codes()
    await callback.message.edit_text(
        "🎟 <b>مدیریت کدهای تخفیف</b>\n\n"
        f"تعداد کل کدها: {len(codes)}",
        reply_markup=admin_discounts_kb(codes),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_discount_detail_"))
async def adm_discount_detail(callback: CallbackQuery) -> None:
    if not is_admin(callback.from_user.id):
        return
    # نمایش جزئیات (نیازی به صفحه جدا نیست، اطلاعات کافی در لیست هست)
    await callback.answer("جزئیات در لیست نمایش داده شده است.", show_alert=True)


@router.callback_query(F.data == "adm_discount_create")
async def adm_discount_create(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        return
    await state.set_state(AdminDiscountStates.waiting_for_code)
    await callback.message.answer(
        "🎟 <b>ایجاد کد تخفیف جدید</b>\n\n"
        "کد تخفیف دلخواه را وارد کنید (مثال: SUMMER2025):\n"
        "⚠️ کد به حروف بزرگ تبدیل می‌شود و باید یکتا باشد.",
        reply_markup=back_kb("adm_discounts"),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(AdminDiscountStates.waiting_for_code)
async def adm_discount_code_input(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):
        return
    code = message.text.strip().upper()

    # بررسی تکراری نبودن
    existing = await db.get_discount_code(code)
    if existing:
        await message.answer(
            f"❌ کد «{code}» قبلاً ثبت شده است.\nکد دیگری وارد کنید:"
        )
        return

    await state.update_data(discount_code=code)
    await state.set_state(AdminDiscountStates.waiting_for_percent)
    await message.answer(
        f"✅ کد: <b>{code}</b>\n\n"
        "درصد تخفیف را وارد کنید (عدد بین ۱ تا ۱۰۰):",
        parse_mode="HTML",
    )


@router.message(AdminDiscountStates.waiting_for_percent)
async def adm_discount_percent_input(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):
        return
    try:
        percent = int(message.text.strip())
        if not 1 <= percent <= 100:
            raise ValueError
    except ValueError:
        await message.answer("❌ عدد صحیح بین ۱ تا ۱۰۰ وارد کنید:")
        return

    data = await state.get_data()
    code_record = await db.create_discount_code(
        code=data["discount_code"],
        discount_percent=percent,
        created_by=message.from_user.id,
    )
    await state.clear()

    await message.answer(
        f"✅ <b>کد تخفیف ایجاد شد!</b>\n\n"
        f"🎟 کد: <code>{code_record['code']}</code>\n"
        f"💸 درصد تخفیف: {percent}٪\n\n"
        "این کد تنها یک‌بار قابل استفاده است.",
        parse_mode="HTML",
        reply_markup=back_kb("adm_discounts"),
    )


# ══════════════════════════════════════════════════════════════════════════════
# پیام همگانی
# ══════════════════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "adm_broadcast")
async def adm_broadcast_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(callback.from_user.id):
        return
    total = await db.get_user_count()
    await state.set_state(AdminBroadcastStates.waiting_for_message)
    await callback.message.answer(
        f"📢 <b>پیام همگانی</b>\n\n"
        f"این پیام به {total:,} کاربر ارسال می‌شود.\n"
        "متن پیام را بنویسید (از HTML پشتیبانی می‌شود):",
        reply_markup=back_kb("adm_main"),
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(AdminBroadcastStates.waiting_for_message)
async def process_broadcast(message: Message, state: FSMContext) -> None:
    if not is_admin(message.from_user.id):
        return
    await state.clear()

    users = await db.get_all_users()
    sent, failed = 0, 0

    status_msg = await message.answer(f"⏳ در حال ارسال به {len(users)} کاربر...")

    for user in users:
        try:
            await message.bot.send_message(
                user["telegram_id"],
                message.text,
                parse_mode="HTML",
            )
            sent += 1
        except Exception:
            failed += 1

    await status_msg.edit_text(
        f"📢 <b>پیام همگانی ارسال شد!</b>\n\n"
        f"✅ موفق: {sent}\n"
        f"❌ ناموفق (مسدود/حذف): {failed}",
        parse_mode="HTML",
        reply_markup=back_kb("adm_main"),
    )
