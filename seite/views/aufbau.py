"""Aufbau der Seiten aus Abschnitten: Reihenfolge, eigene Abschnitte, Aussehen."""

from __future__ import annotations

import re

from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.translation import gettext_lazy as _

from ..farben import gradient_css, text_on, text_on_all
from ..site import SAFE_URL, Site
from .beitraege import _post
from .ergebnisse import TOKEN, _wettbewerb
from .termine import _event, _qr_svg

# --- Seiten ---


# Bausteine der Startseite; ältere HUBIplan-Stände ohne „home“ zeigen die
# bisherige Startseite in dieser Reihenfolge
HOME_SECTIONS = (
    "carousel",
    "greeting",
    "events",
    "honors",
    "results",
    "units",
    "instagram",
    "facebook",
)


DEFAULT_HOME = ("carousel", "greeting", "events", "honors", "units")


def _home(site: Site) -> list[str]:
    home = site.info.get("home")
    if not isinstance(home, list):
        home = DEFAULT_HOME
    keys = []
    for key in home:
        if key in HOME_SECTIONS and key not in keys:
            keys.append(key)
    return keys


SIDE_SECTIONS = {"events", "honors", "units"}


# Eigene Abschnitte der Startseite (G3, Ralf 10.11.2026) → Vorlage unter seite/start/
CUSTOM_SECTIONS = {
    "text": "text",
    "text_image": "text_bild",
    "banner": "banner",
    "buttons": "knoepfe",
    "tiles": "kacheln",
    "event": "termin",
    "album": "album",
    "quote": "zitat",
    "contacts": "ansprechpartner",
    "faq": "fragen",
    "partners": "partner",
    "directions": "anfahrt",
    "event_list": "terminliste",
    "document": "dokument",
    "video": "video",
    "chronicle": "chronik",
    "facts": "zahlen",
    "divider": "trenner",
    "countdown": "countdown",
    "join": "mitglied",
    "donation": "spende",
    "hours": "zeiten",
    "columns": "spalten",
    "table": "tabelle",
    "timeline": "zeitstrahl",
    "program": "programm",
    "callout": "hinweis_kasten",
    "accordion": "aufklappbar",
    "images": "bilder",
    "downloads": "downloads",
    "unit_honors": "majestaeten_einheit",
    "competition": "wettbewerb",
    "team": "mannschaft",
    "matches": "spiele",
    "albums": "alben",
    "posts": "neueste_beitraege",
    "app": "app",
    "live_facts": "zahlen",
}


HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


PALETTE_BG = re.compile(r"^p([0-9])$")


GRADIENT_BG = re.compile(r"^g([01])$")


# Aussehen aus der Galerie in HUBIplan (Konzept webseite-individueller W1/W2, ab 04.12.2026):
# nur diese Stufen; alles andere zeigt den Abschnitt wie bisher
LOOKS = {"card": "abschnitt-karte", "highlight": "abschnitt-hervor"}
ALIGNS = {"center": "abschnitt-mittig"}
SPACES = {"compact": "abschnitt-eng", "generous": "abschnitt-weit"}
EDGES = {"slant": "kante-schraeg", "wave": "kante-welle"}
FOCUS = {"top": "top", "bottom": "bottom"}
# W10: Fotos dieses Abschnitts in Originalfarben, auch wenn der Regler „Fotos“ sie einfärbt
TONES = {"original": "abschnitt-originalfarben"}


def _photo(site: Site, s: dict) -> tuple[list[str], str] | None:
    """Bild dahinter (W2): Klassen und Stil, oder None ohne gültiges Bild. Die Abdunklung steht
    fest in seite.css (60 %, bei „Kontrast erhöht“ 75 % Schwarz) und ist nicht abschaltbar;
    die Schrift ist immer weiß. So bleibt der Text auch auf einem weißen Bild bei mindestens
    5,7 : 1 (bzw. 10 : 1)."""
    photo = s.get("photo")
    url = site.local(photo.get("url")) if isinstance(photo, dict) else None
    if not url or not SAFE_URL.match(url):
        return None
    lage = FOCUS.get(s.get("focus"), "center")
    return (
        ["abschnitt-hg", "abschnitt-farbig", "abschnitt-foto"],
        f'--abschnitt-auf:#ffffff;--abschnitt-farbe:#1d2421;--foto:url("{url}");'
        f"--foto-lage:center {lage}",
    )


