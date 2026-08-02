"""Fusion multimodale des détections — règles §26.3, ordre strict.

Module PUR (stdlib seule, aucun état, aucun aléa) :
    fusionner(detections, config) -> ResultatFusion

Ordre des règles (fiche MISSION detect-fuse) :
  1. Groupement classe+face par recouvrement IoU ≥ config.iou_groupe.
  2. EXG-IA-015 : mono-modalité → score plafonné à config.plafond_mono.
  3. EXG-IA-016 : corroboration multi-modalités → score = 1 − ∏(1 − sᵢ).
     Arbitrage gardien Q6 (tour 2) : la modalité CONTEXTE (ultra
     grand-angle, valeur probante faible) NE CORROBORE PAS — listée dans
     `modalites` mais exclue du plafond mono et du produit.
  4. EXG-IA-017 : BOSSE sans modalité STRUCTUREE_* → LOW_CONFIDENCE.
  5. EXG-IA-018 : RAYURE/ERAFLURE fine sans vue ciblée → LOW_CONFIDENCE.
  6. EXG-IA-022 / EXG-PHY-050 : dimension < table de détectabilité (§10)
     → LOW_CONFIDENCE.
  7. EXG-IA-025 : score < config.seuil_confiance → TO_REVIEW, sinon
     DETECTED. LOW_CONFIDENCE (règles 4–6) prime sur DETECTED/TO_REVIEW.
  8. EXG-IA-020 : classes de rejet (REFLET, OMBRE, MARQUAGE_COMMERCIAL)
     jamais dans `anomalies` — retournées dans `rejets` avec motif,
     statut REJECTED.

Tous les seuils viennent de FusionConfig — AUCUN seuil en dur ici.
La sortie est déterministe : triée par score décroissant, puis par clé
stable (classe, face, bbox).
"""

from __future__ import annotations

from detect_fuse.config import FusionConfig
from detect_fuse.enums import (
    CLASSES_DE_REJET,
    MODALITES_STRUCTUREES,
    Modalite,
    StatutAnomalie,
)
from detect_fuse.modeles import (
    AnomalieFusionnee,
    Bbox,
    Detection,
    ResultatFusion,
    _exiger_score,
)


