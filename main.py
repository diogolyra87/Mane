import os
from dotenv import load_dotenv
from telegram_bot.bot import iniciar_bot

load_dotenv()

if __name__ == "__main__":
    print("🤖 Iniciando o Mané — Agente Operacional Jurídico...")
    print("📡 Conectando ao Telegram...")
    iniciar_bot()
