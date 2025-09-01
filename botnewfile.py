import sqlite3
import requests
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, ContextTypes, CallbackQueryHandler
from telegram.error import Forbidden

# ==== CONFIG ====
BOT_TOKEN = "7633684538:AAHNz4rr3FFskWSuVBaEaE45Ts-54zltw0g"
CHANNEL_ID = "@taskblixosint"
API_KEY = "7658050410:s49NSZQR"
API_URL = "https://leakosintapi.com/"   # Documentation ke hisaab se

# Admins who can give credits
ADMINS = [7658050410]   # 👈 apna Telegram user ID yahaan daalo

# ==== DB Setup ====
conn = sqlite3.connect("bot.db", check_same_thread=False)
c = conn.cursor()
c.execute("""CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                credits INTEGER DEFAULT 0
            )""")
conn.commit()

# ==== Helper ====
async def safe_send(update: Update, text: str, reply_markup=None):
    try:
        if update.message:
            await update.message.reply_text(text, parse_mode="Markdown", reply_markup=reply_markup)
        elif update.callback_query:
            await update.callback_query.message.reply_text(text, parse_mode="Markdown", reply_markup=reply_markup)
    except Exception as e:
        print("Send error:", e)

def add_user(user_id: int, username: str):
    c.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    user = c.fetchone()
    if not user:
        c.execute("INSERT INTO users (user_id, username, credits) VALUES (?, ?, ?)",
                  (user_id, username, 15))
        conn.commit()
        return True
    return False

# ==== MAIN MENU ====
def main_menu_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🔍 Search", callback_data="search"),
            InlineKeyboardButton("👑 Owner", callback_data="owner")
        ],
        [
            InlineKeyboardButton("ℹ Help", callback_data="help"),
            InlineKeyboardButton("⚖ Legal", callback_data="legal")
        ]
    ])

