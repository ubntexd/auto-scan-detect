"""Fabriques d'entrées pour l'oracle du module verdict."""

from verdict import (
    Anomalie,
    ClasseAnomalie,
    EntreeVerdict,
    EtatFace,
    FaceVehicule,
    PolitiqueDefaillance,
    StatutAnomalie,
)

TOUTES_FACES = tuple(FaceVehicule)


def faces_ok() -> dict:
    """Les cinq faces, recalage OK et comparables."""
    return {f: EtatFace(score_recalage_ok=True, comparable=True) for f in TOUTES_FACES}


def ano(
    statut: StatutAnomalie,
    classe: ClasseAnomalie = ClasseAnomalie.RAYURE,
    face: FaceVehicule = FaceVehicule.AVANT,
    confiance: float = 0.9,
) -> Anomalie:
    return Anomalie(classe=classe, statut=statut, face=face, confiance=confiance)


def entree(**surcharges) -> EntreeVerdict:
    """Entrée nominale (tout va bien) surchargée champ par champ."""
    base = dict(
        politique=PolitiqueDefaillance.BLOCK,
        dossier_complet=True,
        vues_obligatoires_valides=True,
        modes_degrades=(),
        donnees_suffisantes=True,
        faces=faces_ok(),
        anomalies=(),
    )
    base.update(surcharges)
    return EntreeVerdict(**base)
