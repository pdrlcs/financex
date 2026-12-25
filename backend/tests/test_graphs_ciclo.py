"""Gráficos e orçamentos com mês financeiro D=25 (ciclo Nov/26 = 25/10–24/11)."""
from datetime import date

import pytest

from app.graphs import queries
from app.models import Conta, ContaType, Orcamento, Tag, TagType, Transacao, TransacaoType
from app.services.ciclo import set_inicio_dia


@pytest.fixture()
def d25(db):
    set_inicio_dia(db, 25)
    return db


def _tag(db, name="Mercado"):
    t = Tag(name=name, type=TagType.despesa, color="#FF0000")
    db.add(t)
    db.flush()
    return t


def _conta(db):
    c = Conta(name="Nubank", type=ContaType.banco, color="#820AD1")
    db.add(c)
    db.flush()
    return c


def _despesa(db, conta, value, d, tag=None):
    db.add(Transacao(
        type=TransacaoType.despesa, value=value, date=d,
        account_id=conta.id, tag_id=tag.id if tag else None,
    ))
    db.flush()


def _orcamento(db, tag, year, month, limit):
    db.add(Orcamento(tag_id=tag.id, start_year=year, start_month=month, limit_value=limit))
    db.flush()


# ─── Orçamentos ───────────────────────────────────────────────────────────────

def test_orcamento_progresso_usa_ciclo(d25):
    tag, conta = _tag(d25), _conta(d25)
    _orcamento(d25, tag, 2026, 11, 100)
    _despesa(d25, conta, 30, date(2026, 10, 24), tag)
    _despesa(d25, conta, 40, date(2026, 10, 25), tag)
    itens = queries.orcamento_progresso(d25, 2026, 11)["itens"]
    assert itens[0]["realizado"] == 40.0


def test_orcamento_realizado_usa_ciclo(d25):
    tag, conta = _tag(d25), _conta(d25)
    _orcamento(d25, tag, 2026, 11, 100)
    _despesa(d25, conta, 30, date(2026, 10, 24), tag)
    _despesa(d25, conta, 40, date(2026, 10, 25), tag)
    _despesa(d25, conta, 5, date(2026, 11, 25), tag)
    d = queries.orcamento_realizado(d25, 2026, 11)
    assert d["datasets"][1]["data"] == [40.0]


def test_alerta_estouro_projeta_pelo_dia_do_ciclo(d25):
    tag, conta = _tag(d25), _conta(d25)
    _orcamento(d25, tag, 2026, 11, 100)
    _despesa(d25, conta, 20, date(2026, 10, 25), tag)
    alertas = queries.orcamento_alerta_estouro(d25, 2026, 11, today=date(2026, 10, 26))["alertas"]
    assert alertas[0]["projecao_fim_mes"] == 310.0
