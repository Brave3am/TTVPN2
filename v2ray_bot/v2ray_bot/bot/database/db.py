# bot/database/db.py
# تمام عملیات پایگاه داده با استفاده از asyncpg

import logging
from datetime import datetime
from typing import Optional

import asyncpg

from bot.config import DATABASE_URL

logger = logging.getLogger(__name__)

# ── Connection Pool (global) ──────────────────────────────────────────────────
pool: Optional[asyncpg.Pool] = None


async def init_db() -> None:
    """راه‌اندازی connection pool و ایجاد جداول"""
    global pool
    pool = await asyncpg.create_pool(dsn=DATABASE_URL, min_size=2, max_size=10)
    await _create_tables()
    await _seed_default_plans()
    logger.info("✅ پایگاه داده با موفقیت راه‌اندازی شد")


async def close_db() -> None:
    """بستن connection pool هنگام خاموش شدن ربات"""
    if pool:
        await pool.close()


# ══════════════════════════════════════════════════════════════════════════════
# ساختار جداول
# ══════════════════════════════════════════════════════════════════════════════

async def _create_tables() -> None:
    async with pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id          SERIAL PRIMARY KEY,
                telegram_id BIGINT UNIQUE NOT NULL,
                username    VARCHAR(255),
                full_name   VARCHAR(255) NOT NULL,
                referrer_id BIGINT DEFAULT NULL,
                joined_at   TIMESTAMP DEFAULT NOW(),
                is_blocked  BOOLEAN DEFAULT FALSE
            );

            CREATE TABLE IF NOT EXISTS plans (
                id           SERIAL PRIMARY KEY,
                name         VARCHAR(100) NOT NULL,
                duration_days INTEGER NOT NULL,
                price        INTEGER NOT NULL,
                description  TEXT DEFAULT '',
                is_active    BOOLEAN DEFAULT TRUE,
                created_at   TIMESTAMP DEFAULT NOW()
            );

            CREATE TABLE IF NOT EXISTS orders (
                id              SERIAL PRIMARY KEY,
                user_id         BIGINT NOT NULL,
                plan_id         INTEGER,
                plan_name       VARCHAR(100) NOT NULL,
                plan_price      INTEGER NOT NULL,
                final_price     INTEGER NOT NULL,
                status          VARCHAR(50) NOT NULL DEFAULT 'pending_payment',
                order_type      VARCHAR(20) DEFAULT 'new',
                receipt_file_id VARCHAR(255),
                config_text     TEXT,
                discount_code   VARCHAR(50),
                discount_amount INTEGER DEFAULT 0,
                reject_reason   TEXT,
                created_at      TIMESTAMP DEFAULT NOW(),
                updated_at      TIMESTAMP DEFAULT NOW()
            );

            CREATE TABLE IF NOT EXISTS referrals (
                id          SERIAL PRIMARY KEY,
                referrer_id BIGINT NOT NULL,
                referred_id BIGINT NOT NULL UNIQUE,
                created_at  TIMESTAMP DEFAULT NOW()
            );

            CREATE TABLE IF NOT EXISTS discount_codes (
                id               SERIAL PRIMARY KEY,
                code             VARCHAR(50) UNIQUE NOT NULL,
                discount_percent INTEGER NOT NULL
                                 CHECK (discount_percent > 0 AND discount_percent <= 100),
                is_used          BOOLEAN DEFAULT FALSE,
                used_by          BIGINT,
                created_by       BIGINT NOT NULL,
                created_at       TIMESTAMP DEFAULT NOW(),
                used_at          TIMESTAMP
            );
        """)
        logger.info("✅ جداول با موفقیت ایجاد شدند")


async def _seed_default_plans() -> None:
    """درج پلن‌های پیش‌فرض اگر هنوز موجود نباشند"""
    async with pool.acquire() as conn:
        count = await conn.fetchval("SELECT COUNT(*) FROM plans")
        if count == 0:
            await conn.executemany(
                """
                INSERT INTO plans (name, duration_days, price, description)
                VALUES ($1, $2, $3, $4)
                """,
                [
                    ("یک ماهه 🌙",   30, 150_000, "کانفیگ V2Ray – ۳۰ روزه"),
                    ("دو ماهه 🌟",   60, 280_000, "کانفیگ V2Ray – ۶۰ روزه"),
                    ("سه ماهه 💎",   90, 390_000, "کانفیگ V2Ray – ۹۰ روزه"),
                ],
            )
            logger.info("✅ پلن‌های پیش‌فرض درج شدند")


# ══════════════════════════════════════════════════════════════════════════════
# عملیات کاربران
# ══════════════════════════════════════════════════════════════════════════════

async def get_user(telegram_id: int) -> Optional[asyncpg.Record]:
    async with pool.acquire() as conn:
        return await conn.fetchrow(
            "SELECT * FROM users WHERE telegram_id = $1", telegram_id
        )


async def create_user(
    telegram_id: int,
    username: Optional[str],
    full_name: str,
    referrer_id: Optional[int] = None,
) -> asyncpg.Record:
    async with pool.acquire() as conn:
        return await conn.fetchrow(
            """
            INSERT INTO users (telegram_id, username, full_name, referrer_id)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (telegram_id) DO UPDATE
                SET username  = EXCLUDED.username,
                    full_name = EXCLUDED.full_name
            RETURNING *
            """,
            telegram_id, username, full_name, referrer_id,
        )


async def get_all_users() -> list[asyncpg.Record]:
    async with pool.acquire() as conn:
        return await conn.fetch(
            "SELECT * FROM users ORDER BY joined_at DESC"
        )


async def get_user_count() -> int:
    async with pool.acquire() as conn:
        return await conn.fetchval("SELECT COUNT(*) FROM users")


async def search_users_by_username(query: str) -> list[asyncpg.Record]:
    async with pool.acquire() as conn:
        return await conn.fetch(
            """
            SELECT * FROM users
            WHERE username ILIKE $1 OR full_name ILIKE $1 OR telegram_id::text = $2
            ORDER BY joined_at DESC LIMIT 20
            """,
            f"%{query}%", query,
        )


# ══════════════════════════════════════════════════════════════════════════════
# عملیات پلن‌ها
# ══════════════════════════════════════════════════════════════════════════════

async def get_active_plans() -> list[asyncpg.Record]:
    async with pool.acquire() as conn:
        return await conn.fetch(
            "SELECT * FROM plans WHERE is_active = TRUE ORDER BY duration_days"
        )


async def get_all_plans() -> list[asyncpg.Record]:
    async with pool.acquire() as conn:
        return await conn.fetch("SELECT * FROM plans ORDER BY duration_days")


async def get_plan(plan_id: int) -> Optional[asyncpg.Record]:
    async with pool.acquire() as conn:
        return await conn.fetchrow("SELECT * FROM plans WHERE id = $1", plan_id)


async def create_plan(
    name: str, duration_days: int, price: int, description: str
) -> asyncpg.Record:
    async with pool.acquire() as conn:
        return await conn.fetchrow(
            """
            INSERT INTO plans (name, duration_days, price, description)
            VALUES ($1, $2, $3, $4) RETURNING *
            """,
            name, duration_days, price, description,
        )


async def toggle_plan(plan_id: int) -> Optional[asyncpg.Record]:
    async with pool.acquire() as conn:
        return await conn.fetchrow(
            """
            UPDATE plans SET is_active = NOT is_active
            WHERE id = $1 RETURNING *
            """,
            plan_id,
        )


# ══════════════════════════════════════════════════════════════════════════════
# عملیات سفارشات
# ══════════════════════════════════════════════════════════════════════════════

async def create_order(
    user_id: int,
    plan_id: int,
    plan_name: str,
    plan_price: int,
    final_price: int,
    order_type: str = "new",
    discount_code: Optional[str] = None,
    discount_amount: int = 0,
) -> asyncpg.Record:
    async with pool.acquire() as conn:
        return await conn.fetchrow(
            """
            INSERT INTO orders
                (user_id, plan_id, plan_name, plan_price, final_price,
                 order_type, discount_code, discount_amount, status)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, 'pending_payment')
            RETURNING *
            """,
            user_id, plan_id, plan_name, plan_price, final_price,
            order_type, discount_code, discount_amount,
        )


async def get_order(order_id: int) -> Optional[asyncpg.Record]:
    async with pool.acquire() as conn:
        return await conn.fetchrow("SELECT * FROM orders WHERE id = $1", order_id)


async def get_user_orders(user_id: int) -> list[asyncpg.Record]:
    async with pool.acquire() as conn:
        return await conn.fetch(
            "SELECT * FROM orders WHERE user_id = $1 ORDER BY created_at DESC",
            user_id,
        )


async def get_orders_by_status(status: str) -> list[asyncpg.Record]:
    async with pool.acquire() as conn:
        return await conn.fetch(
            "SELECT * FROM orders WHERE status = $1 ORDER BY created_at DESC",
            status,
        )


async def get_pending_count() -> int:
    async with pool.acquire() as conn:
        return await conn.fetchval(
            "SELECT COUNT(*) FROM orders WHERE status = 'pending_confirmation'"
        )


async def get_total_orders() -> int:
    async with pool.acquire() as conn:
        return await conn.fetchval("SELECT COUNT(*) FROM orders")


async def get_completed_orders() -> int:
    async with pool.acquire() as conn:
        return await conn.fetchval(
            "SELECT COUNT(*) FROM orders WHERE status = 'completed'"
        )


async def update_order_receipt(order_id: int, file_id: str) -> None:
    async with pool.acquire() as conn:
        await conn.execute(
            """
            UPDATE orders
            SET receipt_file_id = $1, status = 'pending_confirmation',
                updated_at = NOW()
            WHERE id = $2
            """,
            file_id, order_id,
        )


async def approve_order(order_id: int) -> None:
    async with pool.acquire() as conn:
        await conn.execute(
            """
            UPDATE orders SET status = 'receipt_approved', updated_at = NOW()
            WHERE id = $1
            """,
            order_id,
        )


async def reject_order(order_id: int, reason: str) -> None:
    async with pool.acquire() as conn:
        await conn.execute(
            """
            UPDATE orders
            SET status = 'rejected', reject_reason = $1, updated_at = NOW()
            WHERE id = $2
            """,
            reason, order_id,
        )


async def complete_order(order_id: int, config_text: str) -> None:
    async with pool.acquire() as conn:
        await conn.execute(
            """
            UPDATE orders
            SET status = 'completed', config_text = $1, updated_at = NOW()
            WHERE id = $2
            """,
            config_text, order_id,
        )


async def search_orders_by_user(query: str) -> list[asyncpg.Record]:
    """جستجوی سفارش بر اساس آی‌دی یا یوزرنیم کاربر"""
    async with pool.acquire() as conn:
        # ابتدا کاربران منطبق پیدا می‌کنیم
        users = await conn.fetch(
            """
            SELECT telegram_id FROM users
            WHERE username ILIKE $1 OR full_name ILIKE $1 OR telegram_id::text = $2
            """,
            f"%{query}%", query,
        )
        if not users:
            return []
        user_ids = [u["telegram_id"] for u in users]
        return await conn.fetch(
            "SELECT * FROM orders WHERE user_id = ANY($1) ORDER BY created_at DESC",
            user_ids,
        )


# ══════════════════════════════════════════════════════════════════════════════
# عملیات رفرال
# ══════════════════════════════════════════════════════════════════════════════

async def create_referral(referrer_id: int, referred_id: int) -> None:
    async with pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO referrals (referrer_id, referred_id)
            VALUES ($1, $2) ON CONFLICT (referred_id) DO NOTHING
            """,
            referrer_id, referred_id,
        )


