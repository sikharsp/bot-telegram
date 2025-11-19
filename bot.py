from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, BotCommand
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, CallbackQueryHandler
from database import (
    init_db, add_user, add_balance, get_balance, get_referrals,
    get_leaderboard, can_claim_daily, update_daily, calculate_level,
    get_all_users, ADMINS
)
import asyncio
import os
from dotenv import load_dotenv
from keep_alive import keep_alive  # For Replit 24/7 uptime

# --- LOAD ENV VARIABLES ---
load_dotenv()
TOKEN = os.getenv("TOKEN")  # Bot token from .env

INVITE_REWARD = 100
DAILY_REWARD = 500
LEADERBOARD_PAGE_SIZE = 5

# --- START THE KEEP ALIVE SERVER ---
keep_alive()

# --- START COMMAND ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = user.id

    referred_by = None
    if context.args:
        try:
            referred_by = int(context.args[0])
        except:
            referred_by = None

    await add_user(user_id, referred_by)
    if referred_by and referred_by != user_id:
        await add_balance(referred_by, INVITE_REWARD)

    bot_username = (await context.bot.get_me()).username
    referral_link = f"https://t.me/{bot_username}?start={user_id}"

    buttons = [
        [InlineKeyboardButton("💰 Balance", callback_data="balance")],
        [InlineKeyboardButton("👥 My Referrals", callback_data="myreferrals")],
        [InlineKeyboardButton("🏆 Leaderboard", callback_data="leaderboard_0")],
        [InlineKeyboardButton("🎁 Daily Reward", callback_data="daily")]
    ]

    reply_markup = InlineKeyboardMarkup(buttons)
    await update.message.reply_text(
        f"👋 Welcome {user.first_name}!\n\n"
        f"Your referral link:\n{referral_link}\n\n"
        f"Earn {INVITE_REWARD} coins per invite!",
        reply_markup=reply_markup
    )

# --- BALANCE COMMAND ---
async def balance_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    bal = await get_balance(user_id)
    lvl = calculate_level(bal)
    await update.message.reply_text(f"💰 Balance: {bal} coins\n⭐ Level: {lvl}")

# --- MYREFERRALS COMMAND ---
async def myreferrals_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    referrals = await get_referrals(user_id)
    if referrals:
        text = f"👥 You have {len(referrals)} referrals:\n"
        for r in referrals:
            try:
                user = await context.bot.get_chat(r)
                name = user.username or user.first_name
                text += f"- {name}\n"
            except:
                text += f"- {r}\n"
    else:
        text = "👥 You have no referrals yet."
    await update.message.reply_text(text)

# --- DAILY REWARD COMMAND ---
async def daily_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if await can_claim_daily(user_id):
        await add_balance(user_id, DAILY_REWARD)
        await update_daily(user_id)
        await update.message.reply_text(f"🎁 You claimed your daily reward of {DAILY_REWARD} coins!")
    else:
        await update.message.reply_text("⏳ You can claim your daily reward only once every 24 hours")

# --- ADMIN PANEL ---
async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id not in ADMINS:
        await update.message.reply_text("❌ You are not an admin.")
        return

    buttons = [
        [InlineKeyboardButton("👥 View Users", callback_data="admin_users")],
        [InlineKeyboardButton("🏆 Leaderboard", callback_data="leaderboard_0")]
    ]
    reply_markup = InlineKeyboardMarkup(buttons)
    await update.message.reply_text("🛠 Admin Panel", reply_markup=reply_markup)

# --- BUTTON HANDLER ---
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    data = query.data

    # Handle all buttons (balance, referrals, leaderboard, daily, admin users, home)
    # ... (Keep your existing button handler code here)

# --- SHOW MAIN MENU ---
async def show_main_menu(query):
    buttons = [
        [InlineKeyboardButton("💰 Balance", callback_data="balance")],
        [InlineKeyboardButton("👥 My Referrals", callback_data="myreferrals")],
        [InlineKeyboardButton("🏆 Leaderboard", callback_data="leaderboard_0")],
        [InlineKeyboardButton("🎁 Daily Reward", callback_data="daily")]
    ]
    await query.message.edit_text("🏠 Main Menu", reply_markup=InlineKeyboardMarkup(buttons))

# --- SET BOT COMMANDS ---
async def set_bot_commands(app):
    commands = [
        BotCommand("start", "Start the bot and get your referral link"),
        BotCommand("balance", "Check your current balance"),
        BotCommand("myreferrals", "See users you referred"),
        BotCommand("daily", "Claim your daily reward"),
        BotCommand("admin", "Access admin panel (Admins only)")
    ]
    await app.bot.set_my_commands(commands)

# --- MAIN ---
def main():
    app = ApplicationBuilder().token(TOKEN).build()
    asyncio.get_event_loop().run_until_complete(init_db())
    asyncio.get_event_loop().run_until_complete(set_bot_commands(app))

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("balance", balance_command))
    app.add_handler(CommandHandler("myreferrals", myreferrals_command))
    app.add_handler(CommandHandler("daily", daily_command))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(CallbackQueryHandler(button_handler))

    print("🎉 Invite Bot Running...")
    app.run_polling()

if __name__ == "__main__":
    main()
