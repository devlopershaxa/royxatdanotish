import telebot
import logging
from telebot import types
import json
import os
from datetime import datetime

# Bot configuration
TOKEN = "8480809636:AAE3ndyYql2ZcBcaZ__JDQwZED_U3nN-hJY"  # Replace with your actual bot token
ADMIN_CHAT_ID = "8338443630"  # Replace with your actual chat ID
DATA_FILE = "registrations.json"

# Initialize bot
bot = telebot.TeleBot(TOKEN)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# User data storage during registration
user_data = {}

# Registration states
STATE_NAME = "name"
STATE_PHONE = "phone"
STATE_LOCATION = "location"

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    """Send welcome message and start registration process"""
    welcome_text = """
Assalomu alaykum! Ro'yxatdan o'tish botimizga xush kelibsiz!

Botdan foydalanish uchun quyidagi ma'lumotlarni ketma-ket kiriting:
1. Ism va familiyangiz
2. Telefon raqamingiz
3. Tuman va qishlog'ingiz

Boshlash uchun /register tugmasini bosing!
    """
    
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    register_btn = types.KeyboardButton("📝 Ro'yxatdan o'tish")
    markup.add(register_btn)
    
    bot.reply_to(message, welcome_text, reply_markup=markup)

@bot.message_handler(commands=['register'])
def start_registration(message):
    """Start the registration process"""
    user_id = message.from_user.id
    user_data[user_id] = {
        "chat_id": message.chat.id,
        "step": STATE_NAME
    }
    
    msg = bot.reply_to(message, "Ism va familiyangizni kiriting:")
    bot.register_next_step_handler(msg, process_name_step)

def process_name_step(message):
    """Process name input"""
    user_id = message.from_user.id
    
    if user_id not in user_data:
        bot.reply_to(message, "Xatolik yuz berdi. Iltimos, /register tugmasini bosing.")
        return
        
    name = message.text.strip()
    
    if len(name) < 3:
        msg = bot.reply_to(message, "Ism va familiya kamida 3 ta belgidan iborat bo'lishi kerak. Qaytadan kiriting:")
        bot.register_next_step_handler(msg, process_name_step)
        return
    
    user_data[user_id]["name"] = name
    user_data[user_id]["step"] = STATE_PHONE
    
    msg = bot.reply_to(message, "Telefon raqamingizni kiriting (+998XXYYYYYYY formatida):")
    bot.register_next_step_handler(msg, process_phone_step)

def process_phone_step(message):
    """Process phone number input"""
    user_id = message.from_user.id
    
    if user_id not in user_data:
        bot.reply_to(message, "Xatolik yuz berdi. Iltimos, /register tugmasini bosing.")
        return
    
    phone = message.text.strip()
    
    # Simple phone validation for Uzbekistan numbers
    if not phone.startswith("+998") or len(phone) != 13 or not phone[1:].isdigit():
        msg = bot.reply_to(message, "Telefon raqam noto'g'ri formatda. Iltimos, +998XXYYYYYYY formatida kiriting:")
        bot.register_next_step_handler(msg, process_phone_step)
        return
    
    user_data[user_id]["phone"] = phone
    user_data[user_id]["step"] = STATE_LOCATION
    
    msg = bot.reply_to(message, "Tuman va qishlog'ingizni kiriting:")
    bot.register_next_step_handler(msg, process_location_step)

def process_location_step(message):
    """Process location input and finalize registration"""
    user_id = message.from_user.id
    
    if user_id not in user_data:
        bot.reply_to(message, "Xatolik yuz berdi. Iltimos, /register tugmasini bosing.")
        return
    
    location = message.text.strip()
    
    if len(location) < 3:
        msg = bot.reply_to(message, "Manzil kamida 3 ta belgidan iborat bo'lishi kerak. Qaytadan kiriting:")
        bot.register_next_step_handler(msg, process_location_step)
        return
    
    user_data[user_id]["location"] = location
    user_data[user_id]["timestamp"] = datetime.now().isoformat()
    
    # Save registration data
    save_registration(user_data[user_id])
    
    # Send confirmation to user
    confirmation_text = f"""
✅ Ro'yxatdan o'tish muvaffaqiyatli yakunlandi!
Sizning ma'lumotlaringiz:
👤 Ism-familya: {user_data[user_id]['name']}
📞 Telefon: {user_data[user_id]['phone']}
📍 Manzil: {user_data[user_id]['location']}
📅 Sana: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Ma'lumotlaringiz saqlandi. Rahmat!
    """
    
    # Send notification to admin
    try:
        admin_message = f"""
Yangi foydalanuvchi ro'yxatdan o'tdi:

👤 Ism-familya: {user_data[user_id]['name']}
📞 Telefon: {user_data[user_id]['phone']}
📍 Manzil: {user_data[user_id]['location']}
🆔 Foydalanuvchi ID: {user_id}
📅 Sana: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """
        bot.send_message(ADMIN_CHAT_ID, admin_message)
    except Exception as e:
        logger.error(f"Failed to send message to admin: {e}")
    
    # Clean up user data
    del user_data[user_id]
    
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    register_btn = types.KeyboardButton("📝 Ro'yxatdan o'tish")
    markup.add(register_btn)
    
    bot.reply_to(message, confirmation_text, reply_markup=markup)

def save_registration(data):
    """Save registration data to JSON file"""
    try:
        # Read existing data
        registrations = []
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                registrations = json.load(f)
        
        # Add new registration
        registrations.append(data)
        
        # Save updated data
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(registrations, f, ensure_ascii=False, indent=2)
            
        logger.info("Registration data saved successfully")
    except Exception as e:
        logger.error(f"Error saving registration data: {e}")

@bot.message_handler(func=lambda message: message.text == "📝 Ro'yxatdan o'tish")
def handle_register_button(message):
    """Handle registration button click"""
    start_registration(message)

@bot.message_handler(func=lambda message: True)
def handle_all_messages(message):
    """Handle all other messages"""
    response = """
Noma'lum buyruq. Ro'yxatdan o'tish uchun /register tugmasini bosing 
yoki quyidagi tugmadan foydalaning.
    """
    
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    register_btn = types.KeyboardButton("📝 Ro'yxatdan o'tish")
    markup.add(register_btn)
    
    bot.reply_to(message, response, reply_markup=markup)

if __name__ == "__main__":
    logger.info("Bot is starting...")
    try:
        bot.polling(none_stop=True)
    except Exception as e:

        logger.error(f"Bot polling error: {e}")
