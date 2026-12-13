"""Sicherheitsprüfung 13.12.2026, M-11: Kontaktformular der Vorschau nur als JSON von dieser
Seite (nur erfundene Daten)."""

import pytest


@pytest.fixture
def vorschau(client, hubiplan):
    hubiplan.info["blocks"]["contact"] = True
    client.cookies["vorschau"] = hubiplan.preview_session
    return client


def test_text_plain_von_fremder_seite_abgelehnt(vorschau, hubiplan):
    r = vorschau.post("/kontakt/senden/", '{"name": "Erika Muster"}', content_type="text/plain")
    assert r.status_code == 403
    assert not any(m == "POST" and p.endswith("/contact/") for m, p, _ in hubiplan.calls)


@pytest.mark.parametrize(
    ("kopf", "erwartet"),
    [
        ({"HTTP_SEC_FETCH_SITE": "same-site"}, 403),
        ({"HTTP_SEC_FETCH_SITE": "cross-site"}, 403),
        ({"HTTP_SEC_FETCH_SITE": "same-origin"}, 201),
        ({"HTTP_ORIGIN": "https://nachbar.example.org"}, 403),
        ({"HTTP_ORIGIN": "http://testserver"}, 201),
    ],
)
def test_nur_von_dieser_seite(vorschau, kopf, erwartet):
    r = vorschau.post(
        "/kontakt/senden/", {"name": "Erika Muster"}, content_type="application/json", **kopf
    )
    assert r.status_code == erwartet
