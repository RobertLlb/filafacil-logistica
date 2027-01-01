"""Diagnóstico da conexão Gemini. Consulta somente metadados; não gera tokens.

Uso: python -m filafacil.ai.gemini_check
A credencial é lida em memória e usada exclusivamente no cabeçalho HTTPS.
Não imprime chave, URL com segredo, conteúdo de respostas brutas ou dados de clientes.
"""
import json
import os
from time import perf_counter
from dotenv import dotenv_values
import requests
from filafacil.config import PROJECT_ROOT

CATALOGO = "https://generativelanguage.googleapis.com/v1beta/models"
MODELOS = ("models/gemini-2.5-flash","models/gemini-embedding-001",
           "models/gemini-3.5-flash-lite","models/gemini-3.5-flash",
           "models/gemini-3.8-flash")


def consultar(chave, get=requests.get):
    """Autenticação e compatibilidade por catálogo não comprovam cota de inferência."""
    if not chave:
        return {"chave_configurada":False,"autenticado":False,"status":"chave_ausente"}
    inicio=perf_counter()
    try:
        resp=get(CATALOGO, params={"pageSize":100},
                 headers={"x-goog-api-key":chave}, timeout=12, allow_redirects=False)
        resultado={"chave_configurada":True,"autenticado":resp.status_code==200,
                   "http":resp.status_code,"latencia_ms":round((perf_counter()-inicio)*1000),
                   "inferencia_real_testada":False,"nivel_cobranca_confirmado":False}
        if resp.status_code==200:
            d=resp.json();catalogo=d.get("models",[])
            resultado.update({"modelos_retornados":len(catalogo),
                              "mais_paginas":bool(d.get("nextPageToken")),
                              "modelos_relevantes":{m["name"]:m.get("supportedGenerationMethods",[])
                                  for m in catalogo if m.get("name") in MODELOS}})
        return resultado
    except Exception as e:
        return {"chave_configurada":True,"autenticado":False,"status":type(e).__name__,
                "inferencia_real_testada":False,"nivel_cobranca_confirmado":False}


def main():
    chave=os.getenv("GEMINI_API_KEY")
    if not chave:
        chave=dotenv_values(PROJECT_ROOT/".env").get("GEMINI_API_KEY")
    dados=consultar(chave)
    print(json.dumps(dados,ensure_ascii=False,indent=2))
    return 0 if dados.get("autenticado") else 1


if __name__=="__main__":raise SystemExit(main())
