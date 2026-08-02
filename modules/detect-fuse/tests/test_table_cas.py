"""Oracle en table — ≥ 25 cas nommés couvrant chaque règle §26.3 et les
priorités entre les règles 4/5/6/7. Config de référence : CONFIG_A
(plafond 0.6, seuil confiance 0.7, iou 0.3, rayure fine 2 mm, table A)."""

import pytest

from conftest import CONFIG_A, d
from detect_fuse import ClasseAnomalie as C
from detect_fuse import FaceVehicule as F
from detect_fuse import Modalite as M
from detect_fuse import StatutAnomalie as S
from detect_fuse import fusionner

# Boîtes de référence
B0 = (0.0, 0.0, 10.0, 10.0)
B_RECOUVRE = (2.0, 0.0, 12.0, 10.0)  # IoU(B0) = 80/120 ≈ 0.667
B_CHAINE_2 = (4.0, 0.0, 14.0, 10.0)  # IoU(B0) ≈ 0.428 ; IoU(B_CHAINE_3) ≈ 0.428
B_CHAINE_3 = (8.0, 0.0, 18.0, 10.0)  # IoU(B0) ≈ 0.111 < 0.3
B_LOIN = (50.0, 50.0, 60.0, 60.0)  # IoU(B0) = 0


def cas(nom, detections, verifier, *exigences):
    return pytest.param(
        detections,
        verifier,
        id=nom,
        marks=[pytest.mark.exigence(e) for e in exigences],
    )


def _seule(r):
    assert len(r.anomalies) == 1, r.anomalies
    return r.anomalies[0]


