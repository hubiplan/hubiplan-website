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


# --- Niedrig 14: Vorschau-Schlüssel per Formular, Cookies nur per POST, /medien/m/ je Webseite ---

HUBIPLAN = {"HTTP_ORIGIN": "https://hubiplan.example", "HTTP_SEC_FETCH_SITE": "same-site"}
FREMD = {"HTTP_ORIGIN": "https://nachbar.example.org", "HTTP_SEC_FETCH_SITE": "same-site"}
EIGEN = {"HTTP_SEC_FETCH_SITE": "same-origin"}


def test_vorschau_per_formular_aus_hubiplan(client, hubiplan):
    r = client.post("/vorschau/", {"schluessel": "gut", "design": "stage"}, **HUBIPLAN)
    assert r.status_code == 303
    assert r["Location"] == "/"
    assert r.cookies["vorschau"].value == hubiplan.preview_session
    assert r.cookies["vorschau-design"].value == "stage"
    assert r["Cache-Control"] == "private, no-store"
    assert client.get("/vorstand/").status_code == 200


def test_vorschau_per_formular_ohne_schraegstrich(client, hubiplan):
    r = client.post("/vorschau", {"schluessel": "gut"}, **HUBIPLAN)
    assert r.status_code == 303 and r.cookies["vorschau"].value == hubiplan.preview_session


def test_vorschau_formular_von_fremder_seite_abgelehnt(client, hubiplan):
    r = client.post("/vorschau/", {"schluessel": "gut"}, **FREMD)
    assert r.status_code == 403
    assert "vorschau" not in r.cookies
    r = client.post(
        "/vorschau/", {"schluessel": "gut"}, HTTP_ORIGIN="null", HTTP_SEC_FETCH_SITE="cross-site"
    )
    assert r.status_code == 403 and "vorschau" not in r.cookies


def test_vorschau_formular_ueber_vereinsadresse(client, hubiplan):
    """Issue #729: HUBIplan über die Vereinsadresse der Einheit; die nennt HUBIplan erst beim
    Tausch."""
    hubiplan.frame_origins = ["https://verein.musterkapelle.example"]
    r = client.post(
        "/vorschau/",
        {"schluessel": "gut"},
        HTTP_ORIGIN="https://verein.musterkapelle.example",
        HTTP_SEC_FETCH_SITE="cross-site",
    )
    assert r.status_code == 303 and r.cookies["vorschau"].value == hubiplan.preview_session


def test_vorschau_formular_ohne_schluessel(client, hubiplan):
    r = client.post("/vorschau/", {}, **HUBIPLAN)
    assert r.status_code == 400
    assert not hubiplan.posts


def test_alte_vorschau_adresse_leitet_ohne_schluessel_weiter(client, hubiplan):
    r = client.get("/vorschau?schluessel=gut&seite=x")
    assert r.status_code == 303
    assert r["Location"] == "/"
    assert "schluessel" not in r["Location"]
    assert r["Referrer-Policy"] == "no-referrer"
    assert r.cookies["vorschau"].value == hubiplan.preview_session
    for schluessel in ("falsch", ""):
        r = client.get(f"/vorschau/?schluessel={schluessel}")
        assert r.status_code == 303
        assert "schluessel" not in r["Location"]
        assert r["Referrer-Policy"] == "no-referrer"


def test_vorschau_beenden_nur_per_post(client, hubiplan):
    client.cookies["vorschau"] = hubiplan.preview_session
    assert client.get("/vorschau/ende/").status_code == 405
    r = client.post("/vorschau/ende/", **FREMD)
    assert r.status_code == 403 and "vorschau" not in r.cookies
    r = client.post("/vorschau/ende/", **HUBIPLAN)
    assert r.status_code == 403  # Beenden nur von der Seite selbst
    r = client.post("/vorschau/ende/", **EIGEN)
    assert r.status_code == 303 and r.cookies["vorschau"].value == ""


def test_vorschau_beenden_als_knopf(client, hubiplan):
    client.cookies["vorschau"] = hubiplan.preview_session
    html = client.get("/").content.decode()
    assert '<form method="post" action="/vorschau/ende/"><button type="submit">' in html
    assert 'href="/vorschau/ende/"' not in html


