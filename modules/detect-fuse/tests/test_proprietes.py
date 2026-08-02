"""Oracle par propriétés — génération pseudo-aléatoire SEEDÉE (déterministe),
1000 entrées, vérifiée sous les deux configurations."""

import random

import pytest

from conftest import CONFIG_A, CONFIG_B, d
from detect_fuse import (
    CLASSES_DE_REJET,
    MODALITES_STRUCTUREES,
    ClasseAnomalie,
    FaceVehicule,
    Modalite,
    StatutAnomalie,
    fusionner,
)

GRAINE = 20260802
CLASSES_ANOMALIE = tuple(c for c in ClasseAnomalie if c not in CLASSES_DE_REJET)
MODALITES_DIFFUSES = tuple(m for m in Modalite if m not in MODALITES_STRUCTUREES)


def _detection_aleatoire(rng, classes=tuple(ClasseAnomalie), modalites=tuple(Modalite)):
    x = rng.uniform(0.0, 4000.0)
    y = rng.uniform(0.0, 3000.0)
    return d(
        classe=rng.choice(classes),
        modalite=rng.choice(modalites),
        score=rng.random(),
        face=rng.choice(tuple(FaceVehicule)),
        bbox=(x, y, x + rng.uniform(1.0, 300.0), y + rng.uniform(1.0, 300.0)),
        gsd=rng.choice((0.10, 0.31)),
        dim=rng.uniform(0.1, 120.0),
        ciblee=rng.random() < 0.2,
    )


def _corpus(n=1000):
    rng = random.Random(GRAINE)
    return tuple(_detection_aleatoire(rng) for _ in range(n))


@pytest.mark.exigence("EXG-IA-015")
@pytest.mark.parametrize("config", [CONFIG_A, CONFIG_B], ids=["config-a", "config-b"])
def test_propriete_mono_modalite_jamais_au_dessus_du_plafond(config):
    """1000 détections isolées (mono-modalité par construction) :
    le score fusionné ne dépasse JAMAIS config.plafond_mono."""
    rng = random.Random(GRAINE + 1)
    for _ in range(1000):
        det = _detection_aleatoire(rng, classes=CLASSES_ANOMALIE)
        (anomalie,) = fusionner((det,), config).anomalies
        assert anomalie.score_fusionne <= config.plafond_mono
        assert anomalie.score_fusionne <= det.score or det.score > config.plafond_mono


@pytest.mark.exigence("EXG-IA-017")
@pytest.mark.parametrize("config", [CONFIG_A, CONFIG_B], ids=["config-a", "config-b"])
def test_propriete_bosse_sans_structuree_jamais_detected(config):
    """1000 tirages de groupes BOSSE sans modalité STRUCTUREE_* :
    toujours LOW_CONFIDENCE, jamais DETECTED (ni TO_REVIEW)."""
    rng = random.Random(GRAINE + 2)
    for _ in range(1000):
        taille = rng.randint(1, 3)
        groupe = tuple(
            d(
                classe=ClasseAnomalie.BOSSE,
                modalite=rng.choice(MODALITES_DIFFUSES),
                score=rng.random(),
                dim=rng.uniform(0.1, 120.0),
                ciblee=rng.random() < 0.5,
            )
            for _ in range(taille)
        )
        for anomalie in fusionner(groupe, config).anomalies:
            assert anomalie.statut is StatutAnomalie.LOW_CONFIDENCE
            assert anomalie.statut is not StatutAnomalie.DETECTED


@pytest.mark.exigence("EXG-GEN-010")
@pytest.mark.parametrize("config", [CONFIG_A, CONFIG_B], ids=["config-a", "config-b"])
def test_propriete_scores_et_statuts_bornes(config):
    """Corpus de 1000 détections mêlées : tout score de sortie est dans
    [0, 1] ; statuts de fusion ∈ {DETECTED, LOW_CONFIDENCE, TO_REVIEW} ;
    rejets = classes de rejet uniquement, statut REJECTED."""
    resultat = fusionner(_corpus(), config)
    assert resultat.anomalies  # corpus assez riche pour produire des anomalies
    assert resultat.rejets
    for a in resultat.anomalies:
        assert 0.0 <= a.score_fusionne <= 1.0
        assert a.statut in (
            StatutAnomalie.DETECTED,
            StatutAnomalie.LOW_CONFIDENCE,
            StatutAnomalie.TO_REVIEW,
        )
        assert a.classe not in CLASSES_DE_REJET
        assert a.motifs  # chaque anomalie est motivée
    for r in resultat.rejets:
        assert r.classe in CLASSES_DE_REJET
        assert r.statut is StatutAnomalie.REJECTED
        assert 0.0 <= r.score_fusionne <= 1.0


@pytest.mark.exigence("EXG-IA-025")
@pytest.mark.parametrize("config", [CONFIG_A, CONFIG_B], ids=["config-a", "config-b"])
def test_propriete_seuil_confiance_respecte_partout(config):
    """Sur le corpus : hors LOW_CONFIDENCE, un score < seuil est TO_REVIEW
    et un score ≥ seuil est DETECTED — jamais l'inverse."""
    resultat = fusionner(_corpus(), config)
    for a in resultat.anomalies:
        if a.statut is StatutAnomalie.DETECTED:
            assert a.score_fusionne >= config.seuil_confiance
        elif a.statut is StatutAnomalie.TO_REVIEW:
            assert a.score_fusionne < config.seuil_confiance


@pytest.mark.parametrize("config", [CONFIG_A, CONFIG_B], ids=["config-a", "config-b"])
def test_propriete_sortie_deterministe_et_triee(config):
    """Deux appels identiques → sorties strictement égales ; entrée
    mélangée (seedée) → même sortie ; tri par score décroissant."""
    corpus = _corpus()
    r1 = fusionner(corpus, config)
    r2 = fusionner(corpus, config)
    assert r1 == r2

    melange = list(corpus)
    random.Random(GRAINE + 3).shuffle(melange)
    assert fusionner(tuple(melange), config) == r1

    scores = [a.score_fusionne for a in r1.anomalies]
    assert scores == sorted(scores, reverse=True)
    scores_rejets = [r.score_fusionne for r in r1.rejets]
    assert scores_rejets == sorted(scores_rejets, reverse=True)


@pytest.mark.exigence("EXG-IA-016")
@pytest.mark.parametrize("config", [CONFIG_A, CONFIG_B], ids=["config-a", "config-b"])
def test_propriete_corroboration_monotone(config):
    """1000 tirages : ajouter une modalité corroborante n'abaisse jamais
    le score brut, et 1−∏(1−sᵢ) ≥ max(sᵢ)."""
    rng = random.Random(GRAINE + 4)
    for _ in range(1000):
        s1, s2 = rng.random(), rng.random()
        seul = fusionner((d(score=s1),), config).anomalies[0]
        duo = fusionner(
            (d(score=s1), d(score=s2, modalite=Modalite.RASANTE_GAUCHE)), config
        ).anomalies[0]
        attendu = 1.0 - (1.0 - s1) * (1.0 - s2)
        assert duo.score_fusionne == pytest.approx(attendu)
        assert duo.score_fusionne >= max(s1, s2) - 1e-12
        assert duo.score_fusionne >= seul.score_fusionne - 1e-12
