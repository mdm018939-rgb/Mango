import os
import logging
from flask import Flask
from threading import Thread
from supabase import create_client
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TOKEN = os.environ.get("BOT_TOKEN")
ADMIN_ID = 6625019627

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# ── Data Save/Load (Supabase) ──

def get_content(key):
    try:
        res = supabase.table("bot_data").select("value").eq("key", key).execute()
        if res.data:
            return res.data[0]["value"]
        return None
    except Exception as e:
        logger.error(f"Supabase get error: {e}")
        return None

def set_content(key, content):
    try:
        supabase.table("bot_data").upsert({"key": key, "value": content}).execute()
    except Exception as e:
        logger.error(f"Supabase save error: {e}")

# ── Keep Alive ──
flask_app = Flask(__name__)

@flask_app.route('/')
def home():
    return "✅ MangoQ Bot is alive!"

def run():
    flask_app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.daemon = True
    t.start()

# ── Keyboards ──

def get_main_keyboard(user_id):
    kb = [
        [KeyboardButton("📲 App Download?"), KeyboardButton("👤 Account Create?")],
        [KeyboardButton("📩 SMS Task Problem?"), KeyboardButton("💬 WA Task Problem?")],
        [KeyboardButton("🔴 SMS Red Problem?"), KeyboardButton("💰 SMS Buy")],
        [KeyboardButton("💸 Withdraw Problem?"), KeyboardButton("🚫 Sim Ban Problem?")],
        [KeyboardButton("🎧 Customer Care")],
    ]
    if user_id == ADMIN_ID:
        kb.append([KeyboardButton("⚙️ Admin Panel")])
    return ReplyKeyboardMarkup(kb, resize_keyboard=True)

SMS_BUY_KEYBOARD = ReplyKeyboardMarkup(
    [
        [KeyboardButton("🟡 Banglalink"), KeyboardButton("🟢 Grameenphone")],
        [KeyboardButton("🔵 Robi"), KeyboardButton("🟠 Skitto")],
        [KeyboardButton("🔴 Teletalk")],
        [KeyboardButton("🔙 Back")],
    ],
    resize_keyboard=True,
)

ADMIN_MAIN_KEYBOARD = ReplyKeyboardMarkup(
    [
        [KeyboardButton("📲 App Download Set"), KeyboardButton("👤 Account Create Set")],
        [KeyboardButton("📩 SMS Task Set"), KeyboardButton("💬 WA Task Set")],
        [KeyboardButton("🔴 SMS Red Set"), KeyboardButton("💰 SMS Buy Set")],
        [KeyboardButton("💸 Withdraw Set"), KeyboardButton("🚫 Sim Ban Set")],
        [KeyboardButton("🔙 Back")],
    ],
    resize_keyboard=True,
)

ADMIN_SIM_KEYBOARD = ReplyKeyboardMarkup(
    [
        [KeyboardButton("🟡 Banglalink সেট"), KeyboardButton("🟢 Grameenphone সেট")],
        [KeyboardButton("🔵 Robi সেট"), KeyboardButton("🟠 Skitto সেট")],
        [KeyboardButton("🔴 Teletalk সেট")],
        [KeyboardButton("🔙 Admin Menu")],
    ],
    resize_keyboard=True,
)

CANCEL_KEYBOARD = ReplyKeyboardMarkup(
    [[KeyboardButton("❌ বাতিল")]],
    resize_keyboard=True,
)

ADMIN_SET_BUTTONS = {
    "📲 App Download Set": "app_download",
    "👤 Account Create Set": "account_create",
    "📩 SMS Task Set": "sms_task",
    "💬 WA Task Set": "wa_task",
    "🔴 SMS Red Set": "sms_red",
    "💸 Withdraw Set": "withdraw",
    "🚫 Sim Ban Set": "sim_ban",
}

