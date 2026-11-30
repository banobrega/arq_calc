"""Testes das páginas HTML."""

from app import criar_app


def test_paginas_abrem():
    cliente = criar_app().test_client()
    assert cliente.get("/").status_code == 302
    indices = cliente.get("/indices").get_data(as_text=True)
    assert "Índices urbanísticos" in indices
    assert 'for="area_projecao"' in indices
    rampa = cliente.get("/rampa").get_data(as_text=True)
    assert "8,33 %" in rampa  # referência formatada no padrão brasileiro
    assert 'aria-live="polite"' in rampa
