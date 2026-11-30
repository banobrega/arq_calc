"""Rotas do arq-calc: páginas e endpoints JSON.

As rotas só traduzem HTTP para chamadas aos módulos de cálculo. Nenhuma
fórmula é reimplementada aqui nem no JavaScript.
"""

from __future__ import annotations

from typing import Any

from flask import Blueprint, jsonify, redirect, render_template, request, url_for
from werkzeug.wrappers import Response

from app.calculos.constantes import FAIXAS_RAMPA, INCLINACAO_LIMITE_NAO_RAMPA, INCLINACAO_MAXIMA_RAMPA
from app.calculos.indices import ResultadoIndices, calcular_indices
from app.calculos.numeros import formatar_numero
from app.calculos.rampa import ErroRampa, resolver_rampa

bp = Blueprint("principal", __name__)


# --------------------------------------------------------------------- páginas

@bp.get("/")
def inicio() -> Response:
    """Abre a calculadora de índices, que é a página inicial."""
    return redirect(url_for("principal.pagina_indices"))


@bp.get("/indices")
def pagina_indices() -> str:
    """Página da calculadora de índices urbanísticos."""
    return render_template("indices.html", pagina="indices")


@bp.get("/rampa")
def pagina_rampa() -> str:
    """Página da calculadora de rampa."""
    referencias = [INCLINACAO_LIMITE_NAO_RAMPA] + [f.inclinacao_max for f in FAIXAS_RAMPA]
    return render_template(
        "rampa.html",
        pagina="rampa",
        referencias=referencias,
        inclinacao_maxima=INCLINACAO_MAXIMA_RAMPA,
    )


# --------------------------------------------------------------------- API

def _ler_json() -> dict[str, Any] | None:
    dados = request.get_json(silent=True)
    return dados if isinstance(dados, dict) else None


def _erro_json_invalido() -> tuple[Response, int]:
    return (
        jsonify(
            ok=False,
            erros={"geral": "Envie os dados como um objeto JSON, com Content-Type application/json."},
        ),
        400,
    )


def _indice(valor: float | None, sufixo: str, situacao: Any = None) -> dict[str, Any]:
    if valor is None:
        return {"valor": None, "texto": None, "situacao": None}
    return {
        "valor": round(valor, 6),
        "texto": f"{formatar_numero(valor)}{sufixo}",
        "situacao": situacao.como_dict() if situacao else None,
    }


def _serializar_indices(r: ResultadoIndices) -> dict[str, Any]:
    s = r.situacoes
    return {
        "ok": not r.erros,
        "indices": {
            "taxa_ocupacao": _indice(r.taxa_ocupacao, " %", s.get("taxa_ocupacao")),
            "coeficiente_aproveitamento": _indice(
                r.coeficiente_aproveitamento, "", s.get("coeficiente_aproveitamento")
            ),
            "taxa_permeabilidade": _indice(r.taxa_permeabilidade, " %", s.get("taxa_permeabilidade")),
            "area_permeavel_total": _indice(r.area_permeavel_total, " m²"),
        },
        "areas": {
            nome: {"valor": valor, "texto": f"{formatar_numero(valor)} m²"}
            for nome, valor in {**r.entradas_validas, "area_restante": r.area_restante}.items()
            if valor is not None
        },
        "erros": r.erros,
        "avisos": r.avisos,
    }


@bp.post("/api/indices")
def api_indices() -> tuple[Response, int]:
    """Calcula os índices urbanísticos.

    Corpo JSON com ``area_terreno``, ``area_construida``, ``area_permeavel``,
    ``area_projecao`` e limites opcionais. Valores podem ser texto com vírgula
    ou ponto. Responde sempre 200 com o que foi possível calcular e os erros
    por campo, porque o cálculo é parcial por natureza.
    """
    dados = _ler_json()
    if dados is None:
        return _erro_json_invalido()
    return jsonify(_serializar_indices(calcular_indices(dados))), 200


@bp.post("/api/rampa")
def api_rampa() -> tuple[Response, int]:
    """Calcula o valor que falta na rampa e verifica a NBR 9050.

    Corpo JSON com ``modo`` (``inclinacao``, ``comprimento`` ou ``altura``) e
    os dois valores de entrada do modo. Responde 200 com o resultado ou 422
    com as mensagens de erro por campo.
    """
    dados = _ler_json()
    if dados is None:
        return _erro_json_invalido()
    try:
        r = resolver_rampa(str(dados.get("modo", "")), dados)
    except ErroRampa as erro:
        return jsonify(ok=False, erros=erro.erros), 422

    return (
        jsonify(
            ok=True,
            modo=r.modo,
            valores={
                "comprimento": {"valor": round(r.comprimento, 6), "texto": f"{formatar_numero(r.comprimento)} m"},
                "altura": {"valor": round(r.altura, 6), "texto": f"{formatar_numero(r.altura)} m"},
                "inclinacao": {"valor": round(r.inclinacao, 6), "texto": f"{formatar_numero(r.inclinacao)} %"},
            },
            razao=r.razao,
            graus={"valor": round(r.graus, 6), "texto": f"{formatar_numero(r.graus)}°"},
            verificacao=r.verificacao.como_dict(),
        ),
        200,
    )
