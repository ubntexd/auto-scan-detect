"""Rôles ANNEXE B simplifiés et règle du moindre privilège (EXG-API-011).

Hiérarchie interne : operateur < controleur < admin. Le rôle `partenaire`
(Partenaire API, accès « Limitée » en ANNEXE B) est HORS hiérarchie : il
n'accède qu'aux routes qui l'autorisent explicitement.
"""

from __future__ import annotations

from enum import Enum


class Role(str, Enum):
    OPERATEUR = "operateur"
    CONTROLEUR = "controleur"
    ADMIN = "admin"
    PARTENAIRE = "partenaire"


# Rangs de la hiérarchie interne ; `partenaire` n'y figure pas.
_RANGS: dict[Role, int] = {
    Role.OPERATEUR: 1,
    Role.CONTROLEUR: 2,
    Role.ADMIN: 3,
}


def autorise(role: Role, role_minimal: Role, partenaire_ok: bool) -> bool:
    """Vrai si `role` satisfait la règle (moindre privilège, EXG-API-011)."""
    if role is Role.PARTENAIRE:
        return partenaire_ok
    return _RANGS[role] >= _RANGS[role_minimal]
