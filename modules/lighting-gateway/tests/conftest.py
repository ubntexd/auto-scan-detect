"""Fixtures de la suite de contrat `LightingController`.

La suite est écrite contre l'INTERFACE : chaque test reçoit une
FABRIQUE (`fabrique_lighting`) qui construit l'objet sous test. Seule
implémentation enregistrée aujourd'hui : `FakeLightingController` ; en
P1 il suffira d'ajouter l'implémentation réelle (via un adaptateur
offrant le même pilotage) dans `FABRIQUES` pour rejouer la suite telle
quelle contre le matériel.

Pilotage requis par la suite, au-delà du contrat `LightingController` :
- `advance_to(t_ms)` / `t_ms` : horloge (logique pour le fake) ;
- `panne_panneau` / `reparer_panneau` : injection de défaut panneau ;
- `injecter_echec_confirmation` : injection d'échec de confirmation ;
- `journal` : journal consultable des confirmations et fautes.
"""

from __future__ import annotations

import pytest

from lighting_gateway.fake import FakeLightingController

# Registre des implémentations sous test : nom -> fabrique(**kwargs).
FABRIQUES = {
    "fake": FakeLightingController,
}


@pytest.fixture(params=sorted(FABRIQUES))
def fabrique_lighting(request):
    """Fabrique paramétrée : (**kwargs) -> LightingController sous test."""
    return FABRIQUES[request.param]


@pytest.fixture
def ctrl(fabrique_lighting):
    """Contrôleur sous test en configuration nominale."""
    return fabrique_lighting()
