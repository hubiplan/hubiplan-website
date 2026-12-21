"""„Kontakt speichern“ an Vorstand und Ansprechpartnern (Konzept CardDAV/CalDAV, 21.12.2026).

Die Karte entsteht als ``data:``-Link nur aus Angaben, die die Seite ohnehin zeigt.
Alle Daten erfunden."""

from urllib.parse import unquote

from django.core.cache import cache

from seite.hilfen.visitenkarte import vcard, vcf_name

from . import fake


def hole(client, pfad: str) -> str:
    cache.clear()
    return client.get(pfad).content.decode()


def test_karte_nur_mit_kontaktweg():
    assert vcard({"name": "Max Muster"}, "Kassierer", "Musterverein") == ""
    assert vcard(None) == ""
    text = vcard(
        {
            "name": "Max Muster",
            "email": "max@musterdorf.example",
            "phone": "01234 5678",
            "address": {"street": "Am Markt 1", "postal_code": "12345", "city": "Musterdorf"},
        },
        "1. Vorsitzender",
        "Musikkapelle Musterdorf, Abteilung; Jugend",
    )
    zeilen = text.replace("\r\n ", "").split("\r\n")
    assert zeilen[:4] == ["BEGIN:VCARD", "VERSION:3.0", "FN:Max Muster", "N:Max Muster;;;;"]
    assert "ORG:Musikkapelle Musterdorf\\, Abteilung\\; Jugend" in zeilen
    assert "TITLE:1. Vorsitzender" in zeilen
    assert "EMAIL;TYPE=INTERNET:max@musterdorf.example" in zeilen
    assert "TEL;TYPE=VOICE:01234 5678" in zeilen
    assert "ADR;TYPE=HOME:;;Am Markt 1;Musterdorf;;12345;" in zeilen
    assert all(len(z.encode()) <= 75 for z in text.split("\r\n"))
    assert vcf_name("Max Muster") == "max-muster.vcf"


def test_link_am_vorstand(client, hubiplan):
    html = hole(client, "/vorstand/")
    assert 'class="visitenkarte"' in html and 'download="max-muster.vcf"' in html
    vorne = 'href="data:text/vcard;charset=utf-8,'
    start = html.index(vorne) + len(vorne)
    karte = unquote(html[start : html.index('"', start)])
    assert "FN:Max Muster" in karte and "TITLE:1. Vorsitzender" in karte
    assert "EMAIL;TYPE=INTERNET:max@musterdorf.example" in karte


def test_ohne_kontaktweg_kein_link(client, hubiplan, monkeypatch):
    ohne = [
        {
            **fake.BOARD["roles"][0],
            "holders": [{"name": "Max Muster", "photo_url": None}],
        }
    ]
    monkeypatch.setitem(fake.BOARD, "roles", ohne)
    assert 'class="visitenkarte"' not in hole(client, "/vorstand/")
