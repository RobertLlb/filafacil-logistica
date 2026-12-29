"""Validação pura de manifestos: sem rede, banco ou frameworks."""

import csv
import json
from pathlib import Path

CAMPOS = ("pacote", "rota", "veiculo", "responsavel", "status")


def carregar_manifesto(caminho):
    """Lê uma lista JSON ou um CSV UTF-8 com cabeçalho."""
    arquivo = Path(caminho)
    with arquivo.open(encoding="utf-8-sig", newline="") as entrada:
        if arquivo.suffix.lower() == ".json":
            registros = json.load(entrada)
            if not isinstance(registros, list):
                raise ValueError("O JSON deve conter uma lista de registros.")
            return registros
        if arquivo.suffix.lower() == ".csv":
            leitor = csv.DictReader(entrada, strict=True)
            if leitor.fieldnames is None:
                raise ValueError("CSV sem cabeçalho.")
            if len(leitor.fieldnames) != len(set(leitor.fieldnames)):
                raise ValueError("CSV contém cabeçalhos duplicados.")
            faltantes = set(CAMPOS) - set(leitor.fieldnames)
            if faltantes:
                raise ValueError("Colunas obrigatórias ausentes: " + ", ".join(sorted(faltantes)))
            return list(leitor)
        raise ValueError("Use um arquivo .json ou .csv.")


def _texto(valor):
    # Identificadores e campos do manifesto são texto; outros tipos não são aceitos.
    return valor.strip() if isinstance(valor, str) else ""


def validar_manifesto(registros):
    """Produz um relatório com todos os problemas encontrados e status final."""
    erros = []
    vistos = {}

    def erro(linha, codigo, campo, mensagem):
        erros.append({"registro": linha, "codigo": codigo, "campo": campo, "mensagem": mensagem})

    if not registros:
        erro(None, "manifesto_vazio", None, "O manifesto não contém registros.")

    for linha, registro in enumerate(registros, 1):
        if not isinstance(registro, dict):
            erro(linha, "registro_invalido", None, "O registro deve ser um objeto.")
            continue

        # Um problema por campo obrigatório; rota, veículo e responsável têm código específico.
        for campo in CAMPOS:
            valor = registro.get(campo)
            if not _texto(valor):
                codigo = {
                    "rota": "rota_vazia",
                    "veiculo": "veiculo_ausente",
                    "responsavel": "responsavel_ausente",
                }.get(campo, "campo_obrigatorio")
                erro(linha, codigo, campo, f"Campo obrigatório vazio ou inválido: {campo}.")

        # Número excedente de colunas CSV não pode passar despercebido.
        if None in registro:
            erro(linha, "colunas_excedentes", None, "Há valores sem coluna correspondente.")

        pacote = _texto(registro.get("pacote"))
        chave = pacote.casefold()
        if pacote:
            if chave in vistos:
                erro(linha, "pacote_duplicado", "pacote",
                     f"Pacote duplicado; primeira ocorrência no registro {vistos[chave]}.")
            else:
                vistos[chave] = linha

    return {"total_registros": len(registros), "total_erros": len(erros),
            "erros": erros, "status": "reprovado" if erros else "aprovado"}
