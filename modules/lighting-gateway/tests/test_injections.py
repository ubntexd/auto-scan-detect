"""Injections : panneau en défaut (§25), échec de confirmation
(EXG-DEV-022 / EXG-ECL-004), autodiagnostic et compteur d'heures
(EXG-ECL-007)."""

from __future__ import annotations

import pytest

from lighting_gateway import (
    Modalite,
    Panneau,
    PatternConfirmed,
    PatternFault,
    diffuse,
    rasante_droite,
    rasante_gauche,
    sequence_balayage,
    structuree,
    Orientation,
)


class TestPanneauEnDefaut:
    @pytest.mark.exigence("EXG-ECL-007")
    def test_defaut_barre_laterale_gauche_rasante_indisponible_diffuse_possible(
        self, ctrl
    ):
        """Oracle §3 : défaut du panneau latéral (barre rasante gauche) →
        RASANTE_GAUCHE en PatternFault, mais DIFFUSE reste possible."""
        ctrl.panne_panneau(Panneau.BARRE_RASANTE_GAUCHE, leds_defaillantes=12)
        with pytest.raises(PatternFault) as exc:
            ctrl.set_pattern(rasante_gauche())
        assert exc.value.raison == "panneau_en_defaut"
        assert exc.value.modalites_indisponibles == (Modalite.RASANTE_GAUCHE,)
        # Les autres modalités restent servies.
        assert isinstance(ctrl.set_pattern(diffuse()), PatternConfirmed)
        assert isinstance(ctrl.set_pattern(rasante_droite()), PatternConfirmed)
        assert isinstance(
            ctrl.set_pattern(structuree(Orientation.H, 0)), PatternConfirmed
        )

    def test_defaut_panneau_surfacique_liste_toutes_les_modalites_touchees(self, ctrl):
        """Un panneau latéral surfacique en défaut rend indisponibles
        diffuse ET structurées ; la faute liste TOUTES les modalités
        indisponibles (mode dégradé §25)."""
        ctrl.panne_panneau(Panneau.LATERAL_DROIT)
        with pytest.raises(PatternFault) as exc:
            ctrl.set_pattern(structuree(Orientation.V, 2))
        assert exc.value.modalites_indisponibles == (
            Modalite.DIFFUSE_POLARISEE,
            Modalite.STRUCTUREE_H,
            Modalite.STRUCTUREE_V,
        )
        with pytest.raises(PatternFault):
            ctrl.set_pattern(diffuse())
        # Les rasantes, portées par les barres dédiées, restent servies.
        assert isinstance(ctrl.set_pattern(rasante_gauche()), PatternConfirmed)

    @pytest.mark.exigence("EXG-ECL-007")
    def test_status_expose_le_defaut_et_les_leds(self, ctrl):
        ctrl.panne_panneau(Panneau.SUPERIEUR, leds_defaillantes=7)
        etat = ctrl.status()
        assert etat.panneaux[Panneau.SUPERIEUR].en_defaut
        assert etat.panneaux[Panneau.SUPERIEUR].leds_defaillantes == 7
        assert not etat.panneaux[Panneau.LATERAL_GAUCHE].en_defaut
        assert etat.panneaux_en_defaut() == {Panneau.SUPERIEUR}
        assert etat.modalites_indisponibles() == (
            Modalite.DIFFUSE_POLARISEE,
            Modalite.STRUCTUREE_H,
            Modalite.STRUCTUREE_V,
        )

    def test_reparation_retablit_la_modalite(self, ctrl):
        ctrl.panne_panneau(Panneau.BARRE_RASANTE_DROITE)
        with pytest.raises(PatternFault):
            ctrl.set_pattern(rasante_droite())
        ctrl.reparer_panneau(Panneau.BARRE_RASANTE_DROITE)
        assert isinstance(ctrl.set_pattern(rasante_droite()), PatternConfirmed)
        assert not ctrl.status().panneaux[Panneau.BARRE_RASANTE_DROITE].en_defaut

    def test_panne_invalide_refusee(self, ctrl):
        with pytest.raises(ValueError):
            ctrl.panne_panneau("SUPERIEUR")
        with pytest.raises(ValueError):
            ctrl.panne_panneau(Panneau.SUPERIEUR, leds_defaillantes=0)


