# bot/utils/states.py
# تمام وضعیت‌های FSM برای مدیریت مکالمه‌ها

from aiogram.fsm.state import State, StatesGroup


class OrderStates(StatesGroup):
    """وضعیت‌های جریان خرید کانفیگ"""
    enter_discount = State()   # ورود کد تخفیف
    upload_receipt = State()   # آپلود رسید پرداخت


class RenewStates(StatesGroup):
    """وضعیت‌های جریان تمدید اشتراک"""
    enter_discount = State()   # ورود کد تخفیف
    upload_receipt = State()   # آپلود رسید پرداخت


class AdminOrderStates(StatesGroup):
    """وضعیت‌های ادمین برای مدیریت سفارشات"""
    waiting_for_config = State()       # انتظار برای کانفیگ از ادمین
    waiting_for_reject_reason = State()  # انتظار برای دلیل رد


class AdminDiscountStates(StatesGroup):
    """وضعیت‌های ادمین برای ایجاد کد تخفیف"""
    waiting_for_code = State()         # ورود کد تخفیف
    waiting_for_percent = State()      # ورود درصد تخفیف


class AdminPlanStates(StatesGroup):
    """وضعیت‌های ادمین برای مدیریت پلن‌ها"""
    waiting_for_name = State()
    waiting_for_price = State()
    waiting_for_duration = State()
    waiting_for_description = State()


class AdminBroadcastStates(StatesGroup):
    """وضعیت ارسال پیام همگانی"""
    waiting_for_message = State()


class AdminSearchStates(StatesGroup):
    """وضعیت‌های جستجوی ادمین"""
    search_user = State()
    search_order = State()