async def get_referral_count(referrer_id: int) -> int:
    async with pool.acquire() as conn:
        return await conn.fetchval(
            "SELECT COUNT(*) FROM referrals WHERE referrer_id = $1", referrer_id
        )


async def get_referrals(referrer_id: int) -> list[asyncpg.Record]:
    async with pool.acquire() as conn:
        return await conn.fetch(
            """
            SELECT r.*, u.full_name, u.username
            FROM referrals r JOIN users u ON r.referred_id = u.telegram_id
            WHERE r.referrer_id = $1 ORDER BY r.created_at DESC
            """,
            referrer_id,
        )


# ══════════════════════════════════════════════════════════════════════════════
# عملیات کد تخفیف
# ══════════════════════════════════════════════════════════════════════════════

async def create_discount_code(
    code: str, discount_percent: int, created_by: int
) -> asyncpg.Record:
    async with pool.acquire() as conn:
        return await conn.fetchrow(
            """
            INSERT INTO discount_codes (code, discount_percent, created_by)
            VALUES ($1, $2, $3) RETURNING *
            """,
            code.upper(), discount_percent, created_by,
        )


async def get_discount_code(code: str) -> Optional[asyncpg.Record]:
    async with pool.acquire() as conn:
        return await conn.fetchrow(
            "SELECT * FROM discount_codes WHERE code = $1", code.upper()
        )


async def use_discount_code(code: str, user_id: int) -> None:
    async with pool.acquire() as conn:
        await conn.execute(
            """
            UPDATE discount_codes
            SET is_used = TRUE, used_by = $1, used_at = NOW()
            WHERE code = $2
            """,
            user_id, code.upper(),
        )


async def get_all_discount_codes() -> list[asyncpg.Record]:
    async with pool.acquire() as conn:
        return await conn.fetch(
            "SELECT * FROM discount_codes ORDER BY created_at DESC"
        )
