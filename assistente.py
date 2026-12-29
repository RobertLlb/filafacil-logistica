import os

from dotenv import load_dotenv
from google import genai

load_dotenv()

cliente = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


def perguntar_ia(pergunta, contexto):
    prompt = (
        "Você é o assistente operacional da FilaFácil Logística. "
        "Responda em português, de forma curta e direta, usando apenas os dados abaixo. "
        "Se a resposta não estiver nos dados, diga que não encontrou.\n\n"
        f"Dados das coletas:\n{contexto}\n\n"
        f"Pergunta: {pergunta}"
    )
    resposta = cliente.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    return resposta.text

def gerar_embedding(texto):

    resultado = cliente.models.embed_content(

        model="gemini-embedding-001",

        contents=texto,

    )

    return resultado.embeddings[0].values