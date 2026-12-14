"""Vorschau aus HUBIplan: betreten, Design wählen, beenden."""

from __future__ import annotations

import datetime

from django.conf import settings
from django.http import (
    HttpResponseForbidden,
    HttpResponseRedirect,
)
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.translation import gettext as _
from django.views.decorators.http import require_http_methods, require_POST

from .. import api, designpaket
from ..herkunft import hubiplan_origins, same_origin
from ..site import (
    DESIGN_COOKIE,
    DESIGNS,
    PREVIEW_COOKIE,
    SITE_COOKIE,
    chosen_host,
    host_of,
    load,
)
from .rahmen import error_page

# Letzte Prüfung der Vorlage nach WCAG 2.2 AA (UX-Audit 16./17.11.2026). Bei der nächsten Prüfung
# hier nachziehen; die Seite „Barrierefreiheit“ nennt das Datum.
VORLAGE_GEPRUEFT = datetime.date(2026, 11, 17)


# --- Vorschau ---

# Fehler beim Tausch über die alte Adresse (?schluessel=…): Die Weiterleitung nennt nur die Art
FEHLER = {
    "unvollstaendig": 400,
    "unbekannt": 404,
    "nicht-erreichbar": 503,
    "ungueltig": 403,
}


@require_http_methods(["GET", "HEAD", "POST"])
def preview(request):
    """Vorschau-Schlüssel aus HUBIplan gegen ein Vorschau-Cookie tauschen.

    Richtig ist ein Formular (POST) von HUBIplan mit dem Feld ``schluessel`` (dazu wahlweise
    ``seite`` und ``design``): Der Schlüssel steht so in keiner Adresse, keinem Verlauf und
    keinem Referer (Sicherheitsprüfung 13.12.2026, Niedrig 14). Die alte Adresse
    ``…/vorschau?schluessel=…`` gilt im Übergang weiter; sie leitet sofort auf eine Adresse
    ohne Schlüssel weiter.

    Keine Antwort darf zwischengespeichert werden, auch die Fehlerseiten nicht (Sicherheitsprüfung
    29.11.2026, WEB-M04).
    """
    if request.method == "POST":
        response = _exchange(request, request.POST, check_origin=True)
    elif "schluessel" in request.GET:
        response = _exchange(request, request.GET, check_origin=False)
        if response.status_code != 303:
            # Auch Fehler nur als Weiterleitung: Die Fehlerseite trüge sonst den Schlüssel in
            # der Adresse
            fehler = {v: k for k, v in FEHLER.items()}.get(response.status_code, "ungueltig")
            response = HttpResponseRedirect(reverse("vorschau") + f"?fehler={fehler}", status=303)
        response["Referrer-Policy"] = "no-referrer"
    else:
        response = _error(request, request.GET.get("fehler", ""))
    response["Cache-Control"] = "private, no-store"
    return response


def _error(request, fehler: str):
    if fehler == "unbekannt":
        return error_page(request, 404, _("Seite nicht gefunden"), "")
    if fehler == "nicht-erreichbar":
        return error_page(
            request, 503, _("Gerade nicht erreichbar"), _("Bitte später erneut versuchen.")
        )
    if fehler == "ungueltig":
        return error_page(
            request,
            403,
            _("Vorschau nicht möglich"),
            _(
                "Der Vorschau-Link ist ungültig oder abgelaufen. "
                "Bitte in HUBIplan einen neuen öffnen."
            ),
        )
    return error_page(request, 400, _("Vorschau"), _("Der Vorschau-Link ist unvollständig."))


def _exchange(request, fields, *, check_origin: bool):
    """Schlüssel tauschen; Erfolg: 303 auf die Startseite mit Cookies, sonst eine Fehlerseite."""
    token = fields.get("schluessel", "")
    if not token or len(token) > 500:
        return _error(request, "unvollstaendig")
    # Formular nur von HUBIplan oder von dieser Seite. Die Vereinsadressen der Einheit, über
    # die HUBIplan auch erreichbar ist (Issue #729), nennt HUBIplan erst mit dem Tausch.
    known = not check_origin or same_origin(request, hubiplan_origins())
    # Testserver mit fester Zuordnung: der Vorschau-Link nennt die Webseite (seite=…)
    chosen = chosen_host(fields.get("seite"))
    try:
        key = api.resolve(chosen or settings.SITE_HOST_OVERRIDE or _host(request))
        res = api.post(key, "preview/", {"token": token})
    except api.NotFound:
        return _error(request, "unbekannt")
    except api.Unavailable:
        return _error(request, "nicht-erreichbar")
    if res.status != 200:
        return _error(request, "ungueltig")
    data = res.json()
    frames = data.get("frame_origins") or []
    if not known and not same_origin(request, [*hubiplan_origins(), *frames]):
        return _error(request, "ungueltig")
    # Weiterleitung im Rahmen: auch über die Vereinsadresse der Einheit (Issue #729)
    request.vorschau_rahmen = frames
    response = HttpResponseRedirect(reverse("start"), status=303)
    # Anderes Design nur ansehen (Webseite › Gestaltung › „Vorschau ansehen“)
    _set_design_cookie(response, fields.get("design", ""))
    until = parse_datetime(data.get("until") or "")
    max_age = 8 * 3600
    if until is not None:
        max_age = max(60, min(max_age, int((until - timezone.now()).total_seconds())))
    response.set_cookie(
        PREVIEW_COOKIE,
        data["session"],
        max_age=max_age,
        secure=settings.PREVIEW_COOKIE_SECURE,
        httponly=True,
        samesite="Lax",
        path=settings.BASE_PATH + "/" if settings.BASE_PATH else "/",
    )
    path = settings.BASE_PATH + "/" if settings.BASE_PATH else "/"
    if chosen:
        response.set_cookie(
            SITE_COOKIE,
            chosen,
            max_age=max_age,
            secure=settings.PREVIEW_COOKIE_SECURE,
            httponly=True,
            samesite="Lax",
            path=path,
        )
    else:
        response.delete_cookie(SITE_COOKIE, path=path, samesite="Lax")
    return response


