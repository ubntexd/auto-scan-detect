"""Rejeu d'un passage complet simulé — banc N3 (composition root).

``rejouer_passage(scenario, config)`` pilote :

- la VRAIE machine à états (``orchestrator.step_portique`` /
  ``step_dossier`` via ``PortiqueMachine`` / ``DossierMachine``) ;
- le VRAI ``FakeSiteIO`` (io_gateway), horloge strictement logique ;
- le VRAI qc sur images synthétiques (AVANT toute analyse, EXG-GEN-007) ;
- la VRAIE chaîne deflectometry (images réduites 512×384) ;
- la VRAIE fusion detect_fuse, le VRAI recalage registration ;
- la VRAIE table de décision verdict.

Rôle « orchestrateur aval » (verdict QUESTIONS.md Q8) : ce module assemble
l'``EntreeVerdict`` (politique, complétude, faces, anomalies TRIÉES par la
comparaison avant/après) et journalise le tout, ordonné (EXG-CYC-002).
Aucune E/S, aucun temps réel, aucun aléa non seedé : deux rejeux d'un même
scénario produisent des traces strictement identiques (oracle §4).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import verdict as vd
from deflectometry import detect_bumps, reconstruct
from detect_fuse import (
    AnomalieFusionnee,
    Bbox,
    ClasseAnomalie,
    Detection,
    FaceVehicule,
    Modalite,
    ResultatFusion,
    StatutAnomalie,
    fusionner,
)
from io_gateway import (
    EntreeJournal,
    EvenementSite,
    FakeSiteIO,
    SecondVehicleDetected,
    VehicleApproaching,
    VehicleInZone,
    VehicleLeft,
    VehicleStopped,
)
from orchestrator import (
    AnomalieLogicielle,
    DossierMachine,
    EtatDossier,
    EtatPortique,
    Evenement,
    Gardes,
    PortiqueMachine,
    Transition,
    TransitionInterdite,
)
from qc import (
    MetaVue,
    ResultatQc,
    ResultatSequence,
    StatutDossier,
    controler_sequence,
    controler_vue,
    statut_dossier,
)
from registration import ResultatRecalage, Zone, comparer_zones, recaler

from . import synthese
from .config import VUES_OBLIGATOIRES, SimConfig
from .scenarios import ALLER, RETOUR, ScenarioPassage, SpecVehicule

# Jalons logiques d'un segment (ms, relatifs à sa base).
_T_APPROCHE = 0
_T_ZONE = 2_000
_T_ARRET = 4_000
_T_DEPART_EN_SCAN = 8_000  # S5 : VehicleLeft en pleine fenêtre d'acquisition
_T_FIN_SCAN = 15_000
_T_SORTIE = 16_000
_T_TIMEOUT = 60_000
#: Espacement des segments : chaque segment k démarre à (k+1)·100 000 ms.
_PAS_SEGMENT = 100_000

#: Vues contrôlées par le qc à chaque scan : les 5 faces (obligatoires,
#: DIFFUSE_POLARISEE) + 2 vues structurées + 1 vue contexte
#: (multi-images ET multi-modalités dans le même passage, EXG-GEN-006).
_VUES_SCAN: tuple[tuple[str, str], ...] = tuple(
    [(nom, "DIFFUSE_POLARISEE") for nom in VUES_OBLIGATOIRES]
    + [
        ("STRUCTUREE_H_0", "STRUCTUREE_H"),
        ("STRUCTUREE_V_0", "STRUCTUREE_V"),
        ("CONTEXTE_0", "CONTEXTE"),
    ]
)

#: Classes dont la persistance avant/après signe une salissure (→ statut
#: PERSISTENT_DIRT au triage) ; les autres persistances → PRE_EXISTING.
_CLASSES_SALISSURE = frozenset(
    {
        ClasseAnomalie.SALISSURE_ETENDUE,
        ClasseAnomalie.SALISSURE_LOCALISEE,
        ClasseAnomalie.TRACE_EAU,
        ClasseAnomalie.TACHE,
    }
)

#: Face inspectée par la chaîne déflectométrique dans ce banc.
_FACE_INSPECTEE = FaceVehicule.FLANC_DROIT


@dataclass(frozen=True)
class EntreeJournalSim:
    """Une ligne du journal ordonné du banc (EXG-CYC-002)."""

    seq: int
    t_ms: int
    etape: str
    detail: str


@dataclass
class TraceDossier:
    """Trace complète d'UN dossier au fil du passage."""

    indice: int
    machine: DossierMachine = field(default_factory=DossierMachine)
    spec: SpecVehicule = field(default_factory=SpecVehicule)
    complet: bool = True
    avorte: bool = False
    modes_degrades: tuple[str, ...] = ()
    qc_avant: tuple[ResultatQc, ...] = ()
    qc_apres: tuple[ResultatQc, ...] = ()
    sequence_avant: ResultatSequence | None = None
    sequence_apres: ResultatSequence | None = None
    statut_qc_avant: StatutDossier | None = None
    statut_qc_apres: StatutDossier | None = None
    fusion_avant: ResultatFusion | None = None
    fusion_apres: ResultatFusion | None = None
    recalages: dict[FaceVehicule, ResultatRecalage] = field(default_factory=dict)
    anomalies_triees: tuple[tuple[AnomalieFusionnee, StatutAnomalie], ...] = ()
    verdict: vd.ResultatVerdict | None = None

    @property
    def transitions(self) -> tuple[Transition, ...]:
        return tuple(self.machine.journal)

    @property
    def etat_final(self) -> EtatDossier:
        return self.machine.etat


