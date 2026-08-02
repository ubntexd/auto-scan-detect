"""Table de décision du verdict (§29 du CDC).

Règles EXPLICITES, VERSIONNÉES, AUDITABLES — jamais apprises (EXG-IA-041).
Fonction pure : aucune E/S, aucun accès horloge, aucun aléa, aucun état ;
la même entrée produit toujours le même résultat.

L'ordre de priorité est STRICT (décision du gardien, MISSION §2) : la
première règle dont la condition est vraie donne le verdict retenu ; les
verdicts de rang inférieur dont la condition est aussi vraie sont consignés
dans `constats_secondaires` (rien n'est perdu, tout est auditable).
"""

from .enums import PolitiqueDefaillance, StatutAnomalie, Verdict
from .modeles import EntreeVerdict, ResultatVerdict

# Version des règles, exposée par le module (EXG-IA-041) et recopiée dans
# chaque résultat (EXG-IA-042). À incrémenter à CHAQUE évolution des règles.
VERSION_REGLES = "1.0.0"

# Statuts d'anomalie qui exigent une vérification humaine (règle 3,
# EXG-IA-025) : détection incertaine ou explicitement mise en revue.
_STATUTS_A_VERIFIER = frozenset({StatutAnomalie.TO_REVIEW, StatutAnomalie.LOW_CONFIDENCE})

# Politiques qui interdisent la certification du verdict (EXG-CYC-023).
_POLITIQUES_NON_CERTIFIANTES = frozenset(
    {PolitiqueDefaillance.DEGRADED, PolitiqueDefaillance.BYPASS}
)


def _faces_non_comparables(entree: EntreeVerdict) -> tuple:
    """Faces non comparables (EXG-IA-033).

    Une face est non comparable si `comparable=False` OU si son score de
    recalage est sous le seuil (`score_recalage_ok=False`) : le contrat
    verdict.schema.json précise « sous le seuil → face NON_COMPARABLE »
    (cf. QUESTIONS.md Q2). L'ordre d'entrée du mapping est conservé
    (déterminisme).
    """
    return tuple(
        face
        for face, etat in entree.faces.items()
        if not (etat.comparable and etat.score_recalage_ok)
    )