def test_design_der_vorschau_nur_per_post(client, hubiplan):
    client.cookies["vorschau"] = hubiplan.preview_session
    # GET leitet nur weiter (Neuladen der Vorschau in HUBIplan) und ändert nichts
    r = client.get("/vorschau/design/?design=stage&ziel=unterseite&neu=3")
    assert r.status_code == 303 and r["Location"] == "/impressum/"
    assert "vorschau-design" not in r.cookies
    r = client.post("/vorschau/design/", {"design": "stage"}, **FREMD)
    assert r.status_code == 403 and "vorschau-design" not in r.cookies
    r = client.post("/vorschau/design/", {"design": "stage", "ziel": "termine"}, **HUBIPLAN)
    assert r.status_code == 303 and r["Location"] == "/termine/"
    assert r.cookies["vorschau-design"].value == "stage"
    r = client.post("/vorschau/design/", {}, **EIGEN)
    assert r.cookies["vorschau-design"].value == ""


def test_design_der_vorschau_ueber_vereinsadresse(client, hubiplan):
    hubiplan.frame_origins = ["https://verein.musterkapelle.example"]
    kopf = {
        "HTTP_ORIGIN": "https://verein.musterkapelle.example",
        "HTTP_SEC_FETCH_SITE": "cross-site",
    }
    r = client.post("/vorschau/design/", {"design": "stage"}, **kopf)
    assert r.status_code == 403  # ohne Vorschau kennt die Seite die Adresse nicht
    client.cookies["vorschau"] = hubiplan.preview_session
    r = client.post("/vorschau/design/", {"design": "stage"}, **kopf)
    assert r.status_code == 303 and r.cookies["vorschau-design"].value == "stage"


def test_medien_nur_von_dieser_webseite(client, hubiplan):
    # Ein Logo, das diese Webseite nirgends zeigt (z. B. das eines anderen Vereins)
    assert client.get("/medien/m/logos/vereine/7-20261201120000.png").status_code == 404
    # Das Wappen nennen die Grunddaten
    assert client.get("/medien/m/logos/wappen.png").status_code == 200
    # Homepage-Bild einer Einheit (steht nur unter units/<slug>/): erst, nachdem die Seite der
    # Einheit es gezeigt hat
    bild = "homepages/5-20261201120000.jpg"
    assert client.get(f"/medien/m/{bild}").status_code == 404
    hubiplan.info["units"][0]["homepage"] = "https://www.jaegerzug.example"
    hubiplan.info["units"][0]["homepage_image"] = f"https://hubiplan.example/media/{bild}"
    assert f"/medien/m/{bild}" in client.get("/zuege/jaeger/").content.decode()
    assert client.get(f"/medien/m/{bild}").status_code == 200


def test_medien_in_der_wartung_nur_die_der_wartungsseite(client, hubiplan):
    from .fake import ausgegeben

    logo = "logos/abteilungen/9-20261201120000.png"
    ausgegeben(logo)
    assert client.get(f"/medien/m/{logo}").status_code == 200
    hubiplan.maintenance = True
    cache_leeren()
    assert client.get(f"/medien/m/{logo}").status_code == 404
    assert client.get("/medien/m/logos/wappen.png").status_code == 200
    # Mit Vorschau wie die Seiten: alles, was die Webseite zeigt
    client.cookies["vorschau"] = hubiplan.preview_session
    assert client.get(f"/medien/m/{logo}").status_code == 200


def test_medien_aus_der_vorschau_nicht_oeffentlich(client, hubiplan):
    logo = "logos/abteilungen/9-20261201120000.png"
    hubiplan.info["units"][0]["logo_url"] = f"https://hubiplan.example/media/{logo}"
    client.cookies["vorschau"] = hubiplan.preview_session
    client.get("/zuege/")
    assert client.get(f"/medien/m/{logo}").status_code == 200
    client.cookies.pop("vorschau")
    hubiplan.info["units"][0]["logo_url"] = None
    cache_leeren()
    assert client.get(f"/medien/m/{logo}").status_code == 404


def cache_leeren():
    from django.core.cache import cache, caches

    cache.clear()
    caches["kurz"].clear()
