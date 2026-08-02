"""Oracle §4.3 (image None, sha corrompu) et §4.4 (ISO, EXG-PHY-021)."""

from __future__ import annotations

import hashlib

import pytest

import synth
from qc import MetaVue, QcConfig, StatutVue, controler_vue

CONFIG = QcConfig()


def test_image_none_invalide():
    resultat = controler_vue(None, MetaVue(nom_vue="VUE"), CONFIG)
    assert resultat.statut == StatutVue.INVALIDE
    assert resultat.controles["fichier_corrompu"] == "IMAGE_ABSENTE"


def test_sha_conforme_valide():
    image = synth.image_bruitee()
    donnees = image.tobytes()
    meta = MetaVue(
        nom_vue="VUE",
        sha256_annonce=hashlib.sha256(donnees).hexdigest(),
        donnees=donnees,
    )
    resultat = controler_vue(image, meta, CONFIG)
    assert resultat.statut == StatutVue.VALIDE
    assert resultat.controles["fichier_corrompu"]["conforme"] is True


def test_sha_corrompu_un_octet_invalide():
    """Oracle §4.3 : un seul octet altéré → sha divergent → INVALIDE."""
    image = synth.image_bruitee()
    donnees = image.tobytes()
    annonce = hashlib.sha256(donnees).hexdigest()
    corrompues = bytearray(donnees)
    corrompues[1234] ^= 0x01  # 1 octet
    meta = MetaVue(nom_vue="VUE", sha256_annonce=annonce, donnees=bytes(corrompues))
    resultat = controler_vue(image, meta, CONFIG)
    assert resultat.statut == StatutVue.INVALIDE
    assert resultat.controles["fichier_corrompu"]["conforme"] is False


@pytest.mark.exigence("EXG-PHY-021")
def test_iso_500_image_parfaite_acceptable_avec_reserve():
    """Oracle §4.4 : meta.iso=500 sur image parfaite → ACCEPTABLE_AVEC_RESERVE."""
    resultat = controler_vue(
        synth.image_bruitee(), MetaVue(nom_vue="VUE", iso=500), CONFIG
    )
    assert resultat.statut == StatutVue.ACCEPTABLE_AVEC_RESERVE
    assert resultat.controles["iso"] == 500


@pytest.mark.exigence("EXG-PHY-021")
def test_iso_au_seuil_valide_et_seuil_configurable():
    image = synth.image_bruitee()
    # iso == iso_max → pas de réserve (strictement supérieur).
    assert (
        controler_vue(image, MetaVue(nom_vue="VUE", iso=400), CONFIG).statut
        == StatutVue.VALIDE
    )
    # Le seuil vient de la config : iso_max=800 rend 500 VALIDE.
    assert (
        controler_vue(
            image, MetaVue(nom_vue="VUE", iso=500), QcConfig(iso_max=800)
        ).statut
        == StatutVue.VALIDE
    )


def test_optique_masquee_derive_vs_reference():
    """Dérive moyenne vs référence > seuil configuré → A_REPRENDRE."""
    reference = synth.image_bruitee()
    voilee = (reference.astype(float) * 0.80).astype("uint8")  # ~10 % de dérive
    meta = MetaVue(nom_vue="VUE", reference=reference)
    resultat = controler_vue(voilee, meta, CONFIG)
    assert resultat.statut == StatutVue.A_REPRENDRE
    assert resultat.controles["optique_masquee"] > CONFIG.derive_reference_max_pct
    # Même image, seuil plus tolérant → VALIDE (seuil non codé en dur).
    tolerant = QcConfig(derive_reference_max_pct=20.0)
    assert controler_vue(voilee, meta, tolerant).statut == StatutVue.VALIDE
    # Image identique à la référence → dérive nulle, VALIDE.
    identique = controler_vue(reference, meta, CONFIG)
    assert identique.statut == StatutVue.VALIDE
    assert identique.controles["optique_masquee"] == pytest.approx(0.0)