def _set_design_cookie(response, design: str) -> None:
    path = settings.BASE_PATH + "/" if settings.BASE_PATH else "/"
    # Standarddesign oder Paket (ob es freigegeben ist, prüft die Seite beim Zeichnen)
    if design in DESIGNS or designpaket.KEY.match(design or ""):
        response.set_cookie(
            DESIGN_COOKIE,
            design,
            max_age=8 * 3600,
            secure=settings.PREVIEW_COOKIE_SECURE,
            httponly=True,
            samesite="Lax",
            path=path,
        )
    else:
        response.delete_cookie(DESIGN_COOKIE, path=path, samesite="Lax")


# Unterseiten, die die Vorschau in HUBIplan direkt zeigen kann (Stilregler mit Wirkung dort)
PREVIEW_TARGETS = {"unterseite": "impressum", "termine": "termine"}


@require_http_methods(["GET", "HEAD", "POST"])
def preview_design(request):
    """In der Vorschau ein anderes Design zeigen (``design``) oder zurück zum gewählten.

    ``ziel`` führt danach auf eine feste Unterseite statt auf die Startseite (HUBIplan zeigt
    so die Stelle, die ein Stilregler ändert, Ralf 14.11.2026); nur Namen aus PREVIEW_TARGETS.

    Das Cookie ändert nur ein POST von dieser Seite oder von HUBIplan (Sicherheitsprüfung
    13.12.2026, Niedrig 14). GET leitet nur auf das Ziel weiter und ändert nichts; so bleibt
    das Neuladen der Vorschau in HUBIplan (``…/vorschau/design/?neu=…&ziel=…``) eine reine
    Weiterleitung."""
    fields = request.POST if request.method == "POST" else request.GET
    target = PREVIEW_TARGETS.get(fields.get("ziel", ""), "start")
    response = HttpResponseRedirect(reverse(target), status=303)
    if request.method == "POST":
        if not _from_preview_origin(request):
            return _forbidden()
        _set_design_cookie(response, fields.get("design", ""))
    response["Cache-Control"] = "private, no-store"
    return response


def _from_preview_origin(request) -> bool:
    """Von dieser Seite, von HUBIplan oder von einer Vereinsadresse der Einheit, die HUBIplan
    mit der Vorschau nennt (Issue #729; dafür einmal die Grunddaten mit der Vorschau)."""
    if same_origin(request, hubiplan_origins()):
        return True
    if not request.headers.get("Origin") or not request.COOKIES.get(PREVIEW_COOKIE):
        return False
    try:
        load(request)
    except (api.NotFound, api.Unavailable):
        return False
    frames = getattr(request, "vorschau_rahmen", None) or []
    return bool(frames) and same_origin(request, frames)


def _forbidden():
    response = HttpResponseForbidden("", content_type="text/plain")
    response["Cache-Control"] = "private, no-store"
    return response


@require_POST
def preview_end(request):
    """Vorschau beenden (UX-Audit 31.10. R03): Cookie unter allen Pfaden löschen, unter
    denen es je gesetzt wurde, und den Abschluss sichtbar melden.

    Nur als POST von dieser Seite (Knopf „Vorschau beenden“; Sicherheitsprüfung 13.12.2026,
    Niedrig 14)."""
    if not same_origin(request):
        return _forbidden()
    response = HttpResponseRedirect(reverse("start") + "?vorschau=beendet", status=303)
    _set_design_cookie(response, "")
    main = settings.BASE_PATH + "/" if settings.BASE_PATH else "/"
    response.delete_cookie(PREVIEW_COOKIE, path=main, samesite="Lax")
    response.delete_cookie(SITE_COOKIE, path=main, samesite="Lax")
    if main != "/":
        # Ein früher unter „/“ gesetztes Cookie ebenfalls löschen (zweiter Set-Cookie-Kopf;
        # response.cookies kennt je Name nur einen Eintrag)
        # Mit denselben Merkmalen wie beim Setzen (Sicherheitsprüfung 06.12.2026, L-07)
        response["Set-Cookie"] = (
            f"{PREVIEW_COOKIE}=; expires=Thu, 01 Jan 1970 00:00:00 GMT; Max-Age=0; Path=/; "
            "HttpOnly; SameSite=Lax" + ("; Secure" if settings.PREVIEW_COOKIE_SECURE else "")
        )
    response["Cache-Control"] = "private, no-store"
    return response


def _host(request) -> str:
    return host_of(request)
