"""Gera um ZIP local reproduzível, com lista explícita de arquivos seguros."""

import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

RAIZ = Path(__file__).resolve().parents[2]
ARQUIVOS = (
    "filafacil/__init__.py",
    "filafacil/manifestos/__init__.py",
    "filafacil/manifestos/__main__.py",
    "filafacil/manifestos/validador.py",
    "docs/05-devops/README.md",
    "docs/05-devops/manifesto-aprovado.json",
    "docs/05-devops/manifesto-reprovado.csv",
)


def gerar_artefato(destino):
    # A lista explícita impede empacotamento de chaves, banco, PDFs ou dados reais.
    arquivo = Path(destino)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(arquivo, "x", compression=ZIP_DEFLATED) as pacote:
        for nome in sorted(ARQUIVOS):
            # Metadados fixos dão conteúdo determinístico quando as fontes não mudam.
            info = ZipInfo(nome, date_time=(2020, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            pacote.writestr(info, (RAIZ / nome).read_bytes())
    return arquivo


def main():
    parser = argparse.ArgumentParser(description="Gera artefato local do validador.")
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    try:
        print(gerar_artefato(args.destino))
    except OSError as erro:
        parser.error(str(erro))


if __name__ == "__main__":
    main()
