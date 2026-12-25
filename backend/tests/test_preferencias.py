import pytest


def test_default_e_1(client):
    assert client.get("/configs/preferencias").json() == {"mes_inicio_dia": 1}


def test_put_atualiza(client):
    r = client.put("/configs/preferencias", json={"mes_inicio_dia": 25})
    assert r.status_code == 200
    assert r.json() == {"mes_inicio_dia": 25}
    assert client.get("/configs/preferencias").json() == {"mes_inicio_dia": 25}


@pytest.mark.parametrize("v", [0, 29])
def test_put_rejeita_fora_do_intervalo(client, v):
    r = client.put("/configs/preferencias", json={"mes_inicio_dia": v})
    assert r.status_code == 422


def _conta_selects_preferencias(db, fn):
    from sqlalchemy import event

    hits = []

    def before(conn, cursor, statement, *args):
        if "FROM preferencias" in statement:
            hits.append(statement)

    engine = db.get_bind().engine
    event.listen(engine, "before_cursor_execute", before)
    try:
        fn()
    finally:
        event.remove(engine, "before_cursor_execute", before)
    return len(hits)


def test_dia_de_inicio_lido_uma_vez_por_request(client, db):
    client.put("/configs/preferencias", json={"mes_inicio_dia": 25})
    db.info.clear()  # simula uma sessão nova (um request novo)
    n = _conta_selects_preferencias(
        db,
        lambda: client.get(
            "/graphs/investimentos/acumulado",
            params={"date_from": "2026-01-01", "date_to": "2026-12-31"},
        ),
    )
    assert n == 1


def test_preferencias_so_aceita_uma_linha(db):
    from sqlalchemy.exc import IntegrityError

    from app.models import Preferencias
    from app.services.ciclo import set_inicio_dia

    set_inicio_dia(db, 25)  # cria a linha única
    with pytest.raises(IntegrityError):
        with db.begin_nested():  # savepoint: não derruba a transação da fixture
            db.add(Preferencias(mes_inicio_dia=10))
            db.flush()
