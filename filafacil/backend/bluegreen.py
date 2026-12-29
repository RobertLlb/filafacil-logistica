"""Simulação de deploy local: valida, troca tráfego lógico e reverte se necessário."""
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from .api import create_app

def simular():
    # Dois ambientes usam o mesmo banco temporário; nenhum socket externo.
    with TemporaryDirectory() as pasta, ExitStack() as stack:
        db="sqlite:///"+str(Path(pasta)/"simulacao.db")
        ativos={}
        for cor,versao in (("blue","1.0.0"),("green","1.1.0")):
            ativos[cor]=stack.enter_context(TestClient(create_app(db,ambiente=cor,versao=versao)))
        ativo="blue"
        eventos=[{"evento":"inicio","ativo":ativo}]
        def trocar(alvo, simular_falha=False):
            nonlocal ativo
            resposta=ativos[alvo].get("/health")
            if simular_falha or resposta.status_code!=200 or resposta.json().get("banco")!="ok":
                eventos.append({"evento":"rollback","ativo":ativo,"alvo_rejeitado":alvo})
                return False
            ativo=alvo
            eventos.append({"evento":"troca","ativo":ativo})
            return True
        trocar("green")
        trocar("blue",simular_falha=True)
        trocar("blue")
        return eventos

if __name__=="__main__":
    import json
    print(json.dumps(simular(),ensure_ascii=False,indent=2))
