from datetime import datetime

from sqlalchemy import DateTime, Integer, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class Coleta(Base):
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


engine = create_engine("sqlite:///filafacil.db")
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)