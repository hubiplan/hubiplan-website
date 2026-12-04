"""Vorabladen eigener Seiten über die Kopfzeile Speculation-Rules (Messung 04.12.2026)."""

import json


def test_seiten_verweisen_auf_regeln(client, hubiplan):
    r = client.get("/")
    assert r.status_code == 200
    assert r["Speculation-Rules"] == '"/vorabladen.json"'
    # Die CSP bleibt, wie sie war: keine Skripte in der Seite
    assert "script-src 'self';" in r["Content-Security-Policy"]
    assert "inline-speculation-rules" not in r["Content-Security-Policy"]


def test_regeln_nur_eigene_seiten_und_nur_prefetch(client, hubiplan):
    r = client.get("/vorabladen.json")
    assert r.status_code == 200
    assert r["Content-Type"] == "application/speculationrules+json"
    regeln = json.loads(r.content)
    assert set(regeln) == {"prefetch"}
    (regel,) = regeln["prefetch"]
    assert regel["eagerness"] == "moderate"
    bedingungen = regel["where"]["and"]
    assert {"href_matches": "/*"} in bedingungen
    ausgenommen = bedingungen[1]["not"]["href_matches"]
    # …/vorschau/ende/ beendet die Vorschau: nie vorab abrufen
    assert "/vorschau*" in ausgenommen and "/medien/*" in ausgenommen


def test_nicht_in_der_vorschau(client, hubiplan):
    client.cookies["vorschau"] = hubiplan.preview_session
    r = client.get("/")
    assert r.status_code == 200
    assert "Speculation-Rules" not in r


def test_nicht_bei_bildern_und_fehlern(client, hubiplan):
    assert "Speculation-Rules" not in client.get("/gibt-es-nicht/")
    assert "Speculation-Rules" not in client.get("/robots.txt")
