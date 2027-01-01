"""Mapa real: dados fictícios, SQLite isolado e nenhuma chamada externa."""
from datetime import datetime
from types import SimpleNamespace
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import pytest
from filafacil.persistence.models import Base
from filafacil.persistence import repository
from filafacil.backend.storage import StorageLocal
from filafacil.ui.app import create_app
from filafacil.ui.geo import Rotas, EntradaRota, Ponto, distancia_e_rumo

ROTA={"origem":{"lat":0,"lng":0},"destino":{"lat":0,"lng":1,"endereco":"Destino fictício"}}

@pytest.fixture
def client(monkeypatch,tmp_path):
    motor=create_engine("sqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
    Base.metadata.create_all(motor)
    monkeypatch.setattr(repository,"Session",sessionmaker(bind=motor))
    with TestClient(create_app("sqlite://",StorageLocal(tmp_path/"anexos"),geo_db=tmp_path/"rotas.db")) as web:
        yield web
    motor.dispose()

def criar(client):
    return client.post("/ui/coletas",json={"nome_cliente":"Cliente fictício","endereco":"Rua de teste","quantidade_pacotes":1,"prioridade":"alta"}).json()["id"]

def test_mapa_crud(client):
    id=criar(client)
    assert client.get("/ui/mapa").json()["sem_rota"]==1
    resp=client.put(f"/ui/coletas/{id}/rota",json=ROTA)
    assert resp.status_code==200,resp.text
    rota=resp.json()
    assert rota["distancia_km"]==pytest.approx(111.195,abs=.001)
    assert rota["bearing"]==90
    dados=client.get("/ui/mapa").json()
    assert dados["sem_rota"]==0 and dados["total"]==1
    assert dados["coletas"][0]["rota"]==rota
    assert client.patch(f"/ui/coletas/{id}/status",json={"status":"coletada"}).status_code==200
    assert client.get("/ui/mapa").json()["coletas"][0]["rota"]==rota
    assert client.delete(f"/ui/coletas/{id}/rota").status_code==200
    assert client.get("/ui/mapa").json()["sem_rota"]==1
    assert client.put(f"/ui/coletas/{id}/rota",json=ROTA).status_code==200
    assert client.delete(f"/ui/coletas/{id}").status_code==200
    assert client.get("/ui/mapa").json()["total"]==0
    assert client.put(f"/ui/coletas/{id}/rota",json=ROTA).status_code==404

@pytest.mark.parametrize("rota",[
 {"origem":{"lat":91,"lng":0},"destino":{"lat":0,"lng":1,"endereco":"X"}},
 {"origem":{"lat":0,"lng":0},"destino":{"lat":0,"lng":181,"endereco":"X"}},
 {"origem":{"lat":0,"lng":0},"destino":{"lat":0,"lng":0,"endereco":"X"}},
 {"origem":{"lat":0,"lng":0},"destino":{"lat":0,"lng":1,"endereco":"  "}},
 {"origem":{"lat":0,"lng":180},"destino":{"lat":0,"lng":-180,"endereco":"X"}}
])
def test_rotas_invalidas(client,rota):
    id=criar(client)
    assert client.put(f"/ui/coletas/{id}/rota",json=rota).status_code==422

def test_persistencia_e_id_reutilizado(tmp_path):
    caminho=tmp_path/"rotas.db"
    anterior=SimpleNamespace(id=7,criado_em=datetime(2026,1,1))
    novo=SimpleNamespace(id=7,criado_em=datetime(2027,1,1))
    r=Rotas(caminho)
    salvo=r.salvar(anterior,EntradaRota.model_validate(ROTA))
    r.fechar()
    r=Rotas(caminho)
    assert r.listar([anterior])[r.chave(anterior)]==salvo
    assert r.listar([novo])=={}
    r.remover(anterior)
    assert r.listar([anterior])=={}
    r.fechar()

def test_rumo_norte():
    distancia,rumo=distancia_e_rumo(Ponto(lat=0,lng=0),Ponto(lat=1,lng=0))
    assert distancia==pytest.approx(111.195,abs=.001)
    assert rumo==pytest.approx(0)
