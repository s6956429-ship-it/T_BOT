import time
import os
import re
import psycopg2
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, CallbackQueryHandler, filters, CommandHandler


HELP_TEXT = """
🐱 **به سرزمین میو خوش اومدی!**

اینجا می‌تونی با میو کردن پول جمع کنی، ازدواج کنی، صاحب کسب‌وکار بشی و حتی املاک بخری! 💰

📜 **لیست دستورات و راهنمای بازی**

🐾 **کسب درآمد**
- `میو` / `میو میو` / `میاو`
  هر یک دقیقه، ۲۰ دلار دریافت می‌کنی.

💍 **ازدواج و روابط**
- `ازدواج`
  روی پیام کسی که می‌خوای باهاش ازدواج کنی ریپلای کن.
- `طلاق`
  از همسرت جدا می‌شی و ۲۰۰ دلار مهریه پرداخت می‌کنی.
- `سکس` / `رابطه`
  اگر ازدواج کرده باشی، هر یک ساعت تو و همسرت نفری ۱۰۰۰ دلار دریافت می‌کنین.
- `بوس` / `کیس`
  روی پیام هر کسی ریپلای کن؛ هر یک ساعت، هر دو نفر ۳۰۰ دلار دریافت می‌کنین.
- `گی`
  روی پیام هر کسی ریپلای کن؛ هر یک ساعت، هر دو نفر ۵۰۰ دلار دریافت می‌کنین.
- `لز`
  روی پیام هر کسی ریپلای کن؛ هر یک ساعت، هر دو نفر ۵۰۰ دلار دریافت می‌کنین.
  
💸 **انتقال پول**
- `انتقال میویی [مبلغ]`
  روی پیام شخص موردنظرت ریپلای کن و مبلغ رو بنویس.
  مثال: `انتقال میویی 50`

🏪 **کسب‌وکار و املاک**
- `خرید سوپرمارکت`
  با پرداخت ۲۰۰٬۰۰۰ دلار، صاحب یک سوپرمارکت می‌شی!
- `خرید پمپ بنزین`
  با پرداخت ۴۰۰٬۰۰۰ دلار، صاحب یک پمپ بنزین می‌شی!
- `خرید رستوران`
  با پرداخت ۷۰۰٬۰۰۰ دلار، صاحب یک رستوران می‌شی!
- `خرید کارخونه ماکارونی`
  با پرداخت ۱٬۵۰۰٬۰۰۰ دلار، صاحب یک کارخونه ماکارونی می‌شی!
- `خرید معدن طلا`
  با پرداخت ۳٬۰۰۰٬۰۰۰ دلار، صاحب یک معدن طلا می‌شی!
- `خرید معدن الماس`
  با پرداخت ۶٬۰۰۰٬۰۰۰ دلار، صاحب یک معدن الماس می‌شی!
- `خرید امرد خانه`
  با پرداخت ۱۲٬۰۰۰٬۰۰۰ دلار، صاحب یک امرد خانه می‌شی!
- `خرید پالایشگاه نفت`
  با پرداخت ۳۰٬۰۰۰٬۰۰۰ دلار، صاحب یک پالایشگاه نفت می‌شی!
- `خرید مرکز داده`
  با پرداخت ۵۰٬۰۰۰٬۰۰۰ دلار، صاحب یک مرکز داده می‌شی!
- `خرید اسپیس ایکس`
  با پرداخت ۱۰۰٬۰۰۰٬۰۰۰ دلار، صاحب یک اسپیس ایکس می‌شی!
- `خرید ایستگاه فضایی`
  با پرداخت ۲۰۰٬۰۰۰٬۰۰۰ دلار، صاحب یک ایستگاه فضایی می‌شی!
- `خرید پایگاه مریخ`
  با پرداخت ۸۰۰٬۰۰۰٬۰۰۰ دلار، صاحب یک پایگاه مریخ می‌شی!
- `املاک`
  مشاهده املاک، مدیریت و برداشت سود املاکت.

💳 **اطلاعات حساب**
- `موجودی`
  مشاهده موجودی حساب و وضعیت تأهل.
- `رده‌بندی`
  مشاهده ۱۰ نفر ثروتمند گروه. 🏆

✨ **موفق باشی و از زندگی در سرزمین میو لذت ببر!
"""


