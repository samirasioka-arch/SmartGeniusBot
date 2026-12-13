
import os
import telebot
from telebot import types

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError("BOT_TOKEN is missing")

bot = telebot.TeleBot(TOKEN)

user_states = {}


def calculate_sma(prices, period):
    if len(prices) < period:
        return None
    return sum(prices[-period:]) / period


def calculate_ema(prices, period):
    if len(prices) < period:
        return None

    multiplier = 2 / (period + 1)
    ema = sum(prices[:period]) / period

    for price in prices[period:]:
        ema = (price - ema) * multiplier + ema

    return ema


def calculate_rsi(prices, period=14):
    if len(prices) <= period:
        return None

    changes = [
        prices[i] - prices[i - 1]
        for i in range(1, len(prices))
    ]

    gains = [max(change, 0) for change in changes]
    losses = [max(-change, 0) for change in changes]

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    for i in range(period, len(changes)):
        avg_gain = (
            avg_gain * (period - 1) + gains[i]
        ) / period
        avg_loss = (
            avg_loss * (period - 1) + losses[i]
        ) / period

    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0

    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def analyze_prices(prices):
    if len(prices) < 35:
        return (
            "❌ نحتاج إلى 35 سعراً على الأقل "
            "لحساب المؤشرات الأولية."
        )

    sma20 = calculate_sma(prices, 20)
    rsi = calculate_rsi(prices)

    ema12 = calculate_ema(prices, 12)
    ema26 = calculate_ema(prices, 26)

    if ema12 is None or ema26 is None:
        return "❌ البيانات غير كافية لحساب MACD."

    macd = ema12 - ema26

    signal_values = []
    multiplier = 2 / 10
    signal = macd

    # حساب خط الإشارة بصورة أولية
    signal_values.append(signal)

    difference = macd - signal
    signal_line = signal + multiplier * difference

    last_price = prices[-1]

    if last_price > sma20 and macd > 0:
        trend = "صاعد مبدئياً"
    elif last_price < sma20 and macd < 0:
        trend = "هابط مبدئياً"
    else:
        trend = "متذبذب أو غير واضح"

    if rsi >= 70:
        rsi_status = "منطقة تشبع شرائي محتملة"
    elif rsi <= 30:
        rsi_status = "منطقة تشبع بيعي محتملة"
    else:
        rsi_status = "ضمن النطاق المتوسط"

    return (
        "📊 تقرير Smart Genius\n\n"
        f"السعر الأخير: {last_price:.6f}\n"
        f"SMA 20: {sma20:.6f}\n"
        f"RSI 14: {rsi:.2f}\n"
        f"حالة RSI: {rsi_status}\n"
        f"MACD: {macd:.6f}\n\n"
        f"الاتجاه الأولي: {trend}\n\n"
        "⚠️ هذا تحليل حسابي أولي، "
        "وليس إشارة دخول أو ضماناً للربح."
    )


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


@bot.message_handler(commands=["analysis"])
def analysis(message):
    user_states[message.chat.id] = "prices"
    bot.reply_to(
        message,
        "📊 أرسل أسعار الإغلاق مفصولة بفواصل.\n\n"
        "مثال:\n"
        "1.0820, 1.0825, 1.0823, 1.0828\n\n"
        "أرسل 35 سعراً على الأقل."
    )


@bot.message_handler(commands=["about"])
def about(message):
    bot.reply_to(
        message,
        "أنا Smart Genius 🤖\n\n"
        "مساعد لتحليل الأسواق والمؤشرات.\n"
        "تحليلاتي احتمالية وليست ضماناً للربح."
    )


@bot.message_handler(commands=["help"])
def help_command(message):
    bot.reply_to(
        message,
        "/start - القائمة الرئيسية\n"
        "/analysis - تحليل الأسعار\n"
        "/about - حول البوت"
    )


@bot.message_handler(content_types=["photo"])
def receive_photo(message):
    bot.reply_to(
        message,
        "📷 تم استلام الصورة.\n\n"
        "تحليل الصور الآلي لم يُفعّل بعد. "
        "يمكنك استخدام تحليل الأسعار بإرسال /analysis."
    )


@bot.message_handler(func=lambda message: True)
def reply(message):
    chat_id = message.chat.id
    text = message.text.strip()

    if text == "📊 تحليل السوق":
        analysis(message)

    elif text == "📈 المؤشرات الفنية":
        bot.reply_to(
            message,
            "📈 المؤشرات المتاحة:\n"
            "RSI 14\n"
            "MACD\n"
            "SMA 20\n\n"
            "للبدء أرسل /analysis"
        )

    elif text == "📷 إرسال صورة الرسم البياني":
        bot.reply_to(
            message,
            "أرسل صورة الرسم البياني.\n"
            "ملاحظة: التحليل الآلي للصور لم يُفعّل بعد."
        )

    elif text == "ℹ️ حول Smart Genius":
        about(message)

    elif chat_id in user_states and user_states[chat_id] == "prices":
        try:
            prices = [
                float(value.strip())
                for value in text.replace("\n", ",").split(",")
                if value.strip()
            ]

            if any(price <= 0 for price in prices):
                raise ValueError

            result = analyze_prices(prices)
            bot.reply_to(message, result)

            if len(prices) >= 35:
                user_states.pop(chat_id, None)

        except ValueError:
            bot.reply_to(
                message,
                "❌ صيغة الأسعار غير صحيحة.\n"
                "أرسل أرقاماً موجبة مفصولة بفواصل."
            )

    else:
        bot.reply_to(
            message,
            "مرحباً بك في Smart Genius 🤖\n"
            "اختر إحدى الخدمات من القائمة."
        )


if __name__ == "__main__":
    bot.remove_webhook()
    bot.infinity_polling(skip_pending=True)
