from datetime import date

from app.services.ciclo import (
    ciclo_anterior,
    ciclo_atual,
    ciclo_completo,
    ciclo_de,
    ciclo_range,
)


def test_ciclo_de():
    assert ciclo_de(date(2026, 10, 25), 25) == (2026, 11)
    assert ciclo_de(date(2026, 10, 24), 25) == (2026, 10)
    assert ciclo_de(date(2026, 11, 24), 25) == (2026, 11)
    assert ciclo_de(date(2025, 12, 25), 25) == (2026, 1)
    assert ciclo_de(date(2026, 11, 1), 1) == (2026, 11)
    assert ciclo_de(date(2026, 11, 30), 1) == (2026, 11)


def test_ciclo_range():
    assert ciclo_range(2026, 11, 25) == (date(2026, 10, 25), date(2026, 11, 24))
    assert ciclo_range(2026, 1, 25) == (date(2025, 12, 25), date(2026, 1, 24))
    assert ciclo_range(2026, 3, 28) == (date(2026, 2, 28), date(2026, 3, 27))
    assert ciclo_range(2026, 2, 1) == (date(2026, 2, 1), date(2026, 2, 28))


def test_ciclo_atual_e_anterior():
    assert ciclo_atual(25, today=date(2026, 10, 26)) == (2026, 11)
    assert ciclo_atual(25, today=date(2026, 12, 31)) == (2027, 1)
    assert ciclo_anterior(2026, 1) == (2025, 12)


def test_ciclo_completo():
    assert ciclo_completo(date(2026, 10, 25), date(2026, 11, 24), 25) == (2026, 11)
    assert ciclo_completo(date(2026, 10, 1), date(2026, 10, 31), 25) is None
    assert ciclo_completo(date(2026, 10, 1), date(2026, 10, 31), 1) == (2026, 10)


def test_hoje_usa_fuso_de_sao_paulo():
    from datetime import datetime, timezone

    from app.services.ciclo import hoje

    # 00:30 UTC de 25/11 ainda é 24/11 às 21:30 em São Paulo
    assert hoje(datetime(2026, 11, 25, 0, 30, tzinfo=timezone.utc)) == date(2026, 11, 24)
    assert hoje(datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc)) == date(2026, 11, 25)
