
import os
import re
import telebot
from telebot import types

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError("BOT_TOKEN is missing")

bot = telebot.TeleBot(TOKEN)
user_states = {}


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


def calculate_sma(prices, period):
    if len(prices) < period:
        return None
    return sum(prices[-period:]) / period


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
            avg_gain * (period - 1) + gains[i]
        ) / period

        avg_loss = (
            avg_loss * (period - 1) + losses[i]
        ) / period

    if avg_loss == 0:
        return 50 if avg_gain == 0 else 100

    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def calculate_macd(prices):
    ema12 = ema_values(prices, 12)
    ema26 = ema_values(prices, 26)

    if not ema12 or not ema26:
        return None

    macd_values = []

    for i in range(len(ema26)):
        macd_values.append(
            ema12[i + 14] - ema26[i]
        )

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


# تحليل الشموع وتقدير الدعم والمقاومة
def calculate_support_resistance(candles):
    recent = candles[-50:]

    lows = [c["low"] for c in recent]
    highs = [c["high"] for c in recent]

    last_close = recent[-1]["close"]

    support_levels = []
    resistance_levels = []

    # البحث عن قيعان وقمم محلية
    for i in range(2, len(recent) - 2):
        is_pivot_low = (
            lows[i] <= lows[i - 1]
            and lows[i] <= lows[i - 2]
            and lows[i] < lows[i + 1]
            and lows[i] < lows[i + 2]
        )

        is_pivot_high = (
            highs[i] >= highs[i - 1]
            and highs[i] >= highs[i - 2]
            and highs[i] > highs[i + 1]
            and highs[i] > highs[i + 2]
        )

        if is_pivot_low and lows[i] < last_close:
            support_levels.append(lows[i])

        if is_pivot_high and highs[i] > last_close:
            resistance_levels.append(highs[i])

    support = (
        max(support_levels)
        if support_levels else None
    )

    resistance = (
        min(resistance_levels)
        if resistance_levels else None
    )

    return {
        "support": support,
        "resistance": resistance
    }


def analyze_candles(candles):
    if len(candles) < 35:
        return None

    closes = [c["close"] for c in candles]

    sma20 = calculate_sma(closes, 20)
    rsi = calculate_rsi(closes, 14)
    macd = calculate_macd(closes)
    levels = calculate_support_resistance(candles)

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

    last_price = closes[-1]

    histogram = macd["histogram"]

    if last_price > sma20:
        price_direction = "up"
    elif last_price < sma20:
        price_direction = "down"
    else:
        price_direction = "sideways"

    if histogram > 0:
        momentum_direction = "up"
    elif histogram < 0:
        momentum_direction = "down"
    else:
        momentum_direction = "neutral"

    if price_direction == "up" and momentum_direction == "up":
        trend = "صاعد"
    elif price_direction == "down" and momentum_direction == "down":
        trend = "هابط"
    elif price_direction == "up" and momentum_direction == "down":
        trend = "صاعد مع ضعف الزخم"
    elif price_direction == "down" and momentum_direction == "up":
        trend = "هابط مع ضعف الزخم"
    else:
        trend = "عرضي أو غير مؤكد"

    
    if macd["previous_histogram"] is None:
        momentum = "بيانات غير كافية"
    elif macd["histogram"] > macd["previous_histogram"]:
        momentum = "الزخم يتحسن"
    elif macd["histogram"] < macd["previous_histogram"]:
        momentum = "الزخم يتراجع"
    else:
        momentum = "الزخم مستقر"

    return {
        "price": last_price,
        "sma20": sma20,
        "rsi": rsi,
        "rsi_status": rsi_status,
        "macd": macd["macd"],
        "signal": macd["signal"],
        "histogram": macd["histogram"],
        "macd_status": macd_status,
        "momentum": momentum,
        "trend": trend,
        "support": levels["support"],
        "resistance": levels["resistance"]
    }


# قراءة بيانات الشموع
def parse_candles(text):
    cleaned = text.replace("،", ",").replace("؛", ";")

    rows = [
        row.strip()
        for row in re.split(r"[;\n]+", cleaned)
        if row.strip()
    ]

    candles = []

    for row in rows:
        values = [
            value.strip()
            for value in row.split(",")
        ]

        if len(values) != 4:
            raise ValueError(
                "كل شمعة يجب أن تحتوي على أربعة أرقام."
            )

        try:
            open_price, high, low, close = map(float, values)
        except ValueError:
            raise ValueError("توجد قيمة غير رقمية.")

        if min(open_price, high, low, close) <= 0:
            raise ValueError("الأسعار يجب أن تكون موجبة.")

        if high < max(open_price, close, low):
            raise ValueError("أعلى سعر غير صحيح.")

        if low > min(open_price, close, high):
            raise ValueError("أدنى سعر غير صحيح.")

        candles.append({
            "open": open_price,
            "high": high,
            "low": low,
            "close": close
        })

    return candles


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


