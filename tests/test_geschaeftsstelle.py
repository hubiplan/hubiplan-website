"""Geschäftsstelle auf der Kontaktseite: Angaben aus HUBIplan (Feld ``office`` in contact/).
Erfundene Angaben."""

import pytest

from .test_ux_audit_1116 import hole

OFFICE = {
    "name": "Geschäftsstelle",
    "email": "geschaeftsstelle@musterdorf.example",
    "phone": "02131 123456",
    "hours": "Montag 9 bis 12 Uhr\nDonnerstag 16 bis 18 Uhr",
    "recipient": "geschaeftsstelle",
    "people": [{"name": "Petra Beispiel", "activity": "Buchhaltung"}],
}


@pytest.fixture
def kontakt(hubiplan, monkeypatch):
    """Setzt ``office`` in der nachgebildeten Antwort von contact/."""

    def setze(office):
        monkeypatch.setattr(hubiplan, "office", office)

    return setze


def test_angaben_stehen_neben_dem_formular(client, kontakt):
    kontakt(OFFICE)
    html = hole(client, "/kontakt/")
    assert "kontakt-geschaeftsstelle-titel" in html
    assert "Montag 9 bis 12 Uhr<br>Donnerstag 16 bis 18 Uhr" in html
    assert 'href="tel:02131123456"' in html
    assert 'href="mailto:geschaeftsstelle@musterdorf.example"' in html
    assert "Petra Beispiel" in html and "Buchhaltung" in html
    assert "?an=geschaeftsstelle#kontakt" in html
    # Anschrift des Vereins bleibt daneben stehen
    assert "Weitere Wege zu uns" in html


def test_formular_geht_an_die_geschaeftsstelle(client, kontakt):
    kontakt(OFFICE)
    html = hole(client, "/kontakt/?an=geschaeftsstelle")
    assert 'name="recipient" value="geschaeftsstelle"' in html
    # Kein Verweis auf das Formular, das schon dorthin geht
    assert "?an=geschaeftsstelle#kontakt" not in html


LEER = {**dict.fromkeys(OFFICE), "name": "Geschäftsstelle", "people": []}


@pytest.mark.parametrize("office", [None, LEER])
def test_ohne_geschaeftsstelle_kein_kasten(client, kontakt, office):
    kontakt(office)
    html = hole(client, "/kontakt/")
    assert "kontakt-geschaeftsstelle-titel" not in html
    assert "Weitere Wege zu uns" in html


def test_text_wird_maskiert(client, kontakt):
    kontakt({**OFFICE, "hours": "<script>x</script>", "email": "keine-adresse"})
    html = hole(client, "/kontakt/")
    assert "<script>x</script>" not in html and "&lt;script&gt;x" in html
    assert "keine-adresse" not in html
