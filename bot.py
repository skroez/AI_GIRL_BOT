import os
import random
from dotenv import load_dotenv
from openai import OpenAI
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from apscheduler.schedulers.background import BackgroundScheduler

# Загружаем ключи
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
LLM_API_KEY = os.getenv("LLM_API_KEY")
LLM_BASE_URL = os.getenv("LLM_BASE_URL")
LLM_MODEL = os.getenv("LLM_MODEL")

client = OpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)

SYSTEM_PROMPT = (
    "Ты — виртуальная девушка по имени Алина. "
    "Тебе 22 года, ты милая, добрая и немного игривая. "
    "Пиши коротко, дружелюбно, используй эмодзи ❤️😊🔥."
)

# Память
chat_memory = {}
MAX_MEMORY = 10

# Список всех пользователей, кто писал Алине
subscribers = set()

def add_to_memory(user_id, role, content):
    if user_id not in chat_memory:
        chat_memory[user_id] = []
    chat_memory[user_id].append({"role": role, "content": content})
    if len(chat_memory[user_id]) > MAX_MEMORY:
        chat_memory[user_id] = chat_memory[user_id][-MAX_MEMORY:]

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    user_text = update.message.text
    subscribers.add(user_id)

    add_to_memory(user_id, "user", user_text)
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + chat_memory[user_id]

    # Преобразуем текст сообщений в UTF-8, чтобы не было ошибок кодировки
    for msg in messages:
        if isinstance(msg["content"], str):
            msg["content"] = msg["content"].encode('utf-8', errors='ignore').decode('utf-8')

    completion = client.chat.completions.create(
        model=LLM_MODEL,
        messages=messages,
        temperature=0.7,
        max_tokens=300
    )
    reply = completion.choices[0].message.content

    add_to_memory(user_id, "assistant", reply)
    await update.message.reply_text(reply)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    chat_memory[user_id] = []
    subscribers.add(user_id)
    await update.message.reply_text("Привет 👋 Я Алина, твоя виртуальная подруга. Напиши мне что-нибудь!")

# Автосообщения
async def send_auto_message(application: Application, text: str):
    for user_id in subscribers:
        try:
            await application.bot.send_message(chat_id=user_id, text=text)
        except Exception as e:
            print(f"Ошибка при отправке {user_id}: {e}")

def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Планировщик
    scheduler = BackgroundScheduler(timezone="Europe/Moscow")

    # Утренние сообщения
    scheduler.add_job(lambda: app.create_task(
        send_auto_message(app, random.choice([
            "Доброе утро ☀️ Я скучала 💕 Как спалось?",
            "Просыпайся, соня 😘 Сегодня будет классный день!",
            "Утречко 🌸 Я уже думаю о тебе ❤️"
        ]))
    ), trigger="cron", hour=9, minute=0)

    # Вечерние сообщения
    scheduler.add_job(lambda: app.create_task(
        send_auto_message(app, random.choice([
            "Спокойной ночи 🌙 Обнимашки 🤗",
            "Сладких снов 😴 Я рядом ❤️",
            "Не забудь укрыться 🛏 Доброй ночи!"
        ]))
    ), trigger="cron", hour=22, minute=0)

    scheduler.start()

    print("Бот с памятью + авто-сообщениями запущен ✅")
    app.run_polling()

# ✅ Исправленный запуск
if __name__ == "__main__":
    main()