def produire_verdict(entree: EntreeVerdict) -> ResultatVerdict:
    """Applique la table de décision §29 et produit un ResultatVerdict.

    Pure : pas d'E/S, pas d'état, pas d'aléa. Même entrée → même sortie.
    """
    faces_nc = _faces_non_comparables(entree)
    statuts = tuple(a.statut for a in entree.anomalies)

    # ------------------------------------------------------------------
    # Évaluation des conditions de CHAQUE règle (pour le verdict retenu ET
    # les constats secondaires), dans l'ordre de priorité STRICT.
    # ------------------------------------------------------------------

    # Règle 1 (EXG-GEN-011 : jamais de verdict affirmatif sans données) :
    # données insuffisantes OU pipeline incomplet (aucune face produite par
    # le pipeline — QUESTIONS.md Q1) → ANALYSE_IMPOSSIBLE.
    regle_1 = (not entree.donnees_suffisantes) or len(entree.faces) == 0

    # Règle 2 (EXG-QLT-011) : vues obligatoires invalides OU dossier
    # incomplet → DOSSIER_INCOMPLET.
    regle_2 = (not entree.vues_obligatoires_valides) or (not entree.dossier_complet)

    # Règle 3 (EXG-IA-025, EXG-IA-033) : une anomalie TO_REVIEW ou
    # LOW_CONFIDENCE, OU une face non comparable → A_VERIFIER.
    anomalies_incertaines = any(s in _STATUTS_A_VERIFIER for s in statuts)
    regle_3 = anomalies_incertaines or bool(faces_nc)

    # Règle 4 (EXG-IA-040) : une anomalie POSSIBLE_NEW_DAMAGE →
    # DIFFERENCE_APRES_LAVAGE (revue humaine OBLIGATOIRE, aucune
    # responsabilité établie).
    regle_4 = StatutAnomalie.POSSIBLE_NEW_DAMAGE in statuts

    # Règle 5 : une anomalie PERSISTENT_DIRT → NOUVEAU_LAVAGE_RECOMMANDE.
    regle_5 = StatutAnomalie.PERSISTENT_DIRT in statuts

    # Règle 6 : une anomalie PRE_EXISTING (et rien au-dessus) →
    # DEFAUT_PREEXISTANT.
    regle_6 = StatutAnomalie.PRE_EXISTING in statuts

    # Règle 7 : sinon → CONFORME. Ses préconditions (toutes faces
    # comparables, dossier complet) sont garanties par la non-activation
    # des règles 1 à 3 ci-dessus.

    # Table (priorité, condition, verdict, motif) — l'ordre de cette liste
    # EST l'ordre de priorité strict de la MISSION §2.
    table: tuple[tuple[bool, Verdict, str], ...] = (
        (
            regle_1,
            Verdict.ANALYSE_IMPOSSIBLE,
            "Règle 1 : données insuffisantes ou pipeline incomplet — aucun "
            "verdict affirmatif possible (EXG-GEN-011).",
        ),
        (
            regle_2,
            Verdict.DOSSIER_INCOMPLET,
            "Règle 2 : vues obligatoires invalides ou dossier incomplet "
            "(EXG-QLT-011).",
        ),
        (
            regle_3,
            Verdict.A_VERIFIER,
            "Règle 3 : anomalie TO_REVIEW/LOW_CONFIDENCE ou face non "
            "comparable — vérification humaine requise (EXG-IA-025, EXG-IA-033).",
        ),
        (
            regle_4,
            Verdict.DIFFERENCE_APRES_LAVAGE,
            "Règle 4 : anomalie POSSIBLE_NEW_DAMAGE — différence constatée "
            "après lavage (EXG-IA-040).",
        ),
        (
            regle_5,
            Verdict.NOUVEAU_LAVAGE_RECOMMANDE,
            "Règle 5 : anomalie PERSISTENT_DIRT — salissure persistante, "
            "nouveau lavage recommandé.",
        ),
        (
            regle_6,
            Verdict.DEFAUT_PREEXISTANT,
            "Règle 6 : anomalie PRE_EXISTING — défaut déjà présent avant "
            "lavage.",
        ),
    )

    # ------------------------------------------------------------------
    # Sélection : première règle vraie = verdict retenu ; règles vraies de
    # rang inférieur = constats secondaires (MISSION §2, dernier alinéa).
    # ------------------------------------------------------------------
    verdict_retenu: Verdict | None = None
    motifs: list[str] = []
    secondaires: list[Verdict] = []
    for condition, verdict, motif in table:
        if not condition:
            continue
        if verdict_retenu is None:
            verdict_retenu = verdict
            motifs.append(motif)
        else:
            secondaires.append(verdict)

    if verdict_retenu is None:
        # Règle 7 : rien au-dessus — toutes faces comparables, dossier
        # complet, aucune anomalie décisive → CONFORME.
        verdict_retenu = Verdict.CONFORME
        motifs.append(
            "Règle 7 : dossier complet, toutes faces comparables, aucune "
            "anomalie décisive — CONFORME."
        )

    # Détail des faces non comparables dans les motifs (auditabilité,
    # EXG-IA-033) lorsque c'est ce qui a déclenché ou aggravé la décision.
    if faces_nc:
        motifs.append(
            "Faces non comparables (EXG-IA-033) : "
            + ", ".join(f.value for f in faces_nc)
            + "."
        )

    # ------------------------------------------------------------------
    # Revue humaine (EXG-IA-040, EXG-IA-025).
    # ------------------------------------------------------------------
    revue_humaine = False
    if verdict_retenu is Verdict.DIFFERENCE_APRES_LAVAGE:
        # OBLIGATOIRE : revue humaine + rappel de non-responsabilité.
        revue_humaine = True
        motifs.append(
            "Ce verdict n'établit AUCUNE responsabilité : constat factuel "
            "soumis à revue humaine obligatoire (EXG-IA-040)."
        )
    elif verdict_retenu is Verdict.A_VERIFIER:
        # A_VERIFIER est par nature une demande de vérification humaine
        # (EXG-IA-025 — QUESTIONS.md Q4).
        revue_humaine = True

    # ------------------------------------------------------------------
    # Transversal (EXG-CYC-023) : politique DEGRADED/BYPASS ou mode dégradé
    # actif → certifie=False TOUJOURS, avec mention du mode dans motifs.
    # ------------------------------------------------------------------
    certifie = True
    if entree.politique in _POLITIQUES_NON_CERTIFIANTES:
        certifie = False
        motifs.append(
            f"Politique {entree.politique.value} active : verdict NON "
            "certifié (EXG-CYC-023)."
        )
    if entree.modes_degrades:
        certifie = False
        motifs.append(
            "Modes dégradés actifs (" + ", ".join(entree.modes_degrades) + ") : "
            "verdict NON certifié (EXG-CYC-023)."
        )

    return ResultatVerdict(
        verdict=verdict_retenu,
        version_regles=VERSION_REGLES,  # EXG-IA-042
        certifie=certifie,
        revue_humaine_requise=revue_humaine,
        faces_non_comparables=faces_nc,
        motifs=tuple(motifs),
        constats_secondaires=tuple(secondaires),
    )