def _groupes_par_recouvrement(
    detections: list[Detection], iou_groupe: float
) -> list[list[Detection]]:
    """Règle 1 — composantes connexes du graphe « IoU(bbox) ≥ iou_groupe ».

    Les détections passées ici partagent déjà classe et face. La fermeture
    transitive (union-find) rend le groupement indépendant de l'ordre
    d'entrée.
    """
    n = len(detections)
    parent = list(range(n))

    def racine(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(n):
        for j in range(i + 1, n):
            if detections[i].bbox.iou(detections[j].bbox) >= iou_groupe:
                ri, rj = racine(i), racine(j)
                if ri != rj:
                    parent[rj] = ri

    groupes: dict[int, list[Detection]] = {}
    for i, d in enumerate(detections):
        groupes.setdefault(racine(i), []).append(d)
    return list(groupes.values())


def _score_fusionne(groupe: list[Detection], config: FusionConfig) -> tuple[float, list[str]]:
    """Règles 2 et 3 — score du groupe, avec motifs.

    Règle EXPLICITE (EXG-IA-016), documentée ici :
      * Par modalité m, on retient s_m = max des scores de cette modalité
        dans le groupe : plusieurs détections d'une MÊME modalité ne se
        corroborent pas entre elles (même source physique).
      * Arbitrage gardien Q6 (tour 2) : CONTEXTE (ultra grand-angle,
        GSD ≈ 1,45 mm/px, vue d'ambiance) N'EST PAS PROBANTE — elle est
        listée dans `modalites` mais ne compte ni pour lever le plafond
        mono ni dans le produit. RASANTE + CONTEXTE reste mono-modalité.
      * Corroboration entre modalités PROBANTES distinctes (probabilité
        qu'au moins une ait raison, indépendance supposée) :
            score = 1 − ∏_m (1 − s_m)
        Le score croît avec chaque modalité corroborante et reste ≤ 1.
      * Une seule modalité probante (ou aucune : groupe purement
        CONTEXTE) : score = s_m, plafonné à config.plafond_mono
        (EXG-IA-015).
    """
    par_modalite: dict[Modalite, float] = {}
    for d in groupe:
        par_modalite[d.modalite] = max(par_modalite.get(d.modalite, 0.0), d.score)

    probantes = {m: s for m, s in par_modalite.items() if m is not Modalite.CONTEXTE}

    motifs: list[str] = []
    if len(probantes) >= 2:
        produit = 1.0
        for s in probantes.values():
            produit *= 1.0 - s
        score = 1.0 - produit
        # Garde numérique : le résultat est mathématiquement dans [0, 1].
        score = min(max(score, 0.0), 1.0)
        noms = ", ".join(sorted(m.value for m in probantes))
        motifs.append(
            f"EXG-IA-016: corroboration {len(probantes)} modalités probantes "
            f"({noms}), score = 1 − ∏(1 − sᵢ) — CONTEXTE non corroborant "
            "(arbitrage Q6)"
        )
        return score, motifs

    if probantes:
        (modalite, s), = probantes.items()
    else:  # groupe purement CONTEXTE
        modalite, s = Modalite.CONTEXTE, par_modalite[Modalite.CONTEXTE]
    if s > config.plafond_mono:
        motifs.append(
            f"EXG-IA-015: mono-modalité probante {modalite.value}, score {s:.4f} "
            f"plafonné à {config.plafond_mono:.4f} (CONTEXTE non corroborant, Q6)"
        )
        s = config.plafond_mono
    else:
        motifs.append(
            f"EXG-IA-015: mono-modalité probante {modalite.value}, plafond applicable"
        )
    return s, motifs


def _fusionner_groupe(groupe: list[Detection], config: FusionConfig) -> AnomalieFusionnee:
    """Applique les règles 2 à 7 (ordre strict) à un groupe déjà constitué."""
    classe = groupe[0].classe
    face = groupe[0].face

    # Règles 2–3 : score.
    score, motifs = _score_fusionne(groupe, config)

    modalites = tuple(sorted({d.modalite for d in groupe}, key=lambda m: m.value))
    bbox = groupe[0].bbox
    for d in groupe[1:]:
        bbox = bbox.union(d.bbox)
    # Dimension retenue : la plus grande estimation du groupe (au plus
    # favorable à la détectabilité ; choix documenté dans QUESTIONS.md).
    dimension = max(d.dimension_estimee_mm for d in groupe)

    low_confidence = False

    # Règle 4 — EXG-IA-017 : BOSSE jamais confirmable sans déflectométrie.
    if classe.value == "BOSSE" and not any(m in MODALITES_STRUCTUREES for m in modalites):
        low_confidence = True
        motifs.append(
            "EXG-IA-017: BOSSE sans modalité STRUCTUREE_* (déflectométrie) "
            "→ LOW_CONFIDENCE d'office"
        )

    # Règle 5 — EXG-IA-018 : rayure/éraflure fine sans vue ciblée.
    if (
        classe.value in ("RAYURE", "ERAFLURE")
        and dimension < config.seuil_rayure_fine_mm
        and not any(d.vue_ciblee for d in groupe)
    ):
        low_confidence = True
        motifs.append(
            f"EXG-IA-018: {classe.value} fine ({dimension:.3f} mm < "
            f"{config.seuil_rayure_fine_mm:.3f} mm) sans vue ciblée → LOW_CONFIDENCE"
        )

    # Règle 6 — EXG-IA-022 / EXG-PHY-050 : table de détectabilité §10.
    seuil_table = config.table_detectabilite.get(classe)
    if seuil_table is not None and dimension < seuil_table:
        low_confidence = True
        motifs.append(
            f"EXG-IA-022/EXG-PHY-050: dimension {dimension:.3f} mm < seuil "
            f"table §10 pour {classe.value} ({seuil_table:.3f} mm) → LOW_CONFIDENCE"
        )

    # Règle 7 — EXG-IA-025 : LOW_CONFIDENCE (4–6) prime, puis seuil de confiance.
    if low_confidence:
        statut = StatutAnomalie.LOW_CONFIDENCE
    elif score < config.seuil_confiance:
        statut = StatutAnomalie.TO_REVIEW
        motifs.append(
            f"EXG-IA-025: score {score:.4f} < seuil de confiance "
            f"{config.seuil_confiance:.4f} → TO_REVIEW"
        )
    else:
        statut = StatutAnomalie.DETECTED

    return AnomalieFusionnee(
        classe=classe,
        statut=statut,
        score_fusionne=score,
        modalites=modalites,
        motifs=tuple(motifs),
        dimension_estimee_mm=dimension,
        face=face,
        bbox=bbox,
    )


def _cle_tri(a: AnomalieFusionnee) -> tuple:
    """Tri déterministe : score décroissant, puis clé stable."""
    return (
        -a.score_fusionne,
        a.classe.value,
        a.face.value,
        a.bbox.x_min,
        a.bbox.y_min,
        a.bbox.x_max,
        a.bbox.y_max,
    )


def fusionner(detections: tuple[Detection, ...], config: FusionConfig) -> ResultatFusion:
    """Fusionne les détections élémentaires en anomalies (§26.3).

    Entrée : détections gelées (déjà validées à la construction — un score
    NaN ou hors [0, 1] a levé ValueError, EXG-GEN-010 ; revérifié ici en
    défense en profondeur). Sortie : ResultatFusion(anomalies, rejets),
    chacune triée par score décroissant, déterministe.
    """
    if not isinstance(config, FusionConfig):
        raise ValueError(f"config doit être une FusionConfig, reçu {config!r}")
    for d in detections:
        if not isinstance(d, Detection):
            raise ValueError(f"Entrée non-Detection : {d!r}")
        _exiger_score(d.score, "Detection.score")  # EXG-GEN-010, défense en profondeur

    # Règle 8 (EXG-IA-020) : les classes de rejet sortent du flux anomalies
    # AVANT toute fusion — elles ne corroborent jamais une vraie anomalie.
    candidates = [d for d in detections if d.classe not in CLASSES_DE_REJET]
    rejetees = [d for d in detections if d.classe in CLASSES_DE_REJET]

    anomalies: list[AnomalieFusionnee] = []
    par_classe_face: dict[tuple, list[Detection]] = {}
    for d in candidates:
        par_classe_face.setdefault((d.classe, d.face), []).append(d)
    for (_, _), lot in sorted(
        par_classe_face.items(), key=lambda kv: (kv[0][0].value, kv[0][1].value)
    ):
        for groupe in _groupes_par_recouvrement(lot, config.iou_groupe):
            anomalies.append(_fusionner_groupe(groupe, config))

    rejets: list[AnomalieFusionnee] = []
    par_classe_face_rejet: dict[tuple, list[Detection]] = {}
    for d in rejetees:
        par_classe_face_rejet.setdefault((d.classe, d.face), []).append(d)
    for (classe, _), lot in sorted(
        par_classe_face_rejet.items(), key=lambda kv: (kv[0][0].value, kv[0][1].value)
    ):
        for groupe in _groupes_par_recouvrement(lot, config.iou_groupe):
            score, motifs_score = _score_fusionne(groupe, config)
            bbox = groupe[0].bbox
            for d in groupe[1:]:
                bbox = bbox.union(d.bbox)
            rejets.append(
                AnomalieFusionnee(
                    classe=classe,
                    statut=StatutAnomalie.REJECTED,
                    score_fusionne=score,
                    modalites=tuple(
                        sorted({d.modalite for d in groupe}, key=lambda m: m.value)
                    ),
                    motifs=tuple(motifs_score)
                    + (
                        f"EXG-IA-020: {classe.value} est une classe de rejet — "
                        "jamais dans la sortie anomalies",
                    ),
                    dimension_estimee_mm=max(d.dimension_estimee_mm for d in groupe),
                    face=groupe[0].face,
                    bbox=bbox,
                )
            )

    return ResultatFusion(
        anomalies=tuple(sorted(anomalies, key=_cle_tri)),
        rejets=tuple(sorted(rejets, key=_cle_tri)),
    )
