"""Leistung 14.12.2026: kleine Stildateien eingebettet, CSS verkleinert, ETag für Seiten."""

import re
from pathlib import Path

import pytest

from seite.hilfen.css import css_eingebettet, verkleinern

STATIC = Path(__file__).resolve().parents[1] / "seite" / "static" / "seite"


def test_verkleinern_laesst_zeichenketten_und_pseudoklassen_stehen():
    css = (
        '/* Kommentar */\na :hover , b > c {\n  content: " , { } /* kein */ ";\n  color: red ;\n}\n'
    )
    assert verkleinern(css) == 'a :hover,b > c{content: " , { } /* kein */ ";color: red}'


def test_kommentar_mit_anfuehrungszeichen():
    assert verkleinern("/* don't */ a { color: red; } /* \"x */ b { top: 0 }") == (
        "a{color: red}b{top: 0}"
    )


@pytest.mark.parametrize("datei", sorted(STATIC.glob("**/*.css")), ids=lambda p: p.name)
def test_alle_stildateien_bleiben_ganz(datei):
    """Gleiche Regeln, nur ohne Kommentare und Leerraum (im Browser über CSSOM verglichen)."""
    css = datei.read_text()
    ohne = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    klein = verkleinern(css)
    assert "/*" not in klein and len(klein) < len(css)
    for wert in ("{", "}", "url(", "@media", "@font-face", "var(--", "!important"):
        assert klein.count(wert) == ohne.count(wert), wert


def test_design_css_eingebettet(client, hubiplan):
    html = client.get("/").content.decode()
    assert '<style data-datei="seite/design-classic.css">' in html
    assert 'href="/static/seite/design-classic.css"' not in html
    assert css_eingebettet("seite/design-classic.css").startswith("<style")


def test_seiten_mit_etag_und_304(client, hubiplan):
    erste = client.get("/")
    assert erste.status_code == 200 and erste.has_header("ETag")
    wieder = client.get("/", HTTP_IF_NONE_MATCH=erste["ETag"])
    assert wieder.status_code == 304 and not wieder.content


def test_private_seiten_ohne_etag(client, hubiplan):
    # Kontaktseite: „private, no-store“, also kein ETag und nie „unverändert“
    antwort = client.get("/kontakt/")
    assert "no-store" in antwort["Cache-Control"] and not antwort.has_header("ETag")
