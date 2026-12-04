"""Fotos im Vereinston und Muster auf farbigen Flächen (Konzept webseite-individueller W10, W13).
Alle Daten erfunden."""

import re
from pathlib import Path

from django.core.cache import cache

from seite import stil

from . import fake

STATIC = Path(__file__).resolve().parents[1] / "seite" / "static" / "seite"


def seite(client, pfad="/") -> str:
    cache.clear()
    return client.get(pfad).content.decode()


def html_tag(html: str) -> str:
    return re.search(r"<html[^>]*>", html).group(0)


def test_regler_im_katalog():
    assert stil.CATALOG["photos"] == ("original", "bw", "warm", "duo")
    assert stil.clean({"photos": "sepia"}, "classic") == {}
    assert stil.clean({"pattern": "dots", "pattern_strength": "subtle"}, "classic") == {
        "pattern": "dots",
        "pattern_strength": "subtle",
    }


def test_fotos_nur_als_css_und_nie_im_grossfenster():
    css = (STATIC / "stil.css").read_text()
    regeln = [s for s in re.findall(r"([^{}]+)\{", css) if "data-st-photos" in s]
    assert regeln
    assert not any("bildfenster" in s or "marke" in s or "fuss-bild" in s for s in regeln)
    assert "html[data-st-photos] .abschnitt-originalfarben img { filter: none;" in css


def test_abschnitt_in_originalfarben(client, hubiplan):
    hubiplan.info["style"] = {"photos": "bw"}
    hubiplan.info["home_layout"] = [
        {
            "key": "c:a",
            "kind": "text",
            "title": "Bunt",
            "text": "Erfunden.",
            "bg": "none",
            "width": "content",
            "column": "main",
            "tone": "original",
        }
    ]
    html = seite(client)
    assert 'data-st-photos="bw"' in html_tag(html)
    assert "abschnitt-originalfarben" in html


def test_muster_mit_wappen(client, hubiplan):
    hubiplan.info["style"] = {"pattern": "crest"}
    html = seite(client)
    assert 'data-st-pattern="crest"' in html_tag(html)
    assert "--st-muster-deckung:0.05" in html
    assert '--st-muster:url("/' in html
    assert "hubiplan.example" not in re.search(r"<style>.*?</style>", html, re.S).group(0)


def test_muster_ohne_wappen_entfaellt(client, hubiplan):
    hubiplan.info["style"] = {"pattern": "crest_large"}
    hubiplan.info["logo_url"] = None
    html = seite(client)
    assert "data-st-pattern" not in html_tag(html)
    assert "--st-muster" not in html


def test_muster_bleibt_lesbar(client, hubiplan):
    """Kontrast erhöht verlangt 7:1; reicht das auf einer Fläche nicht, fällt das Muster weg."""
    hubiplan.info["style"] = {"pattern": "dots", "pattern_strength": "subtle", "contrast": True}
    hubiplan.info["theme"] = {**hubiplan.info["theme"], "primary": "#3a7d44"}
    html = seite(client)
    assert "data-st-pattern" not in html_tag(html)
    hubiplan.info["style"] = {"pattern": "dots", "pattern_strength": "subtle"}
    hubiplan.info["theme"] = {**hubiplan.info["theme"], "primary": "#14301c"}
    html = seite(client)
    assert 'data-st-pattern="dots"' in html_tag(html)
    assert re.search(r"--st-muster-deckung:0\.0[369]", html)


def test_beispiel_bleibt_unveraendert(client, hubiplan):
    """Ohne Regler kein Muster und keine Filter (Leitplanke L2)."""
    html = seite(client)
    assert "data-st-photos" not in html and "--st-muster" not in html
    assert fake.BASE
