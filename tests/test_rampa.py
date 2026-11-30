"""Testes das fórmulas de rampa e da verificação NBR 9050."""

import math

import pytest

from app.calculos.rampa import (
    ErroRampa,
    calcular_altura,
    calcular_comprimento,
    calcular_inclinacao,
    formatar_razao,
    inclinacao_em_graus,
    resolver_rampa,
    verificar_nbr9050,
)


# ---------------------------------------------------------------- fórmulas

def test_formulas_sao_consistentes_entre_si():
    i = calcular_inclinacao(12, 0.8)
    assert i == pytest.approx(6.6667, rel=1e-4)
    assert calcular_comprimento(i, 0.8) == pytest.approx(12)
    assert calcular_altura(i, 12) == pytest.approx(0.8)


def test_graus_e_razao():
    assert inclinacao_em_graus(100) == pytest.approx(45)
    assert inclinacao_em_graus(8.33) == pytest.approx(math.degrees(math.atan(0.0833)))
    assert formatar_razao(100 / 12) == "1:12"
    assert formatar_razao(6.25) == "1:16"
    assert formatar_razao(6.4516) == "1:15,5"
    assert formatar_razao(100) == "1:1"
    assert formatar_razao(300) == "3:1"
    assert formatar_razao(250) == "2,5:1"


def test_divisao_por_zero_vira_mensagem_explicativa():
    with pytest.raises(ErroRampa) as e:
        calcular_inclinacao(0, 1)
    assert "parede" in e.value.erros["comprimento"]
    with pytest.raises(ErroRampa) as e:
        calcular_comprimento(0, 1)
    assert "infinito" in e.value.erros["inclinacao"]


# ---------------------------------------------------------------- resolução

@pytest.mark.parametrize(
    "modo, dados, esperado",
    [
        ("inclinacao", {"comprimento": "16", "altura": "1"}, {"inclinacao": 6.25}),
        ("comprimento", {"inclinacao": "8,33", "altura": "0,5"}, {"comprimento": 6.0024}),
        ("altura", {"inclinacao": "5", "comprimento": "10"}, {"altura": 0.5}),
    ],
)
def test_resolver_cada_modo(modo, dados, esperado):
    r = resolver_rampa(modo, dados)
    for campo, valor in esperado.items():
        assert getattr(r, campo) == pytest.approx(valor, rel=1e-3)


def test_modo_desconhecido():
    with pytest.raises(ErroRampa) as e:
        resolver_rampa("volume", {})
    assert "modo" in e.value.erros


@pytest.mark.parametrize("valor", ["0", "-2"])
def test_valores_precisam_ser_maiores_que_zero(valor):
    with pytest.raises(ErroRampa) as e:
        resolver_rampa("inclinacao", {"comprimento": valor, "altura": "1"})
    assert "maior que zero" in e.value.erros["comprimento"]


def test_campos_vazios_pedem_preenchimento():
    with pytest.raises(ErroRampa) as e:
        resolver_rampa("altura", {"inclinacao": "", "comprimento": None})
    assert e.value.erros["inclinacao"] == "Informe a inclinação em %."
    assert e.value.erros["comprimento"] == "Informe o comprimento em m."


def test_texto_invalido():
    with pytest.raises(ErroRampa) as e:
        resolver_rampa("inclinacao", {"comprimento": "doze", "altura": "1"})
    assert "como 0,80" in e.value.erros["comprimento"]


# ---------------------------------------------------------------- NBR 9050

@pytest.mark.parametrize("i", [1, 4.99, 5.0])
def test_ate_cinco_por_cento_nao_e_rampa(i):
    v = verificar_nbr9050(i, 3.0)
    assert v.conforme
    assert "não é considerada rampa" in v.regra


@pytest.mark.parametrize(
    "i, h, conforme",
    [
        (5.01, 1.50, True),
        (6.25, 1.50, True),
        (6.25, 1.51, False),
        (6.26, 0.80, True),
        (8.33, 0.80, True),
        (100 / 12, 0.80, True),  # 1:12 exato
        (8.33, 0.81, False),
        (8.34, 0.10, False),
        (12, 0.30, False),
    ],
)
def test_limites_de_conformidade(i, h, conforme):
    assert verificar_nbr9050(i, h).conforme is conforme


def test_situacao_em_texto():
    assert verificar_nbr9050(6, 1).situacao == "Conforme"
    assert verificar_nbr9050(10, 1).situacao == "Não conforme"


def test_acima_do_maximo_sugere_comprimento_minimo():
    v = verificar_nbr9050(10, 0.5)
    assert "8,33 %" in v.regra
    assert "6,00 m" in v.ajuste  # 0,5 * 12


def test_desnivel_excedido_sugere_segmentos_e_inclinacao_menor():
    v = verificar_nbr9050(8, 1.2)
    assert not v.conforme
    assert "2 segmentos" in v.ajuste
    assert "6,25 %" in v.ajuste


def test_desnivel_grande_na_faixa_baixa_sugere_segmentos():
    v = verificar_nbr9050(6, 3.2)
    assert "3 segmentos de até 1,50 m" in v.ajuste


def test_conforme_nao_tem_ajuste():
    assert verificar_nbr9050(7, 0.5).ajuste is None
