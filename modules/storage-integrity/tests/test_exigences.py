"""§2 — chaque exigence assignée est couverte par au moins un test marqué
@pytest.mark.exigence("EXG-...")."""

import dataclasses

import pytest

import storage_integrity
from storage_integrity import (
    VERSION_ALGO,
    JournalAudit,
    Sceau,
    journal_append,
    sceller_dossier,
    verifier_dossier,
    verifier_journal,
)
from conftest import dossier, entree, falsifier_entree_journal, journal_de


# ---------------------------------------------------------------------------
# EXG-TRC-003 — chaînage ordonné ; le Sceau porte empreinte finale + n + version
# ---------------------------------------------------------------------------
@pytest.mark.exigence("EXG-TRC-003")
def test_sceau_porte_empreinte_finale_n_et_version_algo():
    entrees = dossier(7)
    sceau = sceller_dossier(entrees)
    assert sceau.nombre_entrees == 7
    assert sceau.version_algo == VERSION_ALGO == "sha256-chaine-v1"
    assert sceau.empreinte == sceau.empreintes_chainees[-1]
    assert len(sceau.empreintes_chainees) == 7


@pytest.mark.exigence("EXG-TRC-003")
def test_chainage_h0_puis_hi_conforme_a_la_specification():
    # hᵢ dépend de hᵢ₋₁ : changer l'entrée 0 change TOUTES les empreintes chaînées.
    sceau_a = sceller_dossier(dossier(4))
    entrees_b = dossier(4)
    entrees_b[0] = dataclasses.replace(entrees_b[0], taille=424242)
    sceau_b = sceller_dossier(entrees_b)
    assert all(
        a != b
        for a, b in zip(sceau_a.empreintes_chainees, sceau_b.empreintes_chainees)
    )


# ---------------------------------------------------------------------------
# EXG-TRC-004 — journal append-only, falsification détectable
# ---------------------------------------------------------------------------
@pytest.mark.exigence("EXG-TRC-004")
def test_journal_append_retourne_un_nouveau_journal_sans_muter_l_existant():
    j0 = journal_de(3)
    copie = tuple(j0.entrees)
    j1 = journal_append(j0, "nouvel-evenement")
    assert j1 is not j0
    assert len(j1) == 4 and len(j0) == 3
    assert j0.entrees == copie  # l'existant est intact


@pytest.mark.exigence("EXG-TRC-004")
def test_journal_structures_immuables():
    j = journal_de(2)
    with pytest.raises(dataclasses.FrozenInstanceError):
        j.entrees = ()
    with pytest.raises(dataclasses.FrozenInstanceError):
        j.entrees[0].evenement = "falsifie"
    with pytest.raises(AttributeError):
        j.entrees.append  # tuple : pas d'append en place


@pytest.mark.exigence("EXG-TRC-004")
def test_toute_falsification_d_une_entree_existante_est_detectable():
    journal = journal_de(30)
    for index in (0, 15, 29):
        falsifie = falsifier_entree_journal(journal, index, "FALSIFIE")
        rapport = verifier_journal(falsifie)
        assert rapport.valide is False
        assert rapport.index_divergence == index


# ---------------------------------------------------------------------------
# EXG-TRC-005 — contre-expertise : première divergence localisée (index + chemin)
# ---------------------------------------------------------------------------
@pytest.mark.exigence("EXG-TRC-005")
def test_premiere_divergence_localisee_index_et_chemin():
    entrees = dossier(9)
    sceau = sceller_dossier(entrees)
    # Deux altérations : seule la PREMIÈRE (index 4) doit être rapportée.
    entrees[4] = dataclasses.replace(entrees[4], taille=1)
    entrees[7] = dataclasses.replace(entrees[7], taille=2)
    rapport = verifier_dossier(entrees, sceau)
    assert rapport.valide is False
    assert rapport.index_divergence == 4
    assert rapport.chemin_divergence == entrees[4].chemin_logique