CAS = [
    # ---- Règle 1 : groupement classe+face par IoU -----------------------
    cas(
        "r1-recouvrement-fusionne",
        (d(bbox=B0), d(bbox=B_RECOUVRE, modalite=M.RASANTE_GAUCHE, score=0.8)),
        lambda r: _seule(r).modalites
        == (M.DIFFUSE_POLARISEE, M.RASANTE_GAUCHE),
    ),
    cas(
        "r1-iou-insuffisant-separe",
        (d(bbox=B0), d(bbox=B_LOIN)),
        lambda r: len(r.anomalies) == 2,
    ),
    cas(
        "r1-classes-differentes-jamais-groupees",
        (d(classe=C.TACHE, bbox=B0), d(classe=C.FISSURE, bbox=B0, dim=4.0)),
        lambda r: len(r.anomalies) == 2,
    ),
    cas(
        "r1-faces-differentes-jamais-groupees",
        (d(face=F.AVANT, bbox=B0), d(face=F.ARRIERE, bbox=B0)),
        lambda r: len(r.anomalies) == 2,
    ),
    cas(
        "r1-groupement-transitif",
        (d(bbox=B0), d(bbox=B_CHAINE_2), d(bbox=B_CHAINE_3)),
        lambda r: len(r.anomalies) == 1,
    ),
    cas(
        "r1-bbox-fusionnee-est-l-union",
        (d(bbox=B0), d(bbox=B_RECOUVRE, modalite=M.RASANTE_DROITE)),
        lambda r: (
            _seule(r).bbox.x_min == 0.0 and _seule(r).bbox.x_max == 12.0
        ),
    ),
    # ---- Règle 2 : EXG-IA-015, plafond mono-modalité --------------------
    cas(
        "r2-mono-plafonnee",
        (d(score=0.95),),
        lambda r: _seule(r).score_fusionne == pytest.approx(0.6)
        and _seule(r).statut is S.TO_REVIEW
        and any("EXG-IA-015" in m for m in _seule(r).motifs),
        "EXG-IA-015",
    ),
    cas(
        "r2-mono-sous-plafond-inchangee",
        (d(score=0.5),),
        lambda r: _seule(r).score_fusionne == pytest.approx(0.5),
        "EXG-IA-015",
    ),
    cas(
        "r2-plusieurs-detections-meme-modalite-restent-mono",
        (d(score=0.9, bbox=B0), d(score=0.8, bbox=B_RECOUVRE)),
        lambda r: _seule(r).score_fusionne == pytest.approx(0.6)
        and _seule(r).modalites == (M.DIFFUSE_POLARISEE,),
        "EXG-IA-015",
    ),
    # ---- Règle 3 : EXG-IA-016, corroboration ----------------------------
    cas(
        "r3-corroboration-formule",
        (d(score=0.6, bbox=B0), d(score=0.5, bbox=B_RECOUVRE, modalite=M.RASANTE_GAUCHE)),
        lambda r: _seule(r).score_fusionne == pytest.approx(0.8)  # 1-(0.4*0.5)
        and _seule(r).statut is S.DETECTED
        and any("EXG-IA-016" in m for m in _seule(r).motifs),
        "EXG-IA-016",
    ),
    cas(
        "r3-corroboration-trois-modalites",
        (
            d(score=0.5, bbox=B0),
            d(score=0.5, bbox=B_RECOUVRE, modalite=M.RASANTE_GAUCHE),
            d(score=0.5, bbox=B_RECOUVRE, modalite=M.RASANTE_DROITE),
        ),
        lambda r: _seule(r).score_fusionne == pytest.approx(0.875),  # 1-0.5³
        "EXG-IA-016",
    ),
    cas(
        "r3-meme-modalite-ne-se-corrobore-pas",
        (
            d(score=0.6, bbox=B0),
            d(score=0.6, bbox=B_RECOUVRE),  # même modalité : max, pas produit
            d(score=0.5, bbox=B_RECOUVRE, modalite=M.RASANTE_GAUCHE),
        ),
        lambda r: _seule(r).score_fusionne == pytest.approx(0.8),  # 1-(0.4*0.5)
        "EXG-IA-016",
    ),
    cas(
        "r3-corroboration-depasse-le-plafond-mono",
        (d(score=0.55, bbox=B0), d(score=0.55, bbox=B_RECOUVRE, modalite=M.RASANTE_GAUCHE)),
        lambda r: _seule(r).score_fusionne > CONFIG_A.plafond_mono,
        "EXG-IA-016",
        "EXG-IA-015",
    ),
    # ---- Arbitrage Q6 (tour 2) : CONTEXTE non corroborant ---------------
    cas(
        "q6-rasante-plus-contexte-reste-mono-plafonnee",
        (
            d(classe=C.RAYURE, score=0.9, dim=3.0, bbox=B0, modalite=M.RASANTE_GAUCHE),
            d(classe=C.RAYURE, score=0.9, dim=3.0, bbox=B_RECOUVRE, modalite=M.CONTEXTE, gsd=1.45),
        ),
        lambda r: _seule(r).score_fusionne == pytest.approx(0.6)  # plafond mono
        and _seule(r).statut is S.TO_REVIEW
        and _seule(r).modalites == (M.CONTEXTE, M.RASANTE_GAUCHE)
        and any("EXG-IA-015" in m for m in _seule(r).motifs),
        "EXG-IA-015",
        "EXG-IA-016",
    ),
    cas(
        "q6-contexte-seul-mono-plafonnee",
        (d(score=0.95, modalite=M.CONTEXTE, gsd=1.45),),
        lambda r: _seule(r).score_fusionne == pytest.approx(0.6)
        and _seule(r).modalites == (M.CONTEXTE,),
        "EXG-IA-015",
    ),
    cas(
        "q6-contexte-exclu-du-produit-de-corroboration",
        (
            d(score=0.6, bbox=B0),
            d(score=0.5, bbox=B_RECOUVRE, modalite=M.RASANTE_GAUCHE),
            d(score=0.9, bbox=B_RECOUVRE, modalite=M.CONTEXTE, gsd=1.45),
        ),
        lambda r: _seule(r).score_fusionne == pytest.approx(0.8)  # 1-(0.4*0.5), pas 0.98
        and M.CONTEXTE in _seule(r).modalites,
        "EXG-IA-016",
    ),
    # ---- Règle 4 : EXG-IA-017, BOSSE sans déflectométrie ----------------
    cas(
        "r4-bosse-diffuse-seule-low-confidence",
        (d(classe=C.BOSSE, score=0.95, dim=30.0),),
        lambda r: _seule(r).statut is S.LOW_CONFIDENCE
        and any("EXG-IA-017" in m for m in _seule(r).motifs),
        "EXG-IA-017",
    ),
    cas(
        "r4-bosse-diffuse-plus-rasante-toujours-low-confidence",
        (
            d(classe=C.BOSSE, score=0.9, dim=30.0, bbox=B0),
            d(classe=C.BOSSE, score=0.9, dim=30.0, bbox=B_RECOUVRE, modalite=M.RASANTE_GAUCHE),
        ),
        lambda r: _seule(r).statut is S.LOW_CONFIDENCE,
        "EXG-IA-017",
    ),
    cas(
        "r4-bosse-avec-structuree-confirmable",
        (
            d(classe=C.BOSSE, score=0.8, dim=30.0, bbox=B0, modalite=M.STRUCTUREE_H),
            d(classe=C.BOSSE, score=0.7, dim=30.0, bbox=B_RECOUVRE),
        ),
        lambda r: _seule(r).statut is S.DETECTED
        and _seule(r).score_fusionne == pytest.approx(0.94),
        "EXG-IA-017",
    ),
    cas(
        "r4-bosse-structuree-mono-passe-en-to-review-pas-lc",
        (d(classe=C.BOSSE, score=0.9, dim=30.0, modalite=M.STRUCTUREE_V),),
        lambda r: _seule(r).statut is S.TO_REVIEW,  # plafond 0.6 < 0.7
        "EXG-IA-017",
        "EXG-IA-015",
    ),
    # ---- Règle 5 : EXG-IA-018, rayure fine sans vue ciblée --------------
    cas(
        "r5-rayure-fine-sans-ciblee-low-confidence",
        (
            d(classe=C.RAYURE, score=0.9, dim=1.0, bbox=B0),
            d(classe=C.RAYURE, score=0.9, dim=1.0, bbox=B_RECOUVRE, modalite=M.RASANTE_GAUCHE),
        ),
        lambda r: _seule(r).statut is S.LOW_CONFIDENCE
        and any("EXG-IA-018" in m for m in _seule(r).motifs),
        "EXG-IA-018",
    ),
    cas(
        "r5-rayure-fine-avec-ciblee-confirmee",
        (
            d(classe=C.RAYURE, score=0.9, dim=1.0, bbox=B0),
            d(
                classe=C.RAYURE,
                score=0.9,
                dim=1.0,
                bbox=B_RECOUVRE,
                modalite=M.RASANTE_GAUCHE,
                ciblee=True,
                gsd=0.10,
            ),
        ),
        lambda r: _seule(r).statut is S.DETECTED,
        "EXG-IA-018",
    ),
    cas(
        "r5-eraflure-fine-cumule-regles-5-et-6",
        (
            d(classe=C.ERAFLURE, score=0.9, dim=1.0, bbox=B0),
            d(classe=C.ERAFLURE, score=0.9, dim=1.0, bbox=B_RECOUVRE, modalite=M.RASANTE_DROITE),
        ),
        lambda r: _seule(r).statut is S.LOW_CONFIDENCE
        and any("EXG-IA-018" in m for m in _seule(r).motifs)
        and any("EXG-IA-022" in m for m in _seule(r).motifs),
        "EXG-IA-018",
        "EXG-IA-022",
    ),
    cas(
        "r5-rayure-large-sans-ciblee-confirmable",
        (
            d(classe=C.RAYURE, score=0.9, dim=3.0, bbox=B0),
            d(classe=C.RAYURE, score=0.9, dim=3.0, bbox=B_RECOUVRE, modalite=M.RASANTE_GAUCHE),
        ),
        lambda r: _seule(r).statut is S.DETECTED,
        "EXG-IA-018",
    ),
    # ---- Règle 6 : EXG-IA-022 / EXG-PHY-050, table §10 ------------------
    cas(
        "r6-sous-seuil-table-low-confidence",
        (
            d(classe=C.TACHE, score=0.9, dim=3.0, bbox=B0),
            d(classe=C.TACHE, score=0.9, dim=3.0, bbox=B_RECOUVRE, modalite=M.RASANTE_GAUCHE),
        ),
        lambda r: _seule(r).statut is S.LOW_CONFIDENCE
        and any("EXG-PHY-050" in m for m in _seule(r).motifs),
        "EXG-IA-022",
        "EXG-PHY-050",
    ),
    cas(
        "r6-au-seuil-table-exact-passe",
        (
            d(classe=C.TACHE, score=0.7, dim=5.0, bbox=B0),
            d(classe=C.TACHE, score=0.6, dim=5.0, bbox=B_RECOUVRE, modalite=M.RASANTE_GAUCHE),
        ),
        lambda r: _seule(r).statut is S.DETECTED,  # 5.0 n'est pas < 5.0
        "EXG-IA-022",
        "EXG-PHY-050",
    ),
    cas(
        "r6-classe-absente-de-la-table-non-contrainte",
        (
            d(classe=C.DIFFERENCE_NON_CLASSEE, score=0.9, dim=0.1, bbox=B0),
            d(
                classe=C.DIFFERENCE_NON_CLASSEE,
                score=0.9,
                dim=0.1,
                bbox=B_RECOUVRE,
                modalite=M.RASANTE_GAUCHE,
            ),
        ),
        lambda r: _seule(r).statut is S.DETECTED,
        "EXG-IA-022",
    ),
    cas(
        "r6-dimension-du-groupe-est-le-max",
        (
            d(classe=C.TACHE, score=0.7, dim=3.0, bbox=B0),
            d(classe=C.TACHE, score=0.7, dim=8.0, bbox=B_RECOUVRE, modalite=M.RASANTE_GAUCHE),
        ),
        lambda r: _seule(r).dimension_estimee_mm == pytest.approx(8.0)
        and _seule(r).statut is S.DETECTED,  # 8.0 ≥ 5.0
        "EXG-IA-022",
    ),
    # ---- Règle 7 : EXG-IA-025, seuil de confiance -----------------------
    cas(
        "r7-score-sous-seuil-to-review",
        (
            d(score=0.4, bbox=B0),
            d(score=0.3, bbox=B_RECOUVRE, modalite=M.RASANTE_GAUCHE),
        ),
        lambda r: _seule(r).score_fusionne == pytest.approx(0.58)
        and _seule(r).statut is S.TO_REVIEW
        and any("EXG-IA-025" in m for m in _seule(r).motifs),
        "EXG-IA-025",
    ),
    cas(
        "r7-score-au-dessus-detected",
        (
            d(score=0.7, bbox=B0),
            d(score=0.6, bbox=B_RECOUVRE, modalite=M.RASANTE_GAUCHE),
        ),
        lambda r: _seule(r).score_fusionne == pytest.approx(0.88)
        and _seule(r).statut is S.DETECTED,
        "EXG-IA-025",
    ),
    # ---- Priorités 4/5/6 sur 7 ------------------------------------------
    cas(
        "priorite-regle6-prime-sur-detected",
        (
            d(classe=C.FISSURE, score=0.8, dim=2.0, bbox=B0),
            d(classe=C.FISSURE, score=0.8, dim=2.0, bbox=B_RECOUVRE, modalite=M.RASANTE_GAUCHE),
        ),
        lambda r: _seule(r).score_fusionne == pytest.approx(0.96)
        and _seule(r).statut is S.LOW_CONFIDENCE,  # 2.0 < 3.0 (table FISSURE)
        "EXG-IA-022",
        "EXG-IA-025",
        "EXG-PHY-050",
    ),
    cas(
        "priorite-regle4-prime-sur-to-review",
        (d(classe=C.BOSSE, score=0.3, dim=30.0),),
        lambda r: _seule(r).statut is S.LOW_CONFIDENCE,  # jamais TO_REVIEW
        "EXG-IA-017",
        "EXG-IA-025",
    ),
    cas(
        "priorite-regle5-prime-sur-detected",
        (
            d(classe=C.RAYURE, score=0.9, dim=1.5, bbox=B0),
            d(classe=C.RAYURE, score=0.9, dim=1.5, bbox=B_RECOUVRE, modalite=M.RASANTE_DROITE),
        ),
        lambda r: _seule(r).statut is S.LOW_CONFIDENCE,
        "EXG-IA-018",
        "EXG-IA-025",
    ),
    # ---- Règle 8 : classes de rejet -------------------------------------
    cas(
        "r8-reflet-jamais-dans-anomalies",
        (d(classe=C.REFLET, score=0.9),),
        lambda r: len(r.anomalies) == 0
        and len(r.rejets) == 1
        and r.rejets[0].statut is S.REJECTED
        and any("EXG-IA-020" in m for m in r.rejets[0].motifs),
    ),
    cas(
        "r8-ombre-et-marquage-rejetes",
        (
            d(classe=C.OMBRE, score=0.8, bbox=B0),
            d(classe=C.MARQUAGE_COMMERCIAL, score=0.7, bbox=B_LOIN),
        ),
        lambda r: len(r.anomalies) == 0 and len(r.rejets) == 2,
    ),
    cas(
        "r8-rejet-ne-corrobore-pas-une-anomalie",
        (d(classe=C.REFLET, score=0.9, bbox=B0), d(classe=C.TACHE, score=0.9, bbox=B0)),
        lambda r: len(r.anomalies) == 1
        and r.anomalies[0].classe is C.TACHE
        and r.anomalies[0].score_fusionne == pytest.approx(0.6)  # reste mono
        and len(r.rejets) == 1,
        "EXG-IA-015",
    ),
    # ---- Divers ----------------------------------------------------------
    cas(
        "tri-par-score-decroissant",
        (
            d(classe=C.TACHE, score=0.5, face=F.AVANT, bbox=B0),
            d(classe=C.TACHE, score=0.6, face=F.ARRIERE, bbox=B0),
            d(classe=C.TACHE, score=0.6, face=F.ARRIERE, bbox=B_RECOUVRE, modalite=M.RASANTE_GAUCHE),
            d(classe=C.FISSURE, score=0.9, dim=4.0, face=F.AVANT, bbox=B_LOIN),
            d(classe=C.FISSURE, score=0.9, dim=4.0, face=F.AVANT, bbox=B_LOIN, modalite=M.RASANTE_DROITE),
        ),
        lambda r: [a.score_fusionne for a in r.anomalies]
        == sorted((a.score_fusionne for a in r.anomalies), reverse=True)
        and len(r.anomalies) == 3,
    ),
    cas(
        "entree-vide-sortie-vide",
        (),
        lambda r: r.anomalies == () and r.rejets == (),
    ),
]


@pytest.mark.parametrize("detections, verifier", CAS)
def test_table_de_cas(detections, verifier):
    resultat = fusionner(detections, CONFIG_A)
    assert verifier(resultat)
