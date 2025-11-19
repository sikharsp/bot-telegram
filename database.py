import aiosqlite
import datetime

DB_NAME = "bot.db"
ADMINS = [6461514379]  # <-- Replace with your Telegram ID(s)

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        # Create users table if not exists
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                balance INTEGER DEFAULT 0,
                referred_by INTEGER
            )
        """)
        # Add last_daily column if missing
        cursor = await db.execute("PRAGMA table_info(users)")
        columns = [row[1] for row in await cursor.fetchall()]
        if "last_daily" not in columns:
            await db.execute("ALTER TABLE users ADD COLUMN last_daily TEXT")

        # Create referrals table
        await db.execute("""
            CREATE TABLE IF NOT EXISTS referrals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                referrer_id INTEGER,
                referred_id INTEGER
            )
        """)
        await db.commit()

async def add_user(user_id, referred_by=None):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("SELECT user_id FROM users WHERE user_id=?", (user_id,))
        if not await cursor.fetchone():
            await db.execute(
                "INSERT INTO users (user_id, referred_by) VALUES (?, ?)",
                (user_id, referred_by)
            )
            if referred_by:
                await db.execute(
                    "INSERT INTO referrals (referrer_id, referred_id) VALUES (?, ?)",
                    (referred_by, user_id)
                )
            await db.commit()

async def add_balance(user_id, amount):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "UPDATE users SET balance = balance + ? WHERE user_id = ?",
            (amount, user_id)
        )
        await db.commit()

async def remove_balance(user_id, amount):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "UPDATE users SET balance = balance - ? WHERE user_id = ?",
            (amount, user_id)
        )
        await db.commit()

async def get_balance(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("SELECT balance FROM users WHERE user_id=?", (user_id,))
        row = await cursor.fetchone()
        return row[0] if row else 0

async def get_referrals(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("SELECT referred_id FROM referrals WHERE referrer_id=?", (user_id,))
        rows = await cursor.fetchall()
        return [r[0] for r in rows]

async def get_leaderboard(top=10):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("SELECT user_id, balance FROM users ORDER BY balance DESC LIMIT ?", (top,))
        return await cursor.fetchall()

async def can_claim_daily(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("SELECT last_daily FROM users WHERE user_id=?", (user_id,))
        row = await cursor.fetchone()
        if row and row[0]:
            last = datetime.datetime.fromisoformat(row[0])
            now = datetime.datetime.now()
            return (now - last).total_seconds() >= 24*3600
        return True

async def update_daily(user_id):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "UPDATE users SET last_daily = ? WHERE user_id=?",
            (datetime.datetime.now().isoformat(), user_id)
        )
        await db.commit()

def calculate_level(balance):
    if balance < 500:
        return 1
    elif balance < 1000:
        return 2
    elif balance < 2000:
        return 3
    else:
        return 4

async def get_all_users():
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("SELECT user_id, balance FROM users")
        return await cursor.fetchall()