ADMIN_SIM_BUTTONS = {
    "🟡 Banglalink সেট": "banglalink",
    "🟢 Grameenphone সেট": "grameenphone",
    "🔵 Robi সেট": "robi",
    "🟠 Skitto সেট": "skitto",
    "🔴 Teletalk সেট": "teletalk",
}

KEY_MAP = {
    "📲 App Download?": "app_download",
    "👤 Account Create?": "account_create",
    "📩 SMS Task Problem?": "sms_task",
    "💬 WA Task Problem?": "wa_task",
    "🔴 SMS Red Problem?": "sms_red",
    "💸 Withdraw Problem?": "withdraw",
    "🚫 Sim Ban Problem?": "sim_ban",
    "🟡 Banglalink": "banglalink",
    "🟢 Grameenphone": "grameenphone",
    "🔵 Robi": "robi",
    "🟠 Skitto": "skitto",
    "🔴 Teletalk": "teletalk",
}

# ── Send Content ──

async def send_content(update, content, reply_markup):
    if not content:
        await update.message.reply_text(
            "⚠️ এখনো কোনো তথ্য সেট করা হয়নি।",
            reply_markup=reply_markup,
        )
        return

    if content.get("photo"):
        await update.message.reply_photo(
            photo=content["photo"],
            caption=content.get("text", ""),
        )
    elif content.get("video"):
        await update.message.reply_video(
            video=content["video"],
            caption=content.get("text", ""),
        )
    elif content.get("text"):
        await update.message.reply_text(
            content["text"],
            reply_markup=reply_markup,
        )

# ── Start ──

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    name = update.effective_user.first_name
    context.user_data.clear()
    await update.message.reply_text(
        f"স্বাগতম {name}! 👋\n\n"
        "🍋 *MangoQ Help Center বটে স্বাগতম!*\n\n"
        "এখানে আপনি আপনার সকল সমস্যার সমাধান পাবেন।\n"
        "নিচের বাটন থেকে আপনার সমস্যা বেছে নিন 👇",
        parse_mode="Markdown",
        reply_markup=get_main_keyboard(user_id),
    )

