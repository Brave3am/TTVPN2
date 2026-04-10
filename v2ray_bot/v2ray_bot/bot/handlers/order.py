# bot/handlers/order.py
# جریان کامل خرید و تمدید با FSM

import logging

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, PhotoSize

from bot.config import ADMIN_IDS, PAYMENT_INFO
from bot.database import db
from bot.keyboards.user_kb import (
    confirm_receipt_kb,
    discount_kb,
    main_menu_kb,
    plans_kb,
)
from bot.utils.helpers import format_price
from bot.utils.states import OrderStates, RenewStates

logger = logging.getLogger(__name__)
router = Router(name="order")


# ══════════════════════════════════════════════════════════════════════════════
# نمایش پلن‌ها
# ══════════════════════════════════════════════════════════════════════════════

@router.message(F.text == "🛒 خرید کانفیگ")
async def buy_config_handler(message: Message, state: FSMContext) -> None:
    await state.clear()
    plans = await db.get_active_plans()
    if not plans:
        await message.answer("⚠️ در حال حاضر پلن فعالی وجود ندارد. لطفاً بعداً امتحان کنید.")
        return

    await message.answer(
        "🛒 <b>خرید کانفیگ V2Ray</b>\n\n"
        "یکی از پلن‌های زیر را انتخاب کنید:",
        reply_markup=plans_kb(plans, order_type="new"),
        parse_mode="HTML",
    )


@router.message(F.text == "🔄 تمدید اشتراک")
async def renew_handler(message: Message, state: FSMContext) -> None:
    await state.clear()
    plans = await db.get_active_plans()
    if not plans:
        await message.answer("⚠️ در حال حاضر پلن فعالی وجود ندارد. لطفاً بعداً امتحان کنید.")
        return

    await message.answer(
        "🔄 <b>تمدید اشتراک V2Ray</b>\n\n"
        "پلن تمدید مورد نظر را انتخاب کنید:",
        reply_markup=plans_kb(plans, order_type="renew"),
        parse_mode="HTML",
    )


# ══════════════════════════════════════════════════════════════════════════════
# انتخاب پلن
# ══════════════════════════════════════════════════════════════════════════════

@router.callback_query(F.data.startswith("plan_"))
async def plan_selected(callback: CallbackQuery, state: FSMContext) -> None:
    # فرمت: plan_{plan_id}_{order_type}
    parts = callback.data.split("_")
    plan_id = int(parts[1])
    order_type = parts[2]  # "new" یا "renew"

    plan = await db.get_plan(plan_id)
    if not plan:
        await callback.answer("❌ پلن یافت نشد!", show_alert=True)
        return

    # ذخیره اطلاعات پلن در state
    await state.update_data(
        plan_id=plan_id,
        plan_name=plan["name"],
        plan_price=plan["price"],
        order_type=order_type,
    )

    # مرحله بعد: کد تخفیف
    state_class = OrderStates if order_type == "new" else RenewStates
    await state.set_state(state_class.enter_discount)

    await callback.message.edit_text(
        f"✅ پلن انتخاب شده: <b>{plan['name']}</b>\n"
        f"💰 قیمت: {format_price(plan['price'])}\n\n"
        "🎟 آیا کد تخفیف دارید؟\n"
        "کد تخفیف را وارد کنید یا دکمه «رد کردن» را بزنید:",
        reply_markup=discount_kb(),
        parse_mode="HTML",
    )
    await callback.answer()


