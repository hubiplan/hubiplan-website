"""Sicherheitsprüfung 01.12.2026, Punkte der Webseite (nur erfundene Daten)."""

import datetime
from pathlib import Path

from django.core.cache import cache, caches
from django.utils import timezone

from seite import api, site

from .fake import KEY

HESTIA = Path(__file__).resolve().parent.parent / "deploy" / "hestia"


def _wettbewerb(hubiplan, final=False):
    hubiplan.info["results_url"] = "x"
    hubiplan.antworten["results/vogelschuss-2026/version/"] = {"version": "v1", "final": final}


def test_stand_in_der_vorschau_nie_zwischenspeichern(client, hubiplan):
    # WEB-M1: Auch der kleine Stand laufender Wettbewerbe bleibt in der Vorschau privat
    _wettbewerb(hubiplan)
    r = client.get("/ergebnisse/vogelschuss-2026/stand/")
    assert r.status_code == 200
    assert r["Cache-Control"] == "no-cache"
    client.cookies["vorschau"] = hubiplan.preview_session
    r = client.get("/ergebnisse/vogelschuss-2026/stand/")
    assert r.status_code == 200
    assert r["Cache-Control"] == "private, no-store"


def test_umleitung_der_nebenadresse_ohne_protokoll():
    # WEB-M2: Keine Umleitung auf Server-Ebene vor „access_log off“
    for name in ("webseite-8111.tpl", "webseite-8111.stpl"):
        lines = (HESTIA / name).read_text().splitlines()
        depth = 0
        for line in lines:
            code = line.split("#")[0]
            if depth == 1:
                assert "return 301" not in code, name
                assert not code.strip().startswith("if "), name
                assert "forcessl" not in code, name
            depth += code.count("{") - code.count("}")
        block = "\n".join(lines)
        vorschau = block[block.index("location ~ ^/vorschau/?$") :]
        vorschau = vorschau[: vorschau.index("location /")]
        assert "access_log off;" in vorschau
        assert "return 301 https://%domain_idn%$request_uri;" in vorschau


def test_erfundenes_cookie_waehlt_keine_andere_webseite(client, hubiplan, settings):
    # WEB-M3: Bei fester Zuordnung zählt die gewählte Webseite nur mit bestätigter Vorschau
    settings.SITE_HOST_OVERRIDE = "www.musterdorf.test"
    hubiplan.hosts["www.zweiter-verein.test"] = hubiplan.hosts["www.musterdorf.test"]
    client.cookies["vorschau"] = "erfunden-aber-formal-gueltig"
    client.cookies["vorschau-seite"] = "www.zweiter-verein.test"
    assert client.get("/").status_code == 200
    geladen = [p for _m, p, _v in hubiplan.calls if p == f"{api.PREFIX}{KEY}/"]
    assert geladen
    seite = site.load(_anfrage(client))
    assert seite.preview is None
    assert site.host_of(_anfrage(client)) == "www.musterdorf.test"


def _anfrage(client):
    from django.test import RequestFactory

    request = RequestFactory().get("/")
    request.COOKIES.update({k: v.value for k, v in client.cookies.items()})
    return request


def test_bestaetigte_vorschau_waehlt_die_webseite(client, hubiplan, settings):
    settings.SITE_HOST_OVERRIDE = "www.musterdorf.test"
    hubiplan.hosts["www.zweiter-verein.test"] = hubiplan.hosts["www.musterdorf.test"]
    client.cookies["vorschau"] = hubiplan.preview_session
    client.cookies["vorschau-seite"] = "www.zweiter-verein.test"
    assert site.host_of(_anfrage(client)) == "www.zweiter-verein.test"


def test_pruefzaehler_getrennt_und_je_netz(client, hubiplan, monkeypatch):
    # WEB-M4: Zähler liegen nicht im Zwischenspeicher der Daten; IPv6 zählt je /64
    monkeypatch.setattr(site, "PREVIEW_CHECKS_PER_MINUTE", 2)
    assert site._netz("2001:db8:1:2:aaaa::1") == site._netz("2001:db8:1:2:bbbb::2")
    assert site._netz("2001:db8:1:3::1") != site._netz("2001:db8:1:2::1")
    assert site._netz("192.0.2.7") == "192.0.2.7"
    for i in range(4):
        client.cookies["vorschau"] = f"erfunden-{i:04d}-abcdef"
        client.get("/", REMOTE_ADDR=f"2001:db8:1:2::{i + 1}")
    netz = site._netz("2001:db8:1:2::1")
    assert caches["zaehler"].get("vorschau-pruefen:" + netz) >= 3
    assert cache.get("vorschau-pruefen:" + netz) is None


def test_termine_nur_mit_bekannter_einheit(client, hubiplan):
    # WEB-M4: Frei erfundene Einheiten fragen HUBIplan nicht eigens ab
    assert client.get("/termine/?einheit=gibt-es-nicht").status_code == 200
    assert not any("einheit=gibt-es-nicht" in p for _m, p, _v in hubiplan.calls)
    assert client.get("/termine/?einheit=jaeger").status_code == 200
    assert any("einheit=jaeger" in p for _m, p, _v in hubiplan.calls)


def test_belegung_nur_im_ueberschaubaren_zeitraum(client, hubiplan):
    # WEB-M4, WEB-M6: Daten am Rand des Kalenders ergeben die laufende Woche, keinen Fehler
    hubiplan.info["blocks"]["bookings"] = True
    heute = timezone.localdate()
    montag = heute - datetime.timedelta(days=heute.weekday())
    hubiplan.antworten[f"bookings/?start={montag.isoformat()}"] = {"items": [], "occurrences": []}
    for wert in ("9999-12-31", "0001-01-01", "2199-06-01"):
        assert client.get(f"/belegung/?ab={wert}").status_code == 200
    starts = {p.split("start=")[1] for _m, p, _v in hubiplan.calls if "bookings/?start=" in p}
    assert starts == {montag.isoformat()}
