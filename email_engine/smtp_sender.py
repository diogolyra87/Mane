import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

def enviar_email(destinatario: str, assunto: str, corpo: str) -> bool:
    """Envia email via SMTP com confirmação."""
    try:
        msg = MIMEMultipart()
        msg["From"] = os.getenv("SMTP_USER")
        msg["To"] = destinatario
        msg["Subject"] = assunto
        msg.attach(MIMEText(corpo, "plain", "utf-8"))
        
        with smtplib.SMTP(os.getenv("SMTP_HOST"), int(os.getenv("SMTP_PORT", 587))) as server:
            server.starttls()
            server.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASS"))
            server.sendmail(os.getenv("SMTP_USER"), destinatario, msg.as_string())
        
        registrar_log(f"EMAIL ENVIADO | Para: {destinatario} | Assunto: {assunto}")
        return True
    except Exception as e:
        registrar_log(f"ERRO ENVIO EMAIL | {str(e)}")
        return False

def registrar_log(mensagem: str):
    """Registra ação no log de auditoria."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(r"C:\Mane\logs\auditoria.log", "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] {mensagem}\n")
