"""Catálogo reutilizável de endereços; CEP e coordenadas têm procedência explícita."""
from math import isfinite
from functools import lru_cache
from pathlib import Path
import json
from threading import RLock
from time import monotonic
from typing import Literal
import re
import unicodedata
import requests

from fastapi import HTTPException
from pydantic import BaseModel,ConfigDict,Field,model_validator
from filafacil.ui.geo import Rotas,EntradaRota

# Prefixos oficiais dos códigos de município IBGE por UF.
UF_IBGE=dict(zip("RO AC AM RR PA AP TO MA PI CE RN PB PE AL SE BA MG ES RJ SP PR SC RS MS MT GO DF".split(),
                "11 12 13 14 15 16 17 21 22 23 24 25 26 27 28 29 31 32 33 35 41 42 43 50 51 52 53".split()))

@lru_cache(maxsize=1)
def limites_ufs():
    """Envelope geográfico simplificado dos estados, não é geocodificação de endereço."""
    caminho=Path(__file__).resolve().parent/"static"/"brazil-uf.geojson"
    dados=json.loads(caminho.read_text(encoding="utf-8"))
    limites={}
    def iterar_coordenadas(obj):
        if isinstance(obj,list) and len(obj)>=2 and all(isinstance(x,(int,float)) for x in obj[:2]):
            yield obj[:2]
        elif isinstance(obj,list):
            for x in obj:
                yield from iterar_coordenadas(x)
    for feature in dados["features"]:
        codigo=str(feature["properties"]["codarea"])
        pts=list(iterar_coordenadas(feature["geometry"]["coordinates"]))
        if pts:
            xs,ys=zip(*pts)
            limites[codigo]=(min(xs),min(ys),max(xs),max(ys))
    return limites

def verificar_uf(uf,lat,lng):
    try:
        xmin,ymin,xmax,ymax=limites_ufs()[UF_IBGE[uf]]
    except (OSError,ValueError,KeyError,TypeError):
        raise ValueError("Limites locais da UF indisponíveis; confirme posteriormente.")
    tol=0.1
    if not (xmin-tol<=lng<=xmax+tol and ymin-tol<=lat<=ymax+tol):
        raise ValueError("Coordenadas incompatíveis com os limites aproximados da UF. Confira a posição.")
    # O retângulo não garante presença no polígono nem endereço exato.

def normalizar_cep(cep):
    if not isinstance(cep,str) or not re.fullmatch(r"[0-9]{8}|[0-9]{5}-[0-9]{3}",cep.strip()):
        raise ValueError("CEP deve conter oito dígitos, com ou sem hífen.")
    cep=cep.strip().replace("-","")
    if cep=="00000000":
        raise ValueError("CEP inválido.")
    return cep

def normalizar(texto):
    return " ".join("".join(c for c in unicodedata.normalize("NFD",texto.casefold())
                  if unicodedata.category(c)!="Mn").split())

def coordenadas(lat,lng):
    try:
        if isinstance(lat,bool) or isinstance(lng,bool):
            return None,None
        lat,lng=float(lat),float(lng)
        if isfinite(lat) and isfinite(lng) and -90<=lat<=90 and -180<=lng<=180:
            return lat,lng
    except (ValueError,TypeError,OverflowError):
        pass
    return None,None

def ler_provedor(cep,d,brasil):
    """Rejeita respostas cujo CEP/UF/código de município não corresponda."""
    if d.get("erro") in (True,"true"):
        return None
    if normalizar_cep(d.get("cep"))!=cep:
        return None
    uf=(d.get("state") if brasil else d.get("uf")) or ""
    cidade=(d.get("city") if brasil else d.get("localidade")) or ""
    if uf not in UF_IBGE or not cidade.strip():
        return None
    ibge=d.get("ibge") or ""
    codigo=ibge.get("city","") if isinstance(ibge,dict) else str(ibge)
    if codigo and (not re.fullmatch(r"[0-9]{7}",codigo) or codigo[:2]!=UF_IBGE[uf]):
        return None
    if isinstance(ibge,dict) and ibge.get("state") and str(ibge["state"])!=UF_IBGE[uf]:
        return None
    coords=(d.get("location") or {}).get("coordinates") or {} if brasil else {}
    lat,lng=coordenadas(coords.get("latitude"),coords.get("longitude"))
    return {"cep":cep,"logradouro":(d.get("street") if brasil else d.get("logradouro")) or "",
          "bairro":(d.get("neighborhood") if brasil else d.get("bairro")) or "",
          "cidade":cidade,"uf":uf,"lat":lat,"lng":lng,"validacao_cep":"validado",
          "fonte_coord":"brasilapi_aproximada" if lat is not None else "sem_coordenadas",
          "aviso":("Coordenadas aproximadas do CEP, confirme a posição manualmente."
                   if lat is not None else "CEP consultado; escolha a posição no mapa.")}


