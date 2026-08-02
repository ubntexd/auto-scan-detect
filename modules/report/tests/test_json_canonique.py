"""Oracle §3 — JSON canonique : reproductible bit à bit, sans horodatage
de génération, mentions et scores présents."""

import json

import pytest

from report import (
    FORMAT_RAPPORT,
    VERSION_FORMAT,
    generer_json,
    mentions_obligatoires,
)
from conftest import TABLE_10, dossier_degrade, dossier_nominal


def test_bit_a_bit_deux_constructions_independantes():
    """Deux dossiers construits indépendamment, ordres d'insertion de la
    table §10 différents -> exactement les mêmes octets."""
    a = generer_json(dossier_nominal(table_detectabilite=dict(TABLE_10)))
    b = generer_json(
        dossier_nominal(
            table_detectabilite={
                k: TABLE_10[k] for k in reversed(list(TABLE_10))
            }
        )
    )
    assert a == b
    assert isinstance(a, bytes)


def test_bit_a_bit_rejeu():
    d = dossier_degrade()
    assert generer_json(d) == generer_json(d)


def test_cles_triees_et_compactes():
    octets = generer_json(dossier_nominal())
    contenu = json.loads(octets.decode("utf-8"))
    recanonise = json.dumps(
        contenu, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    assert octets == recanonise


def test_aucun_horodatage_de_generation_dans_le_contenu():
    contenu = json.loads(generer_json(dossier_nominal()))

    def cles(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                yield k
                yield from cles(v)
        elif isinstance(obj, list):
            for v in obj:
                yield from cles(v)

    interdits = ("horodatage", "genere", "date", "timestamp")
    assert not [k for k in cles(contenu) if any(m in k.lower() for m in interdits)]


def test_format_et_version():
    contenu = json.loads(generer_json(dossier_nominal()))
    assert contenu["format"] == FORMAT_RAPPORT
    assert contenu["version_format"] == VERSION_FORMAT


@pytest.mark.exigence("EXG-TRC-010")
def test_mentions_obligatoires_dans_le_json():
    d = dossier_degrade()
    contenu = json.loads(generer_json(d))
    assert contenu["mentions"] == list(mentions_obligatoires(d))
    texte = "\n".join(contenu["mentions"])
    assert "Constat technique" in texte
    assert "ni expertise automobile, ni expertise judiciaire" in texte
    assert "ni décision d'assurance" in texte
    assert "Modes dégradés : ECLAIRAGE_RASANT_HS." in texte
    assert "Zones non exploitables : SURFACES_HAUTES." in texte


@pytest.mark.exigence("EXG-PHY-051")
def test_seuils_de_detectabilite_dans_le_json():
    contenu = json.loads(generer_json(dossier_nominal()))
    assert contenu["seuils_detectabilite_mm"] == TABLE_10
    mention = "\n".join(contenu["mentions"])
    assert "Seuils de détectabilité applicables (table §10)" in mention
    for classe, seuil in TABLE_10.items():
        assert f"{classe} : >= {seuil} mm" in mention


@pytest.mark.exigence("EXG-GEN-010")
def test_scores_de_confiance_affiches_pour_chaque_anomalie():
    d = dossier_nominal()
    contenu = json.loads(generer_json(d))
    assert [a["confiance"] for a in contenu["anomalies"]] == [
        a.confiance for a in d.anomalies
    ]
    assert contenu["anomalies"][0] == {
        "classe": "RAYURE",
        "statut": "PRE_EXISTING",
        "face": "FLANC_DROIT",
        "confiance": 0.91,
        "dimension_mm": 12.0,
    }
    assert contenu["verdict"]["version_regles"] == "1.1.0"


@pytest.mark.exigence("EXG-TRC-006")
def test_reference_integrite_dans_le_json():
    d = dossier_nominal()
    contenu = json.loads(generer_json(d))
    assert contenu["integrite"]["empreinte_sceau"] == d.empreinte_sceau
    assert contenu["integrite"]["algorithme"] == "sha256-chaine-v1"
    assert d.empreinte_sceau in "\n".join(contenu["mentions"])
