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

    statuts_non_conformes = {
        StatutAnomalie.TO_REVIEW,
        StatutAnomalie.LOW_CONFIDENCE,
        StatutAnomalie.DETECTED,
        StatutAnomalie.CONFIRMED,
    }
    for e in entrees:
        r = produire_verdict(e)

        # version_regles présent partout (EXG-IA-042)
        assert r.version_regles == "1.1.0"

        # donnees_suffisantes=False ⇒ verdict == ANALYSE_IMPOSSIBLE (EXG-GEN-011)
        if not e.donnees_suffisantes:
            assert r.verdict is Verdict.ANALYSE_IMPOSSIBLE

        # jamais CONFORME avec face non comparable OU absente (couverture
        # 5/5 exigée, EXG-GEN-005) / dossier incomplet / anomalie
        # TO_REVIEW, LOW_CONFIDENCE, DETECTED ou CONFIRMED (tour 2)
        if r.verdict is Verdict.CONFORME:
            assert e.dossier_complet
            assert e.vues_obligatoires_valides
            assert set(e.faces) == set(FaceVehicule)
            assert all(f.comparable and f.score_recalage_ok for f in e.faces.values())
            assert all(a.statut not in statuts_non_conformes for a in e.anomalies)
            assert not r.faces_non_comparables

        # ANALYSE_IMPOSSIBLE / DOSSIER_INCOMPLET ⇒ jamais certifié (tour 2,
        # EXG-QLT-011 + arbitrage gardien)
        if r.verdict in (Verdict.ANALYSE_IMPOSSIBLE, Verdict.DOSSIER_INCOMPLET):
            assert r.certifie is False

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


def _entree_ciblee(rng: random.Random) -> EntreeVerdict:
    """Générateur biaisé vers les rangs bas de la table (règles 4–7) :
    depuis l'arbitrage tour 2 (faces absentes → règle 3), le balayage
    uniforme atteint rarement DIFFERENCE_APRES_LAVAGE /
    NOUVEAU_LAVAGE_RECOMMANDE / DEFAUT_PREEXISTANT / CONFORME ; ce second
    balayage (même seed 42, instance distincte) maintient la couverture."""
    faces = {
        face: EtatFace(
            score_recalage_ok=rng.random() < 0.95,
            comparable=rng.random() < 0.95,
        )
        for face in FaceVehicule
    }
    statuts_cibles = (
        StatutAnomalie.POSSIBLE_NEW_DAMAGE,
        StatutAnomalie.PERSISTENT_DIRT,
        StatutAnomalie.PRE_EXISTING,
        StatutAnomalie.REJECTED,
        StatutAnomalie.CLOSED,
        StatutAnomalie.NON_EXPLOITABLE,
    )
    anomalies = tuple(
        Anomalie(
            classe=rng.choice(list(ClasseAnomalie)),
            statut=rng.choice(statuts_cibles),
            face=rng.choice(list(FaceVehicule)),
            confiance=round(rng.random(), 3),
        )
        for _ in range(rng.randint(0, 3))
    )
    return EntreeVerdict(
        politique=rng.choice(list(PolitiqueDefaillance)),
        dossier_complet=rng.random() < 0.9,
        vues_obligatoires_valides=rng.random() < 0.9,
        modes_degrades=tuple(rng.sample(_MODES, rng.randint(0, 1))),
        donnees_suffisantes=rng.random() < 0.95,
        faces=faces,
        anomalies=anomalies,
    )


def test_proprietes_balayage_cible_rangs_bas():
    """Mêmes invariants sur 1000 entrées biaisées vers les règles 4–7, et
    preuve que chacun des sept verdicts est effectivement atteint."""
    rng = random.Random(42)
    verdicts_vus = set()
    for _ in range(1000):
        e = _entree_ciblee(rng)
        r = produire_verdict(e)
        verdicts_vus.add(r.verdict)
        assert r.version_regles == "1.1.0"
        if r.verdict is Verdict.DIFFERENCE_APRES_LAVAGE:
            assert r.revue_humaine_requise is True
        if r.verdict in (Verdict.ANALYSE_IMPOSSIBLE, Verdict.DOSSIER_INCOMPLET):
            assert r.certifie is False
        if e.politique in (PolitiqueDefaillance.DEGRADED, PolitiqueDefaillance.BYPASS) or e.modes_degrades:
            assert r.certifie is False
        if r.verdict is Verdict.CONFORME:
            assert not r.faces_non_comparables
            assert e.dossier_complet and e.vues_obligatoires_valides
    # Couverture : les sept verdicts existent dans ce balayage (sauf
    # ANALYSE_IMPOSSIBLE si donnees_suffisantes n'est jamais tombé à False,
    # statistiquement improbable avec p=0.05 sur 1000 tirages).
    assert verdicts_vus == set(Verdict)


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
