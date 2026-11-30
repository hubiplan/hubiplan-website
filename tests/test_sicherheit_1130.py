"""Sicherheitsprüfung 29.11.2026, kleine Punkte der Webseite (nur erfundene Daten)."""

import urllib.request

from seite import api
from seite.hilfen.anzeige import prozent

from .fake import KEY


def test_prozent_nur_von_null_bis_hundert():
    # WEB-L02: Breite im style-Attribut nie ungeprüft aus den Daten
    assert prozent(42) == 42
    assert prozent("57.9") == 57
    assert prozent(250) == 100
    assert prozent(-3) == 0
    assert prozent("100%;background:url(x)") == 0
    assert prozent(None) == 0


def test_keine_weiterleitungen_zu_hubiplan():
    # WEB-L03: Kopfzeilen (Vorschau, Besucher) nie an eine andere Adresse tragen
    handler = api._OhneWeiterleitung()
    req = urllib.request.Request("http://backend:8000/api/x/", headers={"X-Preview-Session": "abc"})
    assert handler.redirect_request(req, None, 302, "Found", {}, "https://fremd.example/") is None
    assert any(isinstance(h, api._OhneWeiterleitung) for h in api._OPENER.handlers)


def test_kontakt_in_der_vorschau_ueber_die_seite(client, hubiplan):
    # WEB-L01: Vorschau-Schlüssel nicht im HTML, Senden über diese Seite mit dem Cookie
    hubiplan.info["blocks"]["contact"] = True
    client.cookies["vorschau"] = hubiplan.preview_session
    html = client.get("/kontakt/").content.decode()
    assert hubiplan.preview_session not in html
    assert 'data-lokal="/kontakt/senden/"' in html
    r = client.post("/kontakt/senden/", {"name": "Erika Muster"}, content_type="application/json")
    assert r.status_code == 201
    assert r["Cache-Control"] == "private, no-store"
    assert ("POST", f"{api.PREFIX}{KEY}/contact/", hubiplan.preview_session) in hubiplan.calls
    assert client.post("/kontakt/senden/", "[]", content_type="application/json").status_code == 400


def test_kontakt_senden_nur_in_der_vorschau(client, hubiplan):
    hubiplan.info["blocks"]["contact"] = True
    r = client.post("/kontakt/senden/", {"name": "Erika Muster"}, content_type="application/json")
    assert r.status_code == 404
    assert not any(m == "POST" and p.endswith("/contact/") for m, p, _ in hubiplan.calls)
