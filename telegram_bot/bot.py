import os
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
from dotenv import load_dotenv
from agente.claude_client import perguntar_mane
from email_engine.imap_reader import ler_emails_nao_lidos
from email_engine.smtp_sender import enviar_email, registrar_log

load_dotenv()

CHAT_ID_AUTORIZADO = int(os.getenv("TELEGRAM_CHAT_ID", 0))

def verificar_acesso(update: Update) -> bool:
    return update.effective_chat.id == CHAT_ID_AUTORIZADO

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not verificar_acesso(update):
        return
    await update.message.reply_text("👋 Olá! Eu sou o *Mané*, seu agente operacional jurídico.\n\nDigite /ajuda para ver todos os comandos disponíveis.", parse_mode="Markdown")

async def cmd_ajuda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not verificar_acesso(update):
        return
    texto = "📋 *Comandos disponíveis:*\n\n/emails — lista emails não lidos\n/urgentes — mostra emails urgentes\n/prazos — lista prazos detectados\n/pendencias — lista demandas em aberto\n/relatorio — relatório operacional do dia\n/ajuda — mostra esta mensagem"
    await update.message.reply_text(texto, parse_mode="Markdown")

async def cmd_emails(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not verificar_acesso(update):
        return
    await update.message.reply_text("📬 Buscando emails não lidos...")
    emails = ler_emails_nao_lidos(limite=10)
    if not emails:
        await update.message.reply_text("✅ Nenhum email não lido no momento.")
        return
    for i, em in enumerate(emails, 1):
        urgente = "⚠️ URGENTE\n" if em["urgente"] else ""
        anexos = f"\n📎 Anexos: {', '.join(em['anexos'])}" if em["anexos"] else ""
        texto = f"{urgente}*{i}. {em['assunto']}*\n👤 {em['remetente']}\n📅 {em['data']}\n🏷️ {em['categoria']}{anexos}"
        await update.message.reply_text(texto, parse_mode="Markdown")

async def cmd_urgentes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not verificar_acesso(update):
        return
    await update.message.reply_text("🔍 Buscando emails urgentes...")
    emails = ler_emails_nao_lidos(limite=20)
    urgentes = [e for e in emails if e["urgente"]]
    if not urgentes:
        await update.message.reply_text("✅ Nenhum email urgente no momento.")
        return
    for i, em in enumerate(urgentes, 1):
        texto = f"⚠️ *URGENTE {i}*\n*{em['assunto']}*\n👤 {em['remetente']}\n📅 {em['data']}\n🏷️ {em['categoria']}"
        await update.message.reply_text(texto, parse_mode="Markdown")

async def cmd_relatorio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not verificar_acesso(update):
        return
    await update.message.reply_text("📊 Gerando relatório operacional...")
    emails = ler_emails_nao_lidos(limite=20)
    total = len(emails)
    urgentes = sum(1 for e in emails if e["urgente"])
    categorias = {}
    for e in emails:
        categorias[e["categoria"]] = categorias.get(e["categoria"], 0) + 1
    cats_texto = "\n".join([f"  • {k}: {v}" for k, v in categorias.items()])
    texto = f"📊 *Relatório Operacional*\n\n📬 Total não lidos: {total}\n⚠️ Urgentes: {urgentes}\n\n🏷️ *Por categoria:*\n{cats_texto if cats_texto else '  Nenhum email'}"
    await update.message.reply_text(texto, parse_mode="Markdown")

async def mensagem_livre(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not verificar_acesso(update):
        return
    texto = update.message.text
    await update.message.reply_text("🤔 Consultando o Mané...")
    resposta = perguntar_mane(texto)
    await update.message.reply_text(resposta)

def iniciar_bot():
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    app = ApplicationBuilder().token(token).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("ajuda", cmd_ajuda))
    app.add_handler(CommandHandler("emails", cmd_emails))
    app.add_handler(CommandHandler("urgentes", cmd_urgentes))
    app.add_handler(CommandHandler("relatorio", cmd_relatorio))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, mensagem_livre))
    registrar_log("BOT INICIADO")
    print("✅ Mané iniciado e aguardando comandos...")
    app.run_polling()