def _look(site: Site, s: dict) -> dict:
    """Breite und Hintergrund eines Abschnitts als Klassen und Stil (nur feste Werte)."""
    look = _look_basis(site, s)
    klassen = look["klassen"]
    if s.get("look") == "photo" and (foto := _photo(site, s)):
        klassen[:] = [k for k in klassen if k not in ("abschnitt-hg", "abschnitt-farbig")]
        klassen.extend(foto[0])
        look["stil"] = foto[1]
    elif s.get("look") in LOOKS:
        # Karte und Hervorgehoben ersetzen Hintergrund und Wasserzeichen
        klassen[:] = [k for k in klassen if k in ("abschnitt-text", "abschnitt-voll")]
        klassen.append(LOOKS[s["look"]])
        look["stil"] = ""
    for field, table in (("align", ALIGNS), ("space", SPACES), ("tone", TONES)):
        if s.get(field) in table:
            klassen.append(table[s[field]])
    if s.get("edge") in EDGES and "abschnitt-farbig" in klassen:
        klassen.append(EDGES[s["edge"]])
    return look


def _look_basis(site: Site, s: dict) -> dict:
    klassen = []
    width = s.get("width")
    if width == "text":
        klassen.append("abschnitt-text")
    elif width == "full":
        klassen.append("abschnitt-voll")
    stil = ""
    bg = s.get("bg")
    if bg == "light":
        klassen.append("abschnitt-hg")
        stil = "background:var(--abschnitt-hell);color:var(--text)"
    elif isinstance(bg, str) and (m := PALETTE_BG.match(bg)):
        palette = site.info.get("palette") or []
        i = int(m.group(1))
        entry = palette[i] if isinstance(palette, list) and i < len(palette) else None
        color = entry.get("color") if isinstance(entry, dict) else None
        on = entry.get("on_color") if isinstance(entry, dict) else None
        if isinstance(color, str) and isinstance(on, str) and HEX.match(color) and HEX.match(on):
            on = text_on(color.lower(), on.lower())  # UX-Audit 16.11. X-03: gegen die Fläche
            klassen.append("abschnitt-hg")
            klassen.append("abschnitt-farbig")
            stil = f"background:{color};color:{on};--abschnitt-auf:{on};--abschnitt-farbe:{color}"
    elif isinstance(bg, str) and (m := GRADIENT_BG.match(bg)):
        # Verlauf aus Einstellungen › Erscheinungsbild (HUBIplan ab 10.11.2026)
        gradients = site.info.get("gradients") or []
        i = int(m.group(1))
        entry = gradients[i] if isinstance(gradients, list) and i < len(gradients) else None
        entry = entry if isinstance(entry, dict) else {}
        pair = entry.get("colors")
        on = entry.get("on_color")
        css = None
        if isinstance(pair, list) and len(pair) == 2:
            css = gradient_css(
                {"from": pair[0], "to": pair[1], "direction": entry.get("direction")}
            )
        if css and isinstance(on, str) and HEX.match(on):
            on = text_on_all(pair, on.lower())
            klassen.append("abschnitt-hg")
            klassen.append("abschnitt-farbig")
            stil = (
                f"background:{pair[0]};background-image:{css};color:{on};--abschnitt-auf:{on};"
                f"--abschnitt-farbe:{pair[0]}"
            )
    if "abschnitt-hg" in klassen and (zeichen := _mark_url(site, s.get("mark"))):
        # Webseite #123: Wasserzeichen groß, zart und angeschnitten hinter dem Abschnitt
        klassen.append("mit-zeichen")
        stil = f'{stil};--zeichen:url("{zeichen}")'
    return {"klassen": klassen, "stil": stil}


def _mark_url(site: Site, mark) -> str | None:
    """Wasserzeichen eines Abschnitts: ``"logo"`` (Wappen) oder ein Bild aus HUBIplan; nur
    Adressen über diese Seite ohne Zeichen, die im CSS ``url("…")`` etwas bedeuten."""
    if mark == "logo":
        url = site.local(site.info.get("logo_url"))
    elif isinstance(mark, dict):
        url = site.local(mark.get("url"))
    else:
        return None
    return url if url and SAFE_URL.match(url) else None


def _layout(site: Site) -> list[dict]:
    """Abschnitte der Startseite in Reihenfolge mit Vorlage, Gestaltung und Inhalt.

    Ältere HUBIplan-Stände ohne ``home_layout``: die festen Bausteine aus ``home``."""
    layout = site.info.get("home_layout")
    if not isinstance(layout, list):
        layout = [
            {"key": k, "kind": k, "column": "side" if k in SIDE_SECTIONS else "main"}
            for k in _home(site)
        ]
    return rows(_layout_entries(site, layout))


# Mannschaften (Spielbetrieb): Wochentage der Trainingszeiten, Montag zuerst
WOCHENTAGE = (
    _("Montag"),
    _("Dienstag"),
    _("Mittwoch"),
    _("Donnerstag"),
    _("Freitag"),
    _("Samstag"),
    _("Sonntag"),
)
AUSGANG = {"win": "sieg", "draw": "remis", "loss": "niederlage"}