# ---------------------------------------------------------------------------
# EXG-INF-017 — toute divergence est signalée, jamais silencieuse
# ---------------------------------------------------------------------------
@pytest.mark.exigence("EXG-INF-017")
def test_divergence_signalee_avec_motif_et_conformite_sans_divergence():
    entrees = dossier(3)
    sceau = sceller_dossier(entrees)
    assert verifier_dossier(entrees, sceau) == storage_integrity.RapportVerification(
        valide=True
    )
    entrees[0] = dataclasses.replace(entrees[0], horodatage="1999-01-01T00:00:00Z")
    rapport = verifier_dossier(entrees, sceau)
    assert rapport.valide is False
    assert rapport.motif is not None


@pytest.mark.exigence("EXG-INF-017")
def test_version_algo_inconnue_refusee_pas_de_verification_silencieuse():
    entrees = dossier(2)
    sceau = sceller_dossier(entrees)
    sceau_exotique = dataclasses.replace(sceau, version_algo="md5-v0")
    with pytest.raises(ValueError):
        verifier_dossier(entrees, sceau_exotique)
    journal_exotique = JournalAudit(version_algo="md5-v0")
    with pytest.raises(ValueError):
        journal_append(journal_exotique, "e")
    with pytest.raises(ValueError):
        verifier_journal(journal_exotique)


# ---------------------------------------------------------------------------
# EXG-BDD-011 — le scellement ne mute jamais les entrées
# ---------------------------------------------------------------------------
@pytest.mark.exigence("EXG-BDD-011")
def test_sceller_dossier_ne_mute_pas_les_entrees():
    entrees = dossier(5)
    avant = [dataclasses.replace(e) for e in entrees]
    sceller_dossier(entrees)
    assert entrees == avant


@pytest.mark.exigence("EXG-BDD-011")
def test_entrees_et_sceau_sont_geles():
    e = entree(0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        e.taille = 0
    sceau = sceller_dossier([e])
    with pytest.raises(dataclasses.FrozenInstanceError):
        sceau.empreinte = "0" * 64


# ---------------------------------------------------------------------------
# EXG-BDD-012 — parcours de vérification périodique rejouable
# ---------------------------------------------------------------------------
@pytest.mark.exigence("EXG-BDD-012")
def test_verification_periodique_rejouable_resultat_stable():
    entrees = dossier(6)
    sceau = sceller_dossier(entrees)
    rapports = [verifier_dossier(entrees, sceau) for _ in range(3)]
    assert all(r == rapports[0] and r.valide for r in rapports)
    # Rejouable aussi après divergence : même localisation à chaque passage.
    entrees[3] = dataclasses.replace(entrees[3], taille=0)
    rapports = [verifier_dossier(entrees, sceau) for _ in range(3)]
    assert all(r == rapports[0] and r.index_divergence == 3 for r in rapports)


@pytest.mark.exigence("EXG-BDD-012")
def test_verifier_dossier_ne_mute_ni_entrees_ni_sceau():
    entrees = dossier(4)
    sceau = sceller_dossier(entrees)
    avant_entrees = [dataclasses.replace(e) for e in entrees]
    avant_sceau = dataclasses.replace(sceau)
    verifier_dossier(entrees, sceau)
    assert entrees == avant_entrees and sceau == avant_sceau


# ---------------------------------------------------------------------------
# Couverture : chaque EXG assignée a au moins un test marqué
# ---------------------------------------------------------------------------
EXG_ASSIGNEES = {
    "EXG-TRC-003",
    "EXG-TRC-004",
    "EXG-TRC-005",
    "EXG-INF-017",
    "EXG-BDD-011",
    "EXG-BDD-012",
}


def test_toutes_les_exigences_assignees_sont_couvertes():
    import ast
    import pathlib

    source = pathlib.Path(__file__).read_text(encoding="utf-8")
    marquees = {
        node.args[0].value
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "exigence"
        and node.args
        and isinstance(node.args[0], ast.Constant)
    }
    assert EXG_ASSIGNEES <= marquees
