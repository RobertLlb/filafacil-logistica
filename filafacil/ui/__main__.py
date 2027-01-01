"""Inicializador local do FilaFácil: reaproveita servidor, abre o navegador."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.request import urlopen
import webbrowser
from filafacil.config import PROJECT_ROOT


def verifica(porta):
    try:
        with urlopen(f"http://127.0.0.1:{porta}/health",timeout=1) as r:
            d=json.load(r)
            return d.get("modo")=="local" and d.get("gemini_inferencia")=="desativada"
    except Exception:
        return False


def main():
    p=argparse.ArgumentParser(description="Central logística FilaFácil")
    p.add_argument("--porta",type=int,default=41876)
    p.add_argument("--sem-abrir",action="store_true")
    a=p.parse_args()
    if not 1024<=a.porta<=65535:raise SystemExit("Porta inválida.")
    if not verifica(a.porta):
        # Nunca encerrar um serviço desconhecido na mesma porta.
        with socket.socket() as teste:
            try:teste.bind(("127.0.0.1",a.porta))
            except OSError:raise SystemExit("Porta ocupada por outro serviço.")
        logs=PROJECT_ROOT/"runtime"/"ui";logs.mkdir(parents=True,exist_ok=True)
        opts={}
        if os.name=="nt":opts["creationflags"]=subprocess.CREATE_NO_WINDOW|subprocess.DETACHED_PROCESS
        else:opts["start_new_session"]=True
        with (logs/"servidor.log").open("ab") as out, (logs/"erros.log").open("ab") as err:
            proc=subprocess.Popen([sys.executable,"-B","-m","uvicorn","filafacil.ui.app:create_app","--factory","--host","127.0.0.1","--port",str(a.porta),"--no-access-log"],cwd=PROJECT_ROOT,stdout=out,stderr=err,stdin=subprocess.DEVNULL,**opts)
        for _ in range(40):
            if verifica(a.porta):break
            if proc.poll() is not None:raise SystemExit("Servidor falhou. Consulte runtime/ui/erros.log.")
            time.sleep(.25)
        else:
            proc.terminate()
            raise SystemExit("Servidor não respondeu no prazo.")
    url=f"http://127.0.0.1:{a.porta}/"
    print("FilaFácil:",url)
    if not a.sem_abrir:webbrowser.open(url,new=2)


if __name__=="__main__":main()
