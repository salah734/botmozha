import json, base64, logging, os
from datetime import datetime
import telebot
from telebot.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

logging.basicConfig(level=logging.INFO)

# ⚠️⚠️⚠️ عدّل هذي القيمتين ⚠️⚠️⚠️
BOT_TOKEN = "1919645767:AAHQY6911NN3MfELUdpJcjOhU3f7A07z5sY"
WEB_URL   = "https://trollbot-bot.onrender.com"

bot = telebot.TeleBot(BOT_TOKEN)

PLATFORMS = {
    "facebook":  "📘 فيسبوك",
    "instagram": "📸 إنستغرام",
    "snapchat":  "👻 سناب شات",
    "telegram":  "✈️ تيليجرام",
    "tiktok":    "🎵 تيك توك",
    "twitter":   "🐦 تويتر",
    "whatsapp":  "💚 واتساب",
}

def encode_payload(page, victim, chat_id):
    data = {"page": page, "victim": victim, "chat_id": chat_id,
            "time": datetime.now().isoformat()}
    return base64.urlsafe_b64encode(json.dumps(data, ensure_ascii=False).encode()).decode()

@bot.message_handler(commands=["start"])
def start(m):
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    for key, label in PLATFORMS.items():
        kb.add(KeyboardButton(label))
    bot.send_message(m.chat.id,
        "🎭 <b>بوت الروابط المزحة</b>\n\n"
        "اختر المنصة من الأزرار تحت 👇\n"
        "بعدها اكتب اسم الشخص اللي بتمزح معه\n"
        "وراح يوصلك رابط جاهز ترسله له 😄",
        parse_mode="HTML", reply_markup=kb)

platform_map = {v: k for k, v in PLATFORMS.items()}

@bot.message_handler(func=lambda m: m.text in platform_map)
def choose_platform(m):
    page = platform_map[m.text]
    msg = bot.send_message(m.chat.id,
        f"✅ اخترت: <b>{PLATFORMS[page]}</b>\n\n"
        f"✏️ اكتب الآن <b>اسم الشخص</b> اللي بتمزح معه:",
        parse_mode="HTML")
    bot.register_next_step_handler(msg, ask_victim, page)

def ask_victim(m, page):
    victim = m.text.strip()
    if len(victim) > 50:
        bot.send_message(m.chat.id, "⚠️ الاسم طويل جداً")
        return
    token = encode_payload(page, victim, m.chat.id)
    link = f"{WEB_URL.rstrip('/')}/p/{page}?t={token}"
    text = (f"🎭 <b>تم توليد الرابط!</b>\n\n"
            f"👤 الضحية: <b>{victim}</b>\n"
            f"📱 المنصة: <b>{PLATFORMS[page]}</b>\n\n"
            f"🔗 <code>{link}</code>\n\n"
            f"📋 <b>انسخ الرابط وأرسله لصديقك</b>\n"
            f"كل ما يكتبه راح يوصلك هنا 😉")
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("📋 افتح الرابط", url=link))
    bot.send_message(m.chat.id, text, parse_mode="HTML", reply_markup=kb)

@bot.message_handler(func=lambda m: True)
def other(m):
    bot.send_message(m.chat.id, "استخدم /start لاختيار منصة 😄")

print("=" * 40)
print("🤖 البوت شغّال...")
print("=" * 40)
bot.infinity_polling()
