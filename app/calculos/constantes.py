"""Limites de inclinação de rampas segundo a ABNT NBR 9050.

ATENÇÃO: confirme estes valores na versão vigente da ABNT NBR 9050 antes de
publicar ou usar este projeto em trabalho real. A norma é revisada
periodicamente e pode trazer condições adicionais (número máximo de
segmentos, patamares, largura, corrimãos, situações de reforma) que esta
calculadora não verifica.
"""

from __future__ import annotations

from dataclasses import dataclass

# Até este valor (inclusive), a superfície inclinada não é considerada rampa.
INCLINACAO_LIMITE_NAO_RAMPA: float = 5.0  # %

# Acima deste valor (1:12), a rampa não é conforme.
INCLINACAO_MAXIMA_RAMPA: float = 8.33  # %

# Casas decimais usadas ao comparar a inclinação com os limites. A norma
# expressa os limites com duas casas (8,33 %), então uma rampa de exatamente
# 1:12 (8,333... %) é tratada como 8,33 % e fica conforme.
CASAS_COMPARACAO: int = 2


@dataclass(frozen=True)
class FaixaRampa:
    """Faixa de inclinação com o desnível máximo permitido por segmento."""

    inclinacao_min: float  # % (exclusivo)
    inclinacao_max: float  # % (inclusivo)
    desnivel_max: float  # m por segmento
    razao: str  # razão equivalente ao limite superior

    @property
    def descricao(self) -> str:
        """Descrição curta da faixa, em português."""
        de = f"{self.inclinacao_min:.2f}".replace(".", ",").rstrip("0").rstrip(",")
        ate = f"{self.inclinacao_max:.2f}".replace(".", ",").rstrip("0").rstrip(",")
        desnivel = f"{self.desnivel_max:.2f}".replace(".", ",")
        return f"acima de {de} % até {ate} %: desnível máximo de {desnivel} m por segmento"


FAIXAS_RAMPA: tuple[FaixaRampa, ...] = (
    FaixaRampa(inclinacao_min=5.0, inclinacao_max=6.25, desnivel_max=1.50, razao="1:16"),
    FaixaRampa(inclinacao_min=6.25, inclinacao_max=8.33, desnivel_max=0.80, razao="1:12"),
)
