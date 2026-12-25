"""Mês financeiro (ciclo).

Com dia de início D, o ciclo "M/AAAA" vai do dia D do mês anterior até o dia
D-1 de M — o ciclo leva o nome do mês em que termina. Com D = 1 o ciclo é o
mês-calendário. Toda a aritmética de ciclo do backend passa por aqui.
"""
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from typing import Optional, Tuple
from zoneinfo import ZoneInfo

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Preferencias
from app.settings import settings

YearMonth = Tuple[int, int]


def hoje(now: Optional[datetime] = None) -> date:
    """Data de hoje no fuso do usuário (`settings.timezone`), não no do servidor."""
    return (now or datetime.now(timezone.utc)).astimezone(ZoneInfo(settings.timezone)).date()


_CACHE_KEY = "mes_inicio_dia"


def get_inicio_dia(db: Session) -> int:
    """Dia de início, lido do banco uma vez por sessão (= por request)."""
    if _CACHE_KEY not in db.info:
        pref = db.query(Preferencias).order_by(Preferencias.id).first()
        db.info[_CACHE_KEY] = pref.mes_inicio_dia if pref else 1
    return db.info[_CACHE_KEY]


def set_inicio_dia(db: Session, dia: int) -> None:
    pref = db.query(Preferencias).order_by(Preferencias.id).first()
    if pref is None:
        db.add(Preferencias(id=1, mes_inicio_dia=dia))
    else:
        pref.mes_inicio_dia = dia
    db.flush()
    db.info[_CACHE_KEY] = dia


def _add_months(year: int, month: int, n: int) -> YearMonth:
    idx = year * 12 + (month - 1) + n
    return idx // 12, idx % 12 + 1


def ciclo_de(d: date, inicio_dia: int) -> YearMonth:
    shifted = d - timedelta(days=inicio_dia - 1)
    if inicio_dia > 1:
        return _add_months(shifted.year, shifted.month, 1)
    return shifted.year, shifted.month


def ciclo_range(year: int, month: int, inicio_dia: int) -> Tuple[date, date]:
    if inicio_dia == 1:
        return date(year, month, 1), date(year, month, monthrange(year, month)[1])
    py, pm = _add_months(year, month, -1)
    return date(py, pm, inicio_dia), date(year, month, inicio_dia - 1)


def ciclo_atual(inicio_dia: int, today: Optional[date] = None) -> YearMonth:
    return ciclo_de(today or hoje(), inicio_dia)


def ciclo_anterior(year: int, month: int) -> YearMonth:
    return _add_months(year, month, -1)


def ciclo_completo(date_from: date, date_to: date, inicio_dia: int) -> Optional[YearMonth]:
    """(ano, mês) se o range é exatamente um ciclo; senão None."""
    ym = ciclo_de(date_from, inicio_dia)
    if (date_from, date_to) == ciclo_range(*ym, inicio_dia):
        return ym
    return None


def period_expr(column, granularity: str, inicio_dia: int):
    """Expressão SQL de agrupamento temporal.

    `month` vira o ciclo, rotulado pelo dia 1 do mês que lhe dá nome (então
    os rótulos "Nov/26" continuam saindo do mês do timestamp). As demais
    granularidades seguem o `date_trunc` puro.
    """
    if granularity != "month":
        return func.date_trunc(granularity, column)
    base = func.date_trunc("month", column - func.make_interval(0, 0, 0, inicio_dia - 1))
    if inicio_dia > 1:
        return base + func.make_interval(0, 1)
    return base
