import imaplib
import email
import os
from email.header import decode_header
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

CATEGORIAS = {
    "JUCERJA": ["jucerja", "junta comercial"],
    "Receita Federal": ["receita federal", "cnpj", "cpf", "simples nacional", "mei"],
    "OAB": ["oab", "ordem dos advogados"],
    "Contratos": ["contrato", "acordo", "instrumento"],
    "Alteracoes Contratuais": ["alteracao contratual", "aditivo"],
    "Notificacoes": ["notificacao", "notificar"],
    "Clientes": ["cliente", "proposta", "orcamento"],
    "Societario": ["societario", "socio", "empresa"],
    "Fiscal": ["fiscal", "imposto", "tributo", "nfe", "nota fiscal"],
    "Administrativo": ["administrativo", "interno", "reuniao"],
    "Alvaras": ["alvara", "licenca"],
    "Registros": ["registro", "certidao"],
    "Protocolos": ["protocolo", "protocolado"],
    "Exigencias": ["exigencia", "pendencia"],
    "Intimacoes": ["intimacao", "citacao", "judicial"]
}

PALAVRAS_URGENCIA = [
    "urgente", "prazo", "vencimento", "vence", "hoje", "amanha",
    "imediato", "imediatamente", "atencao", "importante",
    "intimacao", "citacao", "exigencia", "multa", "penalidade"
]

def conectar_imap():
    mail = imaplib.IMAP4_SSL(os.getenv("IMAP_HOST"), int(os.getenv("IMAP_PORT", 993)))
    mail.login(os.getenv("IMAP_USER"), os.getenv("IMAP_PASS"))
    return mail

def decodificar_header(header):
    decoded = decode_header(header)
    parts = []
    for part, encoding in decoded:
        if isinstance(part, bytes):
            parts.append(part.decode(encoding or "utf-8", errors="ignore"))
        else:
            parts.append(part)
    return " ".join(parts)

def classificar_email(assunto, corpo):
    texto = (assunto + " " + corpo).lower()
    for categoria, palavras in CATEGORIAS.items():
        for palavra in palavras:
            if palavra in texto:
                return categoria
    return "Outros"

def detectar_urgencia(assunto, corpo):
    texto = (assunto + " " + corpo).lower()
    return any(palavra in texto for palavra in PALAVRAS_URGENCIA)

def processar_mensagem(mail, email_id):
    _, dados = mail.fetch(email_id, "(RFC822)")
    msg = email.message_from_bytes(dados[0][1])
    assunto = decodificar_header(msg.get("Subject", "sem assunto"))
    remetente = decodificar_header(msg.get("From", ""))
    data = msg.get("Date", "")
    corpo = ""
    anexos = []
    if msg.is_multipart():
        for parte in msg.walk():
            content_type = parte.get_content_type()
            disposition = str(parte.get("Content-Disposition", ""))
            if content_type == "text/plain" and "attachment" not in disposition:
                corpo = parte.get_payload(decode=True).decode("utf-8", errors="ignore")
            elif "attachment" in disposition:
                nome_arquivo = parte.get_filename()
                if nome_arquivo:
                    nome = decodificar_header(nome_arquivo)
                    anexos.append(nome)
    else:
        corpo = msg.get_payload(decode=True).decode("utf-8", errors="ignore")
    categoria = classificar_email(assunto, corpo)
    urgente = detectar_urgencia(assunto, corpo)
    return {
        "id": email_id.decode(),
        "assunto": assunto,
        "remetente": remetente,
        "data": data,
        "corpo": corpo[:2000],
        "categoria": categoria,
        "urgente": urgente,
        "anexos": anexos
    }

def ler_emails_nao_lidos(limite=20):
    emails = []
    try:
        mail = conectar_imap()
        mail.select("INBOX")
        _, mensagens = mail.search(None, "UNSEEN")
        ids = mensagens[0].split()[-limite:]
        for email_id in reversed(ids):
            emails.append(processar_mensagem(mail, email_id))
        mail.logout()
    except Exception as e:
        print(f"Erro IMAP: {e}")
    return emails

def buscar_emails_avancado(remetente=None, dominio=None, data=None, nao_respondidos=False, limite=50):
    emails = []
    try:
        mail = conectar_imap()
        mail.select("INBOX")

        criterios = []

        if dominio:
            criterios.append('FROM "' + dominio + '"')
        elif remetente:
            criterios.append('FROM "' + remetente + '"')

        if data == "ontem":
            ontem = (datetime.now() - timedelta(days=1)).strftime("%d-%b-%Y")
            criterios.append("ON " + ontem)
        elif data == "hoje":
            hoje = datetime.now().strftime("%d-%b-%Y")
            criterios.append("ON " + hoje)
        elif data == "semana":
            semana = (datetime.now() - timedelta(days=7)).strftime("%d-%b-%Y")
            criterios.append("SINCE " + semana)

        criterio_final = " ".join(criterios) if criterios else "ALL"

        _, mensagens = mail.search(None, criterio_final)
        ids = mensagens[0].split()[-limite:]

        for email_id in reversed(ids):
            em = processar_mensagem(mail, email_id)

            if remetente and remetente.lower() not in em["remetente"].lower():
                if dominio and dominio.lower() not in em["remetente"].lower():
                    continue

            if nao_respondidos:
                mail.select('"Sent"')
                _, enviados = mail.search(None, 'SUBJECT "' + em["assunto"] + '"')
                if enviados[0].split():
                    mail.select("INBOX")
                    continue
                mail.select("INBOX")

            emails.append(em)

        mail.logout()
    except Exception as e:
        print(f"Erro busca avancada: {e}")
    return emails
