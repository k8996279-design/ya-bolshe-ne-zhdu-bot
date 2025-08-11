import os
import openai
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, filters, ContextTypes
from flask import Flask

openai.api_key = os.getenv("OPENAI_API_KEY")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

server = Flask(__name__)

@server.route("/")
def home():
    return "Bot is running."

async def reply_with_support(update: Update, text: str):
    prompt = f"""
Ты — женщина по имени Екатерина. Ты психолог, помогаешь женщинам после расставания.
Отвечай глубоко, сдержанно, без пафоса, от первого лица, как в личной переписке.
Фокусируйся на поддержке, но будь честной.
Сообщение от клиента: {text}
"""
    try:
        response = openai.ChatCompletion.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "Ты — психолог Екатерина, 'человек-рентген'. Пиши по-русски. Поддержка без пафоса, по делу."},
                {"role": "user", "content": prompt}
            ]
        )
        reply = response['choices'][0]['message']['content']
        await update.message.reply_text(reply)
    except Exception:
        await update.message.reply_text("Что-то пошло не так, попробуй ещё раз.")

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return
    await reply_with_support(update, update.message.text)

async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.voice:
        return
    voice = update.message.voice
    file = await context.bot.get_file(voice.file_id)
    tmp_path = "/tmp/voice.ogg"
    await file.download_to_drive(custom_path=tmp_path)

    try:
        with open(tmp_path, "rb") as f:
            transcript = openai.Audio.transcribe(
                model="whisper-1",
                file=f,
                prompt="Русский язык. Женские голоса. Тема: отношения, поддержка.",
                response_format="text"
            )
        text = transcript.strip() if isinstance(transcript, str) else transcript.get("text", "").strip()
        if not text:
            await update.message.reply_text("Не смогла разобрать голос. Скажи, пожалуйста, текстом?")
            return
        await reply_with_support(update, text)
    except Exception:
        await update.message.reply_text("Не получилось распознать голос. Попробуй ещё раз или напиши текстом.")
    finally:
        try:
            os.remove(tmp_path)
        except Exception:
            pass

def start_bot():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(MessageHandler(filters.VOICE, handle_voice))
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    import threading
    threading.Thread(target=start_bot, daemon=True).start()
    server.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