class TestEchecConfirmation:
    @pytest.mark.exigence("EXG-DEV-022")
    def test_echec_injecte_aucune_confirmation_emise(self, ctrl):
        """Jamais de confirmation silencieusement fausse : l'échec lève
        PatternFault, aucune PatternConfirmed n'est émise."""
        ctrl.injecter_echec_confirmation()
        with pytest.raises(PatternFault) as exc:
            ctrl.set_pattern(diffuse())
        assert exc.value.raison == "echec_confirmation"
        assert not any(e[0] == "confirmation" for e in ctrl.journal)

    @pytest.mark.exigence("EXG-ECL-004")
    def test_apres_echec_le_motif_actif_est_invalide(self, ctrl):
        """Après un échec, l'état est réputé inconnu : re-demander le
        même motif exige une VRAIE re-commutation (pas de stabilité
        héritée d'un état non confirmé)."""
        ctrl.set_pattern(diffuse())
        ctrl.injecter_echec_confirmation()
        with pytest.raises(PatternFault):
            ctrl.set_pattern(diffuse())
        confirmation = ctrl.set_pattern(diffuse())
        assert isinstance(confirmation, PatternConfirmed)
        # Journal : confirmation, faute, puis re-commutation NON stable.
        assert [e[0] for e in ctrl.journal] == ["confirmation", "faute", "confirmation"]
        assert ctrl.journal[-1][3] is False

    @pytest.mark.exigence("EXG-DEV-022")
    def test_n_echecs_puis_reprise(self, ctrl):
        ctrl.injecter_echec_confirmation(2)
        for _ in range(2):
            with pytest.raises(PatternFault):
                ctrl.set_pattern(rasante_gauche())
        assert isinstance(ctrl.set_pattern(rasante_gauche()), PatternConfirmed)

    def test_injection_invalide_refusee(self, ctrl):
        with pytest.raises(ValueError):
            ctrl.injecter_echec_confirmation(0)


class TestCompteurHeures:
    @pytest.mark.exigence("EXG-ECL-007")
    def test_compteur_croit_avec_le_temps_logique(self, ctrl):
        """Oracle §3 : le compteur d'heures croît avec le temps logique
        pour les panneaux sollicités par le motif actif."""
        ctrl.set_pattern(rasante_gauche())
        t0 = ctrl.status().panneaux[Panneau.BARRE_RASANTE_GAUCHE].heures_ms
        ctrl.advance_to(ctrl.t_ms + 3_600_000)  # 1 h logique
        etat = ctrl.status()
        actif = etat.panneaux[Panneau.BARRE_RASANTE_GAUCHE]
        assert actif.heures_ms == t0 + 3_600_000
        assert actif.heures == pytest.approx(t0 / 3_600_000 + 1.0)
        # Un panneau non sollicité par le motif actif ne cumule pas.
        assert etat.panneaux[Panneau.BARRE_RASANTE_DROITE].heures_ms == 0

    @pytest.mark.exigence("EXG-ECL-007")
    def test_aucun_cumul_sans_motif_actif(self, ctrl):
        ctrl.advance_to(10_000)
        assert all(e.heures_ms == 0 for e in ctrl.status().panneaux.values())

    @pytest.mark.exigence("EXG-ECL-007")
    def test_la_commutation_impute_la_latence_aux_panneaux_cibles(self, ctrl):
        confirmation = ctrl.set_pattern(diffuse())
        etat = ctrl.status()
        assert etat.panneaux[Panneau.LATERAL_GAUCHE].heures_ms == confirmation.t_ms
        assert etat.panneaux[Panneau.BARRE_RASANTE_GAUCHE].heures_ms == 0

    @pytest.mark.exigence("EXG-ECL-007")
    def test_status_est_un_instantane_immuable(self, ctrl):
        etat = ctrl.status()
        with pytest.raises(TypeError):
            etat.panneaux[Panneau.SUPERIEUR] = None
        ctrl.set_pattern(diffuse())
        ctrl.advance_to(5_000)
        # L'instantané pris avant n'a pas bougé.
        assert etat.panneaux[Panneau.SUPERIEUR].heures_ms == 0


def test_sequence_complete_apres_reparation(ctrl):
    """Scénario intégral : défaut, mode dégradé, réparation, puis la
    séquence §21.1 passe entièrement."""
    ctrl.panne_panneau(Panneau.LATERAL_GAUCHE)
    with pytest.raises(PatternFault):
        ctrl.set_pattern(diffuse())
    ctrl.reparer_panneau(Panneau.LATERAL_GAUCHE)
    confirmations = [ctrl.set_pattern(p) for p in sequence_balayage()]
    assert len(confirmations) == 13
