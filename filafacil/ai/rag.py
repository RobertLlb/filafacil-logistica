"""RAG: corpus operacional isolado de material acadêmico privado."""
import os
from pathlib import Path
from filafacil.config import PROJECT_ROOT
import re
import math
from pypdf import PdfReader



from filafacil.ai.assistente import gerar_embedding, perguntar_ia

PASTA_DOCUMENTOS = PROJECT_ROOT / "documentos"
PASTA_DOCS = PROJECT_ROOT / "docs"


def carregar_trechos(corpus="todos"):
    """Separa materiais acadêmicos de manuais operacionais."""
    pastas = {"todos": (PASTA_DOCUMENTOS, PASTA_DOCS),
              "operacional": (PASTA_DOCUMENTOS,), "academico": (PASTA_DOCS,)}
    if corpus not in pastas:
        raise ValueError("Corpus inválido.")
    trechos = []
    for pasta in pastas[corpus]:
        if not os.path.isdir(pasta):
            continue
        for caminho in sorted(Path(pasta).rglob("*")):
            if not caminho.is_file():
                continue
            nome_arquivo = caminho.relative_to(pasta).as_posix()
            if nome_arquivo.lower().endswith(".txt"):
                with open(caminho, encoding="utf-8") as arquivo:
                    paginas = [arquivo.read()]
            elif nome_arquivo.lower().endswith(".pdf"):
                paginas = [(pagina.extract_text() or "") for pagina in PdfReader(caminho).pages]
            else:
                continue
            for numero, texto in enumerate(paginas, 1):
                for paragrafo in texto.split("\n\n"):
                    if paragrafo.strip():
                        fonte = f"{nome_arquivo} (p. {numero})" if nome_arquivo.lower().endswith(".pdf") else nome_arquivo
                        trechos.append({"fonte": fonte, "texto": paragrafo.strip()})
    return trechos


def pontuar(pergunta, texto):
    palavras_pergunta = set(re.findall(r"\w+", pergunta.lower()))
    palavras_texto = set(re.findall(r"\w+", texto.lower()))
    return len(palavras_pergunta & palavras_texto)


def buscar_trechos(pergunta, limite=3, corpus="operacional"):
    """Busca textual local; acadêmico pode ser consultado sem enviar PDFs ao modelo."""
    trechos = carregar_trechos(corpus)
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
    try:
        resposta = perguntar_ia(pergunta, contexto)
    except Exception:
        # Fallback conservador: mostrar apenas as fontes recuperadas, sem inventar.
        resposta = "Modelo indisponível. Trechos locais encontrados:\n" + contexto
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
        candidatos = []
        # Conteúdo acadêmico fica local, e o cache só é publicado após concluir.
        for trecho in carregar_trechos("operacional"):
            trecho["embedding"] = gerar_embedding(trecho["texto"])
            candidatos.append(trecho)
        _cache_trechos = candidatos
    return _cache_trechos


def buscar_trechos_semantico(pergunta, limite=3, minimo=0.55):
    vetor_pergunta = gerar_embedding(pergunta)
    pontuados = []
    for trecho in trechos_com_embedding():
        nota = similaridade(vetor_pergunta, trecho["embedding"])
        pontuados.append((nota, trecho))
    pontuados.sort(key=lambda item: item[0], reverse=True)
    return [trecho for nota, trecho in pontuados[:limite] if nota >= minimo]
