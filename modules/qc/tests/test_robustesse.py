"""Tour 2 — robustesse : images dégénérées, NaN, contrat d'erreur,
multiplicité de séquence, trace sha non vérifiable."""

from __future__ import annotations

import numpy as np
import pytest

import synth
from qc import MetaVue, QcConfig, StatutVue, controler_sequence, controler_vue

CONFIG = QcConfig()
META = MetaVue(nom_vue="VUE")


# --- BLOQUANT C1 : image dégénérée ne peut plus traverser en VALIDE -------


@pytest.mark.exigence("EXG-QLT-010")
@pytest.mark.parametrize(
    "forme",
    [(0, 0), (1, 1), (2, 2), (0, 5), (2, 100), (100, 2)],
)
def test_image_degeneree_invalide(forme):
    resultat = controler_vue(np.zeros(forme, dtype=np.uint8), META, CONFIG)
    assert resultat.statut == StatutVue.INVALIDE
    assert resultat.controles["fichier_corrompu"] == "IMAGE_DEGENEREE"


def test_image_degeneree_jamais_valide_meme_avec_sha_conforme():
    """Même un sha conforme ne blanchit pas une image inexploitable."""
    import hashlib

    image = np.zeros((1, 1), dtype=np.uint8)
    donnees = image.tobytes()
    meta = MetaVue(
        nom_vue="VUE",
        sha256_annonce=hashlib.sha256(donnees).hexdigest(),
        donnees=donnees,
    )
    assert controler_vue(image, meta, CONFIG).statut == StatutVue.INVALIDE


def test_aucune_mesure_nan_ne_produit_un_statut_exploitable():
    """Garde défensive : une image float contenant des NaN → INVALIDE
    (sans la garde, nan < seuil vaut False et la vue passerait VALIDE)."""
    toute_nan = np.full((10, 10), np.nan, dtype=np.float64)
    resultat = controler_vue(toute_nan, META, CONFIG)
    assert resultat.statut == StatutVue.INVALIDE

    # Image saine en échelle native (aucun autre contrôle ne déclenche) :
    # sans la garde, le seul effet du NaN serait flou=nan → VALIDE à tort.
    un_nan = synth.image_bruitee().astype(np.float64)
    un_nan[5, 5] = np.nan
    assert controler_vue(un_nan, META, CONFIG).statut == StatutVue.INVALIDE


# --- MAJEUR C2 : contrat d'erreur (violation d'appel amont) ---------------


@pytest.mark.parametrize(
    "image",
    [
        np.zeros(10, dtype=np.uint8),  # 1D
        np.zeros((10, 10, 3), dtype=np.uint8),  # 3D
        np.zeros((2, 2, 2, 2), dtype=np.uint8),  # 4D
    ],
)
def test_image_non_2d_leve_valueerror(image):
    with pytest.raises(ValueError, match="2D"):
        controler_vue(image, META, CONFIG)


def test_reference_de_forme_differente_leve_valueerror():
    image = synth.image_bruitee(taille=100)
    reference = synth.image_bruitee(taille=50)
    meta = MetaVue(nom_vue="VUE", reference=reference)
    with pytest.raises(ValueError, match="reference"):
        controler_vue(image, meta, CONFIG)


def test_reference_broadcastable_mais_differente_leve_valueerror():
    """Couvre C4 : le broadcasting numpy silencieux est interdit."""
    image = synth.image_bruitee(taille=100)
    meta = MetaVue(nom_vue="VUE", reference=np.full((1, 100), 128, dtype=np.uint8))
    with pytest.raises(ValueError, match="reference"):
        controler_vue(image, meta, CONFIG)


# --- C6 : multiplicité de la séquence -------------------------------------


@pytest.mark.exigence("EXG-QLT-011")
def test_sequence_multiplicite_vue_attendue_deux_fois_recue_une_fois():
    resultat = controler_sequence(["A", "A", "B"], ["A", "B"])
    assert resultat.manquantes == ("A",)
    assert resultat.doublons == ()
    assert resultat.inattendues == ()
    assert resultat.conforme is False


def test_sequence_multiplicite_exacte_conforme():
    resultat = controler_sequence(["A", "A", "B"], ["A", "B", "A"])
    assert resultat.manquantes == ()
    assert resultat.doublons == ()
    assert resultat.conforme is True


def test_sequence_multiplicite_excedent_est_doublon():
    resultat = controler_sequence(["A", "A", "B"], ["A", "A", "A", "B"])
    assert resultat.manquantes == ()
    assert resultat.doublons == ("A",)
    assert resultat.conforme is False


# --- Durcissement Q8 : trace sha non vérifiable ---------------------------


@pytest.mark.exigence("EXG-QLT-012")
def test_sha_absent_laisse_une_trace_non_bloquante():
    resultat = controler_vue(synth.image_bruitee(), META, CONFIG)
    assert resultat.controles["fichier_corrompu"] == "sha_non_verifiable"
    assert resultat.statut == StatutVue.VALIDE  # trace, pas un échec

    # Idem si seule l'annonce manque (bytes fournis sans sha, et l'inverse).
    donnees = synth.image_bruitee().tobytes()
    resultat = controler_vue(
        synth.image_bruitee(), MetaVue(nom_vue="VUE", donnees=donnees), CONFIG
    )
    assert resultat.controles["fichier_corrompu"] == "sha_non_verifiable"
