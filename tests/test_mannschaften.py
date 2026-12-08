"""Abschnitte „Mannschaft“ und „Spiele am Wochenende“ aus dem Spielbetrieb in HUBIplan.
Alle Daten erfunden."""

import pytest

from .test_abschnitte import layout, text


def _spiel(**extra):
    return {
        "team": "D-Jugend",
        "title": "SV Musterstadt – TV Beispielhausen",
        "opponent": "TV Beispielhausen",
        "venue": "home",
        "venue_label": "Heimspiel",
        "kind_label": "",
        "starts_at": "2099-03-07T15:00:00+01:00",
        "location": "Sportplatz Musterstadt",
        "cancelled": False,
        "result": "",
        "outcome": "",
        **extra,
    }


def test_mannschaft_und_wochenende(client, hubiplan):
    hubiplan.info["home_layout"] = layout(
        {
            "key": "c:m",
            "kind": "team",
            "title": "Unsere D-Jugend",
            "team": {
                "name": "D-Jugend",
                "sport": "Fußball",
                "league": "Kreisliga A",
                "age_group": "U13",
                "trainings": [
                    {
                        "name": "Training D",
                        "weekday": 1,
                        "starts_at": "17:00",
                        "ends_at": "18:30",
                        "location": "Kunstrasen",
                    },
                ],
                "upcoming": [_spiel()],
                "last": [
                    _spiel(
                        title="FC Altdorf – SV Musterstadt",
                        starts_at="2099-02-28T15:00:00+01:00",
                        result="1:3",
                        outcome="win",
                    )
                ],
            },
        },
        {
            "key": "c:w",
            "kind": "matches",
            "title": "",
            "from": "2099-03-06",
            "to": "2099-03-08",
            "matches": [_spiel(cancelled=True), _spiel(team="1. Herren", result="2:2")],
        },
    )
    html = text(client.get("/"))
    assert "Unsere D-Jugend" in html and "Kreisliga A · U13" in html
    assert "Dienstag" in html and "17:00–18:30" in html and "Kunstrasen" in html
    assert "Nächste Spiele" in html and "Letzte Ergebnisse" in html
    assert 'class="spiel-ergebnis spiel-sieg">1:3<' in html
    assert "Spiele am Wochenende" in html
    assert "<strong>1. Herren</strong>" in html and "spiel-abgesagt" in html


@pytest.mark.falsche_daten
def test_kaputte_angaben_fallen_weg(client, hubiplan):
    hubiplan.info["home_layout"] = layout(
        {"key": "c:w", "kind": "matches", "title": "Am Wochenende", "matches": []},
        {"key": "c:m", "kind": "team", "title": "Kaputt", "team": None},
        {
            "key": "c:n",
            "kind": "team",
            "title": "Heil",
            "team": {
                "name": "Heil",
                "trainings": [{"weekday": 9, "starts_at": "x"}, "x"],
                "upcoming": [{"title": "ohne Anpfiff"}, None],
                "last": "x",
            },
        },
    )
    html = text(client.get("/"))
    assert "Am Wochenende" not in html and "Kaputt" not in html
    assert "Heil" in html and "ohne Anpfiff" not in html and "Training</h3>" not in html
