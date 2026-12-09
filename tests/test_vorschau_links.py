"""Links aus der Vorschau im Rahmen von HUBIplan (Ralf 09.12.2026).

Die Vorschau steht in HUBIplan in einem Rahmen. „Antrag ausfüllen“ führt in den
Mitgliederbereich, der sich nicht einrahmen lässt; im Rahmen kam nur „Verbindung verweigert“.
Links außerhalb der Webseite öffnen in der Vorschau deshalb in einem neuen Tab.
"""

import re
from pathlib import Path

from django.core.cache import cache

STATIC = Path(__file__).resolve().parents[1] / "seite" / "static" / "seite"


def _html(client) -> str:
    cache.clear()
    return client.get("/").content.decode()


def test_nur_in_der_vorschau(client, hubiplan):
    assert "rahmen-links.js" not in _html(client)
    assert client.get("/vorschau/?schluessel=gut").status_code == 302
    html = _html(client)
    tag = re.search(r'<script src="[^"]*rahmen-links\.js"[^>]*>', html)
    assert tag, "rahmen-links.js fehlt in der Vorschau"
    # Die Webseite kennt ihren eigenen Pfad; alles darunter bleibt im Rahmen
    assert 'data-basis="/"' in tag.group(0)


def test_skript_oeffnet_nur_fremde_ziele_neu():
    js = (STATIC / "rahmen-links.js").read_text()
    # Nur im Rahmen, nie auf der freien Webseite
    assert "if (window.parent === window) return" in js
    # Neuer Tab statt Wegnavigieren des Rahmens (die Vorschau erlaubt Pop-ups, keine Top-Navigation)
    assert "'_blank'" in js and "noopener" in js and "_top" not in js
    # Eigene target-/download-Angaben bleiben, nur http(s)
    assert "hasAttribute('target')" in js and "hasAttribute('download')" in js
    assert "url.protocol !== 'http:'" in js
