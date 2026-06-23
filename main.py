import os
import threading
from flask import Flask
import telebot

# 1. KODE WEB SERVER (Wajib untuk Render)
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot Telegram Anda Aktif 24 Jam Nonstop!"

def run_flask():
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

# 2. KODE BOT TELEGRAM ANDA
TOKEN = "8785961029:AAHXrXvu2w2QpoJajJSDCBawVJoKXPjLhyg"
bot = telebot.TeleBot(TOKEN)

@bot.message_handler(commands=['start'])
def send_welcome(message):
    bot.reply_to(message, "Halo! Bot ini sudah aktif selamanya di server Cloud Render.")

@bot.message_handler(commands=['ping'])
def send_pong(message):
    bot.reply_to(message, "Pong! Server merespons dengan cepat.")

def run_bot():
    print("Bot Telegram sedang berjalan...")
    bot.infinity_polling()

if __name__ == "__main__":
    t = threading.Thread(target=run_flask)
    t.start()
    run_bot()
