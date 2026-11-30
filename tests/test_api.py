"""Testes dos endpoints JSON."""

import pytest

from app import criar_app


@pytest.fixture()
def cliente():
    app = criar_app()
    app.config.update(TESTING=True)
    return app.test_client()


def test_api_indices_formata_no_padrao_brasileiro(cliente):
    resp = cliente.post(
        "/api/indices",
        json={"area_terreno": "1.200", "area_projecao": "480,5", "taxa_ocupacao_max": "50"},
    )
    dados = resp.get_json()
    assert resp.status_code == 200
    assert dados["indices"]["taxa_ocupacao"]["texto"] == "40,04 %"
    assert dados["indices"]["taxa_ocupacao"]["situacao"]["dentro"] is True
    assert dados["indices"]["coeficiente_aproveitamento"]["valor"] is None
    assert dados["areas"]["area_terreno"]["texto"] == "1.200,00 m²"


def test_api_indices_devolve_erros_por_campo(cliente):
    dados = cliente.post("/api/indices", json={"area_terreno": "0"}).get_json()
    assert dados["ok"] is False
    assert "area_terreno" in dados["erros"]


def test_api_rampa_ok(cliente):
    resp = cliente.post("/api/rampa", json={"modo": "inclinacao", "comprimento": "9,6", "altura": "0,8"})
    dados = resp.get_json()
    assert resp.status_code == 200
    assert dados["valores"]["inclinacao"]["texto"] == "8,33 %"
    assert dados["razao"] == "1:12"
    assert dados["verificacao"]["situacao"] == "Conforme"


def test_api_rampa_erro_422(cliente):
    resp = cliente.post("/api/rampa", json={"modo": "comprimento", "inclinacao": "0", "altura": "1"})
    assert resp.status_code == 422
    assert "inclinacao" in resp.get_json()["erros"]


def test_api_rejeita_corpo_que_nao_e_json(cliente):
    resp = cliente.post("/api/rampa", data="texto", content_type="text/plain")
    assert resp.status_code == 400
