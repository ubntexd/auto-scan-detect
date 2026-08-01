"""Le module doit rester pur : aucune E/S, aucun time/datetime, aucun aléa.
Vérification statique sur les sources (la lecture disque est côté test)."""

from __future__ import annotations

import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src" / "orchestrator"

MOTIFS_INTERDITS = [
    r"^\s*import\s+time\b",
    r"^\s*from\s+time\b",
    r"^\s*import\s+datetime\b",
    r"^\s*from\s+datetime\b",
    r"^\s*import\s+random\b",
    r"^\s*from\s+random\b",
    r"^\s*import\s+os\b",
    r"^\s*from\s+os\b",
    r"^\s*import\s+socket\b",
    r"^\s*import\s+pathlib\b",
    r"\bopen\s*\(",
]


def test_aucune_horloge_ni_es_dans_les_sources():
    fichiers = sorted(SRC.glob("*.py"))
    assert fichiers, "sources introuvables"
    for fichier in fichiers:
        source = fichier.read_text(encoding="utf-8")
        for motif in MOTIFS_INTERDITS:
            assert not re.search(motif, source, flags=re.MULTILINE), (
                f"{fichier.name} contient un motif interdit : {motif}"
            )


def test_aucun_import_d_un_autre_module_du_projet():
    """`contracts/` en lecture seule et aucun import inter-modules : le
    paquet n'importe que la stdlib et lui-même."""
    for fichier in sorted(SRC.glob("*.py")):
        source = fichier.read_text(encoding="utf-8")
        for module in re.findall(
            r"^\s*(?:from|import)\s+([A-Za-z_][\w.]*)", source, flags=re.MULTILINE
        ):
            racine = module.split(".")[0]
            assert racine in {
                "__future__", "dataclasses", "enum", "typing", "orchestrator",
            }, (
                f"{fichier.name} importe {module}"
            )
