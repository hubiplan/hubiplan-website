"""Passende ``sizes`` für Kopfbild und Karussell, kleines Fußwappen (Leistung 14.12.2026).
Alle Daten erfunden."""

import re

from django.core.cache import cache

from seite.hilfen.bilder import INHALTSBREITE, kopfbildbreite

from . import fake


def seite(client, pfad="/") -> str:
    cache.clear()
    return client.get(pfad).content.decode()


def bild(key: str, width=2000, height=1000) -> dict:
    return {
        "key": key,
        "url": f"{fake.BASE}images/{key}/",
        "small_url": f"{fake.BASE}images/{key}/?size=small",
        "width": width,
        "height": height,
        "caption": "",
        "alt": f"Bild {key}",
    }


def sizes_der_bilder(html, key) -> set[str]:
    return set(re.findall(rf'<img src="/medien/a/images/{key}\d*/"[^>]*sizes="([^"]+)"', html))


def galerie(hubiplan, n=3, **abschnitt):
    hubiplan.info["greeting"] = {
        "title": "Willkommen",
        "text": "Hallo",
        "image": bild("titel") if n == 1 else None,
        "gallery": [bild(f"fest{i}") for i in range(n)] if n > 1 else [],
    }
    hubiplan.info["home_layout"] = [
        {
            "bg": "none",
            "width": "content",
            "column": "main",
            "key": "carousel",
            "kind": "carousel",
            **abschnitt,
        },
    ]


def test_kopfbild_nur_so_breit_wie_angezeigt(client, hubiplan):
    hubiplan.info["header_image"] = bild("banner", 2400, 720)
    html = seite(client)
    kopf = re.search(r'<header class="kopf"[^>]*>(.*?)</header>', html, re.S).group(1)
    # 10rem hoch → 160 px × 2400/720 = 534 px breit (vorher 100vw: größte Fassung)
    assert 'sizes="(max-width: 534px) 100vw, 534px"' in kopf
    assert "800w" in kopf


def test_kopfbild_ohne_masse_wie_bisher():
    assert kopfbildbreite({"url": "x"}) == "100vw"
    assert kopfbildbreite(None) == "100vw"


def test_karussell_in_inhaltsbreite(client, hubiplan):
    galerie(hubiplan)
    assert sizes_der_bilder(seite(client), "fest") == {INHALTSBREITE}


def test_titelbild_in_inhaltsbreite(client, hubiplan):
    galerie(hubiplan, n=1)
    assert sizes_der_bilder(seite(client), "titel") == {INHALTSBREITE}


def test_randlos_bleibt_ganze_breite(client, hubiplan):
    galerie(hubiplan)
    hubiplan.info["style"] = {"hero_width": "full"}
    assert sizes_der_bilder(seite(client), "fest") == {"100vw"}


def test_abschnitt_in_voller_breite_bleibt_ganze_breite(client, hubiplan):
    galerie(hubiplan, width="full")
    assert sizes_der_bilder(seite(client), "fest") == {"100vw"}


def test_buehnen_design_bleibt_ganze_breite(client, hubiplan):
    galerie(hubiplan)
    hubiplan.info["design"] = "stage"
    assert sizes_der_bilder(seite(client), "fest") == {"100vw"}
