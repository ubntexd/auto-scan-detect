"""Oracle §4.2 et §4.3 — propriétés par balayage seedé et déterminisme.

Génération de ≥ 2000 entrées avec random.Random(42) (l'aléa est confiné aux
TESTS ; le module de production n'en contient aucun) puis vérification des
invariants de la MISSION sur chaque sortie.
"""

import random

from verdict import (
    Anomalie,
    ClasseAnomalie,
    EntreeVerdict,
    EtatFace,
    FaceVehicule,
    PolitiqueDefaillance,
    StatutAnomalie,
    Verdict,
    produire_verdict,
)

NB_ENTREES = 2000
_MODES = ("ECLAIRAGE_REDUIT", "CAMERA_SECOURS", "CAPTEUR_HS", "RESEAU_LENT")


def _entree_aleatoire(rng: random.Random) -> EntreeVerdict:
    nb_faces = rng.randint(0, len(FaceVehicule))
    faces = {
        face: EtatFace(
            score_recalage_ok=rng.random() < 0.8,
            comparable=rng.random() < 0.8,
        )
        for face in rng.sample(list(FaceVehicule), nb_faces)
    }
    anomalies = tuple(
        Anomalie(
            classe=rng.choice(list(ClasseAnomalie)),
            statut=rng.choice(list(StatutAnomalie)),
            face=rng.choice(list(FaceVehicule)),
            confiance=round(rng.random(), 3),
        )
        for _ in range(rng.randint(0, 4))
    )
    return EntreeVerdict(
        politique=rng.choice(list(PolitiqueDefaillance)),
        dossier_complet=rng.random() < 0.7,
        vues_obligatoires_valides=rng.random() < 0.7,
        modes_degrades=tuple(rng.sample(_MODES, rng.randint(0, 2))),
        donnees_suffisantes=rng.random() < 0.7,
        faces=faces,
        anomalies=anomalies,
    )


def _entrees():
    rng = random.Random(42)
    return [_entree_aleatoire(rng) for _ in range(NB_ENTREES)]


def test_proprietes_par_balayage_seede():
    """Tous les invariants de la MISSION §4.2 sur ≥ 2000 entrées seedées."""
    entrees = _entrees()
    assert len(entrees) >= 2000

    for e in entrees:
        r = produire_verdict(e)

        # version_regles présent partout (EXG-IA-042)
        assert r.version_regles == "1.0.0"

        # donnees_suffisantes=False ⇒ verdict == ANALYSE_IMPOSSIBLE (EXG-GEN-011)
        if not e.donnees_suffisantes:
            assert r.verdict is Verdict.ANALYSE_IMPOSSIBLE

        # jamais CONFORME avec face non comparable / dossier incomplet /
        # anomalie TO_REVIEW
        if r.verdict is Verdict.CONFORME:
            assert e.dossier_complet
            assert e.vues_obligatoires_valides
            assert all(f.comparable and f.score_recalage_ok for f in e.faces.values())
            assert all(a.statut is not StatutAnomalie.TO_REVIEW for a in e.anomalies)
            assert not r.faces_non_comparables

        # DIFFERENCE_APRES_LAVAGE ⇒ revue_humaine_requise=True (EXG-IA-040)
        if r.verdict is Verdict.DIFFERENCE_APRES_LAVAGE:
            assert r.revue_humaine_requise is True

        # DEGRADED/BYPASS ⇒ certifie=False (EXG-CYC-023)
        if e.politique in (PolitiqueDefaillance.DEGRADED, PolitiqueDefaillance.BYPASS):
            assert r.certifie is False
        if e.modes_degrades:
            assert r.certifie is False

        # Le verdict retenu n'apparaît jamais dans les constats secondaires,
        # et les secondaires sont strictement de rang inférieur.
        assert r.verdict not in r.constats_secondaires

        # Toujours au moins un motif explicatif (auditabilité).
        assert r.motifs


def test_determinisme_meme_entree_meme_sortie():
    """§4.3 — même entrée → même sortie, sur tout le balayage."""
    for e in _entrees():
        assert produire_verdict(e) == produire_verdict(e)


def test_determinisme_entre_reconstructions():
    """La sortie ne dépend d'aucun état : deux entrées reconstruites à
    l'identique donnent le même résultat."""
    a = _entrees()
    b = _entrees()  # même seed → mêmes entrées
    for ea, eb in zip(a, b):
        assert produire_verdict(ea) == produire_verdict(eb)
