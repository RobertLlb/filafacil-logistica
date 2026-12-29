"""Casos do módulo 03 sem tocar no SQLite real."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from filafacil.persistence import repository
from filafacil.persistence.models import Base
from filafacil.services import coletas as service

@pytest.fixture
def banco(monkeypatch):
    engine=create_engine("sqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    monkeypatch.setattr(repository,"Session",sessionmaker(bind=engine))
    yield
    engine.dispose()

def test_where_combinado_e_literal(banco):
    a=service.cadastrar_coleta("Cliente % A","Rua A",2,"alta")
    service.cadastrar_coleta("Cliente B","Rua B",3,"alta")
    service.cadastrar_coleta("Cliente % C","Rua C",1,"media")
    assert [x.id for x in service.filtrar_coletas("pendente","alta","%")]==[a.id]
    assert service.filtrar_coletas("coletada","alta","%")==[]

@pytest.mark.parametrize("nome,endereco,pacotes,prioridade",[
    (" ","Rua",1,"alta"),("A"," ",1,"alta"),("A","Rua",True,"alta"),
    ("A","Rua",1.5,"alta"),("A"*121,"Rua",1,"alta"),("A","Rua",1,"urgente")
])
def test_campos_obrigatorios(nome,endereco,pacotes,prioridade):
    with pytest.raises(ValueError):
        service.cadastrar_coleta(nome,endereco,pacotes,prioridade)

def test_status_invalido_e_id_ausente(banco):
    with pytest.raises(service.ColetaNaoEncontrada):
        service.mudar_status(123,"coletada")
    with pytest.raises(ValueError):
        service.mudar_status(1,"em_rota")
    with pytest.raises(ValueError):
        service.remover_coleta(0)

def test_filtros_http_e_erros(banco):
    from fastapi.testclient import TestClient
    from filafacil.controllers.http import app
    a=service.cadastrar_coleta("Cliente X","Rua A",5,"alta")
    service.cadastrar_coleta("Cliente Y","Rua B",4,"baixa")
    client=TestClient(app)
    assert [r["id"] for r in client.get("/coletas?status=pendente&prioridade=alta&cliente=X").json()]==[a.id]
    assert client.get("/coletas?status=voando").status_code==400
    assert client.patch("/coletas/123/status",json={"status":"coletada"}).status_code==404
    assert client.patch(f"/coletas/{a.id}/status",json={"status":"voando"}).status_code==400
