"""Persistência relacional independente; metadados não incluem coletas antigas."""
from sqlalchemy import String, Integer, Date, Time, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    pass

class Doca(Base):
    __tablename__ = "agendamentos_docas"
    id: Mapped[int] = mapped_column(primary_key=True)
    transportadora: Mapped[str] = mapped_column(String(100))
    placa: Mapped[str] = mapped_column(String(10))
    doca: Mapped[str] = mapped_column(String(40))
    data: Mapped[object] = mapped_column(Date)
    inicio: Mapped[object] = mapped_column(Time)
    fim: Mapped[object] = mapped_column(Time)
    status: Mapped[str] = mapped_column(String(20), default="agendado")
    anexo_ref: Mapped[str | None] = mapped_column(String(100), nullable=True)

class Janela(Base):
    __tablename__ = "janelas_coleta"
    id: Mapped[int] = mapped_column(primary_key=True)
    data: Mapped[object] = mapped_column(Date)
    inicio: Mapped[object] = mapped_column(Time)
    fim: Mapped[object] = mapped_column(Time)
    capacidade_maxima: Mapped[int] = mapped_column(Integer)
    capacidade_ocupada: Mapped[int] = mapped_column(Integer, default=0)
    cancelada: Mapped[int] = mapped_column(Integer, default=0)

    __table_args__ = (UniqueConstraint("data", "inicio", "fim", name="uq_janela_horario"),)
