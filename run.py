"""Ponto de entrada para rodar o arq-calc localmente.

Uso:
    python run.py
"""

from app import criar_app

app = criar_app()

if __name__ == "__main__":
    app.run(debug=True)
