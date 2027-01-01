"""Geolocalização manual, sem geocodificador externo nem alterações no banco de coletas."""
from datetime import datetime, timezone
from math import radians, sin, cos, sqrt, atan2, degrees
from pathlib import Path
from threading import RLock
import os
import sqlite3

from pydantic import BaseModel, Field, ConfigDict, model_validator
from filafacil.config import PROJECT_ROOT


class Ponto(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class Destino(Ponto):
    endereco: str = Field(min_length=1, max_length=1500)


def distancia_e_rumo(origem, destino):
    """Haversine (raio terrestre médio) e azimute inicial verdadeiro em graus."""
    phi1, phi2 = radians(origem.lat), radians(destino.lat)
    dphi, dl = phi2-phi1, radians(destino.lng-origem.lng)
    a = sin(dphi/2)**2 + cos(phi1)*cos(phi2)*sin(dl/2)**2
    a = min(1.0,max(0.0,a))
    distancia = 6371.0088 * 2 * atan2(sqrt(a),sqrt(1-a))
    rumo = (degrees(atan2(sin(dl)*cos(phi2),
              cos(phi1)*sin(phi2)-sin(phi1)*cos(phi2)*cos(dl)))+360) % 360
    return distancia, rumo


class EntradaRota(BaseModel):
    model_config = ConfigDict(extra="forbid")
    origem: Ponto
    destino: Destino

    @model_validator(mode="after")
    def validar(self):
        self.destino.endereco = self.destino.endereco.strip()
        if not self.destino.endereco:
            raise ValueError("Informe o rótulo de destino.")
        distancia, _ = distancia_e_rumo(self.origem,self.destino)
        if distancia < 1e-8:
            raise ValueError("Origem e destino devem ser diferentes.")
        return self


class Rotas:
    """SQLite auxiliar; chave composta protege contra reutilização de IDs."""
    def __init__(self, caminho=None):
        self.caminho = str(caminho or os.getenv("FILAFACIL_ROTAS_DB") or PROJECT_ROOT/"filafacil-rotas.db")
        if self.caminho != ":memory:":
            resolvido=Path(self.caminho).resolve()
            if resolvido == (PROJECT_ROOT/"filafacil.db").resolve():
                raise ValueError("O banco de rotas não pode ser o banco de coletas.")
            self.caminho=str(resolvido)
        self.lock=RLock()
        self.conn=None

    def _abrir(self):
        if self.conn is None:
            self.conn=sqlite3.connect(self.caminho,check_same_thread=False)
            self.conn.row_factory=sqlite3.Row
            self.conn.execute("""CREATE TABLE IF NOT EXISTS rotas(
                    coleta_id INTEGER NOT NULL, criado_em TEXT NOT NULL,
                    origem_lat REAL NOT NULL, origem_lng REAL NOT NULL,
                    destino_lat REAL NOT NULL, destino_lng REAL NOT NULL,
                    destino_endereco TEXT NOT NULL, atualizado_em TEXT NOT NULL,
                    PRIMARY KEY(coleta_id, criado_em))""")
            # Migração incremental restrita ao banco auxiliar.
            existentes={r["name"] for r in self.conn.execute("PRAGMA table_info(rotas)")}
            for coluna,tipo in (("origem_id","INTEGER"),("destino_id","INTEGER"),("origem_endereco","TEXT")):
                if coluna not in existentes:
                    self.conn.execute(f"ALTER TABLE rotas ADD COLUMN {coluna} {tipo}")
            self.conn.commit()
        return self.conn

    def fechar(self):
        with self.lock:
            if self.conn is not None:
                self.conn.close(); self.conn=None

    @staticmethod
    def chave(coleta):
        return coleta.id, coleta.criado_em.isoformat()

    @staticmethod
    def serializar(linha):
        origem=Ponto(lat=linha["origem_lat"],lng=linha["origem_lng"])
        destino=Destino(lat=linha["destino_lat"],lng=linha["destino_lng"],endereco=linha["destino_endereco"])
        distancia,rumo=distancia_e_rumo(origem,destino)
        return {"origem":origem.model_dump(),"destino":destino.model_dump(),
                "distancia_km":round(distancia,3),"bearing":round(rumo,2)%360,
                "atualizado_em":linha["atualizado_em"],"origem_id":linha["origem_id"],
                "destino_id":linha["destino_id"],"origem_endereco":linha["origem_endereco"]}

    def listar(self,coletas):
        with self.lock:
            conn=self._abrir()
            chaves={self.chave(c) for c in coletas}
            return {(r["coleta_id"],r["criado_em"]):self.serializar(r)
                    for r in conn.execute("SELECT * FROM rotas")
                    if (r["coleta_id"],r["criado_em"]) in chaves}

    def salvar(self,c,entrada,origem_id=None,destino_id=None,origem_endereco=None):
        with self.lock:
            conn=self._abrir()
            chave=self.chave(c)
            timestamp=datetime.now(timezone.utc).isoformat()
            with conn:
                conn.execute("""INSERT INTO rotas (coleta_id,criado_em,origem_lat,origem_lng,destino_lat,destino_lng,destino_endereco,atualizado_em,origem_id,destino_id,origem_endereco) VALUES (?,?,?,?,?,?,?,?,?,?,?)
                  ON CONFLICT(coleta_id,criado_em) DO UPDATE SET
                  origem_lat=excluded.origem_lat, origem_lng=excluded.origem_lng,
                  destino_lat=excluded.destino_lat, destino_lng=excluded.destino_lng,
                  destino_endereco=excluded.destino_endereco, atualizado_em=excluded.atualizado_em, origem_id=excluded.origem_id,
                  destino_id=excluded.destino_id, origem_endereco=excluded.origem_endereco""",
                  (*chave,entrada.origem.lat,entrada.origem.lng,entrada.destino.lat,
                   entrada.destino.lng,entrada.destino.endereco,timestamp,origem_id,destino_id,origem_endereco))
            linha=conn.execute("SELECT * FROM rotas WHERE coleta_id=? AND criado_em=?",chave).fetchone()
            return self.serializar(linha)

    def remover(self,c):
        with self.lock:
            # Exclusões de coleta sem rotas não precisam criar banco auxiliar.
            if self.conn is None and (self.caminho==":memory:" or not Path(self.caminho).exists()):
                return
            conn=self._abrir()
            with conn:
                conn.execute("DELETE FROM rotas WHERE coleta_id=? AND criado_em=?",self.chave(c))
