# -*- coding: utf-8 -*-
# =================================================================================
# ULTIMATE INSTAGRAM AI BOT v2.0 - RENDER READY (LOGOUT PROOF)
# Yeh bot ab Render par bina logout hue 24/7 chalega.
# =================================================================================

import logging
import asyncio
import threading
import time
import json
import os
import re

import google.generativeai as genai
from telegram import Update
from telegram.ext import (
    Application, CommandHandler, MessageHandler, ContextTypes, filters
)
from instagrapi import Client
from instagrapi.exceptions import UserNotFound
from flask import Flask

# =================================================================================
#  CREDENTIALS AUR CONFIGURATION 
# Aapki saari details yahan bilkul safe hain aur inhein chheda nahi gaya hai.
# =================================================================================

# --- Telegram Bot Details ---
TELEGRAM_BOT_TOKEN = "8043438384:AAE2PuMcYow-lqmFiPxsL5luWePk7Z7TDKk"

# --- Admin Details ---
ADMIN_CHAT_ID = 5481411257

# --- Instagram Account Details ---
IG_USERNAME = "edward.nxt"
IG_PASSWORD = "divyanshu88@kd"

# --- Google Gemini API Details ---
GEMINI_API_KEY = "AIzaSyCRdZl0nn3gurxC3C7kmmCgH7cJ18OExnI"

# =================================================================================
#  ADVANCED SETTINGS - RENDER UPGRADE 
# File paths ko Render ke Persistent Disk ke hisab se set kiya gaya hai.
# Isse data aur session kabhi delete nahi honge.
# =================================================================================
RENDER_DISK_PATH = "/var/data"  # Yeh Render ki permanent storage location hai
DATA_FILE = os.path.join(RENDER_DISK_PATH, "bot_data.json")
SESSION_FILE = os.path.join(RENDER_DISK_PATH, "session.json")
DEFAULT_GEMINI_PROMPT = "You are a friendly and helpful chat assistant. Keep your replies concise and natural, like a real person talking. Reply in Hinglish if the user messages in Hinglish."

# --- Logging Setup ---
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# --- Global Variables ---
cl = Client()
app = None
bot_data = {"users": {}, "prompts": {}}
bot_running_event = threading.Event()
instagram_listener_thread = None

# --- Gemini Model Initialization ---
try:
    if GEMINI_API_KEY:
        genai.configure(api_key=GEMINI_API_KEY)
        logger.info(" Google Gemini API configured successfully.")
    else:
        logger.warning(" GEMINI_API_KEY not provided. AI features will be disabled.")
        genai = None
except Exception as e:
    logger.error(f" Gemini configuration failed: {e}")
    genai = None

# --- Render Health Check Server ---
# Yeh chhota sa web server bot ko Render par hamesha active rakhega.
flask_app = Flask(__name__)
@flask_app.route('/')
def health_check():
    return "Bot is alive and running!", 200

def run_flask():
    port = int(os.environ.get('PORT', 10000))
    flask_app.run(host='0.0.0.0', port=port)

# =================================================================================
#  DATA STORAGE FUNCTIONS (RENDER READY) 
# =================================================================================
def ensure_disk_path():
    """Permanent storage directory ko check karta hai aur zaroorat padne par banata hai."""
    if not os.path.exists(RENDER_DISK_PATH):
        try:
            os.makedirs(RENDER_DISK_PATH)
            logger.info(f"Created Render persistent disk directory at: {RENDER_DISK_PATH}")
        except OSError as e:
            logger.error(f"Error creating directory {RENDER_DISK_PATH}: {e}")

def save_data():
    """Bot data ko permanent disk par save karta hai."""
    ensure_disk_path()
    try:
        with open(DATA_FILE, 'w') as f:
            json.dump(bot_data, f, indent=4)
        logger.info(" Bot data saved successfully to persistent disk.")
    except Exception as e:
        logger.error(f"Failed to save data: {e}")

