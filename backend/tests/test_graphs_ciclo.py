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


# ─── Gráficos ─────────────────────────────────────────────────────────────────

def test_por_mes_agrupa_por_ciclo(d25):
    conta = _conta(d25)
    _despesa(d25, conta, 100, date(2026, 10, 24))
    _despesa(d25, conta, 50, date(2026, 10, 25))
    d = queries.por_mes(d25, date(2026, 9, 25), date(2026, 11, 24))
    assert d["labels"] == ["Out/26", "Nov/26"]
    assert d["datasets"][1]["data"] == [100.0, 50.0]


def test_variacao_tags_compara_ciclo_anterior(d25):
    tag, conta = _tag(d25), _conta(d25)
    _despesa(d25, conta, 1000, date(2026, 9, 24), tag)  # ciclo Set: fora da comparação
    _despesa(d25, conta, 80, date(2026, 9, 25), tag)
    _despesa(d25, conta, 40, date(2026, 10, 25), tag)
    d = queries.variacao_tags(d25, date(2026, 10, 25), date(2026, 11, 24))
    assert d["meta"]["absolutos"]["Mercado"] == {"atual": 40.0, "anterior": 80.0}


def test_burndown_eixo_do_ciclo(d25):
    conta = _conta(d25)
    _despesa(d25, conta, 10, date(2026, 10, 25))
    _despesa(d25, conta, 5, date(2026, 10, 26))
    d = queries.burndown(d25, today=date(2026, 10, 26))
    assert d["labels"][0] == "25"
    assert d["labels"][-1] == "24"
    assert len(d["labels"]) == 31
    assert d["datasets"][0]["data"][:3] == [10.0, 15.0, None]


def test_burndown_media_historica_por_dia_do_ciclo(d25):
    conta = _conta(d25)
    # 1º dia do ciclo Out/26 (25/09) e do ciclo Set/26 (25/08)
    _despesa(d25, conta, 30, date(2026, 9, 25))
    _despesa(d25, conta, 10, date(2026, 8, 25))
    d = queries.burndown(d25, today=date(2026, 10, 26))
    assert d["datasets"][1]["data"][0] == 20.0


def test_run_rate_por_ciclo(d25):
    conta = _conta(d25)
    _despesa(d25, conta, 10, date(2026, 10, 25))
    _despesa(d25, conta, 5, date(2026, 10, 26))
    d = queries.previsao_run_rate(d25, today=date(2026, 10, 26))
    assert d == {"gasto_ate_agora": 15.0, "dia_atual": 2, "dias_no_mes": 31, "projecao_fim_mes": 232.5}


def test_sazonalidade_ano_do_ciclo(d25):
    conta = _conta(d25)
    _despesa(d25, conta, 70, date(2025, 12, 26))
    d = queries.previsao_sazonalidade(d25, date(2026, 1, 1), date(2026, 12, 31), today=date(2026, 6, 1))
    assert d["datasets"][0]["label"] == "2026"
    assert d["datasets"][0]["data"][0] == 70.0


def test_sazonalidade_virada_de_ano_usa_ano_do_ciclo(d25):
    d = queries.previsao_sazonalidade(d25, date(2026, 1, 1), date(2026, 12, 31), today=date(2026, 12, 26))
    assert d["datasets"][0]["label"] == "2027"


def test_default_period_e_o_ciclo_atual(client, d25):
    from app.services.ciclo import ciclo_atual, ciclo_range
    inicio, fim = ciclo_range(*ciclo_atual(25), 25)
    conta = _conta(d25)
    _despesa(d25, conta, 77, inicio)
    _despesa(d25, conta, 3, fim)
    assert client.get("/graphs/resumo").json()["despesas"] == 80.0


def test_orcamento_rotas_default_sao_o_ciclo_atual(client, d25):
    from app.services.ciclo import ciclo_atual, ciclo_range
    y, m = ciclo_atual(25)
    _, fim = ciclo_range(y, m, 25)
    tag, conta = _tag(d25), _conta(d25)
    _orcamento(d25, tag, y, m, 100)
    _despesa(d25, conta, 12, fim, tag)
    itens = client.get("/graphs/orcamento/progresso").json()["itens"]
    assert itens[0]["realizado"] == 12.0


# ─── Séries por ciclo (D=25) que faltavam ─────────────────────────────────────

def _tag_inv(db, name="Tesouro"):
    t = Tag(name=name, type=TagType.investimento, color="#00AA00")
    db.add(t)
    db.flush()
    return t


def _tx(db, conta, t_type, value, d, tag):
    db.add(Transacao(type=t_type, value=value, date=d, account_id=conta.id, tag_id=tag.id))
    db.flush()


def test_por_tag_temporal_agrupa_por_ciclo(d25):
    tag, conta = _tag(d25), _conta(d25)
    _despesa(d25, conta, 100, date(2026, 10, 24), tag)
    _despesa(d25, conta, 50, date(2026, 10, 25), tag)
    d = queries.por_tag_temporal(d25, date(2026, 9, 25), date(2026, 11, 24))
    assert d["labels"] == ["Out/26", "Nov/26"]
    assert d["datasets"][0]["data"] == [100.0, 50.0]


def test_investimentos_aporte_liquido_por_ciclo(d25):
    tag, conta = _tag_inv(d25), _conta(d25)
    _tx(d25, conta, TransacaoType.investimento, 200, date(2026, 10, 25), tag)
    _tx(d25, conta, TransacaoType.retirada_investimento, 50, date(2026, 11, 24), tag)
    d = queries.investimentos_aporte(d25, date(2026, 10, 25), date(2026, 11, 24))
    assert d["labels"] == ["Nov/26"]
    assert d["datasets"][0]["data"] == [150.0]


def test_investimentos_acumulado_saldo_anterior_por_ciclo(d25):
    tag, conta = _tag_inv(d25), _conta(d25)
    _tx(d25, conta, TransacaoType.investimento, 300, date(2026, 9, 30), tag)   # ciclo Out
    _tx(d25, conta, TransacaoType.investimento, 200, date(2026, 10, 25), tag)  # ciclo Nov
    d = queries.investimentos_acumulado(d25, date(2026, 10, 25), date(2026, 11, 24))
    assert d["labels"] == ["Nov/26"]
    assert d["datasets"][0]["data"] == [500.0]