class ConsultaCEP:
    """Só consulta CEP digitado, nunca nome/endereço. Cache e timeout limitam uso."""
    def __init__(self):
        self.cache={}
        self.lock=RLock()

    def obter_cache(self,cep):
        with self.lock:
            item=self.cache.get(cep)
            return item[1].copy() if item and monotonic()-item[0]<86400 else None

    def consultar(self,cep):
        cep=normalizar_cep(cep)
        cache=self.obter_cache(cep)
        if cache:
            return cache
        inexistentes=0
        for brasil,url in ((True,f"https://brasilapi.com.br/api/cep/v2/{cep}"),
                           (False,f"https://viacep.com.br/ws/{cep}/json/")):
            try:
                resposta=requests.get(url,timeout=(3,5),allow_redirects=False)
                if resposta.status_code==404:
                    inexistentes+=1;continue
                if resposta.status_code!=200:
                    continue
                dados=resposta.json()
                if dados.get("erro") in (True,"true"):
                    inexistentes+=1;continue
                resultado=ler_provedor(cep,dados,brasil)
                if resultado is not None:
                    with self.lock:
                        if len(self.cache)>=512:
                            self.cache.pop(next(iter(self.cache)))
                        self.cache[cep]=(monotonic(),resultado)
                    return resultado.copy()
            except (requests.RequestException,ValueError,TypeError,AttributeError,KeyError):
                continue
        if inexistentes==2:
            raise HTTPException(404,"CEP não encontrado nos provedores.")
        raise HTTPException(503,"Não foi possível validar o CEP. Tente novamente ou cadastre pendente.")


class EntradaPonto(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True,allow_inf_nan=False)
    nome:str=Field(min_length=1,max_length=120)
    tipo:Literal["coleta","entrega","ambos","base"]
    cep:str
    logradouro:str=""
    numero:str=""
    bairro:str=""
    cidade:str=Field(min_length=1,max_length=120)
    uf:str=Field(min_length=2,max_length=2)
    complemento:str=""
    lat:float|None=Field(default=None,ge=-90,le=90)
    lng:float|None=Field(default=None,ge=-180,le=180)
    confirmado:bool=False
    ativo:bool=True
    # O frontend pode reenviar esses campos; o servidor os ignora e recalcula.
    validacao_cep:str|None=None
    fonte_coord:str|None=None
    endereco:str|None=None

    @model_validator(mode="after")
    def validar(self):
        for k in ("nome","logradouro","numero","bairro","cidade","uf","complemento"):
            valor=getattr(self,k).strip()
            if len(valor)>255:
                raise ValueError("Campo de endereço excede 255 caracteres.")
            setattr(self,k,valor)
        self.cep=normalizar_cep(self.cep)
        self.uf=self.uf.upper()
        if not self.nome or not self.cidade or self.uf not in UF_IBGE:
            raise ValueError("Informe nome, cidade e UF válida.")
        if (self.lat is None)!=(self.lng is None):
            raise ValueError("Latitude e longitude devem ser informadas juntas.")
        if self.confirmado and self.lat is None:
            raise ValueError("Confirme somente após escolher coordenadas.")
        if self.confirmado:
            verificar_uf(self.uf,self.lat,self.lng)
        return self


