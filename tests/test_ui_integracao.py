"""Testes da fachada local, banco temporário e modelos simulados."""
from pathlib import Path
import json
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from filafacil.persistence.models import Base
from filafacil.persistence import repository
from filafacil.backend.storage import StorageLocal
from filafacil.ui.app import create_app

@pytest.fixture
def client(monkeypatch,tmp_path):
    motor=create_engine("sqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
    Base.metadata.create_all(motor)
    monkeypatch.setattr(repository,"Session",sessionmaker(bind=motor))
    with TestClient(create_app("sqlite://",StorageLocal(tmp_path/"anexos"))) as web:
        yield web
    motor.dispose()

def test_coletas_crud_e_filtros(client):
    item={"nome_cliente":"Cliente fictício","endereco":"Rua Teste","quantidade_pacotes":2,"prioridade":"alta"}
    r=client.post("/ui/coletas",json=item)
    assert r.status_code==201,r.text
    cid=r.json()["id"]
    assert client.get("/ui/resumo").json()["total_pacotes"]==2
    assert len(client.get("/ui/coletas?prioridade=alta").json())==1
    assert client.get("/ui/coletas?prioridade=baixa").json()==[]
    assert client.patch(f"/ui/coletas/{cid}/status",json={"status":"coletada"}).json()["status"]=="coletada"
    assert client.delete(f"/ui/coletas/{cid}").json()["ok"]
    assert client.get("/ui/coletas").json()==[]
    assert client.delete(f"/ui/coletas/{cid}").status_code==404

def test_backend_montado_lifespan(client):
    assert client.get("/backend/health").json()["banco"]=="ok"
    entrada={"transportadora":"Demo","placa":"ABC1D23","doca":"D01","data":"2027-01-01","inicio":"08:00","fim":"09:00"}
    a=client.post("/backend/agendamentos",json=entrada)
    assert a.status_code==201,a.text
    assert len(client.get("/backend/agendamentos").json())==1
    assert client.get("/backend/api/v2/janelas").status_code==200

def test_manifestos_json_csv(client):
    item={"pacote":"P1","rota":"R1","veiculo":"V1","responsavel":"Teste","status":"pendente"}
    r=client.post("/ui/manifestos",json={"formato":"json","conteudo":json.dumps([item])})
    assert r.status_code==200,r.text
    assert r.json()["status"]=="aprovado"
    erro=client.post("/ui/manifestos",json={"formato":"csv","conteudo":"pacote,rota,veiculo,responsavel,status\nP1,,V1,Teste,pendente"})
    assert erro.status_code==200 and erro.json()["status"]=="reprovado"

def test_ia_mock_e_evidencias(client):
    r=client.post("/ui/ia/triagem",json={"mensagem":"Entrega PED-123, Cliente: Fictício."})
    assert r.status_code==200,r.text
    assert r.json()["triagem"]["codigo"]=="PED-123"
    r=client.post("/ui/ia/prompts",json={"tarefa":"resposta_interna","historico":["Entrega; código: FIC-01"]})
    assert r.status_code==200 and r.json()["validacao"]["aprovado"]
    e=client.get("/ui/evidencias").json()
    assert "modulos" in e and "gemini" in e
    assert "chave" not in e["gemini"]
    assert client.get("/docs-local/00-ESTRUTURA-E-REQUISITOS.md").status_code==200

def test_origem_e_host(client):
    item={"nome_cliente":"Teste","endereco":"Rua Teste","quantidade_pacotes":2,"prioridade":"alta"}
    assert client.post("/ui/coletas",json=item,headers={"Origin":"https://malicioso.invalid"}).status_code==403
    assert client.get("/health",headers={"Host":"malicioso.invalid"}).status_code==400
    assert client.get("/health").json()["modo"]=="local"


def test_interface_estatica_e_cenario(client):
    pagina=client.get("/")
    assert pagina.status_code==200
    for item in ("view-patio","scene-detail","view-coletas","view-docas","view-janelas","view-manifestos","view-ia","view-docs"):
        assert item in pagina.text
    for recurso in ("style.css","scene.css","scene.js","app.js"):
        assert client.get("/static/"+recurso).status_code==200
    assert "FilaScene" in client.get("/static/scene.js").text

def test_arquivos_privados_nao_sao_servidos(client):
    assert client.get("/.env").status_code==404
    assert client.get("/filafacil.db").status_code==404
    assert client.get("/static/.env").status_code==404

def test_mapa_e_apresentacao_incluidos(client):
    pagina=client.get("/?view=mapa")
    assert pagina.status_code==200
    assert 'id="view-mapa"' in pagina.text
    for recurso in ("geo-map.css","geo-map.js","presentation.css","presentation.js"):
        assert client.get("/static/"+recurso).status_code==200
    assert client.get("/ui/mapa").json()["total"]==0