# ── رد کردن کد تخفیف ─────────────────────────────────────────────────────────
@router.callback_query(F.data == "skip_discount")
async def skip_discount(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    order_type = data.get("order_type", "new")
    state_class = OrderStates if order_type == "new" else RenewStates
    await state.set_state(state_class.upload_receipt)
    await state.update_data(discount_code=None, discount_amount=0, final_price=data["plan_price"])

    await _show_payment_info(callback.message, data["plan_price"], data["plan_price"])
    await callback.answer()


# ── ورود کد تخفیف ────────────────────────────────────────────────────────────
@router.message(OrderStates.enter_discount)
@router.message(RenewStates.enter_discount)
async def process_discount_code(message: Message, state: FSMContext) -> None:
    code = message.text.strip().upper()
    data = await state.get_data()
    order_type = data.get("order_type", "new")
    plan_price = data["plan_price"]

    discount_record = await db.get_discount_code(code)

    if not discount_record:
        await message.answer(
            "❌ کد تخفیف نامعتبر است.\n"
            "دوباره وارد کنید یا «رد کردن» را بزنید:",
            reply_markup=discount_kb(),
        )
        return

    if discount_record["is_used"]:
        await message.answer(
            "❌ این کد تخفیف قبلاً استفاده شده است.\n"
            "دوباره وارد کنید یا «رد کردن» را بزنید:",
            reply_markup=discount_kb(),
        )
        return

    # محاسبه تخفیف
    percent = discount_record["discount_percent"]
    discount_amount = int(plan_price * percent / 100)
    final_price = plan_price - discount_amount

    await state.update_data(
        discount_code=code,
        discount_amount=discount_amount,
        final_price=final_price,
    )

    state_class = OrderStates if order_type == "new" else RenewStates
    await state.set_state(state_class.upload_receipt)

    await message.answer(
        f"✅ کد تخفیف <b>{code}</b> اعمال شد!\n"
        f"🎟 تخفیف: {percent}٪ – {format_price(discount_amount)}\n"
        f"💵 قیمت نهایی: {format_price(final_price)}\n",
        parse_mode="HTML",
    )
    await _show_payment_info(message, plan_price, final_price)


# ── نمایش اطلاعات پرداخت ─────────────────────────────────────────────────────
async def _show_payment_info(
    target: Message, original_price: int, final_price: int
) -> None:
    discount_line = ""
    if original_price != final_price:
        discount_line = (
            f"🏷 قیمت اصلی: <s>{format_price(original_price)}</s>\n"
            f"💵 قیمت نهایی: <b>{format_price(final_price)}</b>\n\n"
        )
    else:
        discount_line = f"💰 مبلغ قابل پرداخت: <b>{format_price(final_price)}</b>\n\n"

    await target.answer(
        f"💳 <b>اطلاعات پرداخت</b>\n"
        f"{'─' * 30}\n"
        f"{discount_line}"
        f"{PAYMENT_INFO}\n\n"
        f"{'─' * 30}\n"
        "📸 پس از واریز، <b>تصویر رسید پرداخت</b> را ارسال کنید:",
        reply_markup=confirm_receipt_kb(),
        parse_mode="HTML",
    )


# ══════════════════════════════════════════════════════════════════════════════
# آپلود رسید
# ══════════════════════════════════════════════════════════════════════════════

@router.message(OrderStates.upload_receipt, F.photo)
@router.message(RenewStates.upload_receipt, F.photo)
async def receipt_uploaded(message: Message, state: FSMContext) -> None:
    data = await state.get_data()

    # گرفتن بالاترین کیفیت عکس
    photo: PhotoSize = message.photo[-1]
    file_id = photo.file_id

    # ایجاد سفارش در پایگاه داده
    order = await db.create_order(
        user_id=message.from_user.id,
        plan_id=data["plan_id"],
        plan_name=data["plan_name"],
        plan_price=data["plan_price"],
        final_price=data.get("final_price", data["plan_price"]),
        order_type=data.get("order_type", "new"),
        discount_code=data.get("discount_code"),
        discount_amount=data.get("discount_amount", 0),
    )

    # ذخیره رسید
    await db.update_order_receipt(order["id"], file_id)

    # علامت‌گذاری کد تخفیف به عنوان استفاده‌شده
    if data.get("discount_code"):
        await db.use_discount_code(data["discount_code"], message.from_user.id)

    await state.clear()

    await message.answer(
        f"✅ <b>رسید شما دریافت شد!</b>\n\n"
        f"🔢 شماره سفارش: <b>#{order['id']}</b>\n"
        f"📊 وضعیت: 🔍 در انتظار تأیید ادمین\n\n"
        "پس از بررسی رسید توسط ادمین، به شما اطلاع داده می‌شود.",
        reply_markup=main_menu_kb(),
        parse_mode="HTML",
    )

    # اطلاع به ادمین‌ها
    await _notify_admins(message, order, data, file_id)


async def _notify_admins(
    message: Message, order, data: dict, file_id: str
) -> None:
    """ارسال اعلان سفارش جدید به تمام ادمین‌ها"""
    user = message.from_user
    uname = f"@{user.username}" if user.username else "—"

    caption = (
        f"🔔 <b>سفارش جدید #{order['id']}</b>\n"
        f"{'─' * 30}\n"
        f"👤 نام: {user.full_name}\n"
        f"🆔 آی‌دی: <code>{user.id}</code>\n"
        f"📎 یوزرنیم: {uname}\n"
        f"📦 پلن: {data['plan_name']}\n"
        f"💰 مبلغ نهایی: {format_price(data.get('final_price', data['plan_price']))}\n"
        f"🔄 نوع: {'خرید جدید' if data.get('order_type') == 'new' else 'تمدید'}\n"
    )
    if data.get("discount_code"):
        caption += f"🎟 کد تخفیف: {data['discount_code']}\n"

    caption += "\nبرای مشاهده و بررسی از /admin استفاده کنید."

    for admin_id in ADMIN_IDS:
        try:
            await message.bot.send_photo(
                admin_id,
                photo=file_id,
                caption=caption,
                parse_mode="HTML",
            )
        except Exception as e:
            logger.warning(f"خطا در ارسال به ادمین {admin_id}: {e}")


# ── عکس اشتباه در مرحله رسید ─────────────────────────────────────────────────
@router.message(OrderStates.upload_receipt, ~F.photo)
@router.message(RenewStates.upload_receipt, ~F.photo)
async def wrong_receipt_type(message: Message) -> None:
    await message.answer("📸 لطفاً تصویر رسید را به صورت عکس ارسال کنید (نه فایل).")


# ── لغو سفارش ────────────────────────────────────────────────────────────────
@router.callback_query(F.data == "cancel_order")
async def cancel_order(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.delete()
    await callback.message.answer("❌ سفارش لغو شد.", reply_markup=main_menu_kb())
    await callback.answer()


# ── بازگشت به پلن‌ها ─────────────────────────────────────────────────────────
@router.callback_query(F.data == "back_plans")
async def back_to_plans(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    order_type = data.get("order_type", "new")
    await state.clear()

    plans = await db.get_active_plans()
    title = "🛒 خرید کانفیگ V2Ray" if order_type == "new" else "🔄 تمدید اشتراک"
    await callback.message.edit_text(
        f"{title}\n\nیکی از پلن‌های زیر را انتخاب کنید:",
        reply_markup=plans_kb(plans, order_type=order_type),
    )
    await callback.answer()
