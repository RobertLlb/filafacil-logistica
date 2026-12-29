from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import pytest
from filafacil.persistence import repository
from filafacil.persistence.models import Base
from filafacil.services import coletas as service

@pytest.fixture
def banco(monkeypatch):
    engine=create_engine("sqlite://", connect_args={"check_same_thread":False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    monkeypatch.setattr(repository,"Session",sessionmaker(bind=engine))
    yield
    engine.dispose()

def test_crud_e_filtros(banco):
    a=service.cadastrar_coleta("Cliente A","Rua A, 10",3,"alta")
    b=service.cadastrar_coleta("Cliente B","Rua B, 12",2,"baixa")
    assert [c.id for c in service.listar_coletas()]==[a.id,b.id]
    assert [c.id for c in service.filtrar_por_prioridade("alta")]==[a.id]
    assert [c.id for c in service.filtrar_por_cliente("Cliente B")]==[b.id]
    service.mudar_status(b.id,"coletada")
    assert [c.id for c in service.filtrar_por_status("coletada")]==[b.id]
    assert service.resumo_operacional()["total_pacotes"]==5
    service.remover_coleta(a.id)
    with pytest.raises(ValueError):
        service.remover_coleta(a.id)

def test_api_sem_chamada_externa(banco,monkeypatch):
    from fastapi.testclient import TestClient
    from filafacil.controllers.http import app
    from filafacil.integrations import cep
    monkeypatch.setattr(cep,"buscar_endereco_por_cep",lambda _:"Rua de Teste")
    client=TestClient(app)
    res=client.post("/coletas",json={"nome_cliente":"Teste","cep":"12345678","numero":"1","quantidade_pacotes":2,"prioridade":"alta"})
    assert res.status_code==201
    cid=res.json()["id"]
    assert client.get("/coletas").json()[0]["id"]==cid
    assert client.get("/resumo").json()["total_pacotes"]==2
    assert client.patch(f"/coletas/{cid}/status",json={"status":"coletada"}).status_code==200
    assert client.delete(f"/coletas/{cid}").status_code==200
    assert client.get("/coletas").json()==[]
