
import os
import telebot
from telebot import types

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError("BOT_TOKEN is missing")

bot = telebot.TeleBot(TOKEN)

user_states = {}


# القائمة الرئيسية
def main_menu():
    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        row_width=2
    )

    markup.add(
        types.KeyboardButton("📊 تحليل السوق"),
        types.KeyboardButton("📈 المؤشرات الفنية"),
        types.KeyboardButton("📷 إرسال صورة الرسم البياني"),
        types.KeyboardButton("ℹ️ حول Smart Genius")
    )

    return markup


# حساب المتوسط المتحرك البسيط SMA
def calculate_sma(prices, period):
    if len(prices) < period:
        return None

    return sum(prices[-period:]) / period


# حساب سلسلة المتوسط الأسي EMA
def ema_values(values, period):
    if len(values) < period:
        return []

    multiplier = 2 / (period + 1)

    current_ema = sum(values[:period]) / period
    result = [current_ema]

    for value in values[period:]:
        current_ema = (
            (value - current_ema) * multiplier
            + current_ema
        )
        result.append(current_ema)

    return result


# حساب RSI بطريقة Wilder
def calculate_rsi(prices, period=14):
    if len(prices) < period + 1:
        return None

    gains = []
    losses = []

    for i in range(1, len(prices)):
        change = prices[i] - prices[i - 1]

        gains.append(max(change, 0))
        losses.append(max(-change, 0))

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    for i in range(period, len(gains)):
        avg_gain = (
            (avg_gain * (period - 1)) + gains[i]
        ) / period

        avg_loss = (
            (avg_loss * (period - 1)) + losses[i]
        ) / period

    if avg_loss == 0:
        if avg_gain == 0:
            return 50
        return 100

    rs = avg_gain / avg_loss

    return 100 - (100 / (1 + rs))


# حساب MACD وخط الإشارة والهيستوغرام
def calculate_macd(prices):
    ema12 = ema_values(prices, 12)
    ema26 = ema_values(prices, 26)

    if not ema12 or not ema26:
        return None

    # محاذاة EMA12 وEMA26 عند نفس الفترات
    macd_values = []

    for i in range(len(ema26)):
        macd_values.append(
            ema12[i + (26 - 12)] - ema26[i]
        )

    # خط الإشارة: EMA 9 لمؤشر MACD
    signal_values = ema_values(macd_values, 9)

    if not signal_values:
        return None

    macd_line = macd_values[-1]
    signal_line = signal_values[-1]
    histogram = macd_line - signal_line

    previous_histogram = None

    if len(signal_values) >= 2:
        previous_histogram = (
            macd_values[-2] - signal_values[-2]
        )

    return {
        "macd": macd_line,
        "signal": signal_line,
        "histogram": histogram,
        "previous_histogram": previous_histogram
    }


# تحليل الأسعار
def analyze_prices(prices):
    if len(prices) < 35:
        return None

    last_price = prices[-1]

    sma20 = calculate_sma(prices, 20)
    rsi = calculate_rsi(prices, 14)
    macd = calculate_macd(prices)

    if sma20 is None or rsi is None or macd is None:
        return None

    if rsi >= 70:
        rsi_status = "قريب من التشبع الشرائي أو فوقه"
    elif rsi <= 30:
        rsi_status = "قريب من التشبع البيعي أو دونه"
    else:
        rsi_status = "ضمن النطاق المتوسط"

    if macd["histogram"] > 0:
        macd_status = "الزخم إيجابي"
    elif macd["histogram"] < 0:
        macd_status = "الزخم سلبي"
    else:
        macd_status = "الزخم محايد"

    if (
        last_price > sma20
        and macd["histogram"] > 0
    ):
        trend = "صاعد مبدئياً"

    elif (
        last_price < sma20
        and macd["histogram"] < 0
    ):
        trend = "هابط مبدئياً"

    else:
        trend = "متذبذب أو غير مؤكد"

    if macd["previous_histogram"] is None:
        momentum_change = "بيانات غير كافية"
    elif (
        macd["histogram"] > macd["previous_histogram"]
    ):
        momentum_change = "الزخم يتحسن"
    elif (
        macd["histogram"] < macd["previous_histogram"]
    ):
        momentum_change = "الزخم يتراجع"
    else:
        momentum_change = "الزخم مستقر"

    return {
        "price": last_price,
        "sma20": sma20,
        "rsi": rsi,
        "rsi_status": rsi_status,
        "macd": macd["macd"],
        "signal": macd["signal"],
        "histogram": macd["histogram"],
        "macd_status": macd_status,
        "momentum_change": momentum_change,
        "trend": trend
    }


