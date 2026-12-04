"""Abschnitte nebeneinander (Konzept webseite-individueller W11). Alle Daten erfunden."""

import re

from django.core.cache import cache

from seite.views.aufbau import flat, rows


def eintrag(key, **extra):
    return {"key": key, "kind": "text", "column": "main", "klassen": [], "stil": "", **extra}


def test_reihen_bilden():
    a = eintrag("a", split="wide_first", klassen=["abschnitt-text"])
    b = eintrag("b", beside=True)
    c = eintrag("c")
    out = rows([a, b, c])
    assert [e["kind"] for e in out] == ["reihe", "text"]
    assert out[0]["klassen"] == ["reihe", "reihe-2", "teilung-2-1"]
    assert out[0]["reihe"][0]["klassen"] == []
    assert [e["key"] for e in flat(out)] == ["a", "b", "c"]


def test_hoechstens_drei_und_gleiche_spalte():
    out = rows([eintrag(k, beside=k != "a", split="wide_last") for k in "abcd"])
    assert out[0]["klassen"] == ["reihe", "reihe-3"]
    assert [e.get("key") for e in out[1:]] == ["d"]
    out = rows([eintrag("a"), eintrag("b", beside=True, column="side")])
    assert [e["kind"] for e in out] == ["text", "text"]
    assert rows([eintrag("a", beside=True)])[0]["kind"] == "text"


def test_startseite_zeigt_reihe(client, hubiplan):
    hubiplan.info["home_layout"] = [
        {
            "key": "c:a",
            "kind": "text",
            "title": "Links",
            "text": "Erfunden.",
            "bg": "none",
            "width": "content",
            "column": "main",
            "split": "wide_last",
        },
        {
            "key": "c:b",
            "kind": "text",
            "title": "Rechts",
            "text": "Erfunden.",
            "bg": "none",
            "width": "full",
            "column": "main",
            "beside": True,
        },
    ]
    cache.clear()
    html = client.get("/").content.decode()
    reihe = re.search(
        r'<div class="reihe reihe-2 teilung-1-2">(.*?)</div>\s*(?:<section|</main)', html, re.S
    )
    assert reihe and "Links" in reihe.group(1) and "Rechts" in reihe.group(1)
    assert "abschnitt-voll" not in reihe.group(1)
