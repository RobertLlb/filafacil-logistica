"""Mapeamento de uma única tabela relacional para o módulo acadêmico de ORM."""
from datetime import datetime
import os
from sqlalchemy.engine import URL
from filafacil.config import PROJECT_ROOT

from sqlalchemy import DateTime, Integer, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class Coleta(Base):
    # Cada atributo mapeado corresponde a uma coluna. O ID é a chave primária.
    __tablename__ = "coletas"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome_cliente: Mapped[str] = mapped_column(String(120), nullable=False)
    endereco: Mapped[str] = mapped_column(String(255), nullable=False)
    quantidade_pacotes: Mapped[int] = mapped_column(Integer, nullable=False)
    prioridade: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pendente")
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    def __repr__(self):
        return (
            f"#{self.id} [{self.status}] {self.nome_cliente} - "
            f"{self.quantidade_pacotes} pacote(s), prioridade {self.prioridade}"
        )


# A URL é configurável; o padrão preserva o banco SQLite existente.
engine = create_engine(os.getenv("FILAFACIL_DATABASE_URL") or URL.create("sqlite", database=str(PROJECT_ROOT / "filafacil.db")))
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)