# ── Message Handler ──

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text if update.message.text else ""
    user_id = update.effective_user.id

    # ── বাতিল বাটন ──
    if text == "❌ বাতিল" and user_id == ADMIN_ID:
        context.user_data.clear()
        await update.message.reply_text(
            "❌ বাতিল করা হয়েছে।",
            reply_markup=ADMIN_MAIN_KEYBOARD,
        )
        return

    # ── Admin Content Save (waiting) ──
    if context.user_data.get("waiting") and user_id == ADMIN_ID:
        key = context.user_data.get("editing_key")
        in_sim = context.user_data.get("in_sim", False)
        reply_markup = ADMIN_SIM_KEYBOARD if in_sim else ADMIN_MAIN_KEYBOARD
        content = {}

        if update.message.photo:
            content["photo"] = update.message.photo[-1].file_id
            if update.message.caption:
                content["text"] = update.message.caption
        elif update.message.video:
            content["video"] = update.message.video.file_id
            if update.message.caption:
                content["text"] = update.message.caption
        elif update.message.text and update.message.text not in ["❌ বাতিল"]:
            content["text"] = update.message.text

        if content:
            set_content(key, content)
            context.user_data["waiting"] = False
            context.user_data["editing_key"] = None
            await update.message.reply_text(
                "✅ সফলভাবে সেভ হয়েছে!",
                reply_markup=reply_markup,
            )
        return

    # ── Admin Panel Open ──
    if text == "⚙️ Admin Panel" and user_id == ADMIN_ID:
        context.user_data.clear()
        await update.message.reply_text(
            "⚙️ *Admin Panel*\n\nকোন বাটনের কন্টেন্ট সেট করতে চাও?",
            parse_mode="Markdown",
            reply_markup=ADMIN_MAIN_KEYBOARD,
        )
        return

    # ── Admin SMS Buy Set ──
    if text == "💰 SMS Buy Set" and user_id == ADMIN_ID:
        context.user_data["in_sim"] = True
        await update.message.reply_text(
            "💰 *SMS Buy - কোন সিমের কন্টেন্ট সেট করতে চাও?*",
            parse_mode="Markdown",
            reply_markup=ADMIN_SIM_KEYBOARD,
        )
        return

    # ── Admin Menu Back ──
    if text == "🔙 Admin Menu" and user_id == ADMIN_ID:
        context.user_data["in_sim"] = False
        await update.message.reply_text(
            "⚙️ *Admin Panel*",
            parse_mode="Markdown",
            reply_markup=ADMIN_MAIN_KEYBOARD,
        )
        return

    # ── Admin Set Buttons ──
    if text in ADMIN_SET_BUTTONS and user_id == ADMIN_ID:
        key = ADMIN_SET_BUTTONS[text]
        context.user_data["editing_key"] = key
        context.user_data["waiting"] = True
        context.user_data["in_sim"] = False
        name_label = text.replace(" সেট", "").replace(" Set", "")
        await update.message.reply_text(
            f"✏️ *{name_label}* এর জন্য কন্টেন্ট পাঠাও:\n\n"
            "📝 টেক্সট\n"
            "🖼 ছবি\n"
            "🎥 ভিডিও\n"
            "🖼+📝 ছবি + টেক্সট\n"
            "🎥+📝 ভিডিও + টেক্সট\n\n"
            "যেকোনোটা পাঠাও, সেভ হয়ে যাবে।",
            parse_mode="Markdown",
            reply_markup=CANCEL_KEYBOARD,
        )
        return

    # ── Admin Sim Set Buttons ──
    if text in ADMIN_SIM_BUTTONS and user_id == ADMIN_ID:
        key = ADMIN_SIM_BUTTONS[text]
        context.user_data["editing_key"] = key
        context.user_data["waiting"] = True
        context.user_data["in_sim"] = True
        name_label = text.replace(" সেট", "")
        await update.message.reply_text(
            f"✏️ *{name_label}* এর জন্য কন্টেন্ট পাঠাও:\n\n"
            "📝 টেক্সট\n"
            "🖼 ছবি\n"
            "🎥 ভিডিও\n"
            "🖼+📝 ছবি + টেক্সট\n"
            "🎥+📝 ভিডিও + টেক্সট\n\n"
            "যেকোনোটা পাঠাও, সেভ হয়ে যাবে।",
            parse_mode="Markdown",
            reply_markup=CANCEL_KEYBOARD,
        )
        return

    # ── Back to Main ──
    if text == "🔙 Back":
        context.user_data.clear()
        await update.message.reply_text(
            "🏠 প্রধান মেনুতে ফিরে এলেন।",
            reply_markup=get_main_keyboard(user_id),
        )
        return

    # ── SMS Buy ──
    if text == "💰 SMS Buy":
        await update.message.reply_text(
            "💰 *SMS Buy - আপনার সিম সিলেক্ট করুন:*",
            parse_mode="Markdown",
            reply_markup=SMS_BUY_KEYBOARD,
        )
        return

    # ── Customer Care Inline ──
    if text == "🎧 Customer Care":
        inline_kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🎧 Srabon", url="https://t.me/MangoQ1")],
            [InlineKeyboardButton("🎧 Mamun", url="https://t.me/mrincome9")],
            [InlineKeyboardButton("🎧Fast Support", url="https://t.me/TEEM_X_FAST_SUPPORT_BOT")],
        ])
        await update.message.reply_text(
            "🎧 *Customer Care*\n\nযোগাযোগ করুন:",
            parse_mode="Markdown",
            reply_markup=inline_kb,
        )
        return

    # ── Main Buttons ──
    if text in KEY_MAP:
        key = KEY_MAP[text]
        content = get_content(key)
        await send_content(update, content, get_main_keyboard(user_id))
        return

# ── Main ──

if __name__ == "__main__":
    keep_alive()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, handle_message))
    logger.info("Bot started...")
    app.run_polling(drop_pending_updates=True)