@bot.message_handler(commands=["analysis"])
def analysis(message):
    user_states[message.chat.id] = "candles"

    bot.send_message(
        message.chat.id,
        "📊 أرسل بيانات الشموع بالترتيب من الأقدم إلى الأحدث.\n\n"
        "كل شمعة يجب أن تحتوي على:\n"
        "Open, High, Low, Close\n\n"
        "أرسل 35 شمعة على الأقل.\n"
        "ضع كل شمعة في سطر مستقل.\n\n"
        "مثال لشمعة واحدة:\n"
        "1.0820,1.0830,1.0815,1.0825\n\n"
        "يمكنك إرسال عدة أسطر في رسالة واحدة.",
        reply_markup=types.ReplyKeyboardRemove()
    )


@bot.message_handler(commands=["about"])
def about(message):
    bot.send_message(
        message.chat.id,
        "🤖 Smart Genius\n\n"
        "مساعد تجريبي للتحليل الفني.\n"
        "يستخدم SMA وRSI وMACD "
        "ويقدّر مستويات الدعم والمقاومة.\n\n"
        "لا ينفذ الصفقات ولا يضمن الأرباح."
    )


@bot.message_handler(commands=["help"])
def help_command(message):
    bot.send_message(
        message.chat.id,
        "للبدء:\n"
        "1- اختر تحليل السوق.\n"
        "2- أرسل 35 شمعة على الأقل.\n"
        "3- استخدم ترتيب Open, High, Low, Close.\n"
        "4- انتظر تقرير التحليل."
    )


@bot.message_handler(content_types=["photo"])
def receive_photo(message):
    bot.reply_to(
        message,
        "📷 تم استلام الصورة.\n"
        "لكن التحليل البصري للرسم البياني "
        "لم يتم تفعيله بعد."
    )


@bot.message_handler(content_types=["text"])
def handle_text(message):
    chat_id = message.chat.id
    text = message.text.strip()

    if text in ("📊 تحليل السوق", "📈 المؤشرات الفنية"):
        analysis(message)
        return

    if text == "📷 إرسال صورة الرسم البياني":
        bot.send_message(
            chat_id,
            "📷 أرسل صورة الرسم البياني.\n"
            "التحليل البصري لم يتم تفعيله بعد."
        )
        return

    if text == "ℹ️ حول Smart Genius":
        about(message)
        return

    if user_states.get(chat_id) == "candles":
        try:
            candles = parse_candles(text)

        except ValueError as error:
            bot.reply_to(
                message,
                "⚠️ لم أتمكن من قراءة البيانات.\n"
                f"السبب: {error}\n\n"
                "أرسل كل شمعة بهذا الترتيب:\n"
                "Open,High,Low,Close"
            )
            return

        if len(candles) < 35:
            bot.reply_to(
                message,
                f"أرسلت {len(candles)} شمعة فقط.\n"
                "نحتاج إلى 35 شمعة على الأقل."
            )
            return

        result = analyze_candles(candles)

        if result is None:
            bot.reply_to(
                message,
                "تعذر إتمام التحليل. حاول مجدداً."
            )
            return

        user_states.pop(chat_id, None)

        support_text = (
            f"{result['support']:.6f}"
            if result["support"] is not None
            else "غير محدد بوضوح"
        )

        resistance_text = (
            f"{result['resistance']:.6f}"
            if result["resistance"] is not None
            else "غير محدد بوضوح"
        )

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
            f"تغير الزخم: {result['momentum']}\n\n"
            "📍 مستويات السعر التقريبية\n"
            f"الدعم: {support_text}\n"
            f"المقاومة: {resistance_text}\n\n"
            f"الاتجاه الأولي: {result['trend']}\n\n"
            "⚠️ التحليل حسابي أولي يعتمد على الشموع المرسلة، "
            "ومستويات الدعم والمقاومة تقديرية وليست مضمونة.\n"
            "لا يمثل التقرير إشارة دخول أو ضماناً للربح."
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

