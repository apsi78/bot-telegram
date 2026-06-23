import os
import re
import telebot
from flask import Flask, request

TOKEN = '8883135458:AAH2HssxIPcJnjJp9O_xm40FjxbrFrL3tt4'
bot = telebot.TeleBot(TOKEN, threaded=False)

app = Flask(__name__)

rekap_data = {
    'K': {},  
    'B': {}
}

def get_first_name(message):
    full_name = message.from_user.first_name
    if not full_name:
        return "USER"
    words = full_name.split()
    if words:
        return words[0].upper()
    return "USER"

def parse_nominal(text_angka):
    try:
        text_angka = text_angka.replace(',', '.')
        val = float(text_angka)
        if val >= 1000: return int(val)
        if 200 <= val < 1000: return int(val)
        if val < 200: return int(val * 1000)
        return int(val)
    except ValueError:
        return 0

def format_rekap():
    text = "K:\n"
    for name, info in rekap_data['K'].items():
        p_tag = " p" if info['is_p'] else ""
        text += f"{name} {info['nominal']}{p_tag}\n"
    text += "\nB:\n"
    for name, info in rekap_data['B'].items():
        p_tag = " p" if info['is_p'] else ""
        text += f"{name} {info['nominal']}{p_tag}\n"
    return text.strip()

@bot.message_handler(func=lambda message: True if re.match(r'^(k|b)\s*\d+[\.,]?\d*$', message.text.strip().lower()) else False)
def handle_bet(message):
    text = message.text.strip().lower()
    match = re.match(r'^(k|b)\s*(\d+[\.,]?\d*)$', text)
    if match:
        tim = match.group(1).upper()  
        angka_raw = match.group(2)
        nominal_baru = parse_nominal(angka_raw)
        if nominal_baru == 0: return
        nama_pemain = get_first_name(message)
        
        if nama_pemain in rekap_data[tim]:
            rekap_data[tim][nama_pemain]['nominal'] += nominal_baru
        else:
            rekap_data[tim][nama_pemain] = {'nominal': nominal_baru, 'is_p': False}
        
        nominal_total = rekap_data[tim][nama_pemain]['nominal']
        bot.reply_to(message, f"BET DITERIMA {tim} {nominal_total}")
        bot.send_message(message.chat.id, format_rekap())

@bot.message_handler(func=lambda message: message.text.strip().lower() == 'ceklw')
def handle_ceklw(message):
    if not message.reply_to_message:
        bot.reply_to(message, "Silakan reply pesan Last Win (LW) yang mau dicek.")
        return
    lw_text = message.reply_to_message.text
    if not lw_text or "SALDO PEMAIN :" not in lw_text:
        bot.reply_to(message, "Pesan yang di-reply tidak mengandung teks 'SALDO PEMAIN :'.")
        return
    parts = lw_text.split("SALDO PEMAIN :")
    daftar_saldo = parts[1] if len(parts) > 1 else ""
    saldo_names = re.findall(r'([A-Za-z0-9]+)\s+\d+', daftar_saldo)
    saldo_names_upper = [name.upper() for name in saldo_names]
    
    updated = False
    for tim in ['K', 'B']:
        for nama in list(rekap_data[tim].keys()):
            if nama in saldo_names_upper:
                rekap_data[tim][nama]['is_p'] = True
                updated = True
    if updated:
        bot.reply_to(message, "Cek LW Berhasil! Tanda 'p' kecil telah ditambahkan.")
        bot.send_message(message.chat.id, format_rekap())
    else:
        bot.reply_to(message, "Tidak ada nama pemain di rekap saat ini yang masuk dalam daftar Saldo Pemain LW.")

@bot.message_handler(commands=['cleanhistory'])
def handle_clean(message):
    global rekap_data
    rekap_data = {'K': {}, 'B': {}}
    bot.reply_to(message, f"RESET HISTORY BERHASIL DILAKUKAN OLEH {get_first_name(message)} 🔥")

@bot.message_handler(commands=['editnom'])
def handle_editnom(message):
    args = message.text.split()
    if len(args) < 3:
        bot.reply_to(message, "Format salah! Gunakan: `/editnom NAMA NOMINAL`", parse_mode="Markdown")
        return
    target_name = args[1].upper()
    try:
        new_nominal = int(args[2])
    except ValueError:
        bot.reply_to(message, "Nominal harus berupa angka murni.")
        return
    found = False
    for tim in ['K', 'B']:
        if target_name in rekap_data[tim]:
            rekap_data[tim][target_name]['nominal'] = new_nominal
            found = True
    if found:
        bot.reply_to(message, f"Berhasil mengubah nominal {target_name} menjadi {new_nominal}.")
        bot.send_message(message.chat.id, format_rekap())

@app.route('/' + TOKEN, methods=['POST'])
def getMessage():
    json_string = request.get_data().decode('utf-8')
    update = telebot.types.Update.de_json(json_string)
    bot.process_new_updates([update])
    return "!", 200

@app.route('/')
def webhook():
    bot.remove_webhook()
    host_url = request.host_url.replace('http://', 'https://')
    bot.set_webhook(url=host_url + TOKEN)
    return f"Webhook Berhasil Didaftarkan ke: {host_url + TOKEN}", 200
