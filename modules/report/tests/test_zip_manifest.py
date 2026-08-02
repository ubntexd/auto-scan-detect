"""Oracle §3 — ZIP relu : arborescence stable, manifest vérifié contre les
sha256 réels, rapport.json identique au JSON canonique."""

import hashlib
import io
import json
import zipfile

import pytest

from report import (
    NOM_MANIFEST,
    NOM_MENTIONS,
    NOM_RAPPORT,
    generer_json,
    generer_zip,
    mentions_obligatoires,
)
from conftest import dossier_degrade, dossier_nominal

PIECES = {
    "images/avant.jpg": b"\xff\xd8avant",
    "images/apres.jpg": b"\xff\xd8apres",
    "journal.txt": b"ligne 1\nligne 2\n",
}


def _ouvrir(octets: bytes) -> zipfile.ZipFile:
    return zipfile.ZipFile(io.BytesIO(octets))


def test_arborescence_stable():
    with _ouvrir(generer_zip(dossier_nominal(), PIECES)) as zf:
        assert zf.namelist() == [
            NOM_MENTIONS,
            "pieces/images/apres.jpg",
            "pieces/images/avant.jpg",
            "pieces/journal.txt",
            NOM_RAPPORT,
            NOM_MANIFEST,
        ]


def test_manifest_verifie_contre_les_sha256_reels():
    with _ouvrir(generer_zip(dossier_nominal(), PIECES)) as zf:
        manifest = json.loads(zf.read(NOM_MANIFEST))
        assert manifest["algorithme"] == "sha256"
        listes = {e["chemin"]: e for e in manifest["fichiers"]}
        autres = [n for n in zf.namelist() if n != NOM_MANIFEST]
        # chaque fichier de l'archive (hors manifest) est listé, et
        # chaque entrée du manifest correspond aux octets RELUS.
        assert sorted(listes) == sorted(autres)
        for chemin, entree in listes.items():
            octets = zf.read(chemin)
            assert entree["sha256"] == hashlib.sha256(octets).hexdigest(), chemin
            assert entree["taille"] == len(octets)


def test_rapport_json_de_l_archive_est_le_json_canonique():
    d = dossier_nominal()
    with _ouvrir(generer_zip(d, PIECES)) as zf:
        assert zf.read(NOM_RAPPORT) == generer_json(d)


def test_pieces_relues_a_l_identique():
    with _ouvrir(generer_zip(dossier_nominal(), PIECES)) as zf:
        for nom, contenu in PIECES.items():
            assert zf.read(f"pieces/{nom}") == contenu


def test_zip_reproductible():
    d = dossier_nominal()
    assert generer_zip(d, PIECES) == generer_zip(d, PIECES)


def test_horodatage_de_generation_en_parametre_dans_le_manifest_seulement():
    d = dossier_nominal()
    z = generer_zip(d, {}, horodatage_generation="2026-08-02T10:00:00Z")
    with _ouvrir(z) as zf:
        manifest = json.loads(zf.read(NOM_MANIFEST))
        assert manifest["horodatage_generation"] == "2026-08-02T10:00:00Z"
        # ... et JAMAIS dans le contenu canonique.
        assert zf.read(NOM_RAPPORT) == generer_json(d)


@pytest.mark.exigence("EXG-TRC-010")
def test_mentions_obligatoires_dans_le_zip():
    d = dossier_degrade()
    with _ouvrir(generer_zip(d, {})) as zf:
        texte = zf.read(NOM_MENTIONS).decode("utf-8")
    for mention in mentions_obligatoires(d):
        assert mention in texte
    assert "ni expertise automobile, ni expertise judiciaire" in texte
    assert "Seuils de détectabilité applicables (table §10)" in texte


@pytest.mark.parametrize(
    "nom",
    ["", "/absolu.txt", "a/../b.txt", "..", "a//b.txt", "dos\\win.txt", "./x.txt", 7],
)
def test_nom_de_piece_invalide_refuse(nom):
    with pytest.raises(ValueError):
        generer_zip(dossier_nominal(), {nom: b"x"})


def test_piece_non_bytes_refusee():
    with pytest.raises(ValueError):
        generer_zip(dossier_nominal(), {"a.txt": "pas des octets"})
