
import os
from flask import Flask, request
import telebot

TOKEN = os.getenv("BOT_TOKEN")
bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

@bot.message_handler(commands=['start'])
def start(message):
    bot.reply_to(message, "مرحباً بك في Smart Genius! 🤖\nكيف يمكنني مساعدتك؟")

@bot.message_handler(func=lambda message: True)
def reply(message):
    bot.reply_to(message, "أنا Smart Genius، مساعدك الذكي. أخبرني كيف أساعدك!")

@app.route('/')
def home():
    return "Smart Genius is running!"

@app.route('/webhook', methods=['POST'])
def webhook():
    if request.headers.get('content-type') == 'application/json':
        json_data = request.get_json()
        update = telebot.types.Update.de_json(json_data)
        bot.process_new_updates([update])
        return '', 200
    return 'Invalid request', 403

if __name__ == '__main__':
    webhook_url = os.getenv("RENDER_EXTERNAL_URL")
    if webhook_url:
        bot.remove_webhook()
        bot.set_webhook(url=webhook_url + '/webhook')
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', 10000)))
