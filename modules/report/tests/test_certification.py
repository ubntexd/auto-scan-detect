"""Oracle §3 — certification : refus explicite de générer « certifié » sans
sceau ; mention « rapport non certifié — mode <X> » dans les TROIS formats
pour un dossier dégradé (EXG-CYC-023)."""

import json

import pytest

from report import (
    ErreurCertification,
    NOM_MENTIONS,
    PREFIXE_NON_CERTIFIE,
    generer_json,
    generer_pdf,
    generer_zip,
)
from conftest import dossier_degrade, dossier_nominal, extraire_texte_pdf, normaliser

TROIS_GENERATEURS = [
    generer_json,
    lambda d: generer_zip(d, {}),
    generer_pdf,
]


@pytest.mark.exigence("EXG-TRC-006")
@pytest.mark.parametrize("generer", TROIS_GENERATEURS)
def test_refus_certifie_sans_sceau(generer):
    d = dossier_nominal(certifie=True, empreinte_sceau=None)
    with pytest.raises(ErreurCertification, match="sans sceau"):
        generer(d)


@pytest.mark.exigence("EXG-CYC-023")
@pytest.mark.parametrize("generer", TROIS_GENERATEURS)
def test_refus_certifie_en_mode_degrade(generer):
    d = dossier_nominal(certifie=True, modes_degrades=("ECLAIRAGE_RASANT_HS",))
    with pytest.raises(ErreurCertification, match="dégradé"):
        generer(d)


@pytest.mark.exigence("EXG-CYC-023")
@pytest.mark.parametrize("generer", TROIS_GENERATEURS)
def test_refus_certifie_dossier_incomplet(generer):
    d = dossier_nominal(certifie=True, complet=False)
    with pytest.raises(ErreurCertification, match="incomplet"):
        generer(d)


MENTION_ATTENDUE = f"{PREFIXE_NON_CERTIFIE} ECLAIRAGE_RASANT_HS."


@pytest.mark.exigence("EXG-CYC-023")
def test_mention_non_certifie_dans_le_json():
    contenu = json.loads(generer_json(dossier_degrade()))
    assert MENTION_ATTENDUE in contenu["mentions"]
    assert contenu["verdict"]["certifie"] is False


@pytest.mark.exigence("EXG-CYC-023")
def test_mention_non_certifie_dans_le_zip():
    import io
    import zipfile

    with zipfile.ZipFile(io.BytesIO(generer_zip(dossier_degrade(), {}))) as zf:
        assert MENTION_ATTENDUE in zf.read(NOM_MENTIONS).decode("utf-8")


@pytest.mark.exigence("EXG-CYC-023")
def test_mention_non_certifie_dans_le_pdf():
    texte = normaliser(extraire_texte_pdf(generer_pdf(dossier_degrade())))
    # visible DEUX fois : bandeau en tête + bloc des mentions
    assert texte.count(MENTION_ATTENDUE) == 2


def test_mode_incomplet_sans_mode_degrade():
    d = dossier_degrade(modes_degrades=(), complet=False)
    contenu = json.loads(generer_json(d))
    assert f"{PREFIXE_NON_CERTIFIE} DOSSIER_INCOMPLET." in contenu["mentions"]


def test_mode_non_nominal_par_defaut():
    d = dossier_degrade(modes_degrades=())
    contenu = json.loads(generer_json(d))
    assert f"{PREFIXE_NON_CERTIFIE} NON_NOMINAL." in contenu["mentions"]


def test_rapport_certifie_sans_mention_non_certifie():
    contenu = json.loads(generer_json(dossier_nominal()))
    assert not any(PREFIXE_NON_CERTIFIE in m for m in contenu["mentions"])
    texte = normaliser(extraire_texte_pdf(generer_pdf(dossier_nominal())))
    assert PREFIXE_NON_CERTIFIE not in texte


def test_dossier_degrade_non_scelle_reste_generable():
    """Non certifié SANS sceau : autorisé — seule la prétention « certifié »
    est refusée. La mention d'intégrité signale l'absence de sceau."""
    d = dossier_degrade()
    contenu = json.loads(generer_json(d))
    assert contenu["integrite"]["empreinte_sceau"] is None
    assert any("ABSENTE" in m for m in contenu["mentions"])
