"""Testes com CEP mockado e bancos temporários; nunca consultam endereços reais."""
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from filafacil.persistence.models import Base
from filafacil.persistence import repository
from filafacil.backend.storage import StorageLocal
from filafacil.ui.app import create_app
from filafacil.ui.geo import Rotas
from filafacil.ui import pontos

@pytest.fixture
def client(monkeypatch,tmp_path):
    motor=create_engine("sqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
    Base.metadata.create_all(motor)
    monkeypatch.setattr(repository,"Session",sessionmaker(bind=motor))
    class Resposta:
        status_code=200
        def json(self):
            return {"cep":"12345678","city":"Cidade Fictícia","state":"SP","street":"Rua Teste","neighborhood":"Bairro Fictício",
                    "ibge":{"city":"3500000","state":"35"},"location":{"coordinates":{"latitude":"-23","longitude":"-46"}}}
    def mock(url,**kwargs):
        assert url=="https://brasilapi.com.br/api/cep/v2/12345678"
        return Resposta()
    monkeypatch.setattr(pontos.requests,"get",mock)
    with TestClient(create_app("sqlite://",StorageLocal(tmp_path/"anexos"),geo_db=tmp_path/"rotas.db")) as web:
        yield web
    motor.dispose()

def dado(**kw):
    return {"nome":"Local fictício","tipo":"coleta","cep":"12345-678","logradouro":"Rua Teste",
      "numero":"10","bairro":"Bairro Fictício","cidade":"Cidade Fictícia","uf":"SP",
      "complemento":"","lat":-23.0,"lng":-46.0,"confirmado":True,"ativo":True}|kw

def novo(client,consultar=False,**kw):
    if consultar:
        assert client.get("/ui/pontos/cep/12345678").status_code==200
    r=client.post("/ui/pontos",json=dado(**kw))
    assert r.status_code==201,r.text
    return r.json()

def test_catalogo_e_duplicata(client):
    o=novo(client,validacao_cep="validado",fonte_coord="brasilapi_aproximada")
    assert o["validacao_cep"]=="pendente" and o["fonte_coord"]=="manual"
    assert client.get("/ui/pontos").json()==[o]
    assert client.post("/ui/pontos",json=dado(nome="  LOCAL FICTÍCIO  ")).status_code==409
    r=client.patch(f"/ui/pontos/{o['id']}/status",json={"ativo":False})
    assert r.json()["ativo"] is False
    assert client.get("/ui/pontos").json()[0]["ativo"] is False
    assert client.put(f"/ui/pontos/{o['id']}",json=dado(nome="Renomeado",ativo=False)).json()["nome"]=="Renomeado"

def test_cep_cache_e_procedencia(client,monkeypatch):
    chamadas=[]
    class Resposta:
        status_code=200
        def json(self):
            return {"cep":"12345678","city":"Cidade Fictícia","state":"SP","street":"Rua Teste","neighborhood":"Bairro Fictício",
                    "ibge":{"city":"3500000","state":"35"},"location":{"coordinates":{"latitude":"-23","longitude":"-46"}}}
    def mock(url,**kw):
        chamadas.append(url)
        assert "12345678" in url and kw["timeout"]==(3,5)
        return Resposta()
    monkeypatch.setattr(pontos.requests,"get",mock)
    r=client.get("/ui/pontos/cep/12345-678")
    assert r.status_code==200,r.text
    assert r.json()["fonte_coord"]=="brasilapi_aproximada"
    client.get("/ui/pontos/cep/12345678")
    assert len(chamadas)==1
    o=novo(client)
    assert o["validacao_cep"]=="validado" and o["fonte_coord"]=="brasilapi_aproximada"
    outro=novo(client,nome="Outro",cidade="Outra cidade",lat=-22.0)
    assert outro["validacao_cep"]=="divergente" and outro["fonte_coord"]=="manual"
    assert len(chamadas)==1

def test_fallback_e_erros(client,monkeypatch):
    class Resposta:
        def __init__(self,status,data):
            self.status_code=status;self.data=data
        def json(self):return self.data
    chamadas=[]
    def mock(url,**kw):
        chamadas.append(url)
        if "brasilapi" in url:return Resposta(500,{})
        return Resposta(200,{"cep":"12345-678","localidade":"Teste","uf":"SP","ibge":"3500000","logradouro":"Rua Fictícia"})
    monkeypatch.setattr(pontos.requests,"get",mock)
    r=client.get("/ui/pontos/cep/12345678")
    assert r.status_code==200 and r.json()["lat"] is None and len(chamadas)==2
    assert client.get("/ui/pontos/cep/1234567").status_code==400
    monkeypatch.setattr(pontos.requests,"get",lambda *a,**kw:Resposta(404,{}))
    assert client.get("/ui/pontos/cep/87654321").status_code==404
    monkeypatch.setattr(pontos.requests,"get",lambda *a,**kw:Resposta(500,{}))
    assert client.get("/ui/pontos/cep/87654322").status_code==503

@pytest.mark.parametrize("kw",[{"cep":"12345A78"},{"lat":91},{"lat":None},{"lat":None,"lng":None},{"uf":"ZZ"}])
def test_validacao(client,kw):
    assert client.post("/ui/pontos",json=dado(**kw)).status_code==422

def test_pendente_e_rota_snapshot(client):
    origem=novo(client,consultar=True)
    destino=novo(client,nome="Entrega",tipo="entrega",lat=-24.0)
    pendente=novo(client,nome="Pendente",tipo="entrega",lat=None,lng=None,confirmado=False)
    req={"nome_cliente":"Coleta fictícia","quantidade_pacotes":1,"prioridade":"alta",
         "origem_id":origem["id"],"destino_id":pendente["id"]}
    assert client.post("/ui/coletas/com-pontos",json=req).status_code==400
    assert client.get("/ui/coletas").json()==[]
    req["destino_id"]=destino["id"]
    r=client.post("/ui/coletas/com-pontos",json=req)
    assert r.status_code==201,r.text
    coleta,rota=r.json()["coleta"],r.json()["rota"]
    assert coleta["endereco"]==origem["endereco"] and rota["origem_id"]==origem["id"] and rota["destino_id"]==destino["id"]
    client.put(f"/ui/pontos/{destino['id']}",json=dado(nome="Entrega",tipo="entrega",lat=-25.0))
    mapa=client.get("/ui/mapa").json()
    assert mapa["coletas"][0]["rota"]==rota
    r=client.put(f"/ui/coletas/{coleta['id']}/rota-pontos",json={"origem_id":origem["id"],"destino_id":destino["id"]})
    assert r.status_code==200 and r.json()["destino"]["lat"]==-25
    assert client.put(f"/ui/coletas/{coleta['id']}/rota-pontos",json={"origem_id":destino["id"],"destino_id":origem["id"]}).status_code==400
    assert client.patch(f"/ui/pontos/{destino['id']}/status",json={"ativo":False}).status_code==200
    assert client.put(f"/ui/coletas/{coleta['id']}/rota-pontos",json={"origem_id":origem["id"],"destino_id":destino["id"]}).status_code==400

def test_compensacao_coleta(client,monkeypatch):
    o=novo(client,consultar=True)
    d=novo(client,nome="Entrega",tipo="entrega",lat=-24.0)
    anterior=client.post("/ui/coletas",json={"nome_cliente":"Anterior","quantidade_pacotes":1,"endereco":"Rua teste","prioridade":"alta"}).json()
    def falhar(*args,**kwargs):raise RuntimeError("simulação")
    monkeypatch.setattr(Rotas,"salvar",falhar)
    r=client.post("/ui/coletas/com-pontos",json={"nome_cliente":"Nova","quantidade_pacotes":1,"prioridade":"alta","origem_id":o["id"],"destino_id":d["id"]})
    assert r.status_code==500 and "revertida" in r.json()["detail"]
    assert client.get("/ui/coletas").json()==[anterior]

def test_migracao_auxiliar_preserva_rota_manual(tmp_path):
    import sqlite3
    from datetime import datetime
    from types import SimpleNamespace
    db=tmp_path/"preexistente.db"
    with sqlite3.connect(db) as conn:
        conn.execute("""CREATE TABLE rotas (coleta_id INTEGER NOT NULL, criado_em TEXT NOT NULL,
            origem_lat REAL NOT NULL, origem_lng REAL NOT NULL, destino_lat REAL NOT NULL,
            destino_lng REAL NOT NULL, destino_endereco TEXT NOT NULL, atualizado_em TEXT NOT NULL,
            PRIMARY KEY(coleta_id, criado_em))""")
        conn.execute("INSERT INTO rotas VALUES (1,'2026-01-01T00:00:00',0,0,0,1,'Destino anterior','2026-01-01')")
    r=Rotas(db)
    c=SimpleNamespace(id=1,criado_em=datetime(2026,1,1))
    rota=r.listar([c])[r.chave(c)]
    assert rota["destino"]["endereco"]=="Destino anterior"
    assert rota["origem_id"] is None and rota["destino_id"] is None
    r.fechar()

def test_cep_origem_externa_nao_consulta(client):
    assert client.get("/ui/pontos/cep/12345678",headers={"sec-fetch-site":"cross-site"}).status_code==403
    assert client.get("/ui/pontos/cep/12345678",headers={"Origin":"https://externo.invalid"}).status_code==403

def test_pendente_divergente_e_uf(client):
    pendente=novo(client,nome="Pendente",tipo="entrega")
    assert pendente["validacao_cep"]=="pendente"
    origem=novo(client,consultar=True,nome="Origem")
    divergente=novo(client,nome="Divergente",tipo="entrega",cidade="Outra Cidade")
    req={"nome_cliente":"Teste","quantidade_pacotes":1,"prioridade":"alta","origem_id":origem["id"]}
    for p in (pendente,divergente):
        assert client.post("/ui/coletas/com-pontos",json=req|{"destino_id":p["id"]}).status_code==400
    assert client.get("/ui/coletas").json()==[]
    assert client.post("/ui/pontos",json=dado(lat=0,lng=0)).status_code==422
