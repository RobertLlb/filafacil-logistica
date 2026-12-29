"""App demonstrável em PaaS sem carregar SQLite, .env ou dados de clientes."""
import os
from fastapi import FastAPI
from .relatorio import relatorio_sintetico

app = FastAPI(title="FilaFácil - Cloud Fundamentals (demo sintético)")


@app.get("/health")
def health():
    # Informações operacionais não sensíveis, sem credenciais ou paths privados.
    return {"status": "ok", "modo": "demonstracao_sintetica",
            "versao": "1.0", "regiao": os.getenv("FILAFACIL_CLOUD_REGION", "local")}


@app.get("/relatorio-exemplo")
def relatorio():
    return relatorio_sintetico()
