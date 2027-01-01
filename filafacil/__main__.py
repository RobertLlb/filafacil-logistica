"""Central de comandos do projeto FilaFácil. Cada modo mantém o escopo acadêmico."""
import argparse
import subprocess
import sys
from filafacil.config import PROJECT_ROOT

COMANDOS={
 "basico":["-m","filafacil.fundamentos","--modo","basico"],
 "intermediario":["-m","filafacil.fundamentos","--modo","intermediario"],
 "banco":["main.py"],
 "manifestos":["-m","filafacil.manifestos","docs/05-devops/manifesto-reprovado.csv"],
 "inferencia":["-m","filafacil.ai.inferencia","--avaliar"],
 "prompts":["-m","filafacil.ai.prompts"],
 "backend":["-m","uvicorn","filafacil.backend.api:create_app","--factory","--host","127.0.0.1","--port","8001"],
 "bluegreen":["-m","filafacil.backend.bluegreen"],
 "cloud":["-m","filafacil.cloud"],
 "interface":["-m","filafacil.ui"],
 "painel":["-m","filafacil.progresso","--abrir"],
 "testar":["-m","filafacil.progresso","--testar"]
}


def main():
    parser=argparse.ArgumentParser(description="Central FilaFácil: escolha um laboratório ou painel.")
    parser.add_argument("modo",nargs="?",choices=list(COMANDOS))
    a=parser.parse_args()
    if a.modo is None:
        print("FilaFácil Logística")
        for modo,cmd in COMANDOS.items():print(f"  {modo:16} python {' '.join(cmd)}")
        return 0
    return subprocess.call([sys.executable,*COMANDOS[a.modo]],cwd=PROJECT_ROOT)


if __name__=="__main__": raise SystemExit(main())
