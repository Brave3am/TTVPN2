# 🤖 ربات فروش V2Ray Config

ربات تلگرام حرفه‌ای برای فروش کانفیگ‌های V2Ray با پنل ادمین کامل.

---

## 📁 ساختار پروژه

```
v2ray_bot/
├── bot/
│   ├── main.py                  # نقطه ورود اصلی
│   ├── config.py                # تنظیمات از env
│   ├── handlers/
│   │   ├── start.py             # /start + بررسی کانال
│   │   ├── user.py              # منو کاربر، سفارشات، رفرال
│   │   ├── order.py             # جریان خرید و تمدید (FSM)
│   │   └── admin.py             # پنل کامل ادمین
│   ├── keyboards/
│   │   ├── user_kb.py           # کیبوردهای کاربر
│   │   └── admin_kb.py          # کیبوردهای ادمین
│   ├── database/
│   │   └── db.py                # تمام عملیات PostgreSQL
│   ├── middlewares/
│   │   └── channel_check.py     # جوین اجباری کانال
│   └── utils/
│       ├── states.py            # وضعیت‌های FSM
│       └── helpers.py           # توابع کمکی
├── requirements.txt
├── Procfile                     # Railway
├── railway.toml                 # Railway config
└── .env.example                 # نمونه متغیرهای محیطی
```

---

## ✨ امکانات

- 🛒 **خرید کانفیگ** با انتخاب پلن و پرداخت
- 🔄 **تمدید اشتراک**
- 🎟 **کدهای تخفیف** (یک‌بار مصرف، توسط ادمین ساخته می‌شود)
- 📢 **جوین اجباری کانال** قبل از استفاده
- 👥 **سیستم رفرال** با ردیابی دعوت‌کنندگان
- ⚙️ **پنل ادمین کامل** با داشبورد، مدیریت سفارشات/کاربران/پلن‌ها
- 📤 **ارسال دستی کانفیگ** توسط ادمین
- 📢 **پیام همگانی** به تمام کاربران

---

## 🚀 نصب و راه‌اندازی

### ۱. پیش‌نیازها
- Python 3.11+
- PostgreSQL (یا Railway PostgreSQL Plugin)

### ۲. کلون و نصب

```bash
git clone https://github.com/your-repo/v2ray-bot.git
cd v2ray-bot
pip install -r requirements.txt
```

### ۳. تنظیم متغیرهای محیطی

```bash
cp .env.example .env
# فایل .env را ویرایش کنید
```

| متغیر | توضیح | مثال |
|-------|-------|------|
| `BOT_TOKEN` | توکن ربات از @BotFather | `1234567890:ABC...` |
| `ADMIN_IDS` | آی‌دی(های) ادمین (کاما جدا) | `123456789` |
| `CHANNEL_ID` | آی‌دی یا یوزرنیم کانال | `@mychannel` |
| `CHANNEL_LINK` | لینک کانال | `https://t.me/mychannel` |
| `DATABASE_URL` | آدرس PostgreSQL | `postgresql://...` |
| `PAYMENT_INFO` | اطلاعات پرداخت | شماره کارت و... |
| `SUPPORT_USERNAME` | یوزرنیم پشتیبانی | `my_support` |

### ۴. اجرای محلی

```bash
python -m bot.main
```

---

## 🚂 دپلوی روی Railway (رایگان)

### مرحله ۱ – ایجاد پروژه
1. به [railway.app](https://railway.app) بروید و Login کنید
2. کلیک کنید: **New Project → Deploy from GitHub repo**
3. ریپوی گیت‌هاب خود را انتخاب کنید

### مرحله ۲ – افزودن PostgreSQL
1. در پروژه: **New → Database → Add PostgreSQL**
2. Railway به صورت خودکار `DATABASE_URL` را تنظیم می‌کند

### مرحله ۳ – تنظیم متغیرهای محیطی
1. روی سرویس ربات کلیک کنید
2. وارد تب **Variables** شوید
3. متغیرهای زیر را اضافه کنید:

```
BOT_TOKEN          = توکن ربات شما
ADMIN_IDS          = آی‌دی عددی شما
CHANNEL_ID         = @your_channel
CHANNEL_LINK       = https://t.me/your_channel
PAYMENT_INFO       = اطلاعات پرداخت
SUPPORT_USERNAME   = your_support
```

> ⚠️ `DATABASE_URL` توسط Railway به صورت خودکار از Plugin PostgreSQL تنظیم می‌شود.

### مرحله ۴ – دپلوی
Railway با هر push به `main` به صورت خودکار دپلوی می‌کند.  
یا دستی: **Deploy → Deploy Now**

### مرحله ۵ – بررسی لاگ‌ها
در تب **Deployments** لاگ‌های زیر را باید ببینید:
```
✅ پایگاه داده راه‌اندازی شد
✅ ربات @your_bot راه‌اندازی شد!
🚀 در حال شروع polling...
```

---

## ⚙️ دستورات ادمین

| دستور | توضیح |
|-------|-------|
| `/admin` | باز کردن پنل مدیریت |
| `/start` | منوی اصلی |

### جریان پنل ادمین:
```
/admin
 ├── 📊 داشبورد         → آمار کلی
 ├── 📋 مدیریت سفارشات
 │    ├── ⏳ در انتظار تأیید   → بررسی + تأیید/رد رسید
 │    ├── ✅ تأیید شده        → ارسال کانفیگ
 │    ├── ❌ رد شده
 │    ├── 🎉 تکمیل شده
 │    └── 🔍 جستجوی سفارش
 ├── 👥 مدیریت کاربران
 │    ├── 📋 لیست کاربران
 │    └── 🔍 جستجوی کاربر
 ├── 📦 مدیریت پلن‌ها   → فعال/غیرفعال + افزودن پلن
 ├── 🎟 کدهای تخفیف    → ایجاد کد تخفیف یک‌بار مصرف
 └── 📢 پیام همگانی
```

---

## 🗄 شِمای پایگاه داده

```sql
-- کاربران
users (id, telegram_id, username, full_name, referrer_id, joined_at, is_blocked)

-- پلن‌ها
plans (id, name, duration_days, price, description, is_active, created_at)

-- سفارشات
orders (id, user_id, plan_id, plan_name, plan_price, final_price,
        status, order_type, receipt_file_id, config_text,
        discount_code, discount_amount, reject_reason, created_at, updated_at)

-- رفرال‌ها
referrals (id, referrer_id, referred_id, created_at)

-- کدهای تخفیف
discount_codes (id, code, discount_percent, is_used, used_by, created_by, created_at, used_at)
```

### وضعیت‌های سفارش:
| وضعیت | توضیح |
|--------|-------|
| `pending_payment` | کاربر هنوز رسید ارسال نکرده |
| `pending_confirmation` | رسید آپلود شده، منتظر تأیید ادمین |
| `receipt_approved` | رسید تأیید شد، منتظر ارسال کانفیگ |
| `rejected` | رسید رد شد |
| `completed` | کانفیگ ارسال شد، سفارش تکمیل |

---

## 🔧 نکات مهم

- **ربات باید ادمین کانال باشد** تا بتواند عضویت کاربران را بررسی کند.
- کانفیگ‌ها **به صورت خودکار** ساخته نمی‌شوند؛ ادمین باید دستی ارسال کند.
- برای چند ادمین: `ADMIN_IDS=111,222,333`
- لاگ‌ها در `stdout` نوشته می‌شوند (در Railway قابل مشاهده‌اند).
