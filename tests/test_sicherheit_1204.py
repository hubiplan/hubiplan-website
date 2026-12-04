"""Sicherheitsprüfung 04.12.2026, WEB-M1: Zufallsadressen verdrängen keine gültigen Stände,
Hintergrundabrufe und Sperren sind begrenzt. Erfundene Daten."""

from __future__ import annotations

import threading

import pytest
from django.core.cache import cache, caches

from seite import api
from tests.fake import KEY


def test_404_liegt_nur_kurz_und_getrennt(hubiplan):
    with pytest.raises(api.NotFound):
        api.get(KEY, "pages/gibt-es-nicht-zufall/")
    ck = api._key("get", f"{api.PREFIX}{KEY}/pages/gibt-es-nicht-zufall/", "")
    assert cache.get(ck) is None
    assert caches["kurz"].get(ck) is not None
    # Zweiter Abruf aus dem kurzen Zwischenspeicher, ohne HUBIplan zu fragen
    vorher = len(hubiplan.calls)
    with pytest.raises(api.NotFound):
        api.get(KEY, "pages/gibt-es-nicht-zufall/")
    assert len(hubiplan.calls) == vorher


def test_unbekannter_hostname_liegt_nur_kurz(hubiplan):
    with pytest.raises(api.NotFound):
        api.resolve("unbekannt.example.org")
    ck = api._key("resolve", "unbekannt.example.org")
    assert cache.get(ck) is None and caches["kurz"].get(ck) == ""


def test_sperren_feste_tabelle():
    assert api._lock_for("a") is api._lock_for("a")
    sperren = {id(api._lock_for(f"schluessel-{n}")) for n in range(5000)}
    assert len(sperren) <= api._LOCK_STRIPES


def test_hintergrundabrufe_begrenzt(hubiplan, monkeypatch, settings):
    settings.REFRESH_IN_BACKGROUND = True
    jetzt = [1000.0]
    monkeypatch.setattr(api.time, "time", lambda: jetzt[0])
    api.get(KEY)
    jetzt[0] += settings.CACHE_SECONDS + 1
    gestartet = []
    monkeypatch.setattr(
        api.threading, "Thread", lambda *a, **kw: gestartet.append(1) or threading.Thread()
    )
    slots = threading.BoundedSemaphore(1)
    slots.acquire()  # alle Plätze belegt
    monkeypatch.setattr(api, "_refresh_slots", slots)
    # Letzter Stand sofort, aber kein weiterer Thread
    assert api.get(KEY)["name"] == hubiplan.info["name"]
    assert gestartet == []
    assert not api._lock_for(api._key("get", f"{api.PREFIX}{KEY}/", "")).locked()


@pytest.mark.parametrize(
    "ziel", ["HTTPS://example.org/", "//example.org/x", "mailto:a@example.org"]
)
def test_markdown_links_nach_aussen_ohne_opener(ziel):
    from seite import markdown

    assert 'rel="noopener noreferrer"' in markdown.render(f"[x]({ziel})")
