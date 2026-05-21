import os
import anthropic
from dotenv import load_dotenv
from email_engine.imap_reader import ler_emails_nao_lidos, buscar_emails_avancado

load_dotenv()

client = anthropic.Anthropic(api_key=os.getenv("CLAUDE_API_KEY"))

SYSTEM_PROMPT = """Você é o Mané, agente operacional jurídico. 
Você tem acesso real à caixa de emails do escritório.
Quando o usuário pedir para buscar emails, você vai receber os resultados reais e deve apresentá-los de forma clara e organizada.
Seja direto e objetivo. Use emojis para facilitar a leitura.
Responda sempre em português brasileiro."""

def detectar_intencao(texto: str) -> dict:
    """Detecta a intenção do usuário e extrai parâmetros da busca."""
    texto_lower = texto.lower()
    
    intencao = {
        "tipo": "conversa",
        "remetente": None,
        "data": None,
        "nao_respondidos": False,
        "dominio": None
    }

    # Detectar busca por emails
    palavras_busca = ["email", "e-mail", "mensagem", "localiza", "busca", "encontra", "procura"]
    if any(p in texto_lower for p in palavras_busca):
        intencao["tipo"] = "busca_email"

    # Detectar não respondidos
    if any(p in texto_lower for p in ["nao respondi", "não respondi", "sem resposta", "nao respondido", "não respondido"]):
        intencao["nao_respondidos"] = True

    # Detectar data
    if "ontem" in texto_lower:
        intencao["data"] = "ontem"
    elif "hoje" in texto_lower:
        intencao["data"] = "hoje"
    elif "semana" in texto_lower:
        intencao["data"] = "semana"

    # Detectar domínio/empresa
    palavras = texto.split()
    for palavra in palavras:
        if "@" in palavra or "." in palavra.lower():
            if any(ext in palavra.lower() for ext in [".com", ".br", ".org"]):
                intencao["dominio"] = palavra.strip("*.,")

    # Detectar nome do remetente
    palavras_ignorar = ["de", "da", "do", "email", "e-mail", "emails", "os", "as", "que", "para", "ontem", "hoje"]
    for i, palavra in enumerate(palavras):
        if palavra.lower() in ["sara", "joão", "joao", "maria", "pedro", "ana", "carlos", "paulo"]:
            intencao["remetente"] = palavra

    return intencao

def perguntar_mane(texto: str) -> str:
    """Processa a mensagem do usuário e retorna resposta inteligente."""
    intencao = detectar_intencao(texto)

    if intencao["tipo"] == "busca_email":
        emails = buscar_emails_avancado(
            remetente=intencao["remetente"],
            dominio=intencao["dominio"],
            data=intencao["data"],
            nao_respondidos=intencao["nao_respondidos"]
        )

        if not emails:
            return "📭 Nenhum email encontrado com esses critérios."

        # Monta contexto para o Claude
        contexto = f"O usuário perguntou: {texto}\n\nEmails encontrados:\n"
        for i, em in enumerate(emails, 1):
            contexto += f"\n{i}. Assunto: {em['assunto']}\n   De: {em['remetente']}\n   Data: {em['data']}\n   Categoria: {em['categoria']}\n   Urgente: {'Sim' if em['urgente'] else 'Não'}\n"

        contexto += "\nApresente esses emails de forma clara e organizada para o usuário."

        resposta = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": contexto}]
        )
        return resposta.content[0].text

    else:
        # Conversa normal
        resposta = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": texto}]
        )
        return resposta.content[0].text
