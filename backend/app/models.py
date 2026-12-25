import enum
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class TransacaoType(str, enum.Enum):
    despesa = "despesa"
    receita = "receita"
    investimento = "investimento"
    retirada_investimento = "retirada_investimento"
    compra_cripto = "compra_cripto"
    venda_cripto = "venda_cripto"


class TagType(str, enum.Enum):
    despesa = "despesa"
    receita = "receita"
    investimento = "investimento"


class PaymentMethod(str, enum.Enum):
    pix = "pix"
    card = "card"
    cash = "cash"
    transfer = "transfer"


class ContaType(str, enum.Enum):
    banco = "banco"
    investimento = "investimento"
    carteira = "carteira"


class Indexador(str, enum.Enum):
    cdi = "cdi"


class TimestampMixin:
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class Tag(TimestampMixin, Base):
    __tablename__ = "tag"

    name: Mapped[str] = mapped_column(String(64), nullable=False)
    type: Mapped[TagType] = mapped_column(
        Enum(TagType, name="tag_type"), nullable=False
    )
    color: Mapped[str] = mapped_column(String(7), nullable=False)


class Conta(TimestampMixin, Base):
    __tablename__ = "conta"

    name: Mapped[str] = mapped_column(String(64), nullable=False)
    type: Mapped[ContaType] = mapped_column(
        Enum(ContaType, name="conta_type"), nullable=False
    )
    color: Mapped[str] = mapped_column(String(7), nullable=False)
    indexador: Mapped[Indexador | None] = mapped_column(
        Enum(Indexador, name="indexador"), nullable=True
    )
    indexador_percent: Mapped[Decimal | None] = mapped_column(
        Numeric(6, 2), nullable=True
    )


class Transacao(TimestampMixin, Base):
    __tablename__ = "transacao"

    type: Mapped[TransacaoType] = mapped_column(
        Enum(TransacaoType, name="transacao_type"), nullable=False
    )
    value: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    account_id: Mapped[int] = mapped_column(
        ForeignKey("conta.id"), nullable=False
    )
    tag_id: Mapped[int | None] = mapped_column(
        ForeignKey("tag.id"), nullable=True
    )
    payment_method: Mapped[PaymentMethod | None] = mapped_column(
        Enum(PaymentMethod, name="payment_method"), nullable=True
    )
    quantity: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 8), nullable=True
    )
    gasto_fixo_id: Mapped[int | None] = mapped_column(
        ForeignKey("gasto_fixo.id"), nullable=True
    )
    # Ciclo (mês financeiro) que este pagamento quita — fixado ao marcar pago,
    # independe da data (pagamento atrasado) e do dia de início.
    gasto_fixo_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gasto_fixo_month: Mapped[int | None] = mapped_column(Integer, nullable=True)

    account: Mapped["Conta"] = relationship("Conta")
    tag: Mapped["Tag | None"] = relationship("Tag")
    gasto_fixo: Mapped["GastoFixo | None"] = relationship("GastoFixo")


class Orcamento(TimestampMixin, Base):
    __tablename__ = "orcamento"

    tag_id: Mapped[int] = mapped_column(ForeignKey("tag.id"), nullable=False)
    start_year: Mapped[int] = mapped_column(Integer, nullable=False)
    start_month: Mapped[int] = mapped_column(Integer, nullable=False)
    limit_value: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    tag: Mapped["Tag"] = relationship("Tag")


class GastoFixo(TimestampMixin, Base):
    __tablename__ = "gasto_fixo"

    name: Mapped[str] = mapped_column(String(64), nullable=False)
    tag_id: Mapped[int] = mapped_column(ForeignKey("tag.id"), nullable=False)
    expected_value: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    default_account_id: Mapped[int | None] = mapped_column(
        ForeignKey("conta.id"), nullable=True
    )
    default_payment_method: Mapped[PaymentMethod | None] = mapped_column(
        Enum(PaymentMethod, name="payment_method"), nullable=True
    )
    due_day: Mapped[int | None] = mapped_column(Integer, nullable=True)
    start_year: Mapped[int] = mapped_column(Integer, nullable=False)
    start_month: Mapped[int] = mapped_column(Integer, nullable=False)

    tag: Mapped["Tag"] = relationship("Tag")
    default_account: Mapped["Conta | None"] = relationship("Conta")


class Preferencias(TimestampMixin, Base):
    """Linha única com as preferências globais do app."""

    __tablename__ = "preferencias"
    # Linha única: só existe a preferência de id 1.
    __table_args__ = (CheckConstraint("id = 1", name="preferencias_linha_unica"),)

    # Dia (1..28) em que começa o mês financeiro. 1 = mês-calendário.
    mes_inicio_dia: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )
