"""Cálculo de índices urbanísticos: ocupação, aproveitamento e permeabilidade.

Módulo puro, sem dependência do Flask. Cada índice é calculado assim que os
campos de que ele depende estiverem válidos, sem exigir os demais.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from app.calculos.numeros import ErroDeConversao, converter_numero, formatar_numero

# Nomes que a pessoa entende, usados nas mensagens de erro.
ROTULOS: dict[str, str] = {
    "area_terreno": "área do terreno",
    "area_construida": "área construída",
    "area_permeavel": "área permeável",
    "area_projecao": "área de projeção",
    "taxa_ocupacao_max": "taxa de ocupação máxima",
    "coeficiente_aproveitamento_max": "coeficiente de aproveitamento máximo",
    "taxa_permeabilidade_min": "taxa de permeabilidade mínima",
}


# --------------------------------------------------------------------------
# Fórmulas
# --------------------------------------------------------------------------


def taxa_de_permeabilidade(area_permeavel: float, area_terreno: float) -> float:
    """Calcula a taxa de permeabilidade em porcentagem.

    Fórmula: ``area_permeavel / area_terreno * 100``.

    Args:
        area_permeavel: Área permeável, em m².
        area_terreno: Área total do terreno, em m² (maior que zero).

    Returns:
        Taxa de permeabilidade em %.

    Raises:
        ValueError: Se a área do terreno não for maior que zero.
    """
    _exigir_terreno_positivo(area_terreno)
    return area_permeavel / area_terreno * 100


def coeficiente_de_aproveitamento(area_construida: float, area_terreno: float) -> float:
    """Calcula o coeficiente de aproveitamento (adimensional).

    Fórmula: ``area_construida / area_terreno``. Valores acima de 1 são normais
    em edifícios de vários pavimentos.

    Args:
        area_construida: Soma das áreas de todos os pavimentos, em m².
        area_terreno: Área total do terreno, em m² (maior que zero).

    Returns:
        Coeficiente de aproveitamento.

    Raises:
        ValueError: Se a área do terreno não for maior que zero.
    """
    _exigir_terreno_positivo(area_terreno)
    return area_construida / area_terreno


def taxa_de_ocupacao(area_projecao: float, area_terreno: float) -> float:
    """Calcula a taxa de ocupação em porcentagem.

    Fórmula: ``area_projecao / area_terreno * 100``.

    Args:
        area_projecao: Área de projeção da construção (toda a área coberta), em m².
        area_terreno: Área total do terreno, em m² (maior que zero).

    Returns:
        Taxa de ocupação em %.

    Raises:
        ValueError: Se a área do terreno não for maior que zero.
    """
    _exigir_terreno_positivo(area_terreno)
    return area_projecao / area_terreno * 100


def _exigir_terreno_positivo(area_terreno: float) -> None:
    if area_terreno <= 0:
        raise ValueError(
            "A área do terreno precisa ser maior que zero para calcular os índices."
        )


# --------------------------------------------------------------------------
# Comparação com limites legais
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class SituacaoLimite:
    """Resultado da comparação de um índice com o limite informado."""

    dentro: bool
    limite: float
    margem: float
    mensagem: str

    def como_dict(self) -> dict[str, Any]:
        """Representação serializável em JSON."""
        return {
            "dentro": self.dentro,
            "limite": self.limite,
            "margem": round(self.margem, 6),
            "mensagem": self.mensagem,
        }


def _pp(valor: float) -> str:
    texto = formatar_numero(valor, 1)
    unidade = "ponto percentual" if texto == "1,0" else "pontos percentuais"
    return f"{texto} {unidade}"


def comparar_taxa_ocupacao(taxa: float, maxima: float, area_terreno: float) -> SituacaoLimite:
    """Compara a taxa de ocupação com a máxima permitida.

    Args:
        taxa: Taxa de ocupação calculada, em %.
        maxima: Taxa de ocupação máxima da zona, em %.
        area_terreno: Área do terreno, em m², para traduzir a margem em área.

    Returns:
        Situação com margem em pontos percentuais e mensagem pronta.
    """
    margem = maxima - taxa
    area = abs(margem) / 100 * area_terreno
    if margem >= 0:
        msg = (
            f"Dentro do limite, sobram {_pp(margem)} "
            f"(cerca de {formatar_numero(area)} m² de projeção)."
        )
    else:
        msg = (
            f"Fora do limite, passa {_pp(-margem)}. Reduza a área de projeção "
            f"em pelo menos {formatar_numero(area)} m²."
        )
    return SituacaoLimite(margem >= 0, maxima, margem, msg)


def comparar_coeficiente(coeficiente: float, maximo: float, area_terreno: float) -> SituacaoLimite:
    """Compara o coeficiente de aproveitamento com o máximo permitido.

    Args:
        coeficiente: Coeficiente calculado.
        maximo: Coeficiente máximo da zona.
        area_terreno: Área do terreno, em m², para traduzir a margem em área.

    Returns:
        Situação com margem no próprio coeficiente e mensagem pronta.
    """
    margem = maximo - coeficiente
    area = abs(margem) * area_terreno
    if margem >= 0:
        msg = (
            f"Dentro do limite, sobram {formatar_numero(margem)} no coeficiente "
            f"(cerca de {formatar_numero(area)} m² de área construída)."
        )
    else:
        msg = (
            f"Fora do limite, passa {formatar_numero(-margem)} no coeficiente. "
            f"Reduza a área construída em pelo menos {formatar_numero(area)} m²."
        )
    return SituacaoLimite(margem >= 0, maximo, margem, msg)


def comparar_taxa_permeabilidade(taxa: float, minima: float, area_terreno: float) -> SituacaoLimite:
    """Compara a taxa de permeabilidade com a mínima exigida.

    Args:
        taxa: Taxa de permeabilidade calculada, em %.
        minima: Taxa de permeabilidade mínima da zona, em %.
        area_terreno: Área do terreno, em m², para traduzir a margem em área.

    Returns:
        Situação com margem em pontos percentuais e mensagem pronta.
    """
    margem = taxa - minima
    area = abs(margem) / 100 * area_terreno
    if margem >= 0:
        msg = (
            f"Dentro do limite, sobram {_pp(margem)} "
            f"(cerca de {formatar_numero(area)} m² de área permeável)."
        )
    else:
        msg = (
            f"Fora do limite, faltam {_pp(-margem)}. Aumente a área permeável "
            f"em pelo menos {formatar_numero(area)} m²."
        )
    return SituacaoLimite(margem >= 0, minima, margem, msg)


# --------------------------------------------------------------------------
# Leitura e validação das entradas
# --------------------------------------------------------------------------


@dataclass
class ResultadoIndices:
    """Resultado parcial ou completo do cálculo de índices."""

    taxa_ocupacao: float | None = None
    coeficiente_aproveitamento: float | None = None
    taxa_permeabilidade: float | None = None
    area_permeavel_total: float | None = None
    area_restante: float | None = None
    situacoes: dict[str, SituacaoLimite] = field(default_factory=dict)
    erros: dict[str, str] = field(default_factory=dict)
    avisos: list[str] = field(default_factory=list)
    entradas_validas: dict[str, float] = field(default_factory=dict)


def _ler(dados: Mapping[str, Any], campo: str, erros: dict[str, str]) -> float | None:
    try:
        return converter_numero(dados.get(campo))
    except ErroDeConversao:
        erros[campo] = (
            f"Não reconhecemos o valor da {ROTULOS[campo]} como número. "
            "Digite só algarismos, com vírgula ou ponto para decimais, como 360,5."
        )
        return None


def _validar_area(nome: str, valor: float | None, erros: dict[str, str]) -> float | None:
    if valor is None:
        return None
    if valor < 0:
        erros[nome] = f"A {ROTULOS[nome]} não pode ser negativa. Informe um valor a partir de zero."
        return None
    return valor


def _validar_percentual(nome: str, valor: float | None, erros: dict[str, str]) -> float | None:
    if valor is None:
        return None
    if valor <= 0 or valor > 100:
        erros[nome] = (
            f"A {ROTULOS[nome]} precisa estar entre 0 e 100 %. "
            "Confira o valor na lei de uso e ocupação do solo do município."
        )
        return None
    return valor


def calcular_indices(dados: Mapping[str, Any]) -> ResultadoIndices:
    """Lê, valida e calcula todos os índices que for possível.

    Os campos podem vir como texto (aceitando vírgula ou ponto) ou número.
    Campos vazios não geram erro: o índice correspondente só fica sem valor.

    Args:
        dados: Mapeamento com ``area_terreno``, ``area_construida``,
            ``area_permeavel``, ``area_projecao`` e, opcionalmente,
            ``taxa_ocupacao_max``, ``coeficiente_aproveitamento_max`` e
            ``taxa_permeabilidade_min``.

    Returns:
        ``ResultadoIndices`` com os índices calculados, as comparações com os
        limites informados, os erros por campo e avisos gerais.
    """
    r = ResultadoIndices()
    erros = r.erros

    terreno = _ler(dados, "area_terreno", erros)
    construida = _ler(dados, "area_construida", erros)
    permeavel = _ler(dados, "area_permeavel", erros)
    projecao = _ler(dados, "area_projecao", erros)
    to_max = _ler(dados, "taxa_ocupacao_max", erros)
    ca_max = _ler(dados, "coeficiente_aproveitamento_max", erros)
    tp_min = _ler(dados, "taxa_permeabilidade_min", erros)

    if terreno is not None and terreno <= 0:
        erros["area_terreno"] = (
            "A área do terreno precisa ser maior que zero, porque todos os "
            "índices são divididos por ela."
        )
        terreno = None

    construida = _validar_area("area_construida", construida, erros)
    permeavel = _validar_area("area_permeavel", permeavel, erros)
    projecao = _validar_area("area_projecao", projecao, erros)

    if terreno is not None:
        for nome, valor in (("area_permeavel", permeavel), ("area_projecao", projecao)):
            if valor is not None and valor > terreno:
                erros[nome] = (
                    f"A {ROTULOS[nome]} ({formatar_numero(valor)} m²) é maior que o "
                    f"terreno ({formatar_numero(terreno)} m²). Ela precisa caber "
                    "dentro do lote: confira os dois valores."
                )
        if "area_permeavel" in erros:
            permeavel = None
        if "area_projecao" in erros:
            projecao = None

    to_max = _validar_percentual("taxa_ocupacao_max", to_max, erros)
    tp_min = _validar_percentual("taxa_permeabilidade_min", tp_min, erros)
    if ca_max is not None and ca_max <= 0:
        erros["coeficiente_aproveitamento_max"] = (
            "O coeficiente de aproveitamento máximo precisa ser maior que zero. "
            "Confira o valor na lei de uso e ocupação do solo do município."
        )
        ca_max = None

    if terreno is None:
        return r

    for nome, valor in (
        ("area_terreno", terreno),
        ("area_construida", construida),
        ("area_permeavel", permeavel),
        ("area_projecao", projecao),
    ):
        if valor is not None:
            r.entradas_validas[nome] = valor

    if projecao is not None:
        r.taxa_ocupacao = taxa_de_ocupacao(projecao, terreno)
        if to_max is not None:
            r.situacoes["taxa_ocupacao"] = comparar_taxa_ocupacao(r.taxa_ocupacao, to_max, terreno)

    if construida is not None:
        r.coeficiente_aproveitamento = coeficiente_de_aproveitamento(construida, terreno)
        if ca_max is not None:
            r.situacoes["coeficiente_aproveitamento"] = comparar_coeficiente(
                r.coeficiente_aproveitamento, ca_max, terreno
            )

    if permeavel is not None:
        r.taxa_permeabilidade = taxa_de_permeabilidade(permeavel, terreno)
        r.area_permeavel_total = permeavel
        if tp_min is not None:
            r.situacoes["taxa_permeabilidade"] = comparar_taxa_permeabilidade(
                r.taxa_permeabilidade, tp_min, terreno
            )

    if projecao is not None and permeavel is not None and projecao + permeavel <= terreno:
        # Parte do lote que não é coberta nem permeável (pisos, acessos etc.).
        r.area_restante = terreno - projecao - permeavel

    if projecao is not None and permeavel is not None and projecao + permeavel > terreno:
        r.avisos.append(
            "A soma da área de projeção com a área permeável passa a área do terreno. "
            "Isso só faz sentido se parte da área coberta for permeável, como uma "
            "cobertura verde sobre solo natural. Se não for o caso, confira os valores."
        )

    return r
