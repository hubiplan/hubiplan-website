"""Sprungmarken, Symbole, Zusatzzeile, Farben für Überschriften und Knöpfe sowie Aufbau und
Aussehen je Textseite (Konzept webseite-individueller W6, W12). Alle Daten erfunden."""

import pytest
from django.core.cache import cache

from seite.symbole import SYMBOLE


def abschnitt(**s):
    return {"bg": "none", "width": "content", "column": "main", **s}


def seite(hubiplan, *sections):
    hubiplan.antworten["pages/anfahrt/"] = {
        "slug": "anfahrt",
        "title": "Anfahrt",
        "text": "Mit dem Bus.",
        "image": None,
        "sections": list(sections),
    }
    cache.clear()


def test_sprungmarke_und_symbol_am_knopf(client, hubiplan):
    seite(
        hubiplan,
        abschnitt(key="body", kind="body"),
        abschnitt(key="c:t", kind="text", title="Parken", text="Am Rathaus.", anchor="parken"),
        abschnitt(
            key="c:k",
            kind="buttons",
            title="",
            align="left",
            buttons=[
                {
                    "label": "Zum Parken",
                    "target": {"key": "home", "anchor": "parken"},
                    "icon": "auto",
                },
                {"label": "Unbekannt", "target": {"key": "contact"}, "icon": "<script>"},
            ],
        ),
    )
    html = client.get("/seite/anfahrt/").content.decode()
    assert 'id="parken"' in html
    assert 'href="/#parken"' in html
    # Bekannte Symbole als eingebettetes SVG, unbekannte gar nicht
    assert html.count('class="symbol"') == 1
    assert "<script>" not in html
    assert len(SYMBOLE) == 40


def test_inhaltsverzeichnis_und_randspalte(client, hubiplan):
    seite(
        hubiplan,
        abschnitt(key="body", kind="body", page_layout="toc"),
        abschnitt(key="c:a", kind="text", title="Mit dem Auto", text="A1."),
        abschnitt(key="c:b", kind="text", title="Mit der Bahn", text="RE 7.", anchor="bahn"),
    )
    html = client.get("/seite/anfahrt/").content.decode()
    assert "inhaltsverzeichnis" in html
    assert 'href="#bahn"' in html and 'id="bahn"' in html
    assert 'href="#abschnitt-2"' in html and 'id="abschnitt-2"' in html
    # Nur ein Abschnitt mit Überschrift: kein Verzeichnis
    seite(
        hubiplan,
        abschnitt(key="body", kind="body", page_layout="toc"),
        abschnitt(key="c:a", kind="text", title="Mit dem Auto", text="A1."),
    )
    assert "inhaltsverzeichnis" not in client.get("/seite/anfahrt/").content.decode()
    seite(
        hubiplan,
        abschnitt(key="body", kind="body", page_layout="aside"),
        abschnitt(key="c:r", kind="text", title="Ansprechpartner", text="Erfunden.", column="side"),
    )
    html = client.get("/seite/anfahrt/").content.decode()
    assert "textseite-spalten" in html
    assert html.index("Mit dem Bus.") < html.index("Ansprechpartner")


# „header“ schickt HUBIplan nie je Seite; die Webseite übergeht es trotzdem
@pytest.mark.falsche_daten
def test_aussehen_nur_auf_dieser_seite(client, hubiplan):
    seite(
        hubiplan,
        abschnitt(
            key="body",
            kind="body",
            page_style={"heading_font": "fraktur", "page_title": "band", "header": "dark"},
        ),
    )
    html = client.get("/seite/anfahrt/").content.decode()
    assert 'data-st-heading-font="fraktur"' in html
    assert 'data-st-page-title="band"' in html
    # Kopf gehört nicht zu den Werten je Seite
    assert 'data-st-header="dark"' not in html
    start = client.get("/").content.decode()
    assert 'data-st-heading-font="fraktur"' not in start


def test_zusatzzeile_und_farben_fuer_ueberschriften(client, hubiplan):
    hubiplan.info["tagline"] = "Gegründet 1900 · Musterdorf"
    hubiplan.info["designs"] = {
        "classic": {
            "headings": {"color": "#7a1f1f", "on_color": "#ffffff"},
            "buttons": {"color": "#1f4e2c", "on_color": "#ffffff"},
        }
    }
    cache.clear()
    html = client.get("/").content.decode()
    assert '<small class="marke-zeile">Gegründet 1900 · Musterdorf</small>' in html
    assert 'data-farbe-ueberschrift="on"' in html
    assert "--knopf:#1f4e2c;--auf-knopf:#ffffff" in html


def test_neue_designs_bringen_stufen_mit(client, hubiplan):
    """W14: neue Designs ohne neue Regler, nur mit Stufen vorhandener Regler als Vorgabe."""
    hubiplan.info["design"] = "simple"
    cache.clear()
    html = client.get("/").content.decode()
    assert 'class="design-simple"' in html
    assert 'data-st-nav="text"' in html and 'data-st-cards="flat"' in html
    # Verstellt gilt die eigene Wahl
    hubiplan.info["style"] = {"nav": "bar"}
    cache.clear()
    html = client.get("/").content.decode()
    assert 'data-st-nav="bar"' in html and 'data-st-nav="text"' not in html
    hubiplan.info["design"] = "bold"
    hubiplan.info["style"] = {}
    cache.clear()
    html = client.get("/").content.decode()
    assert 'data-st-sections="alternate"' in html and 'data-st-heading-font="strong"' in html
    hubiplan.info["design"] = "club"
    hubiplan.info["tagline"] = "Gegründet 1900"
    cache.clear()
    html = client.get("/").content.decode()
    assert 'data-st-nav="bar"' in html and 'data-st-footer-layout="full"' in html
    assert "Gegründet 1900" in html
