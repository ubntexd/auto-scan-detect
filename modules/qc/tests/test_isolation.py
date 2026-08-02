"""EXG-QLT-001 / EXG-GEN-007 — le QC ne dépend d'AUCUN module de détection.

Test d'introspection : analyse AST des imports de tout src/qc + vérification
qu'importer qc ne charge aucun autre module du dépôt.
"""

from __future__ import annotations

import ast
import pathlib
import sys

import pytest

SRC_QC = pathlib.Path(__file__).resolve().parents[1] / "src" / "qc"
RACINE_MODULES = pathlib.Path(__file__).resolve().parents[3] / "modules"

#: Seuls imports absolus autorisés en production : stdlib minimale + numpy + qc.
IMPORTS_AUTORISES = {
    "__future__",
    "collections",
    "dataclasses",
    "enum",
    "hashlib",
    "typing",
    "numpy",
    "qc",
}


def _imports_du_fichier(chemin: pathlib.Path) -> set[str]:
    arbre = ast.parse(chemin.read_text(encoding="utf-8"))
    racines: set[str] = set()
    for noeud in ast.walk(arbre):
        if isinstance(noeud, ast.Import):
            racines.update(alias.name.split(".")[0] for alias in noeud.names)
        elif isinstance(noeud, ast.ImportFrom):
            if noeud.level == 0 and noeud.module:  # les imports relatifs restent dans qc
                racines.add(noeud.module.split(".")[0])
    return racines


@pytest.mark.exigence("EXG-QLT-001")
def test_aucun_import_de_module_de_detection_dans_src_qc():
    fichiers = sorted(SRC_QC.rglob("*.py"))
    assert fichiers, f"src/qc introuvable : {SRC_QC}"
    autres_modules = {
        d.name.replace("-", "_")
        for d in RACINE_MODULES.iterdir()
        if d.is_dir() and d.name != "qc"
    } | {d.name for d in RACINE_MODULES.iterdir() if d.is_dir() and d.name != "qc"}
    for fichier in fichiers:
        importes = _imports_du_fichier(fichier)
        interdits = importes & autres_modules
        assert not interdits, f"{fichier.name} importe {sorted(interdits)}"
        hors_liste = importes - IMPORTS_AUTORISES
        assert not hors_liste, f"{fichier.name} importe hors liste : {sorted(hors_liste)}"


@pytest.mark.exigence("EXG-GEN-007")
def test_import_qc_ne_charge_aucun_module_de_detection():
    """Le QC s'exécute AVANT toute analyse IA : importer qc ne doit charger
    ni segmentation, ni detect_fuse, ni aucun autre module du dépôt."""
    import qc  # noqa: F401 — déjà importé par la suite de tests, idempotent

    noms_interdits = {
        d.name.replace("-", "_") for d in RACINE_MODULES.iterdir() if d.is_dir()
    } - {"qc"}
    charges = {nom.split(".")[0] for nom in sys.modules}
    assert not (charges & noms_interdits), sorted(charges & noms_interdits)