DATABASE_URL = os.environ.get("DATABASE_URL")

# --- تنظیمات املاک و بیزینس‌ها (قابل توسعه در آینده) ---
PROPERTIES_CONFIG = {
    "supermarket": {
        "name": "سوپرمارکت",
        "command": "خرید سوپرمارکت",
        "price": 200000,
        "profit_per_sec": 0.5,  # ثانیه‌ای نیم دلار سود
    },
    # برای اضافه کردن ملک جدید در آینده، کافیه اینجا کپی کنی:
     "gas_station": {
         "name": "پمپ بنزین",
         "command": "خرید پمپ بنزین",
         "price": 400000,
         "profit_per_sec": 1.0,
     },
     "restaurant": {
         "name": "رستوران",
         "command": "خرید رستوران",
         "price": 700000,
         "profit_per_sec": 2.0,
     },
# برای اضافه کردن ملک جدید در آینده، کافیه اینجا کپی کنی:
     "macaronifactory": {
         "name": "کارخونه ماکارونی",
         "command": "خرید کارخونه ماکارونی",
         "price": 1500000,
         "profit_per_sec": 5.0,
     },
     "goldmine": {
         "name": "معدن طلا",
         "command": "خرید معدن طلا",
         "price": 3000000,
         "profit_per_sec": 10.0,
     },
     "diamondmine": {
         "name": "معدن الماس",
         "command": "خرید معدن الماس",
         "price": 6000000,
         "profit_per_sec": 20.0,
     },
     "amradkhane": {
         "name": "امرد خانه",
         "command": "خرید امرد خانه",
         "price": 12000000,
         "profit_per_sec": 50.0,
     },
     "oil_refinery": {
         "name": "پالایشگاه نفت",
         "command": "خرید پالایشگاه نفت",
         "price": 30000000,
         "profit_per_sec": 100.0,
     },
     "data_center": {
         "name": "مرکز داده",
         "command": "خرید مرکز داده",
         "price": 50000000,
         "profit_per_sec": 150.0,
     },
     "space_x": {
         "name": "اسپیس ایکس",
         "command": "خرید اسپیس ایکس",
         "price": 100000000,
         "profit_per_sec": 250.0,
     },
     "space_station": {
         "name": "ایستگاه فضایی",
         "command": "خرید ایستگاه فضایی",
         "price": 200000000,
         "profit_per_sec": 350.0,
     },
     "mars_base": {
         "name": "پایگاه مریخ",
         "command": "خرید پایگاه مریخ",
         "price": 800000000,
         "profit_per_sec": 800.0,
     },
}

# تابع اتصال امن به دیتابیس ابری
def get_db_connection():
    try:
        conn = psycopg2.connect(DATABASE_URL)
        return conn
    except Exception as e:
        print(f"خطا در اتصال به دیتابیس: {e}")
        return None

