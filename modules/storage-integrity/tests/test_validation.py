"""Validation stricte des entrées et pureté du module (zéro E/S)."""

import pathlib

import pytest

import storage_integrity
from storage_integrity import (
    EntreeDossier,
    EntreeJournal,
    JournalAudit,
    RapportVerification,
    Sceau,
    empreinte_fichier,
    journal_append,
    sceller_dossier,
    valider_empreinte,
    verifier_dossier,
    verifier_fichier,
)
from conftest import dossier, entree


EMPREINTES_INVALIDES = [
    "",
    "abc",
    "g" * 64,                # hors alphabet hexadécimal
    "A" * 64,                # majuscules refusées
    "a" * 63,                # trop court
    "a" * 65,                # trop long
    "ab" * 31 + "aG",        # un seul caractère fautif
    None,
    123,
]


@pytest.mark.parametrize("mauvaise", EMPREINTES_INVALIDES)
def test_empreinte_hors_motif_leve_valueerror(mauvaise):
    with pytest.raises(ValueError):
        valider_empreinte(mauvaise)
    with pytest.raises(ValueError):
        verifier_fichier(b"donnees", mauvaise)
    with pytest.raises(ValueError):
        EntreeDossier("x", mauvaise, 1, "2026-01-01T00:00:00Z")


def test_empreinte_valide_acceptee_et_retournee():
    assert valider_empreinte("ab" * 32) == "ab" * 32


@pytest.mark.parametrize(
    "champs",
    [
        dict(chemin_logique=""),
        dict(chemin_logique=None),
        dict(taille=-1),
        dict(taille="12"),
        dict(taille=True),
        dict(horodatage=""),
        dict(horodatage=None),
    ],
)
def test_entree_dossier_champs_invalides(champs):
    base = dict(
        chemin_logique="x/y.bin", sha256="ab" * 32, taille=1, horodatage="2026"
    )
    base.update(champs)
    with pytest.raises(ValueError):
        EntreeDossier(**base)


def test_empreinte_fichier_refuse_non_octets():
    with pytest.raises(ValueError):
        empreinte_fichier("pas des octets")
    assert empreinte_fichier(bytearray(b"abc")) == empreinte_fichier(b"abc")
    assert empreinte_fichier(memoryview(b"abc")) == empreinte_fichier(b"abc")


def test_sceller_dossier_refuse_entree_non_typee():
    with pytest.raises(ValueError):
        sceller_dossier([entree(0), "pas une entree"])


def test_verifier_dossier_refuse_sceau_non_type():
    with pytest.raises(ValueError):
        verifier_dossier(dossier(1), "pas un sceau")


def test_sceau_incoherent_refuse():
    with pytest.raises(ValueError):
        Sceau(empreinte="a" * 64, nombre_entrees=2, version_algo="v",
              empreintes_chainees=("b" * 64,))
    with pytest.raises(ValueError):
        Sceau(empreinte="a" * 64, nombre_entrees=1, version_algo="v",
              empreintes_chainees=("b" * 64,))  # finale incohérente
    with pytest.raises(ValueError):
        Sceau(empreinte="a" * 64, nombre_entrees=-1, version_algo="v")
    with pytest.raises(ValueError):
        Sceau(empreinte="a" * 64, nombre_entrees=0, version_algo="")


def test_rapport_verification_coherence():
    with pytest.raises(ValueError):
        RapportVerification(valide=True, index_divergence=3)
    with pytest.raises(ValueError):
        RapportVerification(valide=False)  # motif obligatoire


def test_journal_refuse_indices_non_contigus():
    e = EntreeJournal(index=1, evenement="x", empreinte="a" * 64)
    with pytest.raises(ValueError):
        JournalAudit(entrees=(e,))
    with pytest.raises(ValueError):
        JournalAudit(entrees=[])  # liste refusée : tuple obligatoire


def test_journal_append_refuse_evenement_non_chaine():
    with pytest.raises(ValueError):
        journal_append(JournalAudit(), b"octets")
    with pytest.raises(ValueError):
        journal_append("pas un journal", "e")


def test_module_pur_aucune_es_fichier_en_production():
    src = pathlib.Path(storage_integrity.__file__).resolve().parent
    interdits = ("open(", "pathlib", "os.path", "import os", "import io", "socket")
    for fichier in src.glob("*.py"):
        contenu = fichier.read_text(encoding="utf-8")
        for motif in interdits:
            assert motif not in contenu, f"{fichier.name} contient {motif!r}"


def test_stdlib_pur_hashlib_seulement():
    """Seuls hashlib et des outils de structuration stdlib sont importés."""
    import ast

    autorises = {"hashlib", "re", "dataclasses", "collections", "collections.abc", "__future__"}
    src = pathlib.Path(storage_integrity.__file__).resolve().parent
    for fichier in src.glob("*.py"):
        arbre = ast.parse(fichier.read_text(encoding="utf-8"))
        for noeud in ast.walk(arbre):
            if isinstance(noeud, ast.Import):
                for alias in noeud.names:
                    assert alias.name in autorises, f"{fichier.name}: import {alias.name}"
            elif isinstance(noeud, ast.ImportFrom) and noeud.level == 0:
                assert noeud.module in autorises, f"{fichier.name}: from {noeud.module}"
