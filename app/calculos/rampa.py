"""Cálculo de rampas: inclinação, comprimento ou altura, e verificação NBR 9050.

Módulo puro, sem dependência do Flask. Comprimento e altura em metros,
inclinação em porcentagem.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Literal, Mapping

from app.calculos.constantes import (
    CASAS_COMPARACAO,
    FAIXAS_RAMPA,
    INCLINACAO_LIMITE_NAO_RAMPA,
    INCLINACAO_MAXIMA_RAMPA,
)
from app.calculos.numeros import ErroDeConversao, converter_numero, formatar_numero

Modo = Literal["inclinacao", "comprimento", "altura"]

MODOS: dict[str, tuple[str, str]] = {
    "inclinacao": ("comprimento", "altura"),
    "comprimento": ("inclinacao", "altura"),
    "altura": ("inclinacao", "comprimento"),
}

ROTULOS: dict[str, str] = {
    "comprimento": "comprimento",
    "altura": "altura",
    "inclinacao": "inclinação",
}


class ErroRampa(ValueError):
    """Erro de validação com mensagens por campo."""

    def __init__(self, erros: dict[str, str]) -> None:
        super().__init__("; ".join(erros.values()))
        self.erros = erros


# --------------------------------------------------------------------------
# Fórmulas
# --------------------------------------------------------------------------


def calcular_inclinacao(comprimento: float, altura: float) -> float:
    """Calcula a inclinação da rampa em porcentagem.

    Fórmula: ``i = (h / c) * 100``.

    Args:
        comprimento: Projeção horizontal da rampa (c), em metros.
        altura: Desnível vencido (h), em metros.

    Returns:
        Inclinação em %.

    Raises:
        ErroRampa: Se o comprimento não for maior que zero.
    """
    if comprimento <= 0:
        raise ErroRampa(
            {
                "comprimento": (
                    "O comprimento precisa ser maior que zero: com comprimento "
                    "zero a rampa seria uma parede e a inclinação não existe."
                )
            }
        )
    return altura / comprimento * 100


def calcular_comprimento(inclinacao: float, altura: float) -> float:
    """Calcula o comprimento (projeção horizontal) da rampa em metros.

    Fórmula: ``c = (h / i) * 100``.

    Args:
        inclinacao: Inclinação (i), em %.
        altura: Desnível vencido (h), em metros.

    Returns:
        Comprimento em metros.

    Raises:
        ErroRampa: Se a inclinação não for maior que zero.
    """
    if inclinacao <= 0:
        raise ErroRampa(
            {
                "inclinacao": (
                    "A inclinação precisa ser maior que zero: com 0 % a rampa "
                    "nunca venceria o desnível e o comprimento seria infinito."
                )
            }
        )
    return altura / inclinacao * 100


def calcular_altura(inclinacao: float, comprimento: float) -> float:
    """Calcula a altura (desnível) vencida pela rampa em metros.

    Fórmula: ``h = (c * i) / 100``.

    Args:
        inclinacao: Inclinação (i), em %.
        comprimento: Projeção horizontal (c), em metros.

    Returns:
        Altura em metros.
    """
    return comprimento * inclinacao / 100


def inclinacao_em_graus(inclinacao: float) -> float:
    """Converte a inclinação de porcentagem para graus.

    Args:
        inclinacao: Inclinação em %.

    Returns:
        Ângulo com a horizontal, em graus.
    """
    return math.degrees(math.atan(inclinacao / 100))


def razao_um_para_n(inclinacao: float) -> float:
    """Retorna o ``n`` da razão 1:n equivalente à inclinação.

    Uma inclinação de 8,33 % equivale a 1:12 (sobe 1 a cada 12 na horizontal).

    Args:
        inclinacao: Inclinação em %, maior que zero.

    Returns:
        O valor ``n``.

    Raises:
        ErroRampa: Se a inclinação não for maior que zero.
    """
    if inclinacao <= 0:
        raise ErroRampa({"inclinacao": "A inclinação precisa ser maior que zero para virar razão 1:n."})
    return 100 / inclinacao


def formatar_razao(inclinacao: float) -> str:
    """Formata a inclinação como razão ``1:n`` no padrão brasileiro.

    Args:
        inclinacao: Inclinação em %, maior que zero.

    Acima de 100 % a rampa sobe mais do que avança, e ``1:n`` teria ``n``
    menor que 1 (``"1:0,3"``), o que é difícil de ler. Nesse caso a razão é
    escrita como ``m:1`` (sobe ``m`` a cada 1 na horizontal).

    Returns:
        Texto como ``"1:12"``, ``"1:15,5"`` ou ``"3:1"``.
    """
    n = razao_um_para_n(inclinacao)
    if n < 1:
        m = inclinacao / 100
        casas = 0 if abs(m - round(m)) < 0.05 else 1
        return f"{formatar_numero(round(m) if casas == 0 else m, casas)}:1"
    if abs(n - round(n)) < 0.05:
        return f"1:{formatar_numero(round(n), 0)}"
    return f"1:{formatar_numero(n, 1)}"


# --------------------------------------------------------------------------
# Verificação NBR 9050
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class VerificacaoNBR:
    """Resultado da verificação de uma rampa (um segmento) frente à NBR 9050."""

    conforme: bool
    regra: str
    explicacao: str
    ajuste: str | None

    @property
    def situacao(self) -> str:
        """``"Conforme"`` ou ``"Não conforme"``."""
        return "Conforme" if self.conforme else "Não conforme"

    def como_dict(self) -> dict[str, Any]:
        """Representação serializável em JSON."""
        return {
            "conforme": self.conforme,
            "situacao": self.situacao,
            "regra": self.regra,
            "explicacao": self.explicacao,
            "ajuste": self.ajuste,
        }


def _m(valor: float) -> str:
    return f"{formatar_numero(valor)} m"


def _sugestao_para_altura(altura: float) -> str:
    """Monta o caminho mais curto para uma altura ficar conforme."""
    faixa_baixa, faixa_alta = FAIXAS_RAMPA
    if altura <= faixa_alta.desnivel_max:
        return (
            f"Aumente o comprimento para pelo menos {_m(altura * 12)}, o que leva a "
            f"inclinação para 8,33 % (1:12)."
        )
    if altura <= faixa_baixa.desnivel_max:
        segmentos = math.ceil(altura / faixa_alta.desnivel_max)
        return (
            f"Use inclinação de até 6,25 % (1:16), com comprimento de pelo menos "
            f"{_m(altura * 16)}, ou divida o desnível em {segmentos} segmentos de "
            f"até 0,80 m a 8,33 %, com patamares entre eles."
        )
    seg_baixa = math.ceil(altura / faixa_baixa.desnivel_max)
    seg_alta = math.ceil(altura / faixa_alta.desnivel_max)
    return (
        f"Divida o desnível em segmentos com patamares entre eles: {seg_baixa} "
        f"segmentos de até 1,50 m a 6,25 % ou {seg_alta} segmentos de até 0,80 m "
        "a 8,33 %."
    )


def verificar_nbr9050(inclinacao: float, altura: float) -> VerificacaoNBR:
    """Verifica um segmento de rampa contra os limites guardados em ``constantes``.

    A comparação usa a inclinação arredondada para ``CASAS_COMPARACAO`` casas,
    como a norma expressa os limites. Assim, 1:12 (8,333... %) fica conforme.

    Args:
        inclinacao: Inclinação do segmento, em %.
        altura: Desnível vencido pelo segmento, em metros.

    Returns:
        ``VerificacaoNBR`` com a situação, a regra aplicada e o que ajustar.
    """
    i = round(inclinacao, CASAS_COMPARACAO)
    texto_i = f"{formatar_numero(i)} %"

    if i <= INCLINACAO_LIMITE_NAO_RAMPA:
        return VerificacaoNBR(
            conforme=True,
            regra="Inclinação até 5 %: não é considerada rampa",
            explicacao=(
                f"Com {texto_i}, a superfície é um piso inclinado, não uma rampa, "
                "e não há limite de desnível por segmento nesta verificação."
            ),
            ajuste=None,
        )

    if i > INCLINACAO_MAXIMA_RAMPA:
        return VerificacaoNBR(
            conforme=False,
            regra="Inclinação acima de 8,33 % (1:12): não conforme",
            explicacao=f"Com {texto_i}, a rampa passa da inclinação máxima admitida.",
            ajuste=_sugestao_para_altura(altura),
        )

    faixa = next(f for f in FAIXAS_RAMPA if f.inclinacao_min < i <= f.inclinacao_max)
    regra = "Inclinação " + faixa.descricao
    if altura <= faixa.desnivel_max:
        return VerificacaoNBR(
            conforme=True,
            regra=regra,
            explicacao=(
                f"Com {texto_i}, o desnível de {_m(altura)} cabe no máximo de "
                f"{_m(faixa.desnivel_max)} por segmento."
            ),
            ajuste=None,
        )

    segmentos = math.ceil(altura / faixa.desnivel_max)
    ajuste = (
        f"Divida o desnível em {segmentos} segmentos de até "
        f"{_m(faixa.desnivel_max)}, com patamares entre eles"
    )
    if faixa is FAIXAS_RAMPA[1] and altura <= FAIXAS_RAMPA[0].desnivel_max:
        ajuste += (
            f", ou reduza a inclinação para até 6,25 % (comprimento de pelo menos "
            f"{_m(altura * 16)}), o que permite até 1,50 m por segmento"
        )
    return VerificacaoNBR(
        conforme=False,
        regra=regra,
        explicacao=(
            f"Com {texto_i}, o desnível de {_m(altura)} passa do máximo de "
            f"{_m(faixa.desnivel_max)} por segmento."
        ),
        ajuste=ajuste + ".",
    )


# --------------------------------------------------------------------------
# Resolução completa a partir das entradas
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class ResultadoRampa:
    """Valores completos da rampa depois do cálculo."""

    modo: Modo
    comprimento: float
    altura: float
    inclinacao: float
    graus: float
    razao: str
    verificacao: VerificacaoNBR


def resolver_rampa(modo: str, dados: Mapping[str, Any]) -> ResultadoRampa:
    """Lê as duas entradas do modo escolhido e calcula o valor que falta.

    Args:
        modo: ``"inclinacao"``, ``"comprimento"`` ou ``"altura"``: o valor a
            descobrir.
        dados: Mapeamento com os dois valores de entrada do modo, como texto
            (vírgula ou ponto) ou número.

    Returns:
        ``ResultadoRampa`` com os três valores, graus, razão e verificação.

    Raises:
        ErroRampa: Se o modo for desconhecido ou alguma entrada for inválida.
            Campos vazios geram mensagem convidando a preencher.
    """
    if modo not in MODOS:
        raise ErroRampa(
            {"modo": "Escolha o que calcular: inclinação, comprimento ou altura."}
        )

    erros: dict[str, str] = {}
    valores: dict[str, float] = {}
    unidades = {"comprimento": "m", "altura": "m", "inclinacao": "%"}
    for campo in MODOS[modo]:
        try:
            valor = converter_numero(dados.get(campo))
        except ErroDeConversao:
            erros[campo] = (
                f"Não reconhecemos o valor de {ROTULOS[campo]} como número. "
                "Use algarismos, com vírgula ou ponto para decimais, como 0,80."
            )
            continue
        if valor is None:
            erros[campo] = f"Informe {'a' if campo != 'comprimento' else 'o'} {ROTULOS[campo]} em {unidades[campo]}."
        elif valor <= 0:
            erros[campo] = (
                f"{'A' if campo != 'comprimento' else 'O'} {ROTULOS[campo]} precisa ser "
                "maior que zero."
            )
        else:
            valores[campo] = valor
    if erros:
        raise ErroRampa(erros)

    if modo == "inclinacao":
        c, h = valores["comprimento"], valores["altura"]
        i = calcular_inclinacao(c, h)
    elif modo == "comprimento":
        i, h = valores["inclinacao"], valores["altura"]
        c = calcular_comprimento(i, h)
    else:
        i, c = valores["inclinacao"], valores["comprimento"]
        h = calcular_altura(i, c)

    return ResultadoRampa(
        modo=modo,  # type: ignore[arg-type]
        comprimento=c,
        altura=h,
        inclinacao=i,
        graus=inclinacao_em_graus(i),
        razao=formatar_razao(i),
        verificacao=verificar_nbr9050(i, h),
    )
