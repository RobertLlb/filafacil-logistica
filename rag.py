import os
import re

from assistente import perguntar_ia

PASTA_DOCUMENTOS = "documentos"


def carregar_trechos():
    trechos = []
    for nome_arquivo in os.listdir(PASTA_DOCUMENTOS):
        if nome_arquivo.endswith(".txt"):
            caminho = os.path.join(PASTA_DOCUMENTOS, nome_arquivo)
            with open(caminho, encoding="utf-8") as arquivo:
                texto = arquivo.read()
            for paragrafo in texto.split("\n\n"):
                if paragrafo.strip():
                    trechos.append({"fonte": nome_arquivo, "texto": paragrafo.strip()})
    return trechos


def pontuar(pergunta, texto):
    palavras_pergunta = set(re.findall(r"\w+", pergunta.lower()))
    palavras_texto = set(re.findall(r"\w+", texto.lower()))
    return len(palavras_pergunta & palavras_texto)


def buscar_trechos(pergunta, limite=3):
    trechos = carregar_trechos()
    ordenados = sorted(
        trechos, key=lambda trecho: pontuar(pergunta, trecho["texto"]), reverse=True
    )
    return [trecho for trecho in ordenados[:limite] if pontuar(pergunta, trecho["texto"]) > 0]


def responder_com_documentos(pergunta):
    trechos = buscar_trechos(pergunta)
    if len(trechos) == 0:
        return {"resposta": "Não encontrei isso nos documentos.", "fontes": []}

    contexto = "\n\n".join(
        f"[Fonte: {trecho['fonte']}]\n{trecho['texto']}" for trecho in trechos
    )
    resposta = perguntar_ia(pergunta, contexto)
    fontes = sorted({trecho["fonte"] for trecho in trechos})
    return {"resposta": resposta, "fontes": fontes}