import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import re

TOKEN = '8894460073:AAHbE2kk0WXo_t_MI-jzUy1l06DR0e3aaHA'
bot = telebot.TeleBot(TOKEN)

# Database sementara untuk menyimpan data game
game_data = {
    "current_game": 1,
    "fee": 0,
    "device": "",
    "roll": "",
    "history_game": [],  
    "players": {},       
    "last_win_winner_team": "",
    "waiting_for": None,
    "current_billing": 0,
    "current_round_players": []  # Melacak siapa saja yang ikut bermain di game saat ini
}

def bulatkan_ratusan(nilai):
    return int(round(nilai / 100) * 100)

def generate_last_win_text():
    text = f"DEV: {game_data['device'].upper()}\n"
    text += f"ROL: {game_data['roll'].upper()}\n\n"
    text += f"LAST WIN : (@gr1mreaperrr)\n"
    
    for history in game_data["history_game"]:
        text += f"{history}\n"
        
    text += f"\nSALDO PEMAIN : ({sum(game_data['players'].values())})\n"
    
    # Urutkan nama pemain berdasarkan abjad
    for player in sorted(game_data["players"].keys()):
        text += f"{player} {game_data['players'][player]}\n"
        
    return text.strip()

# ==================== CMD: /resetlw ====================
@bot.message_handler(commands=['resetlw'])
def cmd_resetlw(message):
    global game_data
    game_data = {
        "current_game": 1,
        "fee": 0,
        "device": "",
        "roll": "",
        "history_game": [],
        "players": {},
        "last_win_winner_team": "",
        "waiting_for": None,
        "current_billing": 0,
        "current_round_players": []
    }
    bot.reply_to(message, "seluruh history dibersihkan, ronde dimulai dari awal✅️")

# ==================== CMD: /rekapwin ====================
@bot.message_handler(commands=['rekapwin'])
def cmd_rekapwin(message):
    try:
        args = message.text.split()
        if len(args) < 2:
            bot.reply_to(message, "Format salah! Contoh: /rekapwin 7")
            return
        
        game_data["fee"] = float(args[1])
        
        markup = InlineKeyboardMarkup()
        markup.row(
            InlineKeyboardButton("KECIL", callback_data="win_K"),
            InlineKeyboardButton("BESAR", callback_data="win_B")
        )
        bot.send_message(message.chat.id, "Pilih tim pemenang", reply_markup=markup)
        
    except ValueError:
        bot.reply_to(message, "Fee harus berupa angka!")

@bot.callback_query_handler(func=lambda call: call.data.startswith('win_'))
def callback_winner(call):
    winner_code = call.data.split('_')[1] # 'K' atau 'B'
    game_data["last_win_winner_team"] = winner_code
    
    bot.delete_message(call.message.chat.id, call.message.message_id)
    
    if game_data["current_game"] == 1:
        game_data["waiting_for"] = "roll"
        bot.send_message(call.message.chat.id, "Silahkan masukkan roll", reply_markup=telebot.types.ForceReply(selective=True))
    else:
        game_data["waiting_for"] = "skor"
        bot.send_message(call.message.chat.id, "Silahkan masukkan skor", reply_markup=telebot.types.ForceReply(selective=True))

# ==================== HANDLE INPUT TEKS (Skor & Hasil Akhir) ====================
@bot.message_handler(func=lambda message: game_data["waiting_for"] is not None)
def handle_step_inputs(message):
    state = game_data["waiting_for"]
    input_text = message.text.strip()
    
    if state == "roll":
        game_data["roll"] = input_text
        game_data["waiting_for"] = "device"
        bot.send_message(message.chat.id, "Silahkan masukkan device anda", reply_markup=telebot.types.ForceReply(selective=True))
        
    elif state == "device":
        game_data["device"] = input_text
        game_data["waiting_for"] = "skor"
        bot.send_message(message.chat.id, "Silahkan masukkan skor", reply_markup=telebot.types.ForceReply(selective=True))
        
    elif state == "skor":
        try:
            parts = input_text.split()
            if len(parts) < 2:
                bot.reply_to(message, "Format skor salah! Cukup masukkan 2 angka skor. Contoh: 2 1")
                return
            
            num1 = parts[0]
            num2 = parts[1]
            
            nominal_base = float(game_data["current_billing"])
            if nominal_base <= 0:
                bot.reply_to(message, "⚠️ Error: Nominal Billing 0 atau belum melakukan /rekap sebelum game ini selesai!")
                return
            
            # Hitung saldo bersih pemenang setelah dipotong fee x2
            multiplier_fee = (100 - game_data["fee"]) / 100
            nominal_akhir_raw = (nominal_base * 2) * multiplier_fee
            nominal_final = bulatkan_ratusan(nominal_akhir_raw)
            
            # PROSES UPDATE SALDO AUTOMATIS BERDASARKAN HASIL REKAP
            winner_team = game_data["last_win_winner_team"] # 'K' atau 'B'
            
            for p_info in game_data["current_round_players"]:
                p_name = p_info["name"]
                p_team = p_info["team"]
                
                # Jika dia menang, saldonya bertambah nominal_final setelah dipotong fee
                if p_team == winner_team:
                    if p_name in game_data["players"]:
                        game_data["players"][p_name] += nominal_final
                # Jika kalah, saldonya dikurangi nominal taruhan dasarnya (bisa menjadi minus jika saldo awal 0)
                else:
                    if p_name in game_data["players"]:
                        game_data["players"][p_name] -= int(p_info["bet"])
            
            # Masukkan ke riwayat permainan
            history_string = f"GAME {game_data['current_game']} : {winner_team} {num1} {num2} {int(nominal_final)}"
            game_data["history_game"].append(history_string)
            
            game_data["current_game"] += 1
            game_data["waiting_for"] = None 
            
            last_win_msg = generate_last_win_text()
            sent_msg = bot.send_message(message.chat.id, last_win_msg)
            bot.pin_chat_message(message.chat.id, sent_msg.message_id)
            
        except Exception as e:
            bot.reply_to(message, f"Terjadi kesalahan input skor: {str(e)}")