def _spiel(m) -> dict | None:
    """Ein Spiel aus „Mannschaft“ oder „Spiele am Wochenende“.

    Ohne lesbaren Anpfiff fällt es weg.
    """
    if not isinstance(m, dict):
        return None
    anpfiff = m.get("starts_at")
    start = parse_datetime(anpfiff) if isinstance(anpfiff, str) and anpfiff else None
    if start is None:
        return None
    if timezone.is_naive(start):
        start = timezone.make_aware(start)
    text = lambda key: m.get(key) if isinstance(m.get(key), str) else ""  # noqa: E731
    return {
        "team": text("team"),
        "title": text("title"),
        "opponent": text("opponent"),
        "venue_label": text("venue_label"),
        "kind_label": text("kind_label"),
        "location": text("location"),
        "start": timezone.localtime(start),
        "cancelled": m.get("cancelled") is True,
        "result": text("result"),
        "ausgang": AUSGANG.get(m.get("outcome"), ""),
    }


def _spiele(rows) -> list[dict]:
    if not isinstance(rows, list):
        return []
    return [s for s in (_spiel(m) for m in rows) if s]


def _mannschaft(team) -> dict | None:
    if not isinstance(team, dict) or not isinstance(team.get("name"), str):
        return None
    trainings = []
    for g in team.get("trainings") or []:
        if not isinstance(g, dict) or not isinstance(g.get("weekday"), int):
            continue
        if not 0 <= g["weekday"] <= 6:
            continue
        trainings.append(
            {
                "day": WOCHENTAGE[g["weekday"]],
                "time": f"{g.get('starts_at') or ''}–{g.get('ends_at') or ''}",
                "location": g.get("location") if isinstance(g.get("location"), str) else "",
            }
        )
    return {
        "name": team["name"],
        "league": team.get("league") if isinstance(team.get("league"), str) else "",
        "age_group": team.get("age_group") if isinstance(team.get("age_group"), str) else "",
        "trainings": trainings,
        "upcoming": _spiele(team.get("upcoming")),
        "last": _spiele(team.get("last")),
    }


def _countdown(s: dict) -> dict | None:
    """Countdown (HUBIplan ab 14.11.2026): Ziel mit Zeitzone; der Browser zählt weiter
    (countdown.js). Ohne Skript steht der Stand beim Laden da. Nach Ablauf verschwindet
    der Abschnitt, außer HUBIplan schickt einen Text dafür."""
    after = s.get("after_text") if isinstance(s.get("after_text"), str) else ""
    target = (
        parse_datetime(s["target"]) if isinstance(s.get("target"), str) and s["target"] else None
    )
    if target is not None and timezone.is_naive(target):
        target = None
    texte = {k: s.get(k) if isinstance(s.get(k), str) else "" for k in ("title", "name", "text")}
    now = timezone.now()
    if target is None or target <= now:
        return {**texte, "ziel": None, "danach": after} if after else None
    left = int((target - now).total_seconds())
    return {
        **texte,
        "ziel": timezone.localtime(target),
        "ziel_iso": target.isoformat(),
        "danach": after,
        "rest": {
            "tage": left // 86400,
            "stunden": left % 86400 // 3600,
            "minuten": left % 3600 // 60,
            "sekunden": left % 60,
        },
    }


def _layout_entries(site: Site, layout: list) -> list[dict]:
    result = []
    for s in layout:
        if not isinstance(s, dict):
            continue
        kind = s.get("kind")
        if kind in HOME_SECTIONS:
            name = kind
        elif kind in CUSTOM_SECTIONS:
            name = CUSTOM_SECTIONS[kind]
        else:
            continue
        entry = {**s, "vorlage": f"seite/start/{name}.html", **_look(site, s)}
        if kind == "event":
            event = _event(s.get("event"), site)
            if event is None:
                continue
            # Countdown in Tagen (Ortszeit); am Tag selbst „heute“
            entry["event"] = event
            entry["tage"] = (event.start.date() - timezone.localdate()).days
        elif kind == "countdown":
            countdown = _countdown(s)
            if countdown is None:
                continue
            entry.update(countdown)
        elif kind == "posts":
            posts = [_post(p) for p in s.get("posts") or [] if isinstance(p, dict)]
            if not posts:
                continue
            entry["posts"] = posts
        elif kind == "competition":
            comp = s.get("competition")
            if not isinstance(comp, dict) or not TOKEN.match(str(comp.get("id", ""))):
                continue
            entry["competition"] = _wettbewerb(comp)
        elif kind == "team":
            team = _mannschaft(s.get("team"))
            if team is None:
                continue
            entry["team"] = team
        elif kind == "matches":
            spiele = _spiele(s.get("matches"))
            if not spiele:
                continue
            entry["spiele"] = spiele
        elif kind == "app":
            login = s.get("login_url") if isinstance(s.get("login_url"), str) else ""
            if not login.startswith(("https://", "http://")):
                continue
            entry["qr_svg"] = _qr_svg(login) if s.get("qr") else ""
        elif kind == "event_list":
            events = [_event(e, site) for e in s.get("events") or []]
            events = [e for e in events if e is not None]
            if not events:
                continue
            entry["events"] = events
        result.append(entry)
    return result


