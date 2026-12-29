"""Entrada isolada: python -m filafacil.fundamentos."""
import argparse
import asyncio
from pathlib import Path
from .controller import menu
from .integracao import CepMock, ViaCEP
from .repository import RepositorioJSON
from .service import ServicoColetas


def main():
    parser = argparse.ArgumentParser(description="FilaFácil acadêmica sem banco ou frameworks")
    parser.add_argument("--modo", choices=["basico", "intermediario"], default="basico")
    parser.add_argument("--arquivo", type=Path, default=None)
    parser.add_argument("--cep", choices=["mock", "viacep"], default="mock")
    args = parser.parse_args()
    # O arquivo acadêmico não é o banco oficial. Cada modo usa um JSON independente.
    caminho = args.arquivo or Path(__file__).resolve().parent / f"coletas-{args.modo}.json"
    if caminho.suffix.lower() != ".json":
        parser.error("O arquivo acadêmico deve possuir extensão .json.")
    servico = ServicoColetas(RepositorioJSON(caminho), ViaCEP() if args.cep == "viacep" else CepMock(),
                             intermediario=args.modo == "intermediario")
    asyncio.run(menu(servico))


if __name__ == "__main__":
    main()