# ==================== CMD: /depo & /kur ====================
@bot.message_handler(commands=['depo', 'kur'])
def cmd_depo_kur(message):
    args = message.text.split()
    if len(args) < 3:
        bot.reply_to(message, f"Format salah! Contoh: /depo ANGGA 10000")
        return
        
    cmd = args[0].lower() # /depo atau /kur
    nama = args[1].upper()
    
    try:
        nominal_angka = int(re.sub(r'[^0-9]', '', args[2]))
    except ValueError:
        bot.reply_to(message, "Nominal harus berupa angka!")
        return
        
    if cmd == "/depo":
        if nama in game_data["players"]:
            game_data["players"][nama] += nominal_angka
        else:
            game_data["players"][nama] = nominal_angka
        bot.reply_to(message, f"✅ Saldo {nama} berhasil ditambah {nominal_angka}.")
            
    elif cmd == "/kur":
        if nama in game_data["players"]:
            game_data["players"][nama] -= nominal_angka
            bot.reply_to(message, f"✅ Saldo {nama} dikurangi {nominal_angka}. Saldo sekarang: {game_data['players'][nama]}")
        else:
            bot.reply_to(message, f"❌ Gagal! Nama {nama} tidak ditemukan di list last win.")

# ==================== CMD: /rekap (DETEKSI HURUF P DI LIST) ====================
@bot.message_handler(commands=['rekap'])
def cmd_rekap(message):
    if not message.reply_to_message or not message.reply_to_message.text:
        bot.reply_to(message, "Silahkan gunakan command /rekap dengan mereply pesan list taruhan!")
        return
        
    text_to_parse = message.reply_to_message.text
    
    total_K = 0
    total_B = 0
    current_team = None
    game_data["current_round_players"] = [] 
    
    lines = text_to_parse.split('\n')
    for line in lines:
        line = line.strip().upper()
        if line.startswith('K:'):
            current_team = 'K'
            continue
        elif line.startswith('B:'):
            current_team = 'B'
            continue
            
        # Regex untuk memisahkan Nama, Angka Taruhan, dan Huruf P opsional di akhir
        match = re.search(r'^([A-Z0-9_@]+)\s+(\d+)(P)?$', line)
        if match and current_team:
            p_name = match.group(1)
            p_bet = int(match.group(2))
            is_new_player = match.group(3) is not None 
            
            if current_team == 'K':
                total_K += p_bet
            elif current_team == 'B':
                total_B += p_bet
                
            game_data["current_round_players"].append({
                "name": p_name,
                "team": current_team,
                "bet": p_bet
            })
            
            # --- DETEKSI PADA PEMAIN BARU ---
            # Jika ada huruf P di list taruhan, otomatis daftarkan ke Last Win dengan saldo awal 0
            if is_new_player and p_name not in game_data["players"]:
                game_data["players"][p_name] = 0

    game_data["current_billing"] = total_K 
    
    reply_text = f"⭐️ K: {total_K} = {total_K}\n\n"
    reply_text += f"⭐️ B: {total_B} = {total_B}\n\n"
    
    if total_K != total_B:
        selisih = abs(total_K - total_B)
        kurang_tim = "B" if total_B < total_K else "K"
        lawan_tim = "K" if kurang_tim == "B" else "B"
        reply_text += f"🐠 {kurang_tim} masih kekurangan {selisih} untuk menyamai {lawan_tim}.\n\n"
        
    reply_text += f"💰 Saldo Anda seharusnya: {total_K + total_B}\n"
    reply_text += "CATATAN : CEK NAMA + NOMINAL MASING MASING, KALO UDAH MAEN BARU PROTES = HANGUS"
    
    bot.reply_to(message, reply_text)

print("Bot RekapWin versi Deteksi P Menang/Kalah Minus Aktif!")
bot.infinity_polling()
