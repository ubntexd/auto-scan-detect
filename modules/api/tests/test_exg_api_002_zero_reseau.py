"""EXG-API-002 — fonctionnement intégralement local, zéro réseau sortant.

Test d'introspection : analyse AST de TOUT le code source du paquet
`api_autoscan` ; aucun import (même local ou aliasé) d'un module capable
d'ouvrir une connexion sortante. Aucune requête n'est émise par ce test.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

import api_autoscan

exigence = pytest.mark.exigence

MODULES_RESEAU_INTERDITS = {
    "socket",
    "ssl",
    "http",
    "urllib",
    "urllib3",
    "requests",
    "httpx",
    "aiohttp",
    "websockets",
    "smtplib",
    "ftplib",
    "telnetlib",
    "xmlrpc",
    "socketserver",
}

DOSSIER_PAQUET = Path(api_autoscan.__file__).resolve().parent


def _imports_du_fichier(chemin: Path) -> set[str]:
    arbre = ast.parse(chemin.read_text(encoding="utf-8"))
    modules: set[str] = set()
    for noeud in ast.walk(arbre):
        if isinstance(noeud, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in noeud.names)
        elif isinstance(noeud, ast.ImportFrom) and noeud.module and noeud.level == 0:
            modules.add(noeud.module.split(".")[0])
    return modules


@exigence("EXG-API-002")
def test_le_paquet_contient_bien_du_code_a_inspecter():
    fichiers = list(DOSSIER_PAQUET.rglob("*.py"))
    assert len(fichiers) >= 8, [f.name for f in fichiers]


@exigence("EXG-API-002")
def test_aucun_import_de_module_reseau_dans_le_paquet():
    for fichier in DOSSIER_PAQUET.rglob("*.py"):
        importes = _imports_du_fichier(fichier)
        coupables = importes & MODULES_RESEAU_INTERDITS
        assert not coupables, f"{fichier.name} importe {sorted(coupables)}"


@exigence("EXG-API-002")
def test_aucun_appel_dunder_import_ni_importlib():
    """Interdit les imports dynamiques qui contourneraient l'analyse AST."""
    for fichier in DOSSIER_PAQUET.rglob("*.py"):
        arbre = ast.parse(fichier.read_text(encoding="utf-8"))
        for noeud in ast.walk(arbre):
            if isinstance(noeud, ast.Name):
                assert noeud.id != "__import__", fichier.name
        assert "importlib" not in _imports_du_fichier(fichier), fichier.name
