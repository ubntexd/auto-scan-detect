"""Messages de l'afficheur conducteur et feu tricolore.

EXG-CAP-015 : l'afficheur indique « avancer », « ralentir », « stop »,
« moteur coupé », « scan en cours », « avancer vers le lavage »,
« repositionnement demandé ».

EXG-CAP-016 / EXG-IHM-020 : le feu tricolore COMPLÈTE l'afficheur ;
l'information ne repose JAMAIS sur la couleur seule. Chaque valeur de
``MessageAfficheur`` porte donc un texte ET un pictogramme, la couleur
de feu n'étant qu'un canal redondant.
"""

from __future__ import annotations

from enum import Enum, unique


@unique
class CouleurFeu(Enum):
    """Couleur du feu tricolore — canal REDONDANT, jamais porteur seul."""

    VERT = "vert"
    ORANGE = "orange"
    ROUGE = "rouge"


@unique
class MessageAfficheur(Enum):
    """Messages EXG-CAP-015. Chaque valeur porte texte + pictogramme +
    couleur de feu associée (redondance EXG-CAP-016)."""

    texte: str
    pictogramme: str
    couleur_feu: CouleurFeu

    def __new__(
        cls, texte: str, pictogramme: str, couleur_feu: CouleurFeu
    ) -> "MessageAfficheur":
        obj = object.__new__(cls)
        obj._value_ = texte
        obj.texte = texte
        obj.pictogramme = pictogramme
        obj.couleur_feu = couleur_feu
        return obj

    AVANCER = ("avancer", "fleche_avant", CouleurFeu.VERT)
    RALENTIR = ("ralentir", "triangle_ralentir", CouleurFeu.ORANGE)
    STOP = ("stop", "main_stop", CouleurFeu.ROUGE)
    MOTEUR_COUPE = ("moteur coupé", "cle_contact_coupee", CouleurFeu.ROUGE)
    SCAN_EN_COURS = ("scan en cours", "scanner_actif", CouleurFeu.ROUGE)
    AVANCER_VERS_LAVAGE = (
        "avancer vers le lavage",
        "fleche_vers_lavage",
        CouleurFeu.VERT,
    )
    REPOSITIONNEMENT_DEMANDE = (
        "repositionnement demandé",
        "fleche_demi_tour",
        CouleurFeu.ORANGE,
    )
