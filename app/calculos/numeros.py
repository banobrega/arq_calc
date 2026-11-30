"""Conversão de entradas numéricas e formatação no padrão brasileiro.

Este módulo é puro: não depende do Flask e pode ser usado em qualquer contexto.
"""

from __future__ import annotations

import math
import re


class ErroDeConversao(ValueError):
    """Indica que um texto não pôde ser lido como número."""


_PADRAO_NUMERO = re.compile(r"^[+-]?\d+(\.\d+)?$")
_PADRAO_MILHAR = re.compile(r"^[+-]?[1-9]\d{0,2}\.\d{3}$")


def converter_numero(entrada: str | int | float | None) -> float | None:
    """Converte a entrada da pessoa em ``float``, aceitando vírgula ou ponto.

    Regras de leitura:

    * vazio ou ``None`` retorna ``None`` (campo não preenchido);
    * só vírgula: a vírgula é o separador decimal (``"12,5"`` vira 12.5);
    * só ponto, uma vez: o ponto é o separador decimal (``"12.5"`` vira 12.5),
      exceto quando vem seguido de exatamente três dígitos e a parte inteira
      não é zero, caso em que é milhar (``"1.200"`` vira 1200, como se
      escreve no Brasil; ``"0.125"`` continua 0.125);
    * vários pontos sem vírgula: os pontos separam milhares (``"1.234.567"``);
    * vírgula e ponto juntos: o último que aparece é o decimal
      (``"1.234,56"`` e ``"1,234.56"`` viram 1234.56).

    Args:
        entrada: Texto digitado, número ou ``None``.

    Returns:
        O valor como ``float`` ou ``None`` se a entrada estiver vazia.

    Raises:
        ErroDeConversao: Se o texto não representar um número finito.
    """
    if entrada is None:
        return None
    if isinstance(entrada, bool):
        raise ErroDeConversao("valor lógico não é número")
    if isinstance(entrada, (int, float)):
        valor = float(entrada)
        if not math.isfinite(valor):
            raise ErroDeConversao("número não finito")
        return valor

    texto = str(entrada).strip().replace(" ", "").replace("\u00a0", "")
    if texto == "":
        return None

    tem_virgula = "," in texto
    tem_ponto = "." in texto

    if tem_virgula and tem_ponto:
        if texto.rfind(",") > texto.rfind("."):
            texto = texto.replace(".", "").replace(",", ".")
        else:
            texto = texto.replace(",", "")
    elif tem_virgula:
        if texto.count(",") > 1:
            raise ErroDeConversao("mais de uma vírgula")
        texto = texto.replace(",", ".")
    elif tem_ponto and texto.count(".") > 1:
        texto = texto.replace(".", "")
    elif tem_ponto and _PADRAO_MILHAR.match(texto):
        texto = texto.replace(".", "")

    if not _PADRAO_NUMERO.match(texto):
        raise ErroDeConversao(f"'{entrada}' não é um número")
    return float(texto)


def formatar_numero(valor: float, casas: int = 2) -> str:
    """Formata um número no padrão brasileiro, como ``1.234,56``.

    Args:
        valor: Número a formatar.
        casas: Quantidade de casas decimais.

    Returns:
        Texto com ponto separando milhares e vírgula separando decimais.
    """
    if casas < 0:
        raise ValueError("casas deve ser zero ou positivo")
    texto = f"{valor:,.{casas}f}"
    texto = texto.replace(",", "\u0000").replace(".", ",").replace("\u0000", ".")
    if texto.startswith("-") and float(texto.lstrip("-").replace(".", "").replace(",", ".")) == 0:
        texto = texto[1:]
    return texto
