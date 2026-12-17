"""UI-/UX-Audit 17.12.2026: „Mitglied werden“ nennt den Weg und was es kostet (V-01)."""

from itertools import pairwise

from django.core.cache import cache


def hole(client, pfad: str) -> str:
    cache.clear()
    return client.get(pfad).content.decode()


def _beitritt(hubiplan, arten):
    hubiplan.info["blocks"]["join"] = True
    hubiplan.antworten = {
        "join/": {
            "intro": "",
            "types": arten,
            "units": [],
            "sepa": "off",
            "form_url": "https://hubiplan.example/beitritt/abc/",
        }
    }


def test_beitraege_vor_dem_knopf_ohne_doppelpunkt(client, hubiplan):
    _beitritt(hubiplan, [{"id": 1, "label": "Aktives Mitglied", "text": "", "fee": "60,00"}])
    html = hole(client, "/mitglied-werden/")
    assert html.index("60,00 € im Jahr") < html.index("Antrag ausfüllen")
    assert "Vorstand gern" not in html
    assert "e.V.." not in html and "1900." not in html


def test_ohne_beitrag_weg_zum_vorstand(client, hubiplan):
    hubiplan.info["blocks"]["contact"] = True
    _beitritt(hubiplan, [{"id": 1, "label": "Aktives Mitglied", "text": "", "fee": None}])
    html = hole(client, "/mitglied-werden/")
    assert "Die Beiträge nennt dir der Vorstand gern." in html
    assert '<a href="/kontakt/">Nachricht schreiben</a>' in html


def test_ohne_kontaktformular_impressum(client, hubiplan):
    hubiplan.info["blocks"]["contact"] = False
    hubiplan.info["email"] = ""
    _beitritt(hubiplan, [])
    html = hole(client, "/mitglied-werden/")
    assert "Die Beiträge nennt dir der Vorstand gern." in html
    assert "Kontakt im Impressum</a>" in html


def test_vorstand_ueberschriften_ohne_sprung(client, hubiplan):
    """V-03: Unter der h1 „Vorstand“ folgen die Personenkarten als h2, nicht als h3."""
    import re

    html = hole(client, "/vorstand/")
    ebenen = [int(n) for n in re.findall(r"<h([1-6])[ >]", html.split("<main", 1)[-1])]
    assert ebenen and ebenen[0] == 1
    assert all(b - a <= 1 for a, b in pairwise(ebenen)), ebenen


def test_fusslinks_mindestens_24_px():
    """V-04: Impressum, Datenschutz und Co. im Fuß sind mindestens 24 px hoch."""
    from pathlib import Path

    css = (Path(__file__).resolve().parents[1] / "seite/static/seite/seite.css").read_text()
    assert ".recht a { display: inline-block; min-height: 1.5rem;" in css
