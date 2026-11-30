"""Testes das fórmulas, validações e limites dos índices urbanísticos."""

import pytest

from app.calculos.indices import (
    calcular_indices,
    coeficiente_de_aproveitamento,
    taxa_de_ocupacao,
    taxa_de_permeabilidade,
)
from app.calculos.numeros import ErroDeConversao, converter_numero, formatar_numero


# ---------------------------------------------------------------- números

@pytest.mark.parametrize(
    "entrada, esperado",
    [
        ("12,5", 12.5),
        ("12.5", 12.5),
        ("1.234,56", 1234.56),
        ("1,234.56", 1234.56),
        ("1.234.567", 1234567.0),
        ("1.200", 1200.0),
        ("0.125", 0.125),
        ("12.50", 12.5),
        (" 360 ", 360.0),
        (360, 360.0),
        ("", None),
        (None, None),
    ],
)
def test_converter_numero_aceita_virgula_e_ponto(entrada, esperado):
    assert converter_numero(entrada) == esperado


@pytest.mark.parametrize("entrada", ["abc", "12,5,3", "1e3", "--2", True, float("nan")])
def test_converter_numero_rejeita_texto_invalido(entrada):
    with pytest.raises(ErroDeConversao):
        converter_numero(entrada)


@pytest.mark.parametrize(
    "valor, casas, esperado",
    [(1234.56, 2, "1.234,56"), (0.5, 1, "0,5"), (1_000_000, 0, "1.000.000"), (-0.001, 2, "0,00")],
)
def test_formatar_numero_padrao_brasileiro(valor, casas, esperado):
    assert formatar_numero(valor, casas) == esperado


# ---------------------------------------------------------------- fórmulas

def test_formulas_basicas():
    assert taxa_de_permeabilidade(90, 360) == pytest.approx(25.0)
    assert coeficiente_de_aproveitamento(540, 360) == pytest.approx(1.5)
    assert taxa_de_ocupacao(180, 360) == pytest.approx(50.0)


@pytest.mark.parametrize("funcao", [taxa_de_permeabilidade, coeficiente_de_aproveitamento, taxa_de_ocupacao])
def test_formulas_recusam_terreno_zero(funcao):
    with pytest.raises(ValueError, match="maior que zero"):
        funcao(10, 0)


def test_calculo_completo_com_texto_brasileiro():
    r = calcular_indices(
        {
            "area_terreno": "360,00",
            "area_construida": "540",
            "area_permeavel": "90,0",
            "area_projecao": "180",
        }
    )
    assert r.erros == {}
    assert r.taxa_ocupacao == pytest.approx(50.0)
    assert r.coeficiente_aproveitamento == pytest.approx(1.5)
    assert r.taxa_permeabilidade == pytest.approx(25.0)
    assert r.area_permeavel_total == pytest.approx(90.0)
    assert r.situacoes == {}


def test_coeficiente_maior_que_um_e_aceito():
    r = calcular_indices({"area_terreno": "300", "area_construida": "1200"})
    assert r.erros == {}
    assert r.coeficiente_aproveitamento == pytest.approx(4.0)


def test_cada_indice_e_calculado_independentemente():
    r = calcular_indices({"area_terreno": "400", "area_projecao": "100"})
    assert r.taxa_ocupacao == pytest.approx(25.0)
    assert r.coeficiente_aproveitamento is None
    assert r.taxa_permeabilidade is None
    assert r.erros == {}


def test_sem_terreno_nada_e_calculado_e_nao_ha_erro():
    r = calcular_indices({"area_projecao": "100"})
    assert r.taxa_ocupacao is None
    assert r.erros == {}


# ---------------------------------------------------------------- validações

@pytest.mark.parametrize("terreno", ["0", "-10"])
def test_terreno_precisa_ser_maior_que_zero(terreno):
    r = calcular_indices({"area_terreno": terreno, "area_projecao": "10"})
    assert "maior que zero" in r.erros["area_terreno"]
    assert r.taxa_ocupacao is None


