import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler, filters, 
    ContextTypes, ConversationHandler, CallbackQueryHandler
)
from telegram.constants import ChatAction
import sqlite3
from datetime import datetime
import json

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Database setup
def init_db():
    conn = sqlite3.connect('bot_data.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT, 
                  join_date TEXT, message_count INTEGER DEFAULT 0)''')
    c.execute('''CREATE TABLE IF NOT EXISTS messages
                 (id INTEGER PRIMARY KEY, user_id INTEGER, message TEXT, 
                  timestamp TEXT)''')
    conn.commit()
    conn.close()

def add_user(user_id, username, first_name):
    try:
        conn = sqlite3.connect('bot_data.db')
        c = conn.cursor()
        c.execute('INSERT OR IGNORE INTO users VALUES (?, ?, ?, ?, 0)',
                  (user_id, username, first_name, datetime.now().isoformat()))
        conn.commit()
        conn.close()
    except Exception as e:
        logger.error(f"Error adding user: {e}")

def log_message(user_id, message):
    try:
        conn = sqlite3.connect('bot_data.db')
        c = conn.cursor()
        c.execute('INSERT INTO messages VALUES (NULL, ?, ?, ?)',
                  (user_id, message, datetime.now().isoformat()))
        c.execute('UPDATE users SET message_count = message_count + 1 WHERE user_id = ?',
                  (user_id,))
        conn.commit()
        conn.close()
    except Exception as e:
        logger.error(f"Error logging message: {e}")

def get_user_stats(user_id):
    try:
        conn = sqlite3.connect('bot_data.db')
        c = conn.cursor()
        c.execute('SELECT first_name, message_count, join_date FROM users WHERE user_id = ?',
                  (user_id,))
        result = c.fetchone()
        conn.close()
        return result
    except Exception as e:
        logger.error(f"Error getting user stats: {e}")
        return None

# Command handlers
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    add_user(user.id, user.username, user.first_name)
    
    keyboard = [
        [InlineKeyboardButton("📊 إحصائياتي", callback_data='stats'),
         InlineKeyboardButton("ℹ️ معلومات", callback_data='info')],
        [InlineKeyboardButton("🎮 ألعاب", callback_data='games'),
         InlineKeyboardButton("⚙️ الإعدادات", callback_data='settings')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        f'👋 مرحباً {user.first_name}!\n\n'
        f'أنا بوت قوي ومتكامل يعمل 24/7\n'
        f'اختر من الخيارات أدناه:',
        reply_markup=reply_markup
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    help_text = """
🤖 **قائمة الأوامر:**

/start - بدء البوت
/help - عرض المساعدة
/stats - إحصائياتك
/info - معلومات عنك
/ping - اختبر سرعة البوت
/echo - كرر ما تكتبه
/joke - نكتة عشوائية
/quote - اقتباس ملهم

💡 **الميزات:**
✅ معالجة متقدمة للأوامر
✅ قاعدة بيانات شاملة
✅ تشغيل 24/7
✅ واجهة تفاعلية
✅ نظام إحصائيات
    """
    await update.message.reply_text(help_text, parse_mode='Markdown')

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    stats = get_user_stats(user_id)
    
    if stats:
        first_name, message_count, join_date = stats
        await update.message.reply_text(
            f'📊 **إحصائياتك:**\n\n'
            f'👤 الاسم: {first_name}\n'
            f'💬 عدد الرسائل: {message_count}\n'
            f'📅 تاريخ الانضمام: {join_date[:10]}\n',
            parse_mode='Markdown'
        )
    else:
        await update.message.reply_text('لم أجد بيانات لك. استخدم /start أولاً')

async def ping(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text('🏓 Pong! البوت يعمل بكفاءة ✅')

async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if context.args:
        text = ' '.join(context.args)
        await update.message.reply_text(f'🔊 {text}')
    else:
        await update.message.reply_text('استخدم: /echo <النص>')

async def joke(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    jokes = [
        '😂 لماذا الكمبيوتر حزين؟ لأنه فقد ذاكرته!',
        '😄 ما الفرق بين المبرمج والعالم؟ المبرمج يعرف كم لا يعرف!',
        '🤣 البرمجة مثل الحب: خطأ واحد وتنتهي كل شيء!',
        '😆 لماذا المبرمج يحب الطبيعة؟ لأن فيها شجرة بيانات!',
    ]
    import random
    await update.message.reply_text(random.choice(jokes))

async def quote(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    quotes = [
        '💭 "الفشل ليس نهاية، بل بداية النجاح"',
        '💭 "كل يوم فرصة جديدة للتعلم"',
        '💭 "لا تستسلم، فالنجاح قريب"',
        '💭 "الصبر والإصرار يحققان المستحيل"',
    ]
    import random
    await update.message.reply_text(random.choice(quotes))

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    
    if query.data == 'stats':
        user_id = update.effective_user.id
        stats = get_user_stats(user_id)
        if stats:
            first_name, message_count, join_date = stats
            await query.edit_message_text(
                f'📊 **إحصائياتك:**\n\n'
                f'👤 الاسم: {first_name}\n'
                f'💬 عدد الرسائل: {message_count}\n'
                f'📅 تاريخ الانضمام: {join_date[:10]}\n',
                parse_mode='Markdown'
            )
    elif query.data == 'info':
        user = update.effective_user
        await query.edit_message_text(
            f'ℹ️ **معلوماتك:**\n\n'
            f'👤 الاسم: {user.first_name}\n'
            f'🆔 معرفك: @{user.username or "بدون معرف"}\n'
            f'🌍 اللغة: العربية\n',
            parse_mode='Markdown'
        )
    elif query.data == 'games':
        keyboard = [
            [InlineKeyboardButton("🎲 رمية نرد", callback_data='dice'),
             InlineKeyboardButton("🪙 رمية عملة", callback_data='coin')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text('🎮 اختر لعبة:', reply_markup=reply_markup)
    elif query.data == 'dice':
        import random
        result = random.randint(1, 6)
        await query.edit_message_text(f'🎲 النتيجة: {result}')
    elif query.data == 'coin':
        import random
        result = 'صورة 🪙' if random.random() > 0.5 else 'كتابة 📝'
        await query.edit_message_text(f'🪙 النتيجة: {result}')
    elif query.data == 'settings':
        await query.edit_message_text('⚙️ الإعدادات قيد التطوير...')

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    message_text = update.message.text
    
    log_message(user_id, message_text)
    
    # Simple AI-like responses
    if 'مرحبا' in message_text.lower():
        await update.message.reply_text('👋 مرحباً! كيف حالك؟')
    elif 'شكرا' in message_text.lower():
        await update.message.reply_text('😊 على الرحب والسعة!')
    elif 'كيف حالك' in message_text.lower():
        await update.message.reply_text('✨ أنا بخير، شكراً للسؤال! وأنت؟')
    else:
        await update.message.reply_text(f'✅ تم استقبال رسالتك: "{message_text}"')

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error(f"Exception while handling an update: {context.error}")

def main() -> None:
    # Initialize database
    init_db()
    
    # Get token from environment
    TOKEN = os.environ.get('BOT_TOKEN')
    PORT = int(os.environ.get('PORT', 8080))
    WEBHOOK_URL = os.environ.get('WEBHOOK_URL')
    
    if not TOKEN:
        logger.error('BOT_TOKEN environment variable not set.')
        return
    
    # Create application
    application = Application.builder().token(TOKEN).build()
    
    # Add handlers
    application.add_handler(CommandHandler('start', start))
    application.add_handler(CommandHandler('help', help_command))
    application.add_handler(CommandHandler('stats', stats))
    application.add_handler(CommandHandler('ping', ping))
    application.add_handler(CommandHandler('echo', echo))
    application.add_handler(CommandHandler('joke', joke))
    application.add_handler(CommandHandler('quote', quote))
    
    application.add_handler(CallbackQueryHandler(button_callback))
    
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    application.add_error_handler(error_handler)
    
    # Start bot
    if WEBHOOK_URL:
        logger.info(f'Starting bot with webhook at {WEBHOOK_URL}')
        application.run_webhook(
            listen='0.0.0.0',
            port=PORT,
            url_path=TOKEN,
            webhook_url=f'{WEBHOOK_URL}/{TOKEN}'
        )
    else:
        logger.info('Starting bot with polling')
        application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