def load_data():
    """Bot data ko permanent disk se load karta hai."""
    global bot_data
    ensure_disk_path()
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r') as f:
                bot_data = json.load(f)
                logger.info(f"Loaded {len(bot_data.get('users', {}))} users from persistent disk.")
        except Exception as e:
            logger.error(f"Failed to load data: {e}")
            bot_data = {'users': {}, 'prompts': {}} # Load fail hone par reset karein
    if 'users' not in bot_data:
        bot_data['users'] = {}
    if 'prompts' not in bot_data:
        bot_data['prompts'] = {}

# =================================================================================
#  GEMINI & INSTAGRAM CORE FUNCTIONS (Code Logic Unchanged) 
# =================================================================================
def generate_gemini_reply(message_text, username):
    if not genai: return "Sorry, AI service is currently unavailable."
    system_prompt = bot_data['prompts'].get(username, DEFAULT_GEMINI_PROMPT)
    try:
        model = genai.GenerativeModel('gemini-1.5-flash', system_instruction=system_prompt)
        response = model.generate_content(message_text)
        return response.text
    except Exception as e:
        logger.error(f" Error generating Gemini reply for @{username}: {e}")
        return "Sorry, AI me kuch problem aa gayi hai."

def instagram_listener():
    logger.info(" Instagram listener thread started.")
    while bot_running_event.is_set():
        try:
            threads = cl.direct_threads(selected_filter='unread')
            for thread in threads:
                if not bot_running_event.is_set(): break
                msg = thread.messages[0]
                if msg.user_id == cl.user_id: continue
                sender_info = cl.user_info(msg.user_id)
                sender_username = sender_info.username
                if sender_username in bot_data['users']:
                    logger.info(f"Auto-replying to @{sender_username}...")
                    reply = generate_gemini_reply(msg.text, sender_username)
                    if reply:
                        cl.direct_send(reply, user_ids=[msg.user_id])
                    cl.direct_thread_mark_as_seen(thread.id)
            time.sleep(15)
        except Exception as e:
            logger.error(f"Error in listener loop: {e}")
            if "login_required" in str(e).lower():
                logger.critical("FATAL: LOGIN REQUIRED. BOT STOPPED. Please check credentials or restart the service.")
                bot_running_event.clear() # Stop the bot on login failure
            time.sleep(60)
    logger.info(" Instagram listener thread stopped.")


# =================================================================================
#  TELEGRAM ADMIN PANEL COMMANDS (Code Logic Unchanged)
# =================================================================================

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != ADMIN_CHAT_ID: return
    await update.message.reply_text(" **Instagram AI Admin Panel (Render Edition)**", parse_mode='Markdown')

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != ADMIN_CHAT_ID: return
    await update.message.reply_text(
        "** Bot Command Guide **\n\n"
        "*/add <username/URL>*\n"
        "*/remove <username>*\n"
        "*/list*\n"
        "*/setprompt <username> <prompt>*\n"
        "*/startbot*\n"
        "*/stopbot*\n"
        "*/status*",
        parse_mode='Markdown'
    )

async def add_user_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != ADMIN_CHAT_ID: return
    if not context.args:
        await update.message.reply_text("Format: `/add <username/URL>`")
        return
    input_text = context.args[0]
    match = re.search(r"instagram\.com/([A-Za-z0-9_.]+)", input_text)
    username = match.group(1) if match else input_text
    try:
        user_id = cl.user_id_from_username(username)
        bot_data['users'][username] = user_id
        save_data()
        await update.message.reply_text(f" @{username} added to auto-reply list.")
    except UserNotFound:
        await update.message.reply_text(f" User @{username} not found.")
    except Exception as e:
        await update.message.reply_text(f" Error: {e}")