# ۱. راه‌اندازی و ساخت جدول
# ۱. راه‌اندازی و ساخت جدول (به همراه اضافه کردن خودکار ستون‌های جدید)
def init_db():
    if not DATABASE_URL:
        print("خطا: متغیر محیطی DATABASE_URL تنظیم نشده است!")
        return
        
    conn = get_db_connection()
    if not conn:
        return
        
    cursor = conn.cursor()
    
    # ساخت جدول اصلی کاربران (اگر اصلاً وجود نداشت)
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id BIGINT PRIMARY KEY,
            username TEXT,
            score INTEGER DEFAULT 0,
            last_action_time DOUBLE PRECISION DEFAULT 0,
            spouse_id BIGINT DEFAULT NULL,
            last_sex_time DOUBLE PRECISION DEFAULT 0,
            inventory TEXT DEFAULT '',
            business_balance DOUBLE PRECISION DEFAULT 0,
            last_kiss_time DOUBLE PRECISION DEFAULT 0,
            last_kiss2_time DOUBLE PRECISION DEFAULT 0,
            last_kiss3_time DOUBLE PRECISION DEFAULT 0
        )
    """
    )
    
    # ساخت جدول املاک (اگر وجود نداشت)
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS user_properties (
            user_id BIGINT,
            property_id TEXT,
            quantity INTEGER DEFAULT 1,
            purchase_time DOUBLE PRECISION,
            last_collect_time DOUBLE PRECISION,
            PRIMARY KEY (user_id, property_id)
        )
    """
    )
    
    # --- بخش حیاتی: اضافه کردن خودکار ستون‌ها به جدول موجود (بدون از دست رفتن دیتا) ---
    columns_to_check = [
        ("business_balance", "DOUBLE PRECISION DEFAULT 0"),
        ("last_kiss_time", "DOUBLE PRECISION DEFAULT 0"),
        ("last_kiss2_time", "DOUBLE PRECISION DEFAULT 0"),
        ("last_kiss3_time", "DOUBLE PRECISION DEFAULT 0"),
        ("inventory", "TEXT DEFAULT ''")
    ]
    
    for col_name, col_type in columns_to_check:
        try:
            cursor.execute(f"ALTER TABLE users ADD COLUMN IF NOT EXISTS {col_name} {col_type};")
        except Exception as e:
            pass # اگر ستون از قبل وجود داشت خطا رو نادیده بگیر
            
    conn.commit()
    cursor.close()
    conn.close()
    print("اتصال به دیتابیس ابری و بررسی ساختار جدول‌ها با موفقیت انجام شد!")


def ensure_user(cursor, user_id, username):
    cursor.execute("SELECT user_id FROM users WHERE user_id = %s", (user_id,))
    if not cursor.fetchone():
        cursor.execute(
            "INSERT INTO users (user_id, username, score, last_action_time, spouse_id, last_sex_time, inventory, business_balance) VALUES (%s, %s, 0, 0, NULL, 0, '', 0)",
            (user_id, username)
        )

def check_and_update_score(user_id, username, points=10, cooldown=60):
    conn = get_db_connection()
    if not conn:
        return False, 0, 60
        
    cursor = conn.cursor()
    ensure_user(cursor, user_id, username)
    current_time = time.time()

    cursor.execute("SELECT score, last_action_time FROM users WHERE user_id = %s", (user_id,))
    result = cursor.fetchone()
    score, last_action_time = result if result else (0, 0)

    time_diff = current_time - last_action_time

    if time_diff < cooldown:
        remaining_time = int(cooldown - time_diff)
        cursor.close()
        conn.close()
        return False, score, remaining_time
    else:
        new_score = score + points
        cursor.execute(
            "UPDATE users SET score = %s, last_action_time = %s WHERE user_id = %s",
            (new_score, current_time, user_id),
        )
        conn.commit()
        cursor.close()
        conn.close()
        return True, new_score, 0


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "سلام! 🐱\n"
        "به سرزمین میویی خوش اومدی!\n\n"
        "برای دیدن لیست دستورات و راهنمای بازی، بنویس: راهنما"
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP_TEXT, parse_mode="Markdown")


