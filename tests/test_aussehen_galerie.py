"""Aussehen der Abschnitte aus der Galerie in HUBIplan (Konzept webseite-individueller W1–W3):
Karte, Hervorgehoben, Bild dahinter, Ausrichtung, Abstand, Kante und Klick in der Vorschau.
Alle Daten erfunden."""

import re
from pathlib import Path

from django.core.cache import cache

from seite import farben

from . import fake

STATIC = Path(__file__).resolve().parents[1] / "seite" / "static" / "seite"


def seite(client, pfad="/") -> str:
    cache.clear()
    return client.get(pfad).content.decode()


def layout(*sections):
    return [{"bg": "none", "width": "content", "column": "main", **s} for s in sections]


def bild(key: str) -> dict:
    return {
        "key": key,
        "url": f"{fake.BASE}images/{key}/",
        "small_url": "",
        "width": 1600,
        "height": 900,
        "caption": "",
        "alt": f"Bild {key}",
    }


def abschnitt(html: str, titel: str) -> str:
    for tag, rest in re.findall(r"(<section[^>]*>)(.*?)</section>", html, re.S):
        if titel in rest:
            return tag
    raise AssertionError(titel)


def text(key, titel, **look):
    return {"key": key, "kind": "text", "title": titel, "text": "Erfunden.", **look}


def test_ohne_neue_felder_wie_bisher(client, hubiplan):
    hubiplan.info["home_layout"] = layout(text("c:a", "Schlicht"))
    tag = abschnitt(seite(client), "Schlicht")
    assert "abschnitt-karte" not in tag and "abschnitt-foto" not in tag


def test_karte_und_hervorgehoben(client, hubiplan):
    hubiplan.info["palette"] = [{"color": "#123456", "on_color": "#ffffff"}]
    hubiplan.info["home_layout"] = layout(
        text("c:a", "Als Karte", look="card", bg="p0", mark="logo"),
        text("c:b", "Hervor", look="highlight", width="text"),
    )
    html = seite(client)
    karte = abschnitt(html, "Als Karte")
    # Karte ersetzt Hintergrund und Wasserzeichen
    assert "abschnitt-karte" in karte
    assert "abschnitt-farbig" not in karte and "--zeichen" not in karte and "style=" not in karte
    hervor = abschnitt(html, "Hervor")
    assert "abschnitt-hervor" in hervor and "abschnitt-text" in hervor


def test_bild_dahinter_immer_abgedunkelt(client, hubiplan):
    hubiplan.info["home_layout"] = layout(
        text("c:a", "Mit Bild", look="photo", photo=bild("fest"), focus="bottom", edge="wave"),
        # ohne gültiges Bild: wie ohne Aussehen, fremde Adressen nie
        text(
            "c:b",
            "Fremdes Bild",
            look="photo",
            photo={"url": 'https://boese.example/x.png") ; background:red'},
        ),
    )
    html = seite(client)
    tag = abschnitt(html, "Mit Bild")
    assert "abschnitt-foto" in tag and "abschnitt-farbig" in tag and "kante-welle" in tag
    assert "--foto-lage:center bottom" in tag
    assert "--abschnitt-auf:#ffffff" in tag
    assert "boese.example" not in html
    assert "abschnitt-foto" not in abschnitt(html, "Fremdes Bild")
    css = (STATIC / "seite.css").read_text()
    assert "--foto-dunkel: rgb(0 0 0 / .6)" in css
    assert 'html[data-st-contrast="on"] .abschnitt-foto { --foto-dunkel: rgb(0 0 0 / .75); }' in css


def test_abdunklung_reicht_auch_auf_weissem_bild():
    """Rechnerisch: weißes Bild unter 60 % Schwarz ergibt #666666, unter 75 % #404040."""
    assert farben.contrast("#ffffff", "#666666") >= 4.5
    assert farben.contrast("#ffffff", "#404040") >= 7


def test_ausrichtung_abstand_und_kante(client, hubiplan):
    hubiplan.info["palette"] = [{"color": "#123456", "on_color": "#ffffff"}]
    hubiplan.info["home_layout"] = layout(
        text("c:a", "Mittig", align="center", space="generous"),
        text("c:b", "Schraeg", bg="p0", edge="slant", space="compact"),
        # Kante nur an Farbe oder Bild
        text("c:c", "Hell", bg="light", edge="wave"),
        # Unbekanntes bleibt wirkungslos
        text("c:d", "Unbekannt", look="<b>", align="rechts", edge="zacken"),
    )
    html = seite(client)
    mittig = abschnitt(html, "Mittig")
    assert "abschnitt-mittig" in mittig and "abschnitt-weit" in mittig
    schraeg = abschnitt(html, "Schraeg")
    assert "kante-schraeg" in schraeg and "abschnitt-eng" in schraeg
    assert "kante-welle" not in abschnitt(html, "Hell")
    unbekannt = abschnitt(html, "Unbekannt")
    assert "rechts" not in unbekannt and "zacken" not in unbekannt and "<b>" not in unbekannt


def test_abschnitte_nur_in_der_vorschau_anklickbar(client, hubiplan):
    hubiplan.info["home_layout"] = layout(text("c:a", "Klickbar"))
    assert "data-abschnitt" not in seite(client)
    assert client.get("/vorschau/?schluessel=gut").status_code == 302
    cache.clear()
    html = client.get("/").content.decode()
    assert 'data-abschnitt="c:a"' in abschnitt(html, "Klickbar")
    js = (STATIC / "zeigen.js").read_text()
    assert "[data-abschnitt]" in js and "'abschnitt:' + key" in js
    # Der Klick geht weiter nur an die Seite, die den Modus eingeschaltet hat
    assert "bereich: teil.bereich }, ziel)" in js
