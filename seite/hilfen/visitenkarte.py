"""„Kontakt speichern“ an Vorstand und Ansprechpartnern: Visitenkarte (vCard 3.0) als Link.

Die Karte enthält nur, was die Seite ohnehin zeigt (Name, Amt, E-Mail, Telefon, Anschrift),
also nur Angaben, für die die Person eingewilligt hat. Sie entsteht in der Seite selbst als
``data:``-Link mit ``download``; es gibt keinen eigenen Abruf und kein Adressbuch zum Abonnieren
(Konzept CardDAV/CalDAV, 21.12.2026).
"""

from __future__ import annotations

import re
from urllib.parse import quote

from .register import register


def _wert(text) -> str:
    return (
        str(text or "")
        .strip()
        .replace("\\", "\\\\")
        .replace(",", "\\,")
        .replace(";", "\\;")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def _falten(zeile: str) -> list[str]:
    """Nach höchstens 75 Bytes umbrechen; Folgezeilen beginnen mit einem Leerzeichen."""
    teile, aktuell = [], ""
    for zeichen in zeile:
        grenze = 75 if not teile else 74
        if len((aktuell + zeichen).encode()) > grenze:
            teile.append(aktuell)
            aktuell = zeichen
        else:
            aktuell += zeichen
    teile.append(aktuell)
    return [teile[0], *(" " + t for t in teile[1:])]


def vcard(person: dict, amt: str = "", verein: str = "") -> str:
    """Text der Karte für einen Eintrag aus ``holders`` (leer ohne E-Mail und Telefon)."""
    if not isinstance(person, dict):
        return ""
    email, phone = person.get("email") or "", person.get("phone") or ""
    name = (person.get("name") or "").strip()
    if not name or not (email or phone):
        return ""
    zeilen = ["BEGIN:VCARD", "VERSION:3.0", f"FN:{_wert(name)}", f"N:{_wert(name)};;;;"]
    if verein:
        zeilen.append(f"ORG:{_wert(verein)}")
    if amt:
        zeilen.append(f"TITLE:{_wert(amt)}")
    if email:
        zeilen.append(f"EMAIL;TYPE=INTERNET:{_wert(email)}")
    if phone:
        zeilen.append(f"TEL;TYPE=VOICE:{_wert(phone)}")
    adresse = person.get("address")
    if isinstance(adresse, dict) and adresse.get("street"):
        strasse, ort = adresse.get("street"), adresse.get("city")
        teile = ["", "", strasse, ort, "", adresse.get("postal_code"), ""]
        zeilen.append("ADR;TYPE=HOME:" + ";".join(_wert(t) for t in teile))
    zeilen.append("END:VCARD")
    gefaltet = [teil for zeile in zeilen for teil in _falten(zeile)]
    return "\r\n".join(gefaltet) + "\r\n"


@register.simple_tag
def visitenkarte(person, amt="", verein="") -> str:
    """``data:``-Adresse der Karte oder leer, wenn es nichts zu speichern gibt."""
    text = vcard(person, amt, verein)
    if not text:
        return ""
    return "data:text/vcard;charset=utf-8," + quote(text, safe="")


@register.filter
def vcf_name(name) -> str:
    """Dateiname aus dem Namen: nur Buchstaben, Ziffern und Bindestriche."""
    base = re.sub(r"[^\w-]+", "-", str(name or ""), flags=re.ASCII).strip("-").lower()
    return f"{base or 'kontakt'}.vcf"
