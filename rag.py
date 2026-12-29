import os
import re
import math



from assistente import gerar_embedding, perguntar_ia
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
    try:
        trechos = buscar_trechos_semantico(pergunta)
    except Exception:
        trechos = buscar_trechos(pergunta)
    if len(trechos) == 0:
        return {"resposta": "Não encontrei isso nos documentos.", "fontes": []}
    contexto = "\n\n".join(
        f"[Fonte: {trecho['fonte']}]\n{trecho['texto']}" for trecho in trechos
    )
    resposta = perguntar_ia(pergunta, contexto)
    fontes = sorted({trecho["fonte"] for trecho in trechos})
    return {"resposta": resposta, "fontes": fontes}



def similaridade(vetor_a, vetor_b):
    produto = sum(a * b for a, b in zip(vetor_a, vetor_b))
    norma_a = math.sqrt(sum(a * a for a in vetor_a))
    norma_b = math.sqrt(sum(b * b for b in vetor_b))
    if norma_a == 0 or norma_b == 0:
        return 0
    return produto / (norma_a * norma_b)


_cache_trechos = None


def trechos_com_embedding():
    global _cache_trechos
    if _cache_trechos is None:
        _cache_trechos = []
        for trecho in carregar_trechos():
            trecho["embedding"] = gerar_embedding(trecho["texto"])
            _cache_trechos.append(trecho)
    return _cache_trechos


def buscar_trechos_semantico(pergunta, limite=3, minimo=0.55):
    vetor_pergunta = gerar_embedding(pergunta)
    pontuados = []
    for trecho in trechos_com_embedding():
        nota = similaridade(vetor_pergunta, trecho["embedding"])
        pontuados.append((nota, trecho))
    pontuados.sort(key=lambda item: item[0], reverse=True)
    return [trecho for nota, trecho in pontuados[:limite] if nota >= minimo]