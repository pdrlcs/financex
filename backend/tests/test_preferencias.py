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