class StatusPonto(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    ativo:bool


class EntradaRotaPontos(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    origem_id:int=Field(gt=0)
    destino_id:int=Field(gt=0)


def endereco(p):
    return ", ".join(v for v in (
        p["logradouro"],p["numero"],p["complemento"],p["bairro"],
        p["cidade"]+" - "+p["uf"],p["cep"]) if v)


class CatalogoPontos:
    def __init__(self,rotas:Rotas,consulta:ConsultaCEP):
        self.rotas,self.consulta=rotas,consulta

    def _abrir(self):
        conn=self.rotas._abrir()
        conn.execute("""CREATE TABLE IF NOT EXISTS pontos (
          id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL, tipo TEXT NOT NULL,
          cep TEXT NOT NULL, logradouro TEXT NOT NULL, numero TEXT NOT NULL, bairro TEXT NOT NULL,
          cidade TEXT NOT NULL, uf TEXT NOT NULL, complemento TEXT NOT NULL,
          lat REAL, lng REAL, confirmado INTEGER NOT NULL, ativo INTEGER NOT NULL,
          validacao_cep TEXT NOT NULL, fonte_coord TEXT NOT NULL, endereco TEXT NOT NULL,
          chave_unica TEXT NOT NULL UNIQUE)""")
        conn.commit()
        return conn

    @staticmethod
    def _serializar(linha):
        d=dict(linha)
        d.pop("chave_unica")
        for k in ("ativo","confirmado"):
            d[k]=bool(d[k])
        return d

    def listar(self):
        with self.rotas.lock:
            return [self._serializar(x) for x in self._abrir().execute("SELECT * FROM pontos ORDER BY nome,id")]

    def _obter(self,conn,id):
        linha=conn.execute("SELECT * FROM pontos WHERE id=?",(id,)).fetchone()
        if linha is None:
            raise HTTPException(404,"Ponto não encontrado.")
        return self._serializar(linha)

    def salvar(self,dados,id=None):
        p=dados.model_dump(exclude={"fonte_coord","validacao_cep","endereco"})
        with self.rotas.lock:
            conn=self._abrir()
            anterior=self._obter(conn,id) if id is not None else None
            cache=self.consulta.obter_cache(p["cep"])
            campos=("cep","logradouro","bairro","cidade","uf")
            consistente=bool(cache and all(not cache[k] or normalizar(cache[k])==normalizar(p[k]) for k in campos))
            mesmo_endereco=bool(anterior and all(normalizar(anterior[k])==normalizar(p[k]) for k in campos))
            p["validacao_cep"]="validado" if consistente else "divergente" if cache else anterior["validacao_cep"] if mesmo_endereco else "pendente"
            mesmo_ponto=mesmo_endereco and anterior["lat"]==p["lat"] and anterior["lng"]==p["lng"]
            if p["lat"] is None:
                p["fonte_coord"]="sem_coordenadas"
            elif consistente and cache["lat"] is not None and abs(cache["lat"]-p["lat"])<1e-7 and abs(cache["lng"]-p["lng"])<1e-7:
                p["fonte_coord"]="brasilapi_aproximada"
            elif mesmo_ponto:
                p["fonte_coord"]=anterior["fonte_coord"]
            else:
                p["fonte_coord"]="manual"
            p["endereco"]=endereco(p)
            p["chave_unica"]=normalizar(p["nome"])+"|"+normalizar(p["endereco"])
            # Bloqueia duplicata nome+endereço inclusive desativado; operador deve editar/reativar.
            if conn.execute("SELECT 1 FROM pontos WHERE chave_unica=? AND id<>?",(p["chave_unica"],id or -1)).fetchone():
                raise HTTPException(409,"Ponto já cadastrado. Edite ou reative o existente.")
            with conn:
                if id is None:
                    id=conn.execute("INSERT INTO pontos ("+",".join(p)+") VALUES ("+",".join("?" for _ in p)+")",tuple(p.values())).lastrowid
                else:
                    conn.execute("UPDATE pontos SET "+",".join(k+"=?" for k in p)+" WHERE id=?",(*p.values(),id))
            return self._obter(conn,id)

    def alterar_status(self,id,ativo):
        with self.rotas.lock:
            conn=self._abrir()
            self._obter(conn,id)
            with conn:
                conn.execute("UPDATE pontos SET ativo=? WHERE id=?",(ativo,id))
            return self._obter(conn,id)

    def preparar_rota(self,dados):
        if dados.origem_id==dados.destino_id:
            raise HTTPException(400,"Escolha pontos diferentes.")
        with self.rotas.lock:
            conn=self._abrir()
            o,d=(self._obter(conn,i) for i in (dados.origem_id,dados.destino_id))
            for ponto,tipos in ((o,{"coleta","ambos","base"}),(d,{"entrega","ambos","base"})):
                if ponto["tipo"] not in tipos:
                    raise HTTPException(400,"Tipo de ponto incompatível com origem/destino.")
                if not ponto["ativo"] or not ponto["confirmado"] or ponto["lat"] is None or ponto["lng"] is None:
                    raise HTTPException(400,"Use apenas pontos ativos, confirmados e com coordenadas.")
                if ponto["validacao_cep"]!="validado":
                    raise HTTPException(400,"O CEP do ponto precisa estar validado e compatível com o endereço.")
                verificar_uf(ponto["uf"],ponto["lat"],ponto["lng"])
            entrada=EntradaRota(origem={"lat":o["lat"],"lng":o["lng"]},
                 destino={"lat":d["lat"],"lng":d["lng"],"endereco":d["endereco"]})
            return o,d,entrada

    def rota(self,coleta,dados):
        with self.rotas.lock:
            o,d,entrada=self.preparar_rota(dados)
            return self.rotas.salvar(coleta,entrada,origem_id=o["id"],destino_id=d["id"],origem_endereco=o["endereco"])

