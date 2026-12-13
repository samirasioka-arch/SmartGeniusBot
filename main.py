
import os
import telebot
from telebot import types

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError("BOT_TOKEN is missing")

bot = telebot.TeleBot(TOKEN)


@bot.message_handler(commands=["start"])
def start(message):
    keyboard = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )

    keyboard.row("📊 تحليل السوق", "📈 المؤشرات الفنية")
    keyboard.row("📷 إرسال صورة الرسم البياني")
    keyboard.row("ℹ️ حول Smart Genius")

    bot.send_message(
        message.chat.id,
        "مرحباً بك في Smart Genius! 🤖\n\n"
        "مساعدك الذكي لتحليل الأسواق.\n"
        "اختر الخدمة التي تريدها من القائمة.",
        reply_markup=keyboard
    )


@bot.message_handler(commands=["help"])
def help_command(message):
    bot.reply_to(
        message,
        "أوامر Smart Genius:\n\n"
        "/start - القائمة الرئيسية\n"
        "/analysis - تحليل السوق\n"
        "/help - المساعدة\n"
        "/about - حول البوت"
    )


@bot.message_handler(commands=["analysis"])
def analysis(message):
    bot.reply_to(
        message,
        "📊 وضع تحليل السوق\n\n"
        "أرسل صورة الرسم البياني "
        "مع اسم الأصل والإطار الزمني.\n\n"
        "سيتم تطوير محرك التحليل الفني "
        "في المرحلة القادمة."
    )


@bot.message_handler(commands=["about"])
def about(message):
    bot.reply_to(
        message,
        "أنا Smart Genius 🤖\n\n"
        "مساعد لتحليل الأسواق وقراءة المؤشرات "
        "ودراسة احتمالات حركة الأسعار.\n\n"
        "تحليلاتي احتمالية وليست ضماناً للربح."
    )


@bot.message_handler(content_types=["photo"])
def receive_photo(message):
    bot.reply_to(
        message,
        "📷 تم استلام صورة الرسم البياني.\n\n"
        "Smart Genius جاهز لاستقبال الصور، "
        "وسيتم ربط محرك الرؤية والتحليل الفني "
        "في المرحلة القادمة."
    )


@bot.message_handler(func=lambda message: True)
def reply(message):
    text = message.text

    if text == "📊 تحليل السوق":
        analysis(message)

    elif text == "📈 المؤشرات الفنية":
        bot.reply_to(
            message,
            "سيتم تجهيز تحليل RSI وMACD "
            "والمتوسطات المتحركة في المرحلة القادمة."
        )

    elif text == "📷 إرسال صورة الرسم البياني":
        bot.reply_to(
            message,
            "أرسل صورة واضحة للرسم البياني."
        )

    elif text == "ℹ️ حول Smart Genius":
        about(message)

    else:
        bot.reply_to(
            message,
            "مرحباً بك في Smart Genius 🤖\n"
            "اختر إحدى الخدمات من القائمة."
        )


if __name__ == "__main__":
    bot.remove_webhook()
    bot.infinity_polling(skip_pending=True)
