"""Fixtures de la suite de contrat `SiteIO`.

La suite est écrite contre l'INTERFACE : chaque test reçoit une
FABRIQUE (`fabrique_site_io`) qui construit un objet sous test à partir
d'un scénario. Aujourd'hui la seule implémentation enregistrée est
`FakeSiteIO` ; en P1 il suffira d'ajouter l'implémentation réelle (via
un adaptateur offrant le même pilotage `advance_to` / `journal`) dans
`FABRIQUES` pour rejouer la suite telle quelle (oracle §4.5).

Pilotage requis par la suite, au-delà du contrat `SiteIO` :
- `advance_to(t_ms)` : avance l'horloge (logique pour le fake) ;
- `journal` : journal consultable des événements délivrés et commandes.
"""

from __future__ import annotations

import pytest

from io_gateway.fake import FakeSiteIO

# Registre des implémentations sous test : nom -> fabrique(scenario, **kw).
FABRIQUES = {
    "fake": FakeSiteIO,
}


@pytest.fixture(params=sorted(FABRIQUES))
def fabrique_site_io(request):
    """Fabrique paramétrée : (scenario, **kwargs) -> SiteIO sous test."""
    return FABRIQUES[request.param]


def consommer(site_io):
    """Consomme le flux d'événements courant en liste."""
    return list(site_io.evenements())
