"""Integração Gemini existente. Laboratórios acadêmicos usam mocks, não este cliente."""
import os

from dotenv import load_dotenv
from google import genai

from filafacil.config import PROJECT_ROOT

cliente = None


def get_cliente():
    """Inicializa o provedor somente quando solicitado, sem exigir chave no boot."""
    global cliente
    if cliente is None:
        load_dotenv(PROJECT_ROOT / ".env")
        chave = os.getenv("GEMINI_API_KEY")
        if not chave:
            raise RuntimeError("Gemini não configurado; use os laboratórios offline.")
        cliente = genai.Client(api_key=chave)
    return cliente


def perguntar_ia(pergunta, contexto):
    prompt = (
        "Você é o assistente operacional da FilaFácil Logística. "
        "Responda em português, de forma curta e direta, usando apenas os dados abaixo. "
        "Se a resposta não estiver nos dados, diga que não encontrou.\n\n"
        f"Dados das coletas:\n{contexto}\n\n"
        f"Pergunta: {pergunta}"
    )
    resposta = get_cliente().models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    return resposta.text

def gerar_embedding(texto):

    resultado = get_cliente().models.embed_content(

        model="gemini-embedding-001",

        contents=texto,

    )

    return resultado.embeddings[0].values
