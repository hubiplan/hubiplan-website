"""Woher kommt eine Anfrage, die etwas ändert (Cookies setzen oder löschen, Formular senden)?

Gemeinsame Prüfung für das Kontaktformular der Vorschau und die Vorschau-Adressen
(Sicherheitsprüfung 13.12.2026, M-11 und Niedrig 14): Ein Formular von einer fremden Seite,
auch von einer Nachbar-Subdomain (die Vorschau-Cookies sind nur „Lax“), ändert nichts.
"""

from __future__ import annotations

from collections.abc import Iterable
from urllib.parse import urlsplit

from django.conf import settings

from .middleware import clean_origin


def hubiplan_origins() -> list[str]:
    """Feste Adressen von HUBIplan: öffentliche Adresse und HUBIPLAN_EXTRA_ORIGINS."""
    result = []
    for value in (settings.HUBIPLAN_PUBLIC_URL, *settings.HUBIPLAN_EXTRA_ORIGINS):
        parts = urlsplit(value or "")
        origin = clean_origin(f"{parts.scheme}://{parts.netloc}") if parts.netloc else ""
        if origin and origin not in result:
            result.append(origin)
    return result


def same_origin(request, allowed: Iterable[str] = ()) -> bool:
    """Kommt die Anfrage von dieser Seite selbst oder von einer der Adressen ``allowed``?

    ``Sec-Fetch-Site: same-origin`` genügt. Sonst entscheidet ``Origin``: dieselbe Adresse
    wie die Anfrage oder eine aus ``allowed`` (nur Schema, Host und Port). Schickt ein älterer
    Browser keine der beiden Kopfzeilen, gilt die Anfrage als eigene (wie beim Kontaktformular,
    b17ecf2); ``Origin: null`` und eine fremde Adresse nie."""
    fetch_site = request.headers.get("Sec-Fetch-Site")
    if fetch_site == "same-origin":
        return True
    origin = request.headers.get("Origin")
    if origin is None:
        return fetch_site is None
    if fetch_site is None and urlsplit(origin).netloc == request.get_host():
        return True
    wanted = clean_origin(origin)
    return bool(wanted) and wanted in {clean_origin(o) for o in allowed}