@dataclass(frozen=True)
class DossierSimule:
    """Résultat d'un rejeu : traces des deux automates, statuts qc,
    anomalies fusionnées et triées, recalage, verdict(s), journal ordonné."""

    scenario_nom: str
    dossiers: tuple[TraceDossier, ...]
    transitions_portique: tuple[Transition, ...]
    anomalies_logicielles: tuple[AnomalieLogicielle, ...]
    journal: tuple[EntreeJournalSim, ...]
    journal_site: tuple[EntreeJournal, ...]

    @property
    def verdict(self) -> vd.ResultatVerdict | None:
        """Verdict du dossier principal (premier créé)."""
        return self.dossiers[0].verdict if self.dossiers else None


class _Simulateur:
    def __init__(self, scenario: ScenarioPassage, config: SimConfig) -> None:
        self.scenario = scenario
        self.config = config
        self.portique = PortiqueMachine()
        self.dossiers: list[TraceDossier] = []
        self.anomalies_logicielles: list[AnomalieLogicielle] = []
        self.journal: list[EntreeJournalSim] = []
        self._seq = 0
        self._segment: tuple[str, TraceDossier | None] = (ALLER, None)
        self.site = FakeSiteIO(scenario=self._evenements_site())

    # ------------------------------------------------------------------
    # Construction du scénario site (horodatages croissants)
    # ------------------------------------------------------------------

    def _evenements_site(self) -> tuple[tuple[int, EvenementSite], ...]:
        evts: list[tuple[int, EvenementSite]] = []
        for k, (i_veh, sens) in enumerate(self.scenario.ordre):
            base = (k + 1) * _PAS_SEGMENT
            spec = self.scenario.vehicules[i_veh]
            evts.append((base + _T_APPROCHE, VehicleApproaching()))
            evts.append((base + _T_ZONE, VehicleInZone()))
            evts.append((base + _T_ARRET, VehicleStopped(x_mm=60.0)))
            if sens == ALLER and spec.depart_en_plein_scan:
                evts.append((base + _T_DEPART_EN_SCAN, VehicleLeft()))
            else:
                evts.append((base + _T_SORTIE, VehicleLeft()))
        return tuple(evts)

    # ------------------------------------------------------------------
    # Journal ordonné
    # ------------------------------------------------------------------

    def _log(self, etape: str, detail: str) -> None:
        self.journal.append(
            EntreeJournalSim(
                seq=self._seq, t_ms=self.site.t_ms, etape=etape, detail=detail
            )
        )
        self._seq += 1

    def _horodatage(self) -> str:
        return f"T+{self.site.t_ms:07d}ms"

    # ------------------------------------------------------------------
    # Pas de machine à états (transitions légales uniquement)
    # ------------------------------------------------------------------

    def _gardes(self, **surcharges) -> Gardes:
        return Gardes(
            horodatage=self._horodatage(),
            politique=self.config.politique,
            **surcharges,
        )

    def _step_portique(self, evenement: Evenement, **gardes) -> Transition:
        transition = self.portique.traiter(evenement, self._gardes(**gardes))
        self._log(
            "TRANSITION_PORTIQUE",
            f"{transition.etat_courant.value} --{evenement.value}--> "
            f"{transition.etat_suivant.value} "
            f"[{', '.join(type(a).__name__ for a in transition.actions)}]",
        )
        return transition

    def _step_dossier(
        self, d: TraceDossier, evenement: Evenement, **gardes
    ) -> Transition:
        transition = d.machine.traiter(evenement, self._gardes(**gardes))
        self._log(
            "TRANSITION_DOSSIER",
            f"D{d.indice} {transition.etat_courant.value} "
            f"--{evenement.value}--> {transition.etat_suivant.value} "
            f"[{', '.join(type(a).__name__ for a in transition.actions)}]",
        )
        return transition

    # ------------------------------------------------------------------
    # Pompe d'événements du site (FakeSiteIO → automates)
    # ------------------------------------------------------------------

    def _pomper(self, t_ms: int) -> None:
        self.site.advance_to(t_ms)
        for ev in self.site.evenements():
            self._traiter_evenement_site(ev)

    def _traiter_evenement_site(self, ev: EvenementSite) -> None:
        self._log("EVENEMENT_SITE", f"{type(ev).__name__}(t={ev.t_ms})")
        sens, dossier = self._segment
        etat = self.portique.etat

        if isinstance(ev, VehicleApproaching):
            if sens == RETOUR:
                # « WAITING_AFTER | retour_identifie | dossier avant trouvé »
                self._step_portique(
                    Evenement.RETOUR_IDENTIFIE, dossier_avant_trouve=True
                )
            else:
                transition = self._step_portique(Evenement.DETECTION_APPROCHE)
                if any(
                    type(a).__name__ == "CreerDossier" for a in transition.actions
                ):
                    d = TraceDossier(indice=len(self.dossiers))
                    self.dossiers.append(d)
                    self._segment = (sens, d)
                    self._log("DOSSIER_CREE", f"D{d.indice} OUVERT")
        elif isinstance(ev, VehicleInZone):
            if etat is EtatPortique.VEHICLE_APPROACH:
                self._step_portique(Evenement.VEHICULE_EN_ZONE)
            else:
                self._log("EVENEMENT_IGNORE", "VehicleInZone hors approche")
        elif isinstance(ev, VehicleStopped):
            if etat is EtatPortique.POSITIONING:
                self._step_portique(Evenement.ARRET_DETECTE)
            else:
                self._log("EVENEMENT_IGNORE", "VehicleStopped hors positionnement")
        elif isinstance(ev, VehicleLeft):
            self._traiter_sortie(dossier)
        elif isinstance(ev, SecondVehicleDetected):
            if etat is EtatPortique.VEHICLE_APPROACH:
                self._step_portique(Evenement.DEUX_VEHICULES)
            else:
                self._log("EVENEMENT_IGNORE", "SecondVehicleDetected ignoré")
        else:
            self._log("EVENEMENT_IGNORE", type(ev).__name__)

    def _traiter_sortie(self, dossier: TraceDossier | None) -> None:
        etat = self.portique.etat
        if etat is EtatPortique.READY:
            # Portique déjà libéré (SCAN_APRES) : rien à transiter.
            self._log("EVENEMENT_IGNORE", "VehicleLeft, portique déjà READY")
            return
        try:
            self._step_portique(Evenement.VEHICULE_SORTI)
        except TransitionInterdite as exc:
            # S5 — départ en plein scan : la matrice §20.2 n'admet pas
            # vehicule_sorti ici. L'anomalie logicielle est JOURNALISÉE et
            # le dossier est marqué non complet (jamais de crash du banc).
            self.anomalies_logicielles.append(exc.anomalie)
            self._log(
                "ANOMALIE_LOGICIELLE",
                f"{exc.anomalie.code} [{exc.anomalie.automate}] "
                f"{exc.anomalie.etat} --{exc.anomalie.evenement}--> ? "
                f"({exc.anomalie.detail})",
            )
            if dossier is not None:
                dossier.avorte = True
                dossier.complet = False
                self._log(
                    "DOSSIER_AVORTE",
                    f"D{dossier.indice} non complet (départ en plein scan)",
                )
            return
        if dossier is not None and dossier.machine.etat is EtatDossier.AVANT_EN_COURS:
            self._step_dossier(dossier, Evenement.VEHICULE_SORTI)

    # ------------------------------------------------------------------
    # Qc (AVANT toute analyse — EXG-GEN-007 / EXG-QLT-001)
    # ------------------------------------------------------------------

    def _controler_scan(
        self, d: TraceDossier, phase: str, seed_base: int, degeneree: bool
    ) -> StatutDossier:
        resultats: list[ResultatQc] = []
        recues: list[str] = []
        for i, (nom, modalite) in enumerate(_VUES_SCAN):
            if degeneree and nom == "FLANC_DROIT":
                image = synthese.image_degeneree()
            else:
                image = synthese.image_vue(
                    self.config.hauteur_px // 4,
                    self.config.largeur_px // 4,
                    seed=seed_base + i,
                )
            resultat = controler_vue(image, MetaVue(nom_vue=nom), self.config.qc)
            resultats.append(resultat)
            recues.append(nom)
            self._log(
                "QC_VUE",
                f"D{d.indice} phase={phase} vue={nom} [{modalite}] "
                f"-> {resultat.statut.value}",
            )
        sequence = controler_sequence([n for n, _ in _VUES_SCAN], recues)
        self._log(
            "QC_SEQUENCE",
            f"D{d.indice} phase={phase} conforme={sequence.conforme}",
        )
        statut = statut_dossier(resultats, VUES_OBLIGATOIRES)
        self._log(
            "QC_DOSSIER",
            f"D{d.indice} phase={phase} complet={statut.complet} "
            f"certifiable={statut.certifiable} "
            f"invalides={list(statut.vues_invalides)}",
        )
        if phase == "AVANT":
            d.qc_avant, d.sequence_avant, d.statut_qc_avant = (
                tuple(resultats),
                sequence,
                statut,
            )
        else:
            d.qc_apres, d.sequence_apres, d.statut_qc_apres = (
                tuple(resultats),
                sequence,
                statut,
            )
        return statut

    # ------------------------------------------------------------------
    # Analyse (déflectométrie réelle + détections scriptées + fusion réelle)
    # ------------------------------------------------------------------

    def _detection_salissure(self) -> Detection:
        return Detection(
            classe=ClasseAnomalie.SALISSURE_LOCALISEE,
            modalite=Modalite.DIFFUSE_POLARISEE,
            score=0.85,
            face=_FACE_INSPECTEE,
            bbox=Bbox(100.0, 80.0, 140.0, 120.0),
            gsd_mm_px=self.config.deflecto.gsd_mm_px,
            dimension_estimee_mm=20.0,
        )

    def _analyser(
        self, d: TraceDossier, phase: str, avec_bosse: bool, avec_salissure: bool
    ) -> ResultatFusion:
        cfg = self.config
        if avec_bosse:
            surface = synthese.surface_avec_bosse(
                cfg.hauteur_px,
                cfg.largeur_px,
                centre_px=(300.0, 200.0),
                profondeur_mm=1.0,
                diametre_mm=40.0,
                gsd_mm_px=cfg.deflecto.gsd_mm_px,
            )
        else:
            surface = synthese.surface_plane(cfg.hauteur_px, cfg.largeur_px)
        seed = 100 * (d.indice + 1) + (1 if phase == "AVANT" else 2)
        images = synthese.images_deflectometrie(
            surface, cfg.deflecto, bruit=cfg.bruit_images, seed=seed
        )
        resultat = reconstruct(images, cfg.deflecto)
        bumps = detect_bumps(resultat.courbure, resultat.qualite, cfg.deflecto)
        self._log(
            "DEFLECTOMETRIE",
            f"D{d.indice} phase={phase} {len(bumps)} bosse(s) détectée(s)",
        )
        detections: list[Detection] = []
        for b in bumps:
            x0, y0, x1, y1 = b.bbox_px
            detections.append(
                Detection(
                    classe=ClasseAnomalie.BOSSE,
                    modalite=Modalite.STRUCTUREE_H,
                    score=min(max(b.score, 0.0), 1.0),
                    face=_FACE_INSPECTEE,
                    bbox=Bbox(float(x0), float(y0), float(x1) + 1.0, float(y1) + 1.0),
                    gsd_mm_px=cfg.deflecto.gsd_mm_px,
                    dimension_estimee_mm=b.diametre_estime_mm,
                    vue_ciblee=True,
                )
            )
        if avec_salissure:
            detections.append(self._detection_salissure())
        fusion = fusionner(tuple(detections), cfg.fusion)
        self._log(
            "FUSION",
            f"D{d.indice} phase={phase} {len(fusion.anomalies)} anomalie(s) : "
            + ", ".join(
                f"{a.classe.value}/{a.statut.value}" for a in fusion.anomalies
            ),
        )
        if phase == "AVANT":
            d.fusion_avant = fusion
        else:
            d.fusion_apres = fusion
        return fusion

    # ------------------------------------------------------------------
    # Recalage réel + comparaison avant/après + triage des anomalies
    # ------------------------------------------------------------------

    def _recaler_et_comparer(self, d: TraceDossier) -> bool:
        cfg = self.config
        for i, face in enumerate(FaceVehicule):
            bruit = (
                d.spec.bruit_recalage_px
                if face is _FACE_INSPECTEE
                else cfg.bruit_recalage_nominal_px
            )
            p, q = synthese.points_recalage(seed=1000 + i, bruit_px=bruit)
            resultat = recaler(p, q, cfg.recalage)
            d.recalages[face] = resultat
            self._log(
                "RECALAGE",
                f"D{d.indice} {face.value} {resultat.statut} "
                f"score={resultat.score:.3f} "
                f"residu={resultat.residu_rms_px:.2f}px "
                f"motif={resultat.motif}",
            )
        resultat_face = d.recalages[_FACE_INSPECTEE]
        transformation = (
            resultat_face.transformation if resultat_face.comparable else None
        )

        anomalies_avant = d.fusion_avant.anomalies if d.fusion_avant else ()
        anomalies_apres = d.fusion_apres.anomalies if d.fusion_apres else ()
        zones_avant = [
            Zone(
                f"AV{i}",
                (a.bbox.x_min + a.bbox.x_max) / 2.0,
                (a.bbox.y_min + a.bbox.y_max) / 2.0,
            )
            for i, a in enumerate(anomalies_avant)
        ]
        zones_apres = [
            Zone(
                f"AP{i}",
                (a.bbox.x_min + a.bbox.x_max) / 2.0,
                (a.bbox.y_min + a.bbox.y_max) / 2.0,
            )
            for i, a in enumerate(anomalies_apres)
        ]
        appariement = comparer_zones(
            zones_avant, zones_apres, transformation, cfg.recalage
        )
        self._log(
            "COMPARAISON",
            f"D{d.indice} paires={len(appariement.paires)} "
            f"orphelines_avant={list(appariement.orphelines_avant)} "
            f"orphelines_apres={list(appariement.orphelines_apres)}",
        )

        # Triage (rôle orchestrateur aval, verdict Q8) : une anomalie APRÈS
        # appariée à une anomalie AVANT est persistante (PERSISTENT_DIRT si
        # salissure, PRE_EXISTING sinon) ; une anomalie APRÈS orpheline est
        # POSSIBLE_NEW_DAMAGE (différence apparue après lavage).
        appariees = {p.id_apres for p in appariement.paires}
        triees: list[tuple[AnomalieFusionnee, StatutAnomalie]] = []
        for i, a in enumerate(anomalies_apres):
            if f"AP{i}" in appariees:
                statut = (
                    StatutAnomalie.PERSISTENT_DIRT
                    if a.classe in _CLASSES_SALISSURE
                    else StatutAnomalie.PRE_EXISTING
                )
            else:
                statut = StatutAnomalie.POSSIBLE_NEW_DAMAGE
            triees.append((a, statut))
            self._log(
                "TRIAGE",
                f"D{d.indice} {a.classe.value} {a.statut.value} -> {statut.value}",
            )
        d.anomalies_triees = tuple(triees)
        return all(r.comparable for r in d.recalages.values())

    # ------------------------------------------------------------------
    # Verdict (assemblage EntreeVerdict — rôle orchestrateur aval, Q8)
    # ------------------------------------------------------------------

    def _produire_verdict(
        self,
        d: TraceDossier,
        faces: dict[vd.FaceVehicule, vd.EtatFace],
        donnees_suffisantes: bool,
    ) -> None:
        anomalies = tuple(
            vd.Anomalie(
                classe=vd.ClasseAnomalie(a.classe.value),
                statut=vd.StatutAnomalie(statut.value),
                face=vd.FaceVehicule(a.face.value),
                confiance=a.score_fusionne,
            )
            for a, statut in d.anomalies_triees
        )
        entree = vd.EntreeVerdict(
            politique=vd.PolitiqueDefaillance(self.config.politique.value),
            dossier_complet=d.complet,
            vues_obligatoires_valides=d.complet,
            modes_degrades=d.modes_degrades,
            donnees_suffisantes=donnees_suffisantes,
            faces=faces,
            anomalies=anomalies,
        )
        resultat = vd.produire_verdict(entree)
        d.verdict = resultat
        self._log(
            "VERDICT",
            f"D{d.indice} {resultat.verdict.value} "
            f"certifie={resultat.certifie} "
            f"revue_humaine={resultat.revue_humaine_requise} "
            f"faces_nc={[f.value for f in resultat.faces_non_comparables]} "
            f"regles=v{resultat.version_regles}",
        )

    def _faces_depuis_recalage(
        self, d: TraceDossier
    ) -> dict[vd.FaceVehicule, vd.EtatFace]:
        seuil = self.config.recalage.seuil_score
        return {
            vd.FaceVehicule(face.value): vd.EtatFace(
                score_recalage_ok=r.score >= seuil, comparable=r.comparable
            )
            for face, r in d.recalages.items()
        }

    # ------------------------------------------------------------------
    # Segments
    # ------------------------------------------------------------------

    def _jouer_aller(self, spec: SpecVehicule, base: int) -> TraceDossier | None:
        self._segment = (ALLER, None)
        self._pomper(base + _T_APPROCHE)  # approche → dossier créé
        d = self._segment[1]
        if d is None:
            return None
        d.spec = spec
        self._pomper(base + _T_ZONE)  # en zone → POSITIONING
        self._pomper(base + _T_ARRET)  # arrêt → POSITION_CHECK
        self._step_portique(Evenement.POSE_CONFORME)  # → STABILITY_CHECK
        self._step_portique(Evenement.STABLE)  # → SCANNING_SWEEP
        # Fenêtre d'acquisition : les événements du site peuvent l'interrompre
        # (S5 : VehicleLeft en plein scan → TransitionInterdite gérée).
        self._pomper(base + _T_FIN_SCAN)
        if d.avorte:
            return d
        statut = self._controler_scan(
            d, "AVANT", seed_base=base, degeneree=spec.vue_degeneree_avant
        )
        self._step_portique(Evenement.SEQUENCE_TERMINEE)  # → SWEEP_PROCESSING
        if statut.complet:
            self._step_portique(Evenement.QUALITE_CONFORME)  # → SCANNING_TARGET
            self._step_portique(Evenement.SEQUENCE_TERMINEE)  # → SCAN_COMPLETE
        else:
            # Reprises épuisées (essais ≥ 2) → poursuite, dossier marqué
            # incomplet (EXG-CYC-031). NB : la voie « essais < 2 → RETRY »
            # est une impasse de la matrice (cf. QUESTIONS.md).
            d.complet = False
            self._step_portique(
                Evenement.QUALITE_INSUFFISANTE, essais_qualite=2
            )  # → SCAN_COMPLETE [MarquerDossierIncomplet]
        self._step_portique(Evenement.SCAN_AVANT)  # → BEFORE_PROCESSING
        self._step_dossier(d, Evenement.SCAN_AVANT)  # OUVERT → AVANT_EN_COURS
        if d.complet:
            # Le qc a validé les vues AVANT l'analyse (EXG-GEN-007).
            self._analyser(
                d, "AVANT", avec_bosse=False, avec_salissure=spec.salissure_avant
            )
        else:
            self._log(
                "ANALYSE_SAUTEE",
                f"D{d.indice} AVANT : vues obligatoires invalides, "
                "analyse non lancée (EXG-QLT-011)",
            )
        transition = self._step_portique(
            Evenement.ANALYSE_TERMINEE,
            vues_obligatoires_valides=d.complet,
        )  # → WASH_AUTHORIZED ou DEGRADED (politique)
        if transition.etat_suivant is EtatPortique.DEGRADED:
            d.modes_degrades = d.modes_degrades + ("INSPECTION_AVANT_INVALIDE",)
        self._pomper(base + _T_SORTIE)  # sortie → READY, dossier WAITING_AFTER
        return d

    def _jouer_retour(self, d: TraceDossier, base: int) -> None:
        self._segment = (RETOUR, d)
        self._pomper(base + _T_APPROCHE)  # retour identifié → POSITIONING
        self._pomper(base + _T_ZONE)  # VehicleInZone ignoré (mouvement)
        self._pomper(base + _T_ARRET)  # arrêt → POSITION_CHECK
        self._step_portique(Evenement.POSE_CONFORME)
        self._step_portique(Evenement.STABLE)  # → SCANNING_SWEEP
        self._pomper(base + _T_FIN_SCAN)
        if d.avorte:
            return
        self._controler_scan(d, "APRES", seed_base=base, degeneree=False)
        self._step_portique(Evenement.SEQUENCE_TERMINEE)
        self._step_portique(Evenement.QUALITE_CONFORME)
        self._step_portique(Evenement.SEQUENCE_TERMINEE)  # → SCAN_COMPLETE
        # Ligne mixte SCAN_COMPLETE|scan_apres : le portique est LIBÉRÉ
        # (→ READY) pendant que le dossier poursuit (EXG-CYC-004).
        self._step_portique(Evenement.SCAN_APRES)
        self._step_dossier(d, Evenement.SCAN_APRES)  # → AFTER_PROCESSING
        self._analyser(
            d,
            "APRES",
            avec_bosse=d.spec.bosse_apres,
            avec_salissure=d.spec.salissure_apres,
        )
        self._step_dossier(d, Evenement.ANALYSE_TERMINEE)  # → COMPARING [Recaler]
        score_ok = self._recaler_et_comparer(d)
        self._step_dossier(
            d,
            Evenement.COMPARAISON_TERMINEE,
            score_recalage_suffisant=score_ok,
            dossier_complet=d.complet,
        )  # → REPORT_READY [EmettreVerdict | EmettreVerdictSuspendu]
        self._produire_verdict(
            d, faces=self._faces_depuis_recalage(d), donnees_suffisantes=True
        )
        self._pomper(base + _T_SORTIE)  # VehicleLeft : portique déjà READY

    # ------------------------------------------------------------------
    # Rejeu complet
    # ------------------------------------------------------------------

    def rejouer(self) -> DossierSimule:
        # Démarrage du portique (OFFLINE → READY).
        self._step_portique(Evenement.MISE_SOUS_TENSION)
        self._step_portique(Evenement.SERVICES_DEMARRES)
        self._step_portique(Evenement.AUTOTEST_OK)

        dossier_par_vehicule: dict[int, TraceDossier] = {}
        for k, (i_veh, sens) in enumerate(self.scenario.ordre):
            base = (k + 1) * _PAS_SEGMENT
            if sens == ALLER:
                d = self._jouer_aller(self.scenario.vehicules[i_veh], base)
                if d is not None:
                    dossier_par_vehicule[i_veh] = d
            else:
                self._jouer_retour(dossier_par_vehicule[i_veh], base)

        # Clôtures de fin de rejeu.
        t_fin = (len(self.scenario.ordre) + 1) * _PAS_SEGMENT + _T_TIMEOUT
        self.site.advance_to(t_fin)
        for d in self.dossiers:
            if (
                self.scenario.clore_par_timeout
                and d.machine.etat is EtatDossier.WAITING_AFTER
            ):
                # > AFTER_SCAN_TIMEOUT → CLOS_INCOMPLET (EXG-CYC-031).
                self._step_dossier(
                    d, Evenement.DELAI_DEPASSE, delai_apres_timeout_depasse=True
                )
                d.complet = False
                faces = {
                    vd.FaceVehicule(f.value): vd.EtatFace(
                        score_recalage_ok=False, comparable=False
                    )
                    for f in FaceVehicule
                }
                self._produire_verdict(d, faces=faces, donnees_suffisantes=True)
            elif d.avorte and d.verdict is None:
                # S5 : passage interrompu, aucune donnée de comparaison —
                # jamais de verdict affirmatif (EXG-GEN-011).
                self._produire_verdict(d, faces={}, donnees_suffisantes=False)

        return DossierSimule(
            scenario_nom=self.scenario.nom,
            dossiers=tuple(self.dossiers),
            transitions_portique=tuple(self.portique.journal),
            anomalies_logicielles=tuple(self.anomalies_logicielles),
            journal=tuple(self.journal),
            journal_site=self.site.journal,
        )


def rejouer_passage(scenario: ScenarioPassage, config: SimConfig) -> DossierSimule:
    """Rejoue un passage complet simulé, déterministe, en horloge logique."""
    return _Simulateur(scenario, config).rejouer()