async def remove_user_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != ADMIN_CHAT_ID: return
    if not context.args:
        await update.message.reply_text("Format: `/remove <username>`")
        return
    username = context.args[0]
    if username in bot_data['users']:
        del bot_data['users'][username]
        if username in bot_data['prompts']: del bot_data['prompts'][username]
        save_data()
        await update.message.reply_text(f" @{username} removed.")
    else:
        await update.message.reply_text(f" @{username} not in list.")

async def list_users_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != ADMIN_CHAT_ID: return
    users = bot_data['users'].keys()
    if not users:
        await update.message.reply_text("Auto-reply list is empty.")
        return
    message = " **Auto-Reply Users:**\n" + "\n".join([f"- `@{user}`" for user in users])
    await update.message.reply_text(message, parse_mode='Markdown')

async def set_prompt_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != ADMIN_CHAT_ID: return
    if len(context.args) < 2:
        await update.message.reply_text("Format: `/setprompt <username> <prompt>`")
        return
    username, prompt = context.args[0], " ".join(context.args[1:])
    if username in bot_data['users']:
        bot_data['prompts'][username] = prompt
        save_data()
        await update.message.reply_text(f" New personality set for @{username}!")
    else:
        await update.message.reply_text(f" @{username} not in list.")

async def start_bot_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global instagram_listener_thread
    if update.effective_chat.id != ADMIN_CHAT_ID: return
    if not bot_running_event.is_set():
        bot_running_event.set()
        instagram_listener_thread = threading.Thread(target=instagram_listener, daemon=True)
        instagram_listener_thread.start()
        await update.message.reply_text(" **Bot Started.**")
    else:
        await update.message.reply_text("Bot is already running.")

async def stop_bot_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != ADMIN_CHAT_ID: return
    if bot_running_event.is_set():
        bot_running_event.clear()
        await update.message.reply_text(" **Bot Stopped.**")
    else:
        await update.message.reply_text("Bot is already stopped.")

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != ADMIN_CHAT_ID: return
    status = "Running" if bot_running_event.is_set() else "Stopped"
    count = len(bot_data['users'])
    await update.message.reply_text(f" **Status:** {status} | **Watching:** {count} users", parse_mode='Markdown')

# =================================================================================
#  MAIN FUNCTION (RENDER LOGIN LOGIC UPGRADE)
# =================================================================================

def main():
    global app
    load_data()
    
    try:
        logger.info("Attempting to login to Instagram...")
        ensure_disk_path() # Session save/load se pehle directory check karein
        if os.path.exists(SESSION_FILE):
            cl.load_settings(SESSION_FILE)
            cl.login(IG_USERNAME, IG_PASSWORD)
            logger.info(" Logged in successfully using saved session.")
        else:
            cl.login(IG_USERNAME, IG_PASSWORD)
            logger.info(" Logged in for the first time. Saving session...")
        
        cl.dump_settings(SESSION_FILE)
        logger.info(f" Instagram session for @{IG_USERNAME} is secure on persistent disk.")
    except Exception as e:
        logger.error(f" Instagram login failed: {e}")
        # Agar session file corrupt ho to use delete kar dein
        if "login_required" in str(e).lower() and os.path.exists(SESSION_FILE):
            os.remove(SESSION_FILE)
            logger.warning("Session file might be corrupt. It has been deleted. Please restart the service to log in again.")
        return

    # Start Flask in a background thread for Render health checks
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    logger.info(" Health check server started to keep the bot alive.")

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    # Register command handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("add", add_user_command))
    app.add_handler(CommandHandler("remove", remove_user_command))
    app.add_handler(CommandHandler("list", list_users_command))
    app.add_handler(CommandHandler("setprompt", set_prompt_command))
    app.add_handler(CommandHandler("startbot", start_bot_command))
    app.add_handler(CommandHandler("stopbot", stop_bot_command))
    app.add_handler(CommandHandler("status", status_command))
    
    logger.info(" Telegram bot is starting...")
    app.run_polling()


if __name__ == "__main__":
    main()