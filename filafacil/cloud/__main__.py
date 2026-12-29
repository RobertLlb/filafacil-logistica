"""CLI local: gera relatório e simula storage; nuvem exige escolha explícita pelo operador."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
from .relatorio import salvar_relatorio
from .storage import StorageLocal, StorageS3
from filafacil.config import PROJECT_ROOT


def main():
    parser = argparse.ArgumentParser(description="Laboratório Cloud Fundamentals.")
    parser.add_argument("--diretorio", type=Path, default=PROJECT_ROOT / "runtime" / "cloud-demo")
    parser.add_argument("--enviar-sintetico", action="store_true",
                        help="Usa S3 configurado conscientemente; pode ter custo.")
    args = parser.parse_args()
    try:
        storage = StorageS3.do_ambiente() if args.enviar_sintetico else StorageLocal(args.diretorio)
        print(json.dumps(asdict(salvar_relatorio(storage)), ensure_ascii=False, indent=2))
        return 0
    except Exception as erro:
        # Não imprimir payload, URL assinada, chave ou stack trace com credenciais.
        print(f"Não foi possível salvar o relatório ({type(erro).__name__}).")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
