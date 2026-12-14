"""Kleine Stildateien direkt in die Seite (Leistung 14.12.2026).

Die Seite lud bisher neben ``seite.css`` noch das Design-CSS (0,4–3 KB) und bei Verläufen
``verlauf.css`` als eigene Dateien; jede hält das erste Zeichnen auf. Eingebettet sind sie
mit der Seite da. Die CSP erlaubt eingebettete Stile schon (``style-src 'unsafe-inline'``),
die Dateien enthalten keine ``url()``, die sich auf ihren Ort bezöge.
"""

from __future__ import annotations

import functools
import re

from django.contrib.staticfiles import finders
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from .register import register

_KOMMENTAR = re.compile(r"/\*.*?\*/", re.S)
_LEER = re.compile(r"\s+")
_UM_ZEICHEN = re.compile(r"\s*([{};,])\s*")


def verkleinern(css: str) -> str:
    """CSS ohne Kommentare und überflüssige Leerzeichen.

    Bewusst vorsichtig: nur um ``{ } ; ,`` und nie in Zeichenketten (``content: " , "``),
    Leerzeichen vor ``:`` bleiben (``a :hover`` ist etwas anderes als ``a:hover``)."""
    teile = re.split(r"""("(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*')""", css)
    for i in range(0, len(teile), 2):
        teile[i] = _KOMMENTAR.sub("", teile[i])
    # Kommentare können Zeichenketten vortäuschen: erst danach neu zerlegen
    teile = re.split(r"""("(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*')""", "".join(teile))
    for i in range(0, len(teile), 2):
        teile[i] = _UM_ZEICHEN.sub(r"\1", _LEER.sub(" ", teile[i]))
    return "".join(teile).replace(";}", "}").strip()


@functools.cache
def _inhalt(name: str) -> str:
    pfad = finders.find(name)
    if not pfad:
        return ""
    with open(pfad, encoding="utf-8") as datei:
        css = verkleinern(datei.read())
    if "</" in css or "url(" in css:
        # Ende des style-Elements oder Verweise relativ zur Datei: nur als Datei laden
        raise ValueError(f"{name} lässt sich nicht einbetten")
    return css


@register.simple_tag
def css_eingebettet(name: str):
    """``<style>`` mit dem Inhalt einer kleinen Stildatei aus ``static``."""
    return format_html('<style data-datei="{}">{}</style>', name, mark_safe(_inhalt(name)))  # noqa: S308 – eigene Datei aus dem Repo
