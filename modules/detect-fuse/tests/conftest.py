"""Aides de test detect-fuse : fabrique de détections et configurations.

DEUX configurations complètes et différentes (CONFIG_A, CONFIG_B) : l'oracle
les confronte pour prouver qu'aucun seuil n'est en dur dans le code.
"""

from detect_fuse import (
    Bbox,
    ClasseAnomalie,
    Detection,
    FaceVehicule,
    FusionConfig,
    Modalite,
)


def d(
    classe=ClasseAnomalie.TACHE,
    modalite=Modalite.DIFFUSE_POLARISEE,
    score=0.9,
    face=FaceVehicule.AVANT,
    bbox=(0.0, 0.0, 10.0, 10.0),
    gsd=0.31,
    dim=10.0,
    ciblee=False,
) -> Detection:
    """Détection valide par défaut ; chaque champ est surchargeable."""
    return Detection(
        classe=classe,
        modalite=modalite,
        score=score,
        face=face,
        bbox=Bbox(*bbox),
        gsd_mm_px=gsd,
        dimension_estimee_mm=dim,
        vue_ciblee=ciblee,
    )


#: Table §10 (dimensions minimales détectables, mm) — jeu A.
TABLE_A = {
    ClasseAnomalie.SALISSURE_ETENDUE: 50.0,
    ClasseAnomalie.SALISSURE_LOCALISEE: 20.0,
    ClasseAnomalie.TRACE_EAU: 10.0,
    ClasseAnomalie.TACHE: 5.0,
    ClasseAnomalie.BOSSE: 20.0,
    ClasseAnomalie.PIECE_MANQUANTE: 30.0,
    ClasseAnomalie.ELEMENT_DEPLACE: 30.0,
    ClasseAnomalie.FISSURE: 3.0,
    ClasseAnomalie.ERAFLURE: 2.0,
    ClasseAnomalie.RAYURE: 0.5,
}

CONFIG_A = FusionConfig(
    iou_groupe=0.3,
    plafond_mono=0.6,
    seuil_rayure_fine_mm=2.0,
    table_detectabilite=TABLE_A,
    seuil_confiance=0.7,
)

#: Jeu B : tous les seuils diffèrent de A.
TABLE_B = {
    ClasseAnomalie.SALISSURE_ETENDUE: 80.0,
    ClasseAnomalie.SALISSURE_LOCALISEE: 30.0,
    ClasseAnomalie.TRACE_EAU: 15.0,
    ClasseAnomalie.TACHE: 8.0,
    ClasseAnomalie.BOSSE: 12.0,
    ClasseAnomalie.PIECE_MANQUANTE: 40.0,
    ClasseAnomalie.ELEMENT_DEPLACE: 40.0,
    ClasseAnomalie.FISSURE: 5.0,
    ClasseAnomalie.ERAFLURE: 3.0,
    ClasseAnomalie.RAYURE: 1.0,
}

CONFIG_B = FusionConfig(
    iou_groupe=0.6,
    plafond_mono=0.45,
    seuil_rayure_fine_mm=4.0,
    table_detectabilite=TABLE_B,
    seuil_confiance=0.85,
)
