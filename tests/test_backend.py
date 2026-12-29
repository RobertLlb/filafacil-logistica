"""Provas locais com dados fictícios, sem rede e sem banco do usuário."""
import base64
import pytest
from fastapi.testclient import TestClient
from filafacil.backend import create_app
from filafacil.backend.storage import StorageLocal
from filafacil.backend.bluegreen import simular

@pytest.fixture
def api(tmp_path):
    with TestClient(create_app("sqlite:///:memory:",StorageLocal(tmp_path/"anexos"))) as cliente:
        yield cliente

def doca(**mudancas):
    return {"data":"2027-01-02","inicio":"08:00","fim":"09:00","transportadora":"Empresa Fictícia",
            "placa":"ABC1D23","doca":"D01",**mudancas}

def janela(**mudancas):
    return {"data":"2027-01-02","inicio":"08:00","fim":"09:00","capacidade_maxima":3,"capacidade_ocupada":1,**mudancas}

def test_docas_crud_conflito_cancelamento(api):
    a=api.post("/agendamentos",json=doca())
    assert a.status_code==201
    id=a.json()["id"]
    assert api.post("/agendamentos",json=doca(inicio="08:30")).status_code==409
    assert api.post("/agendamentos",json=doca(inicio="09:00",fim="10:00")).status_code==201
    assert len(api.get("/agendamentos?data=2027-01-02").json())==2
    assert api.get(f"/agendamentos/{id}").status_code==200
    assert api.patch(f"/agendamentos/{id}/status",json={"status":"em_descarga"}).status_code==200
    assert api.delete(f"/agendamentos/{id}").json()["status"]=="cancelado"
    assert api.post("/agendamentos",json=doca()).status_code==201
    assert api.put(f"/agendamentos/{id}",json=doca(status="agendado")).status_code==409

def test_anexo(api):
    id=api.post("/agendamentos",json=doca()).json()["id"]
    dado=base64.b64encode(b"teste ficticio").decode()
    assert api.post(f"/agendamentos/{id}/anexo",json={"nome":"../segredo.txt","conteudo_base64":dado}).status_code==422
    a=api.post(f"/agendamentos/{id}/anexo",json={"nome":"teste.txt","conteudo_base64":dado})
    assert a.status_code==201
    assert api.get(f"/agendamentos/{id}").json()["anexo_ref"]==a.json()["referencia"]

def test_janelas_versionadas(api):
    raiz="/api/v1/janelas"
    assert api.post(raiz,json=janela(capacidade_ocupada=4)).status_code==422
    a=api.post(raiz,json=janela())
    assert a.status_code==201
    assert "vagas_disponiveis" not in a.json()
    id=a.json()["id"]
    v2=f"/api/v2/janelas/{id}"
    assert api.get(v2).json()["vagas_disponiveis"]==2
    assert api.put(v2,json=janela(capacidade_ocupada=3)).json()["status"]=="lotada"
    assert api.get(f"{raiz}/{id}").json()["capacidade_ocupada"]==3
    assert api.delete(v2).json()["status"]=="cancelada"
    assert api.get("/health").json()["janelas"]==1

def test_validacoes_e_health(api):
    assert api.post("/agendamentos",json=doca(fim="07:00")).status_code==422
    h=api.get("/health")
    assert h.status_code==200 and h.json()["banco"]=="ok"
    assert api.get("/agendamentos/999").status_code==404

def test_bluegreen():
    eventos=simular()
    assert [e["ativo"] for e in eventos]==["blue","green","green","blue"]
    assert eventos[2]["evento"]=="rollback"
