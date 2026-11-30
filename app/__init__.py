"""Fábrica da aplicação Flask do arq-calc."""

from flask import Flask


def criar_app() -> Flask:
    """Cria e configura a aplicação Flask.

    Returns:
        Instância configurada do Flask, com as rotas registradas.
    """
    app = Flask(__name__)
    app.json.ensure_ascii = False
    app.json.sort_keys = False

    from app.calculos.numeros import formatar_numero
    from app.rotas import bp

    app.add_template_filter(formatar_numero, "br")

    app.register_blueprint(bp)
    return app
