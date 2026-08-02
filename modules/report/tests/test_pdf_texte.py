"""Oracle §3 — PDF : extraction du texte (flux non compressés) et contrôle
de la présence des mentions obligatoires, du verdict et des scores."""

import pytest

from report import generer_pdf, mentions_obligatoires
from conftest import dossier_degrade, dossier_nominal, extraire_texte_pdf, normaliser


def test_octets_pdf_valides():
    octets = generer_pdf(dossier_nominal())
    assert octets.startswith(b"%PDF-")
    assert b"%%EOF" in octets


def test_titre_dossier_et_verdict():
    texte = normaliser(extraire_texte_pdf(generer_pdf(dossier_nominal())))
    assert "AUTO-SCAN DETECT — Rapport de passage" in texte
    assert "Dossier : dossier-0001" in texte
    assert "Plaque : 1234 AB 01" in texte
    assert "VERDICT : DEFAUT_PREEXISTANT (règles 1.1.0)" in texte


@pytest.mark.exigence("EXG-GEN-010")
def test_tableau_anomalies_avec_scores():
    texte = normaliser(extraire_texte_pdf(generer_pdf(dossier_nominal())))
    assert "Anomalies constatées (2)" in texte
    assert "RAYURE | PRE_EXISTING | FLANC_DROIT | confiance 0.91 | 12.0 mm" in texte
    assert "TACHE | TO_REVIEW | AVANT | confiance 0.42 | n/d" in texte


@pytest.mark.exigence("EXG-TRC-010")
@pytest.mark.exigence("EXG-PHY-051")
def test_toutes_les_mentions_obligatoires_extraites_du_pdf():
    d = dossier_degrade()
    texte = normaliser(extraire_texte_pdf(generer_pdf(d)))
    for mention in mentions_obligatoires(d):
        assert normaliser(mention) in texte, mention
    assert "ni expertise automobile, ni expertise judiciaire" in texte
    assert "BOSSE : >= 20.0 mm" in texte
    assert "Modes dégradés : ECLAIRAGE_RASANT_HS." in texte
    assert "Zones non exploitables : SURFACES_HAUTES." in texte


@pytest.mark.exigence("EXG-TRC-006")
def test_empreinte_du_sceau_dans_le_pdf():
    d = dossier_nominal()
    texte = normaliser(extraire_texte_pdf(generer_pdf(d)))
    assert d.empreinte_sceau in texte
    assert "Référence d'intégrité du dossier" in texte


def test_horodatage_generation_en_parametre():
    texte = normaliser(
        extraire_texte_pdf(
            generer_pdf(dossier_nominal(), horodatage_generation="2026-08-02T10:00:00Z")
        )
    )
    assert "Généré le : 2026-08-02T10:00:00Z" in texte
    # sans paramètre, aucune date de génération n'est inventée
    texte_sans = normaliser(extraire_texte_pdf(generer_pdf(dossier_nominal())))
    assert "Généré le" not in texte_sans


def test_beaucoup_d_anomalies_multi_pages():
    from conftest import ANOMALIES

    d = dossier_nominal(anomalies=ANOMALIES * 40)
    texte = normaliser(extraire_texte_pdf(generer_pdf(d)))
    assert "Anomalies constatées (80)" in texte
    assert texte.count("confiance 0.91") == 40
    # les mentions restent présentes après le saut de page
    assert "ni expertise automobile" in texte
