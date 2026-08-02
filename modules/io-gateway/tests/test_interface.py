"""Oracle §4.5 — la suite de contrat est écrite contre l'INTERFACE.

Les tests de contrat ne construisent JAMAIS l'implémentation
directement : ils passent par la fixture-fabrique `fabrique_site_io`
(paramétrée par le registre `FABRIQUES` de conftest.py). Pour rejouer la
suite contre l'implémentation réelle en P1, il suffira d'enregistrer sa
fabrique dans ce registre."""

from __future__ import annotations

from pathlib import Path

from conftest import FABRIQUES
from io_gateway.interface import SiteIO


def test_toute_fabrique_produit_un_site_io(fabrique_site_io):
    io = fabrique_site_io([])
    assert isinstance(io, SiteIO)  # Protocol runtime_checkable


def test_le_registre_contient_le_fake():
    assert "fake" in FABRIQUES


def test_les_tests_de_contrat_n_instancient_pas_le_fake_directement():
    # Garde structurelle : hors conftest.py (le registre) et ce fichier,
    # aucun test n'importe FakeSiteIO — la suite reste rejouable telle
    # quelle contre l'implémentation réelle via la fabrique.
    dossier = Path(__file__).parent
    fautifs = [
        f.name
        for f in dossier.glob("test_*.py")
        if f.name not in {"test_interface.py", "test_surface_api.py"}
        and "FakeSiteIO" in f.read_text(encoding="utf-8")
    ]
    assert fautifs == [], (
        f"tests couplés à l'implémentation : {fautifs} — "
        "passer par la fixture fabrique_site_io"
    )
