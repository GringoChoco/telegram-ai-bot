import os
import logging
from dotenv import load_dotenv
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters
from langchain_mistralai import ChatMistralAI
from langchain_core.messages import HumanMessage, SystemMessage

# 1. Setup & Keys
load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
MISTRAL_KEY = os.getenv("MISTRAL_API_KEY")

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# 2. LLM Initialisierung mit System-Anweisung für HTML
llm = ChatMistralAI(model="mistral-large-latest", mistral_api_key=MISTRAL_KEY)

# Ein System-Prompt zwingt das LLM, Telegram-kompatibles HTML zu nutzen
SYSTEM_INSTRUCTION = SystemMessage(content=(
    "Du bist ein hilfreicher Assistent. Antworte ausschließlich in Telegram-kompatiblem HTML. "
    "Nutze <b>...</b> für Fett, <i>...</i> für Kursiv und <pre>...</pre> für Code-Blöcke. "
    "Verwende keine Markdown-Symbole wie ** oder `. "
    "Halte die Struktur übersichtlich."
))

async def send_split_message(update: Update, text: str, placeholder=None):
    """Teilt Texte auf und nutzt HTML-Formatierung."""
    MAX = 4000
    
    if len(text) <= MAX and placeholder:
        try:
            await placeholder.edit_text(text, parse_mode=ParseMode.HTML)
            return
        except Exception:
            # Falls das HTML fehlerhaft war, senden wir es als Plain Text
            await placeholder.edit_text(text)
            return

    if placeholder:
        await placeholder.delete()
        
    for i in range(0, len(text), MAX):
        try:
            await update.message.reply_text(text[i:i+MAX], parse_mode=ParseMode.HTML)
        except Exception:
            await update.message.reply_text(text[i:i+MAX])

# 3. Die Funktion, die auf Nachrichten reagiert
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    print(f"User sagt: {user_text}")
    
    placeholder = await update.message.reply_text("Grüble nach... 🧠")

    try:
        # Wir übergeben die System-Anweisung + die User-Frage
        messages = [SYSTEM_INSTRUCTION, HumanMessage(content=user_text)]
        ai_response = llm.invoke(messages)
        
        await send_split_message(update, ai_response.content, placeholder)

    except Exception as e:
        print(f"❌ FEHLER: {e}")
        if placeholder:
            await placeholder.edit_text(f"Fehler: {e}")

if __name__ == '__main__':
    application = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    echo_handler = MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message)
    application.add_handler(echo_handler)
    
    print("Bot läuft... Drücke Strg+C zum Beenden.")
    application.run_polling()