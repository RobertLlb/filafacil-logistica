"""Entrada local do validador de manifestos."""

import argparse
import csv
import json
import sys
from pathlib import Path

from .validador import carregar_manifesto, validar_manifesto


def main(argv=None):
    parser = argparse.ArgumentParser(description="Valida um manifesto de carga JSON/CSV.")
    parser.add_argument("arquivo", type=Path)
    parser.add_argument("--relatorio", type=Path, help="Caminho opcional do relatório JSON.")
    args = parser.parse_args(argv)
    try:
        if args.relatorio and args.relatorio.resolve() == args.arquivo.resolve():
            raise ValueError("O relatório não pode sobrescrever o manifesto.")
        relatorio = validar_manifesto(carregar_manifesto(args.arquivo))
        texto = json.dumps(relatorio, ensure_ascii=False, indent=2)
        print(texto)
        if args.relatorio:
            # Saída opcional solicitada pelo operador, sem alterar o manifesto de entrada.
            args.relatorio.write_text(texto + "\n", encoding="utf-8")
    except (OSError, ValueError, csv.Error) as erro:
        print(f"Erro de leitura ou escrita: {erro}", file=sys.stderr)
        return 2
    return 0 if relatorio["status"] == "aprovado" else 1


if __name__ == "__main__":
    raise SystemExit(main())