# رسالة بدء التشغيل
@bot.message_handler(commands=["start"])
def start(message):
    user_states.pop(message.chat.id, None)

    bot.send_message(
        message.chat.id,
        "مرحباً بك في Smart Genius! 🤖\n\n"
        "مساعدك الذكي لتحليل الأسواق.\n"
        "اختر الخدمة التي تريدها من القائمة.",
        reply_markup=main_menu()
    )


# طلب تحليل السوق
@bot.message_handler(commands=["analysis"])
def analysis(message):
    user_states[message.chat.id] = "prices"

    bot.send_message(
        message.chat.id,
        "📊 أرسل أسعار الإغلاق بالترتيب من الأقدم إلى الأحدث.\n\n"
        "أرسل 35 سعراً على الأقل، وافصل بينها بفاصلة.\n\n"
        "مثال:\n"
        "1.0820, 1.0822, 1.0821 ...",
        reply_markup=types.ReplyKeyboardRemove()
    )


# معلومات عن البوت
@bot.message_handler(commands=["about"])
def about(message):
    bot.send_message(
        message.chat.id,
        "🤖 Smart Genius\n\n"
        "مساعد تجريبي للتحليل الفني للأسواق.\n"
        "يستخدم مؤشرات مثل SMA وRSI وMACD.\n\n"
        "لا ينفذ الصفقات ولا يضمن الأرباح."
    )


# المساعدة
@bot.message_handler(commands=["help"])
def help_command(message):
    bot.send_message(
        message.chat.id,
        "للبدء:\n"
        "1- اضغط تحليل السوق.\n"
        "2- أرسل 35 سعراً أو أكثر.\n"
        "3- انتظر تقرير المؤشرات الفنية."
    )


# استقبال الصور
@bot.message_handler(content_types=["photo"])
def receive_photo(message):
    bot.reply_to(
        message,
        "📷 تم استلام الصورة.\n"
        "لكن تحليل الصور والرسوم البيانية "
        "لم يتم تفعيله بعد."
    )


# استقبال الرسائل والأزرار
@bot.message_handler(content_types=["text"])
def handle_text(message):
    chat_id = message.chat.id
    text = message.text.strip()

    if text == "📊 تحليل السوق" or text == "📈 المؤشرات الفنية":
        analysis(message)
        return

    if text == "📷 إرسال صورة الرسم البياني":
        bot.send_message(
            chat_id,
            "📷 أرسل صورة الرسم البياني.\n"
            "ملاحظة: التحليل البصري لم يتم تفعيله بعد."
        )
        return

    if text == "ℹ️ حول Smart Genius":
        about(message)
        return

    if user_states.get(chat_id) == "prices":
        try:
            cleaned_text = text.replace("،", ",")
            cleaned_text = cleaned_text.replace(";", ",")

            parts = [
                item.strip()
                for item in cleaned_text.split(",")
                if item.strip()
            ]

            prices = [float(item) for item in parts]

            if any(price <= 0 for price in prices):
                raise ValueError

        except ValueError:
            bot.reply_to(
                message,
                "⚠️ لم أتمكن من قراءة الأسعار.\n"
                "أرسل أرقاماً صحيحة وافصل بينها بفواصل."
            )
            return

        if len(prices) < 35:
            bot.reply_to(
                message,
                f"⚠️ أرسلت {len(prices)} سعراً فقط.\n"
                "أحتاج إلى 35 سعراً على الأقل."
            )
            return

        result = analyze_prices(prices)

        if result is None:
            bot.reply_to(
                message,
                "تعذر إتمام التحليل. حاول مجدداً."
            )
            return

        user_states.pop(chat_id, None)

        report = (
            "📊 تقرير Smart Genius\n\n"
            f"السعر الأخير: {result['price']:.6f}\n"
            f"SMA 20: {result['sma20']:.6f}\n\n"
            f"RSI 14: {result['rsi']:.2f}\n"
            f"حالة RSI: {result['rsi_status']}\n\n"
            f"MACD: {result['macd']:.6f}\n"
            f"Signal: {result['signal']:.6f}\n"
            f"Histogram: {result['histogram']:.6f}\n"
            f"حالة MACD: {result['macd_status']}\n"
            f"تغير الزخم: {result['momentum_change']}\n\n"
            f"الاتجاه الأولي: {result['trend']}\n\n"
            "⚠️ هذا تحليل حسابي أولي يعتمد على الأسعار "
            "التي أرسلتها، وليس إشارة دخول أو ضماناً للربح.\n"
            "تأكد من أن الأسعار والفترة الزمنية "
            "تطابق الرسم البياني الذي تريد تحليله."
        )

        bot.send_message(
            chat_id,
            report,
            reply_markup=main_menu()
        )
        return

    bot.send_message(
        chat_id,
        "أنا Smart Genius 🤖\n"
        "اختر خدمة من القائمة للبدء.",
        reply_markup=main_menu()
    )


if __name__ == "__main__":
    bot.remove_webhook()
    bot.infinity_polling(skip_pending=True)