# ==== START ====
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    username = update.effective_user.username or update.effective_user.first_name
    new_user = add_user(user_id, username)

    if new_user:
        await safe_send(update, f"✅ Welcome {username}! You got 15 free credits 🎁")
    else:
        c.execute("SELECT credits FROM users WHERE user_id=?", (user_id,))
        credits = c.fetchone()[0]
        await safe_send(update, f"✅ Welcome back {username}! You have {credits} credits.")

    # Force join channel with button
    try:
        member = await context.bot.get_chat_member(CHANNEL_ID, user_id)
        if member.status not in ["member", "administrator", "creator"]:
            keyboard = [[InlineKeyboardButton("🚀 Join Channel", url=f"https://t.me/{CHANNEL_ID[1:]}")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text("📢 Please join our channel first!", reply_markup=reply_markup)
            return
    except Forbidden:
        pass

    # Show main menu
    await update.message.reply_text("👋 Choose an option:", reply_markup=main_menu_keyboard())

# ==== MENU BUTTON HANDLER ====
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "owner":
        keyboard = [[InlineKeyboardButton("↩ Back", callback_data="mainmenu")]]
        await query.edit_message_text(
            "👑 Bot Owner:\n👉 [@TASKBLIX](https://t.me/TASKBLIX)",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif query.data == "help":
        keyboard = [[InlineKeyboardButton("↩ Back", callback_data="mainmenu")]]
        await query.edit_message_text(
            "📖 *Help Menu*\n\n"
            "🔹 /start – Start bot & get free credits\n"
            "🔹 /credits – Check available credits\n"
            "🔹 /num <query> – Lookup number/email/name\n"
            "🔹 /addcredit <userid> <amount> – Admin only\n\n"
            "⚡ Use the main menu buttons for quick navigation.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif query.data == "legal":
        keyboard = [[InlineKeyboardButton("↩ Back", callback_data="mainmenu")]]
        await query.edit_message_text(
            "⚖ *Legal Disclaimer*\n\n"
            "This bot is made *only for educational and research purposes*.\n\n"
            "❌ Illegal use, harassment or privacy violation is strictly prohibited.\n"
            "✅ You are solely responsible for how you use this tool.\n\n"
            "⚠ By using this bot, you agree to follow the rules.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif query.data == "search":
        keyboard = [[InlineKeyboardButton("↩ Back", callback_data="mainmenu")]]
        await query.edit_message_text(
            "🔍 *Search Guide*\n\n"
            "Use the following command to search:\n"
            "👉 /num <phone/email/name>\n\n"
            "💳 Each search costs 1 credit.\n\n"
            "⚠ *For educational purposes only*",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif query.data == "mainmenu":
        await query.edit_message_text("👋 Choose an option:", reply_markup=main_menu_keyboard())

# ==== CREDITS ====
async def credits(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    c.execute("SELECT credits FROM users WHERE user_id=?", (user_id,))
    result = c.fetchone()
    if result:
        await safe_send(update, f"💳 You have {result[0]} credits.")
    else:
        await safe_send(update, "⚠️ Please use /start first.")

# ==== NUM LOOKUP ====
async def num_lookup(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    c.execute("SELECT credits FROM users WHERE user_id=?", (user_id,))
    result = c.fetchone()
    if not result:
        await safe_send(update, "⚠️ Please use /start first.")
        return

    credits = result[0]
    if credits < 1:
        await safe_send(update, "❌ No credits left! Ask admin for credits.")
        return

    if not context.args:
        await safe_send(update, "❌ Usage: /num <number/email/name>")
        return

    query = " ".join(context.args)

    # Deduct 1 credit
    c.execute("UPDATE users SET credits = credits - 1 WHERE user_id=?", (user_id,))
    conn.commit()

    try:
        payload = {"token": API_KEY, "request": query, "limit": 100, "lang": "en"}
        response = requests.post(API_URL, json=payload, timeout=30)
        data = response.json()

        result_text = f"🔍 Lookup result for *{query}*:\n\n"
        if "List" in data:
            for source, source_data in data["List"].items():
                result_text += f"📂 Source: {source}\n"
                for entry in source_data.get("Data", []):
                    if entry.get("FullName"):
                        result_text += f"👤 Name: {entry['FullName']}\n"
                    if entry.get("FatherName"):
                        result_text += f"👨‍👦 Father: {entry['FatherName']}\n"
                    if entry.get("DocNumber"):
                        result_text += f"🆔 DocNumber: {entry['DocNumber']}\n"
                    for i in range(1, 4):
                        key = f"Address{i}" if i > 1 else "Address"
                        if entry.get(key):
                            result_text += f"🏠 {key}: {entry[key]}\n"
                    for i in range(1, 10):
                        key = f"Phone{i}" if i > 1 else "Phone"
                        if entry.get(key):
                            result_text += f"📞 {key}: {entry[key]}\n"
                    result_text += "\n"
        else:
            result_text += str(data)

    except Exception as e:
        result_text = f"⚠️ Error: {e}"

    c.execute("SELECT credits FROM users WHERE user_id=?", (user_id,))
    new_credits = c.fetchone()[0]
    result_text += f"\n💳 Remaining Credits: {new_credits}\n\n⚠ *For educational purposes only*"

    await safe_send(update, result_text)

# ==== ADMIN ADD CREDIT ====
async def add_credit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id not in ADMINS:
        await safe_send(update, "❌ You are not authorized to use this command.")
        return

    if len(context.args) < 2:
        await safe_send(update, "❌ Usage: /addcredit <userid> <amount>")
        return

    try:
        target_id = int(context.args[0])
        amount = int(context.args[1])
        c.execute("UPDATE users SET credits = credits + ? WHERE user_id=?", (amount, target_id))
        conn.commit()
        await safe_send(update, f"✅ Added {amount} credits to user {target_id}.")
    except Exception as e:
        await safe_send(update, f"⚠️ Error: {e}")

# ==== MAIN ====
def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("credits", credits))
    app.add_handler(CommandHandler("num", num_lookup))
    app.add_handler(CommandHandler("addcredit", add_credit))
    app.add_handler(CallbackQueryHandler(button_handler))
    print("🤖 Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()