# Abschnitte nebeneinander (webseite-individueller W11): HUBIplan setzt ``beside`` nur bei
# erlaubten Arten in derselben Spalte, höchstens drei je Reihe; hier wird nur gruppiert.
ROW_SPLITS = {"wide_first": "teilung-2-1", "wide_last": "teilung-1-2"}
ROW_MAX = 3


def rows(entries: list[dict]) -> list[dict]:
    """Fasst Abschnitte mit ``beside`` und ihren Vorgänger zu einer Reihe zusammen. Eine Reihe
    ist ein Eintrag mit der Vorlage ``reihe.html``; die Abschnitte darin behalten ihre Gestaltung,
    nur die Breite übernimmt die Reihe."""
    result: list[dict] = []
    for entry in entries:
        last = result[-1] if result else None
        if (
            entry.get("beside") is True
            and last is not None
            and last.get("column") == entry.get("column")
        ):
            members = last["reihe"] if last.get("kind") == "reihe" else [last]
            if len(members) < ROW_MAX:
                if last.get("kind") != "reihe":
                    result[-1] = last = _row(members)
                members.append(_in_row(entry))
                last["klassen"][1] = f"reihe-{len(members)}"
                if len(members) == 3:
                    last["klassen"][2:] = []
                continue
        result.append(entry)
    return result


def flat(entries: list[dict]) -> list[dict]:
    """Die Abschnitte ohne Reihen, etwa für Designpakete mit eigener ``start.html``."""
    return [m for e in entries for m in (e["reihe"] if e.get("kind") == "reihe" else [e])]


def _in_row(entry: dict) -> dict:
    klassen = [k for k in entry["klassen"] if k not in ("abschnitt-text", "abschnitt-voll")]
    return {**entry, "klassen": klassen}


def _row(members: list[dict]) -> dict:
    first = members[0]
    members[0] = _in_row(first)
    klassen = ["reihe", "reihe-1"]
    if first.get("split") in ROW_SPLITS:
        klassen.append(ROW_SPLITS[first["split"]])
    return {
        "kind": "reihe",
        "vorlage": "seite/start/reihe.html",
        "column": first.get("column"),
        "reihe": members,
        "klassen": klassen,
        "stil": "",
    }


# Feste Blöcke der Seite einer Untereinheit (HUBIplan ab #491) → Vorlage unter seite/einheit/
UNIT_BLOCKS = {
    "body": "text",
    "contact": "kontakt",
    "homepage": "homepage",
    "honors": "majestaeten",
    "events": "termine",
    "news": "beitraege",
    "follow": "folgen",
}


def _unit_layout(site: Site, data: dict) -> list[dict] | None:
    """Abschnitte der Seite einer Untereinheit: feste Blöcke und eigene Abschnitte in der
    Reihenfolge aus HUBIplan. ``None`` bei älteren Ständen ohne Abschnitte (Seite wie bisher)."""
    sections = data.get("sections") if isinstance(data, dict) else None
    if not isinstance(sections, list):
        return None
    result = []
    for s in sections:
        if not isinstance(s, dict):
            continue
        kind = s.get("kind")
        if kind in UNIT_BLOCKS:
            result.append(
                {**s, "vorlage": f"seite/einheit/{UNIT_BLOCKS[kind]}.html", **_look(site, s)}
            )
        elif kind in CUSTOM_SECTIONS:
            result.extend(_layout_entries(site, [s]))
    # Steht die Homepage direkt hinter dem Kontakt, erscheint sie wie bisher als Karte daneben
    for first, second in zip(result, result[1:], strict=False):
        if (
            first["kind"] == "contact"
            and second["kind"] == "homepage"
            and not (first["klassen"] or first["stil"] or second["klassen"] or second["stil"])
        ):
            first["mit_homepage"] = True
            second["bei_kontakt"] = True
    return result


def _page_layout(site: Site, sections: list) -> list[dict]:
    """Abschnitte einer Textseite: fester Abschnitt „body“ (Bild und Text) und eigene."""
    result = []
    for s in sections:
        if isinstance(s, dict) and s.get("kind") == "body":
            result.append({**s, "vorlage": "seite/seite_text.html", **_look(site, s)})
        elif isinstance(s, dict) and s.get("kind") in CUSTOM_SECTIONS:
            result.extend(_layout_entries(site, [s]))
    return rows(result)