@pytest.mark.parametrize("campo", ["area_permeavel", "area_projecao"])
def test_area_maior_que_terreno_gera_erro_explicativo(campo):
    r = calcular_indices({"area_terreno": "200", campo: "250"})
    assert "maior que o terreno" in r.erros[campo]
    assert "250,00 m²" in r.erros[campo]


def test_erro_em_um_campo_nao_bloqueia_os_outros():
    r = calcular_indices({"area_terreno": "200", "area_projecao": "250", "area_construida": "300"})
    assert "area_projecao" in r.erros
    assert r.coeficiente_aproveitamento == pytest.approx(1.5)


def test_texto_invalido_gera_erro_que_explica_como_corrigir():
    r = calcular_indices({"area_terreno": "trezentos"})
    assert "como 360,5" in r.erros["area_terreno"]


def test_area_negativa_e_recusada():
    r = calcular_indices({"area_terreno": "200", "area_construida": "-5"})
    assert "negativa" in r.erros["area_construida"]


def test_soma_de_projecao_e_permeavel_maior_que_terreno_gera_aviso():
    r = calcular_indices({"area_terreno": "100", "area_projecao": "70", "area_permeavel": "40"})
    assert r.erros == {}
    assert len(r.avisos) == 1


@pytest.mark.parametrize("campo", ["taxa_ocupacao_max", "taxa_permeabilidade_min"])
@pytest.mark.parametrize("valor", ["0", "120"])
def test_limites_percentuais_fora_de_faixa(campo, valor):
    r = calcular_indices({"area_terreno": "100", campo: valor})
    assert "entre 0 e 100" in r.erros[campo]


# ---------------------------------------------------------------- limites legais

def test_taxa_de_ocupacao_dentro_do_limite_com_margem():
    r = calcular_indices({"area_terreno": "500", "area_projecao": "279", "taxa_ocupacao_max": "60"})
    s = r.situacoes["taxa_ocupacao"]
    assert s.dentro
    assert s.margem == pytest.approx(4.2)
    assert s.mensagem.startswith("Dentro do limite, sobram 4,2 pontos percentuais")


def test_taxa_de_ocupacao_fora_do_limite_diz_quanto_reduzir():
    r = calcular_indices({"area_terreno": "500", "area_projecao": "350", "taxa_ocupacao_max": "60"})
    s = r.situacoes["taxa_ocupacao"]
    assert not s.dentro
    assert "Reduza a área de projeção em pelo menos 50,00 m²" in s.mensagem


def test_valor_exatamente_no_limite_esta_dentro():
    r = calcular_indices({"area_terreno": "500", "area_projecao": "300", "taxa_ocupacao_max": "60"})
    assert r.situacoes["taxa_ocupacao"].dentro


def test_coeficiente_fora_do_limite():
    r = calcular_indices(
        {"area_terreno": "400", "area_construida": "1000", "coeficiente_aproveitamento_max": "2"}
    )
    s = r.situacoes["coeficiente_aproveitamento"]
    assert not s.dentro
    assert "200,00 m²" in s.mensagem


def test_permeabilidade_abaixo_do_minimo_diz_quanto_aumentar():
    r = calcular_indices(
        {"area_terreno": "400", "area_permeavel": "40", "taxa_permeabilidade_min": "15"}
    )
    s = r.situacoes["taxa_permeabilidade"]
    assert not s.dentro
    assert "faltam 5,0 pontos percentuais" in s.mensagem
    assert "20,00 m²" in s.mensagem


def test_coeficiente_maximo_invalido():
    r = calcular_indices({"area_terreno": "400", "coeficiente_aproveitamento_max": "0"})
    assert "coeficiente_aproveitamento_max" in r.erros


def test_area_restante_quando_todas_as_areas_cabem():
    r = calcular_indices({"area_terreno": "360", "area_projecao": "180", "area_permeavel": "90"})
    assert r.area_restante == pytest.approx(90.0)


def test_area_restante_fica_vazia_quando_ha_sobreposicao():
    r = calcular_indices({"area_terreno": "100", "area_projecao": "70", "area_permeavel": "40"})
    assert r.area_restante is None
