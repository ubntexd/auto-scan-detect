"""AUTO-SCAN DETECT — module report (vague 5).

Génération des rapports de passage (§3.1) en trois formats :

    generer_json(dossier) -> bytes          # canonique, reproductible bit à bit
    generer_zip(dossier, pieces) -> bytes   # arborescence stable + manifest sha256
    generer_pdf(dossier) -> bytes           # simple et lisible (reportlab)

Mentions obligatoires identiques dans les TROIS formats (EXG-TRC-010,
EXG-PHY-051, EXG-TRC-006, §2.1) ; mention « rapport non certifié — mode X »
si le dossier est dégradé, et refus explicite de produire un rapport
« certifié » sans sceau (EXG-CYC-023).
"""

from .mentions import (
    MENTION_CONSTAT,
    PREFIXE_NON_CERTIFIE,
    mention_integrite,
    mention_seuils,
    mentions_obligatoires,
    mode_non_certification,
)
from .modeles import (
    AnomalieRapport,
    DonneesRapport,
    ErreurCertification,
    valider_generation,
)
from .rapport_json import FORMAT_RAPPORT, VERSION_FORMAT, contenu_rapport, generer_json
from .rapport_pdf import generer_pdf
from .rapport_zip import (
    DOSSIER_PIECES,
    NOM_MANIFEST,
    NOM_MENTIONS,
    NOM_RAPPORT,
    generer_zip,
)

__all__ = [
    "AnomalieRapport",
    "DonneesRapport",
    "ErreurCertification",
    "FORMAT_RAPPORT",
    "VERSION_FORMAT",
    "MENTION_CONSTAT",
    "PREFIXE_NON_CERTIFIE",
    "DOSSIER_PIECES",
    "NOM_MANIFEST",
    "NOM_MENTIONS",
    "NOM_RAPPORT",
    "contenu_rapport",
    "generer_json",
    "generer_pdf",
    "generer_zip",
    "mention_integrite",
    "mention_seuils",
    "mentions_obligatoires",
    "mode_non_certification",
    "valider_generation",
]
