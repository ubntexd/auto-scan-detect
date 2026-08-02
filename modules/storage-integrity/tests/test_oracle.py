"""Oracle §3 de MISSION.md — détections localisées, vecteurs connus, déterminisme."""

import dataclasses
import hashlib

import pytest

from storage_integrity import (
    EMPREINTE_DOSSIER_VIDE,
    EntreeDossier,
    empreinte_fichier,
    journal_append,
    sceller_dossier,
    verifier_dossier,
    verifier_fichier,
    verifier_journal,
)
from conftest import dossier, entree, falsifier_entree_journal, journal_de

# ---------------------------------------------------------------------------
# Vecteurs SHA-256 connus (chaîne vide, "abc")
# ---------------------------------------------------------------------------
VECTEURS_CONNUS = [
    (b"", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
    (b"abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
]


@pytest.mark.parametrize("donnees, attendu", VECTEURS_CONNUS)
def test_vecteurs_sha256_connus(donnees, attendu):
    assert empreinte_fichier(donnees) == attendu


@pytest.mark.parametrize("donnees, attendu", VECTEURS_CONNUS)
def test_verifier_fichier_vecteurs_connus(donnees, attendu):
    assert verifier_fichier(donnees, attendu) is True


def test_verifier_fichier_detecte_alteration_un_octet():
    donnees = bytes(range(256))
    attendu = empreinte_fichier(donnees)
    altere = bytearray(donnees)
    altere[128] ^= 0x01
    assert verifier_fichier(bytes(altere), attendu) is False


def test_empreinte_dossier_vide_est_sha256_vide():
    sceau = sceller_dossier([])
    assert sceau.empreinte == EMPREINTE_DOSSIER_VIDE == VECTEURS_CONNUS[0][1]
    assert sceau.nombre_entrees == 0
    assert verifier_dossier([], sceau).valide is True


# ---------------------------------------------------------------------------
# Altération d'UN octet d'UNE entrée → détectée à l'index exact
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("index_altere", [0, 3, 7])
def test_alteration_un_octet_detectee_a_l_index_exact(index_altere):
    entrees = dossier(8)
    sceau = sceller_dossier(entrees)

    # Altération d'un seul octet du contenu → son sha256 change.
    contenu_altere = bytearray(f"contenu-{index_altere}".encode())
    contenu_altere[0] ^= 0x01
    entrees[index_altere] = dataclasses.replace(
        entrees[index_altere],
        sha256=hashlib.sha256(bytes(contenu_altere)).hexdigest(),
    )

    rapport = verifier_dossier(entrees, sceau)
    assert rapport.valide is False
    assert rapport.index_divergence == index_altere
    assert rapport.chemin_divergence == entrees[index_altere].chemin_logique
    assert rapport.motif == "empreinte_chainee_divergente"


@pytest.mark.parametrize(
    "champ, valeur",
    [
        ("chemin_logique", "dossier/piece_999.jpg"),
        ("taille", 9999),
        ("horodatage", "2026-08-02T23:59:59Z"),
    ],
)
def test_alteration_de_chaque_champ_detectee(champ, valeur):
    entrees = dossier(5)
    sceau = sceller_dossier(entrees)
    entrees[2] = dataclasses.replace(entrees[2], **{champ: valeur})
    rapport = verifier_dossier(entrees, sceau)
    assert rapport.valide is False
    assert rapport.index_divergence == 2


# ---------------------------------------------------------------------------
# Permutation de deux entrées → détectée (à la première position permutée)
# ---------------------------------------------------------------------------
def test_permutation_de_deux_entrees_detectee():
    entrees = dossier(6)
    sceau = sceller_dossier(entrees)
    entrees[1], entrees[4] = entrees[4], entrees[1]
    rapport = verifier_dossier(entrees, sceau)
    assert rapport.valide is False
    assert rapport.index_divergence == 1
    assert rapport.chemin_divergence == entrees[1].chemin_logique


def test_permutation_entrees_adjacentes_detectee():
    entrees = dossier(4)
    sceau = sceller_dossier(entrees)
    entrees[2], entrees[3] = entrees[3], entrees[2]
    rapport = verifier_dossier(entrees, sceau)
    assert rapport.valide is False
    assert rapport.index_divergence == 2


# ---------------------------------------------------------------------------
# Entrée supprimée / ajoutée → détectée
# ---------------------------------------------------------------------------
def test_suppression_entree_mediane_detectee():
    entrees = dossier(6)
    sceau = sceller_dossier(entrees)
    del entrees[3]
    rapport = verifier_dossier(entrees, sceau)
    assert rapport.valide is False
    assert rapport.index_divergence == 3


def test_suppression_derniere_entree_detectee():
    entrees = dossier(6)
    sceau = sceller_dossier(entrees)
    del entrees[5]
    rapport = verifier_dossier(entrees, sceau)
    assert rapport.valide is False
    assert rapport.index_divergence == 5
    assert rapport.motif == "entree_manquante"


def test_ajout_entree_mediane_detecte():
    entrees = dossier(5)
    sceau = sceller_dossier(entrees)
    entrees.insert(2, entree(42))
    rapport = verifier_dossier(entrees, sceau)
    assert rapport.valide is False
    assert rapport.index_divergence == 2
    assert rapport.chemin_divergence == entree(42).chemin_logique


def test_ajout_entree_finale_detecte():
    entrees = dossier(5)
    sceau = sceller_dossier(entrees)
    entrees.append(entree(42))
    rapport = verifier_dossier(entrees, sceau)
    assert rapport.valide is False
    assert rapport.index_divergence == 5
    assert rapport.motif == "entree_surnumeraire"


# ---------------------------------------------------------------------------
# Journal : 100 appends puis falsification de l'entrée 50 → échec à 50
# ---------------------------------------------------------------------------
def test_journal_100_appends_falsification_entree_50_detectee_a_50():
    journal = journal_de(100)
    assert len(journal) == 100
    assert verifier_journal(journal).valide is True

    falsifie = falsifier_entree_journal(journal, 50, "evenement-050-FALSIFIE")
    rapport = verifier_journal(falsifie)
    assert rapport.valide is False
    assert rapport.index_divergence == 50
    assert rapport.motif == "entree_journal_falsifiee"


def test_journal_falsification_empreinte_detectee_a_l_index():
    journal = journal_de(10)
    entrees = list(journal.entrees)
    entrees[7] = dataclasses.replace(entrees[7], empreinte="a" * 64)
    falsifie = type(journal)(entrees=tuple(entrees), version_algo=journal.version_algo)
    rapport = verifier_journal(falsifie)
    assert rapport.index_divergence == 7


def test_journal_vide_est_valide():
    from storage_integrity import JournalAudit

    assert verifier_journal(JournalAudit()).valide is True


# ---------------------------------------------------------------------------
# Déterminisme total et insensibilité à la représentation
# ---------------------------------------------------------------------------
def test_determinisme_meme_entrees_meme_sceau_deux_runs():
    sceau_a = sceller_dossier(dossier(10))
    sceau_b = sceller_dossier(dossier(10))
    assert sceau_a == sceau_b


def test_insensibilite_representation_liste_tuple_generateur():
    entrees = dossier(4)
    assert (
        sceller_dossier(entrees)
        == sceller_dossier(tuple(entrees))
        == sceller_dossier(e for e in entrees)
    )


def test_entrees_reconstruites_independamment_meme_sceau():
    a = [EntreeDossier("x/y.bin", "ab" * 32, 12, "2026-01-01T00:00:00Z")]
    b = [EntreeDossier("x" + "/y.bin", "ab" * 32, 12, "2026-01-01T00:00:00Z")]
    assert sceller_dossier(a) == sceller_dossier(b)


def test_encodage_canonique_sans_collision_entre_champs():
    # Le contenu des champs ne doit pas pouvoir "glisser" d'un champ à l'autre.
    a = [EntreeDossier("a", "ab" * 32, 1, "b2026")]
    b = [EntreeDossier("ab", "ab" * 32, 1, "2026")]
    assert sceller_dossier(a) != sceller_dossier(b)


def test_determinisme_journal():
    assert journal_de(20) == journal_de(20)


def test_chainage_depend_de_l_ordre():
    entrees = dossier(3)
    assert sceller_dossier(entrees) != sceller_dossier(list(reversed(entrees)))


def test_journal_append_chaine_bien_les_empreintes():
    # h₀ = H(evt₀) ; h₁ = H(h₀ ‖ H(evt₁)) — vérification indépendante.
    from storage_integrity import JournalAudit

    j = journal_append(journal_append(JournalAudit(), "alpha"), "beta")
    h0 = hashlib.sha256(b"alpha").digest()
    h1 = hashlib.sha256(h0 + hashlib.sha256(b"beta").digest()).hexdigest()
    assert j.entrees[0].empreinte == h0.hex()
    assert j.entrees[1].empreinte == h1