# ۲. مدیریت جامع پیام‌ها
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    text = update.message.text.strip().lower()
    user = update.effective_user
    user_id = user.id
    username = user.username or user.first_name or "Unknown"

    # --- تابع کمکی برای مدیریت مستقل دستورات تعاملی (کیس، بغل و غیره) ---
    async def handle_custom_interaction(action_title, time_column_name, reward_amount, message_template):
        if not update.message.reply_to_message:
            await update.message.reply_text(f"برای انجام «{action_title}» باید روی پیام طرف مقابل ریپلای کنی! 🫂")
            return
            
        target_user = update.message.reply_to_message.from_user
        target_id = target_user.id
        target_name = target_user.username or target_user.first_name or "Unknown"

        if user_id == target_id:
            await update.message.reply_text("نمیتونی این کار رو با خودت انجام بدی عاقل! 😅")
            return
            
        if target_user.is_bot:
            await update.message.reply_text("با بات‌ها نمیشه این کارها رو کرد! 🤖")
            return

        conn = get_db_connection()
        if not conn:
            await update.message.reply_text("خطا در اتصال به دیتابیس!")
            return
        cursor = conn.cursor()
        
        ensure_user(cursor, user_id, username)
        ensure_user(cursor, target_id, target_name)
        
        cursor.execute(f"SELECT score, {time_column_name} FROM users WHERE user_id = %s", (user_id,))
        user_res = cursor.fetchone()
        user_score, last_time = user_res if user_res else (0, 0)
        
        current_time = time.time()
        cooldown = 3600
        time_diff = current_time - last_time
        
        if time_diff < cooldown:
            remaining_min = int((cooldown - time_diff) / 60)
            await update.message.reply_text(f"هنوز زوده! برای این کار باید {remaining_min} دقیقه دیگه صبر کنی. ⏱️")
            cursor.close()
            conn.close()
            return
            
        cursor.execute("SELECT score FROM users WHERE user_id = %s", (target_id,))
        target_res = cursor.fetchone()
        target_score = target_res[0] if target_res else 0
        
        new_user_score = user_score + reward_amount
        new_target_score = target_score + reward_amount
        
        cursor.execute(f"UPDATE users SET score = %s, {time_column_name} = %s WHERE user_id = %s", (new_user_score, current_time, user_id))
        cursor.execute(f"UPDATE users SET score = %s WHERE user_id = %s", (new_target_score, target_id))
        conn.commit()
        cursor.close()
        conn.close()
        
        user_display = f"@{user.username}" if user.username else user.first_name
        target_display = f"@{target_user.username}" if target_user.username else target_user.first_name
        
        final_message = message_template.replace("{user}", user_display).replace("{target}", target_display).replace("{reward}", str(reward_amount))
        await update.message.reply_text(final_message)

    # --- دستور کیس (بوس) ---
    if re.match(r"^(کیس|بوس)\b", text):
        await handle_custom_interaction("کیس", "last_kiss_time", 300, "{user} لبای {target} رو بوسید و نفری {reward} دلار گرفتن. 😘🔥")
        return

    # --- دستور بغل ---
    if re.match(r"^گی\b", text):
        await handle_custom_interaction("گی", "last_kiss2_time", 500, "{user} کون {target} گذاشت و آبشو ریخت توش و نفری {reward} دلار گرفتن. 🍑💦")
        return

    # --- دستور بوس۳ ---
    if re.match(r"^لز\b", text):
        await handle_custom_interaction("لز", "last_kiss3_time", 500, "{user} و {target} قیچی کردن و نفری {reward} دلار گرفتن. 🐳")
        return

    # --- سیستم خرید املاک و بیزینس ---
    matched_property = None
    for prop_id, prop_data in PROPERTIES_CONFIG.items():
        if text == prop_data["command"].lower():
            matched_property = (prop_id, prop_data)
            break

    if matched_property:
        prop_id, prop_data = matched_property
        conn = get_db_connection()
        if not conn:
            await update.message.reply_text("خطا در اتصال به دیتابیس!")
            return
        cursor = conn.cursor()
        
        ensure_user(cursor, user_id, username)
        
        cursor.execute("SELECT quantity FROM user_properties WHERE user_id = %s AND property_id = %s", (user_id, prop_id))
        row = cursor.fetchone()
        current_qty = row[0] if row else 0
        
        if current_qty >= 9:
            await update.message.reply_text(f"شما حداکثر می‌تونی ۹ تا {prop_data['name']} داشته باشی و به سقف مجاز رسیدی! 🚫")
            cursor.close()
            conn.close()
            return
            
        cursor.execute("SELECT score FROM users WHERE user_id = %s", (user_id,))
        user_score = cursor.fetchone()[0]
        
        if user_score < prop_data["price"]:
            await update.message.reply_text(f"موجودی حسابت کافی نیست! برای خرید یک {prop_data['name']} به **{prop_data['price']} دلار** نیاز داری. ❌", parse_mode="Markdown")
            cursor.close()
            conn.close()
            return
            
        current_time = time.time()
        new_score = user_score - prop_data["price"]
        
        cursor.execute("UPDATE users SET score = %s WHERE user_id = %s", (new_score, user_id))
        
        if current_qty == 0:
            cursor.execute(
                "INSERT INTO user_properties (user_id, property_id, quantity, purchase_time, last_collect_time) VALUES (%s, %s, 1, %s, %s)",
                (user_id, prop_id, current_time, current_time)
            )
            new_qty = 1
        else:
            new_qty = current_qty + 1
            cursor.execute(
                "UPDATE user_properties SET quantity = %s WHERE user_id = %s AND property_id = %s",
                (new_qty, user_id, prop_id)
            )
            
        conn.commit()
        cursor.close()
        conn.close()
        
        total_profit_per_sec = prop_data["profit_per_sec"] * new_qty
        await update.message.reply_text(
            f"🎉 مبارکه!\n{user.first_name} عزیز، یک **{prop_data['name']}** دیگر خریدی!\n\n"
            f"📊 تعداد کل این ملک: **{new_qty} از ۹**\n"
            f"📈 سود جدید این بیزینس: ثانیه‌ای **{total_profit_per_sec} دلار** 🏪", 
            parse_mode="Markdown"
        )
        return

    # --- موجودی ---
    if re.match(r"^موجودی\b", text):
        conn = get_db_connection()
        if not conn:
            await update.message.reply_text("خطا در اتصال به دیتابیس!")
            return
        cursor = conn.cursor()
        ensure_user(cursor, user_id, username)
        
        cursor.execute("SELECT score, spouse_id FROM users WHERE user_id = %s", (user_id,))
        score, spouse_id = cursor.fetchone()
        
        spouse_text = "مجرد 🥲"
        if spouse_id:
            cursor.execute("SELECT username FROM users WHERE user_id = %s", (spouse_id,))
            spouse_res = cursor.fetchone()
            if spouse_res:
                spouse_text = f"متاهل با @{spouse_res[0]}" if not spouse_res[0].startswith("http") else f"متاهل"

        cursor.close()
        conn.close()
        
        await update.message.reply_text(f"💳 کارت بانکی شما:\n\n💰 موجودی: {score} دلار\n💍 وضعیت تأهل: {spouse_text}")
        return

    # --- رده‌بندی (/top) ---
    if re.match(r"^(رده‌بندی|رده بندی|top)\b", text):
        conn = get_db_connection()
        if not conn:
            await update.message.reply_text("خطا در اتصال به دیتابیس!")
            return
        cursor = conn.cursor()
        
        cursor.execute("SELECT username, score FROM users ORDER BY score DESC LIMIT 10")
        top_users = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        if not top_users:
            await update.message.reply_text("هنوز هیچ‌کسی امتیازی ثبت نکرده!")
            return
            
        leaderboard_text = "🏆 **۱۰ نفر برتر گروه (ثروتمندان):**\n\n"
        for index, (uname, uscore) in enumerate(top_users, start=1):
            display_name = f"@{uname}" if uname and not uname.startswith("http") else "کارگر بی‌نام"
            medal = "🥇" if index == 1 else "🥈" if index == 2 else "🥉" if index == 3 else f"{index}."
            leaderboard_text += f"{medal} {display_name} ➔ **{uscore} دلار**\n"
            
        await update.message.reply_text(leaderboard_text)
        return

    # --- انتقال وجه ---
    transfer_match = re.match(r"^انتقال میویی\s+(\d+)", text)
    if transfer_match:
        amount = int(transfer_match.group(1))
        
        if amount <= 0:
            await update.message.reply_text("مبلغ انتقال باید بیشتر از صفر باشه! 🤨")
            return
            
        if not update.message.reply_to_message:
            await update.message.reply_text("برای انتقال وجه باید روی پیام شخصی که می‌خوای بهش پول بفرستی ریپلای کنی! 💸")
            return
            
        target_user = update.message.reply_to_message.from_user
        target_id = target_user.id
        target_name = target_user.username or target_user.first_name or "Unknown"
        
        if user_id == target_id:
            await update.message.reply_text("نمی‌تونی به خودت پول انتقال بدی عاقل! 😅")
            return
            
        if target_user.is_bot:
            await update.message.reply_text("با بات‌ها معامله مالی نکن، پولت رو می‌خورن! 🤖")
            return
            
        conn = get_db_connection()
        if not conn:
            await update.message.reply_text("خطا در اتصال به دیتابیس!")
            return
        cursor = conn.cursor()
        
        ensure_user(cursor, user_id, username)
        ensure_user(cursor, target_id, target_name)
        
        cursor.execute("SELECT score FROM users WHERE user_id = %s", (user_id,))
        sender_score = cursor.fetchone()[0]
        
        if sender_score < amount:
            await update.message.reply_text(f"موجودی حسابت کافی نیست! موجودی فعلی شما: {sender_score} دلار ❌")
            cursor.close()
            conn.close()
            return
            
        cursor.execute("UPDATE users SET score = score - %s WHERE user_id = %s", (amount, user_id))
        cursor.execute("UPDATE users SET score = score + %s WHERE user_id = %s", (amount, target_id))
        
        conn.commit()
        
        cursor.execute("SELECT score FROM users WHERE user_id = %s", (user_id,))
        new_sender_score = cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
        
        target_display = f"@{target_user.username}" if target_user.username else target_user.first_name
        sender_display = f"@{user.username}" if user.username else user.first_name
        
        await update.message.reply_text(f"💳 انتقال موفق!\n\nمبلغ **{amount} دلار** از {sender_display} به {target_display} منتقل شد.\nموجودی جدید شما: {new_sender_score} دلار", parse_mode="Markdown")
        return

    # --- ازدواج ---
    if re.match(r"^ازدواج\b", text):
        if not update.message.reply_to_message:
            await update.message.reply_text("برای ازدواج باید روی پیام طرف مقابل ریپلای کنی و بنویسی ازدواج! 💍")
            return
        
        target_user = update.message.reply_to_message.from_user
        target_id = target_user.id
        target_name = target_user.username or target_user.first_name or "Unknown"

        if user_id == target_id:
            await update.message.reply_text("خو عاقل نمیتونی با خودت ازدواج کنی! 😅")
            return
            
        if target_user.is_bot:
            await update.message.reply_text("با بات‌ها نمیشه ازدواج کرد، دل نبند! 🤖")
            return

        conn = get_db_connection()
        if not conn:
            return
        cursor = conn.cursor()
        
        ensure_user(cursor, user_id, username)
        ensure_user(cursor, target_id, target_name)
        
        cursor.execute("SELECT spouse_id FROM users WHERE user_id = %s", (user_id,))
        spouse_a = cursor.fetchone()[0]
        cursor.execute("SELECT spouse_id FROM users WHERE user_id = %s", (target_id,))
        spouse_b = cursor.fetchone()[0]
        
        if spouse_a is not None:
            await update.message.reply_text("تو که خودت متاهلی، اول طلاق بگیر بعد برو سراغ نفر بعدی! 😒")
            cursor.close()
            conn.close()
            return
            
        if spouse_b is not None:
            await update.message.reply_text("اون بنده خدا خودش متاهله، دست از سرش بردار! 🤭")
            cursor.close()
            conn.close()
            return
        
        cursor.execute("UPDATE users SET spouse_id = %s WHERE user_id = %s", (target_id, user_id))
        cursor.execute("UPDATE users SET spouse_id = %s WHERE user_id = %s", (user_id, target_id))
        conn.commit()
        cursor.close()
        conn.close()
        
        await update.message.reply_text(f"مبارکه! 💖\n{user.first_name} و {target_user.first_name} با هم ازدواج کردن!")
        return

    # --- طلاق ---
    if re.match(r"^طلاق\b", text):
        conn = get_db_connection()
        if not conn:
            return
        cursor = conn.cursor()
        
        ensure_user(cursor, user_id, username)
        cursor.execute("SELECT score, spouse_id FROM users WHERE user_id = %s", (user_id,))
        result = cursor.fetchone()
        score, spouse_id = result[0], result[1]
        
        if spouse_id is None:
            await update.message.reply_text("تو اصلاً ازدواج نکردی که حالا می‌خوای طلاق بگیری! مجردی برای خودت حال کن 😂")
            cursor.close()
            conn.close()
            return
            
        if score < 200:
            await update.message.reply_text("شما پول مهریه (۲۰۰ دلار) نداری، پس نمیتونی طلاق بدی! باید بری بیشتر میو کنی تا امتیاز جمع کنی! 💸😂")
            cursor.close()
            conn.close()
            return
            
        new_score = score - 200
        cursor.execute("UPDATE users SET score = %s, spouse_id = NULL WHERE user_id = %s", (new_score, user_id))
        cursor.execute("UPDATE users SET spouse_id = NULL WHERE user_id = %s", (spouse_id,))
        conn.commit()
        cursor.close()
        conn.close()
        
        await update.message.reply_text(f"طلاق صادر شد! 💔\n۲۰۰ دلار بابت مهریه از حسابت کم شد.\nموجودی جدید: {new_score} امتیاز")
        return

    # --- رابطه ---
    if re.match(r"^(سکس|رابطه)\b", text):
        conn = get_db_connection()
        if not conn:
            return
        cursor = conn.cursor()
        
        ensure_user(cursor, user_id, username)
        cursor.execute("SELECT score, spouse_id, last_sex_time FROM users WHERE user_id = %s", (user_id,))
        result = cursor.fetchone()
        score, spouse_id, last_sex_time = result if result else (0, None, 0)
        
        if spouse_id is None:
            await update.message.reply_text("تو مجردی اول باید ازدواج کنی! 🚫")
            cursor.close()
            conn.close()
            return
            
        current_time = time.time()
        cooldown_sex = 3600
        time_diff = current_time - last_sex_time
        
        if time_diff < cooldown_sex:
            remaining_min = int((cooldown_sex - time_diff) / 60)
            await update.message.reply_text(f"هنوز زوده! باید {remaining_min} دقیقه دیگه صبر کنی. ⏱️")
            cursor.close()
            conn.close()
            return
            
        cursor.execute("SELECT score, username FROM users WHERE user_id = %s", (spouse_id,))
        spouse_data = cursor.fetchone()
        spouse_score = spouse_data[0] if spouse_data else 0
        spouse_name = spouse_data[1] if spouse_data else "همسر"
        
        new_user_score = score + 1000
        new_spouse_score = spouse_score + 1000
        
        cursor.execute("UPDATE users SET score = %s, last_sex_time = %s WHERE user_id = %s", (new_user_score, current_time, user_id))
        cursor.execute("UPDATE users SET score = %s, last_sex_time = %s WHERE user_id = %s", (new_spouse_score, current_time, spouse_id))
        conn.commit()
        cursor.close()
        conn.close()
        
        user_display = f"@{user.username}" if user.username else user.first_name
        spouse_display = f"@{spouse_name}" if not spouse_name.startswith("http") and not spouse_name == "Unknown" else spouse_name
        
        await update.message.reply_text(f"{user_display} و {spouse_display} شب خوبی رو با هم گذروندن و هر کدوم ۱۰۰۰ دلار گرفتن! 😏🔥")
        return

    # --- سیستم امتیازدهی میو ---
    meow_pattern = r"^(میوو*|میاوو*|میو\s+میو)"
    
    if re.match(meow_pattern, text):
        success, total_score, remaining = check_and_update_score(user_id, username, points=20, cooldown=60)

        if success:
            reply_text = f"۲۰ امتیاز گرفتی!\nجمع امتیازات: {total_score}"
        else:
            reply_text = f"هر یک دقیقه یکبار میتونی میو میو کنی\n{remaining} ثانیه دیگه دوباره امتحان کن"

        await update.message.reply_text(reply_text)

    # --- دستور املاک (مشاهده دارایی‌ها و سود جمع شده) ---
    # --- دستور املاک (باید بالاترین قسمت handle_message باشد) ---
    if "املاک" in text:
        conn = get_db_connection()
        if not conn:
            await update.message.reply_text("خطا در اتصال به دیتابیس!")
            return
        cursor = conn.cursor()
        
        ensure_user(cursor, user_id, username)
        
        # ۱. خواندن املاک کاربر از دیتابیس
        cursor.execute("SELECT property_id, quantity, last_collect_time FROM user_properties WHERE user_id = %s", (user_id,))
        properties = cursor.fetchall()
        
        current_time = time.time()
        total_pending_profit = 0
        
        for prop_id, qty, last_collect in properties:
            if prop_id in PROPERTIES_CONFIG:
                prop_data = PROPERTIES_CONFIG[prop_id]
                time_diff = current_time - last_collect
                profit = time_diff * prop_data["profit_per_sec"] * qty
                total_pending_profit += profit
                
                cursor.execute(
                    "UPDATE user_properties SET last_collect_time = %s WHERE user_id = %s AND property_id = %s",
                    (current_time, user_id, prop_id)
                )
        
        if total_pending_profit > 0:
            cursor.execute(
                "UPDATE users SET business_balance = business_balance + %s WHERE user_id = %s",
                (total_pending_profit, user_id)
            )
            conn.commit()

        cursor.execute("SELECT business_balance FROM users WHERE user_id = %s", (user_id,))
        res = cursor.fetchone()
        business_balance = res[0] if res else 0
        
        cursor.close()
        conn.close()
        
        # ۲. اگر ملکی نداشت
        if not properties:
            await update.message.reply_text(
                "🏢 **املاک و مستغلات شما:**\n\n"
                "❌ شما هنوز هیچ ملکی نخریدی!\n"
                "🏪 می‌تونی با دستور زیر اولین سوپرمارکتت رو بخری:\n"
                "`خرید سوپرمارکت`",
                parse_mode="Markdown"
            )
            return

        # ۳. اگر ملک داشت، لیست رو بساز
        property_list_text = ""
        for prop_id, qty, _ in properties:
            if prop_id in PROPERTIES_CONFIG:
                prop_data = PROPERTIES_CONFIG[prop_id]
                property_list_text += f"▪️ {prop_data['name']} : **{qty} عدد**\n"

        response_msg = (
            f"🏢 **املاک و مستغلات شما:**\n\n"
            f"{property_list_text}\n"
            f"💰 **سود جمع‌شده در کیف بیزینس:** {int(business_balance)} دلار\n\n"
            f"برای انتقال این سود به حساب اصلی، روی دکمه زیر بزنید 👇"
        )
        
        keyboard = [[InlineKeyboardButton("💵 برداشت سود به حساب اصلی", callback_data="collect_profit")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(response_msg, reply_markup=reply_markup, parse_mode="Markdown")
        return


# --- تابع مدیریت کلیک روی دکمه شیشه‌ای (برداشت سود) ---
async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    
    if query.data == "collect_profit":
        conn = get_db_connection()
        if not conn:
            await query.edit_message_text("خطا در اتصال به دیتابیس!")
            return
        cursor = conn.cursor()
        
        # خواندن موجودی کیف بیزینس
        cursor.execute("SELECT business_balance FROM users WHERE user_id = %s", (user_id,))
        row = cursor.fetchone()
        business_balance = row[0] if row else 0
        
        if business_balance <= 0:
            await query.edit_message_text("سود انباشته‌ای برای برداشت نداری! اول بذار املاکت کار کنن 😅")
            cursor.close()
            conn.close()
            return
            
        # انتقال سود به حساب اصلی و صفر کردن کیف بیزینس
        cursor.execute(
            "UPDATE users SET score = score + %s, business_balance = 0 WHERE user_id = %s",
            (business_balance, user_id)
        )
        conn.commit()
        
        cursor.execute("SELECT score FROM users WHERE user_id = %s", (user_id,))
        new_main_score = cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
        
        await query.edit_message_text(
            f"✅ برداشت موفق!\n\n"
            f"مبلغ **{int(business_balance)} دلار** سود بیزینس به حساب اصلی شما واریز شد.\n"
            f"💰 موجودی جدید حساب اصلی: **{new_main_score} دلار**",
            parse_mode="Markdown"
        )

async def post_init(app):
    await app.bot.set_my_commands([
        ("start", "شروع بازی 🐱"),
        ("help", "راهنمای سرزمین میو 📖"),
    ])

# ۳. تابع اصلی اجرای بات
# ۳. تابع اصلی اجرای بات
def main():
    init_db()

    TOKEN = os.environ.get("BOT_TOKEN")

    # ۱. اول باید شیء app اینجا ساخته بشه
    app = ApplicationBuilder().token(TOKEN).post_init(post_init).build()

    # ۲. بعد از ساخته شدن app، هندلرها رو بهش اضافه می‌کنیم
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message))
    app.add_handler(CallbackQueryHandler(handle_callback))

    print("بات با دیتابیس ابری Supabase و قابلیت املاک روشن شد...")
    app.run_polling()

if __name__ == "__main__":
    main()

