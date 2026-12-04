"""Zugriff auf die öffentliche Schnittstelle von HUBIplan (/api/public/site/v1/…).

Nur lesen (außer Vorschau-Tausch). Antworten werden kurz zwischengespeichert,
in der Vorschau nur wenige Sekunden und je Vorschau getrennt (sonst kostet jedes Bild
einen vollen Abruf der Grunddaten in HUBIplan).
"""

from __future__ import annotations

import contextvars
import hashlib
import json
import logging
import threading
import time
import urllib.error
import urllib.request
import zlib
from dataclasses import dataclass
from urllib.parse import quote, urlparse

from django.conf import settings
from django.core.cache import cache, caches

from .besucher import besucher

log = logging.getLogger(__name__)

PREFIX = "/api/public/site/v1/"
MAX_FILE_BYTES = 20 * 1024 * 1024


class NotFound(Exception):
    """Gibt es nicht (oder nicht öffentlich)."""


class Unavailable(Exception):
    """HUBIplan ist gerade nicht erreichbar oder antwortet mit einem Fehler."""


class Maintenance(Exception):
    """Die Webseite ist im Wartungsmodus; ``data`` enthält die Wartungsangaben."""

    def __init__(self, data: dict):
        super().__init__("Wartung")
        self.data = data


@dataclass
class Response:
    status: int
    body: bytes
    content_type: str
    # Große Datei: Inhalt als Folge von Stücken statt ``body`` (Gesamtaudit 15.11., WEB-03)
    stream: object = None
    length: int = 0

    def json(self):
        return json.loads(self.body.decode() or "null")


STREAM_CHUNK = 64 * 1024


class _OhneWeiterleitung(urllib.request.HTTPRedirectHandler):
    """Weiterleitungen nicht folgen: Sie trügen die Kopfzeilen (Vorschau, Besucher) an eine
    andere Adresse (Sicherheitsprüfung 29.11.2026, WEB-L03). Eine 3xx-Antwort gilt als Fehler."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_OPENER = urllib.request.build_opener(_OhneWeiterleitung)


def _chunks(res, length: int):
    """Inhalt einer offenen Antwort in Stücken, höchstens ``length`` Bytes; schließt sie."""
    try:
        left = length
        while left > 0:
            part = res.read(min(STREAM_CHUNK, left))
            if not part:
                break
            left -= len(part)
            yield part
    finally:
        res.close()


def _request(
    method: str,
    path: str,
    *,
    data=None,
    preview: str | None = None,
    base: str | None = None,
    stream_from: int = 0,
) -> Response:
    """Ein Aufruf an HUBIplan; ``path`` beginnt mit „/“ (z. B. /api/public/site/v1/…)."""
    base = base or settings.HUBIPLAN_API_URL
    url = base + path
    headers = {"Accept": "application/json", "User-Agent": "hubiplan-website"}
    if settings.HUBIPLAN_HOST and urlparse(base).hostname != settings.HUBIPLAN_HOST:
        # Interner Aufruf (z. B. http://backend:8000): HUBIplan erwartet seinen Hostnamen
        headers["Host"] = settings.HUBIPLAN_HOST
        headers["X-Forwarded-Proto"] = "https"
    if preview:
        headers["X-Preview-Session"] = preview
    visitor = besucher()
    if visitor and path.startswith("/api/"):
        # HUBIplan drosselt je Besucher, nicht alle Besucher zusammen als diesen Dienst
        headers["X-Hubiplan-Besucher"] = visitor
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers, method=method)  # noqa: S310
    try:
        res = _OPENER.open(req, timeout=settings.API_TIMEOUT)
        ctype = res.headers.get("Content-Type", "")
        try:
            length = int(res.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if stream_from and res.status == 200 and stream_from < length <= MAX_FILE_BYTES:
            # Große Datei: nicht ganz in den Speicher, Stück für Stück weiterreichen
            return Response(res.status, b"", ctype, stream=_chunks(res, length), length=length)
        with res:
            content = res.read(MAX_FILE_BYTES + 1)
            return Response(res.status, content, ctype)
    except urllib.error.HTTPError as exc:
        return Response(exc.code, exc.read(64 * 1024), exc.headers.get("Content-Type", ""))
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        log.warning("HUBIplan nicht erreichbar: %s", exc)
        raise Unavailable(str(exc)) from exc


def _key(*parts: str) -> str:
    return "api2:" + hashlib.sha256("\x00".join(parts).encode()).hexdigest()


def resolve(host: str) -> str:
    """Schlüssel der Webseite zu einem Hostnamen.

    Ist HUBIplan nicht erreichbar (z. B. beim Ausrollen), gilt die letzte bekannte
    Zuordnung weiter (bis ``STALE_IF_ERROR_SECONDS``)."""
    ck = _key("resolve", host)
    if caches["kurz"].get(ck) == "":
        raise NotFound(host)
    cached = cache.get(ck)
    if isinstance(cached, tuple) and 0 <= _now() - cached[0] < RESOLVE_SECONDS:
        return cached[1]
    try:
        res = _request("GET", f"{PREFIX}resolve/?host={quote(host)}")
    except Unavailable:
        if isinstance(cached, tuple):
            return cached[1]
        raise
    if res.status == 404:
        caches["kurz"].set(ck, "", NOT_FOUND_SECONDS)
        raise NotFound(host)
    if res.status != 200:
        if isinstance(cached, tuple) and res.status in (429, 502, 504):
            return cached[1]
        raise Unavailable(f"resolve {res.status}")
    key = res.json()["key"]
    cache.set(ck, (_now(), key), settings.STALE_IF_ERROR_SECONDS)
    return key


def get(
    key: str,
    path: str = "",
    *,
    preview: str | None = None,
    cached: bool = True,
    seconds: int | None = None,
):
    """JSON einer Adresse der Webseite, z. B. ``board/``. 503 → Maintenance.

    ``seconds``: eigene, kürzere Zwischenspeicherung (z. B. Stand laufender Wettbewerbe)."""
    full = f"{PREFIX}{key}/{path}"
    # Preview permissions and revocation are checked on every request.
    use_cache = cached and not preview
    ck = _key("get", full, preview or "")
    ttl = seconds or settings.CACHE_SECONDS
    if not use_cache:
        return _result(*_fetch(full, path, preview))
    hit = cache.get(ck) or caches["kurz"].get(ck)
    age = _now() - hit[0] if hit is not None else None
    if hit is not None and 0 <= age < ttl:
        return _result(*hit[1])
    lock = _lock_for(ck)
    if hit is not None and 0 <= age < ttl + STALE_SECONDS:
        # Abgelaufen, aber noch recht frisch: Der Besucher bekommt sofort den letzten Stand,
        # neu geholt wird im Hintergrund (Ladezeiten 14.11., sonst wartet nach einer
        # Ruhepause der erste Besucher 0,25 bis 0,5 s). Holt schon ein anderer Thread,
        # bleibt es beim alten Stand, statt HUBIplan doppelt zu fragen.
        if not lock.acquire(blocking=False):
            return _result(*hit[1])
        if settings.REFRESH_IN_BACKGROUND:
            # Höchstens wenige Hintergrundabrufe zugleich (Prozess-/Threadgrenze des
            # Containers, WEB-M1); sonst bleibt es diesmal beim alten Stand
            if not _refresh_slots.acquire(blocking=False):
                lock.release()
                return _result(*hit[1])
            try:
                # Mit dem Kontext der Anfrage (Besucheradresse): Ein neuer Thread erbt ihn nicht,
                # sonst zählte HUBIplan alle Hintergrundabrufe zusammen als diesen Dienst
                # (Gesamtaudit 15.11., WEB-02)
                context = contextvars.copy_context()
                threading.Thread(
                    target=context.run,
                    args=(_refresh, ck, full, path, hit, ttl, lock),
                    daemon=True,
                ).start()
            except RuntimeError:  # kein Thread möglich: Sperre freigeben, Stand bleibt
                _refresh_slots.release()
                lock.release()
            return _result(*hit[1])
    elif not lock.acquire(timeout=settings.API_TIMEOUT):
        return _result(*_fetch_or_stale(full, path, hit)[0])
    try:
        again = cache.get(ck)
        if again is not None and 0 <= _now() - again[0] < ttl:
            return _result(*again[1])
        result, fresh = _fetch_or_stale(full, path, again or hit)
        if fresh:
            _store(ck, result)
        return _result(*result)
    finally:
        lock.release()


def _refresh(ck: str, full: str, path: str, hit, ttl: int, lock: threading.Lock) -> None:
    """Abgelaufenen Stand im Hintergrund neu holen (``lock`` ist schon gehalten)."""
    try:
        again = cache.get(ck)
        if again is not None and 0 <= _now() - again[0] < ttl:
            return
        result, fresh = _fetch_or_stale(full, path, again or hit)
        if fresh:
            _store(ck, result)
    except Exception:  # Hintergrund: der nächste Aufruf versucht es wieder
        log.warning("Neu holen im Hintergrund fehlgeschlagen: %s", path, exc_info=True)
    finally:
        lock.release()
        _refresh_slots.release()


def _store(ck: str, result: tuple[int, object]) -> None:
    """Frisch geholten Stand merken. „Gibt es nicht“ (404) nur kurz und getrennt: Zufällige
    Adressen sollen gültige Stände nicht aus dem Zwischenspeicher verdrängen (WEB-M1)."""
    if result[0] == 404:
        cache.delete(ck)
        caches["kurz"].set(ck, (_now(), result), NOT_FOUND_SECONDS)
    elif result[0] in (200, 503):
        cache.set(ck, (_now(), result), settings.STALE_IF_ERROR_SECONDS)


def _fetch_or_stale(full: str, path: str, hit) -> tuple[tuple[int, object], bool]:
    """Neu holen; ist HUBIplan nicht erreichbar (Ausrollen, Neustart), den letzten guten
    Stand liefern statt einer Fehlerseite. Wartung (503) und „gibt es nicht“ (404) kommen
    von HUBIplan selbst und wirken daher sofort, sobald es wieder antwortet."""
    try:
        return _fetch(full, path, None), True
    except Unavailable:
        if hit is None:
            raise
        log.warning("HUBIplan nicht erreichbar, Stand von vor %d s: %s", _now() - hit[0], path)
        return hit[1], False


def _now() -> float:
    # Wanduhr statt monotonic: Der Zwischenspeicher liegt auf der Platte und übersteht
    # Neustarts des Containers (negative Alter gelten als abgelaufen)
    return time.time()


# So lange nach Ablauf dient der letzte Stand noch, während im Hintergrund neu geholt wird
# (bis 14.11. 600 s und nur für gleichzeitige Aufrufe). Danach wartet der Aufruf auf HUBIplan.
# Mit CACHE_SECONDS zusammen höchstens 15 Minuten (Fachfrage 10 zum Gesamtaudit 10.11.).
STALE_SECONDS = 780
# Zuordnung Hostname → Webseite so lange ohne Rückfrage
RESOLVE_SECONDS = 300
# „Gibt es nicht“ so lange ohne Rückfrage
NOT_FOUND_SECONDS = 60
# Feste Zahl von Sperren, nach Schlüssel verteilt: Die Tabelle wächst nicht und wird nie
# geleert, während jemand eine Sperre hält (WEB-M1)
_LOCK_STRIPES = 256
_locks = [threading.Lock() for _ in range(_LOCK_STRIPES)]
# Höchstens so viele Hintergrundabrufe gleichzeitig je Prozess
_refresh_slots = threading.BoundedSemaphore(4)


def _lock_for(ck: str) -> threading.Lock:
    return _locks[zlib.crc32(ck.encode()) % _LOCK_STRIPES]


def _fetch(full: str, path: str, preview: str | None) -> tuple[int, object]:
    res = _request("GET", full, preview=preview)
    # 429: HUBIplan drosselt gerade; wie ein Ausfall zählt dann der letzte gute Stand
    if res.status == 429 or (res.status >= 500 and res.status != 503):
        raise Unavailable(f"{path} {res.status}")
    try:
        return res.status, res.json()
    except ValueError as exc:
        raise Unavailable(f"{path}: keine JSON-Antwort") from exc


def cached_maintenance(key: str) -> bool:
    """Steht die Webseite laut zwischengespeicherten Grunddaten in Wartung? Ruft
    HUBIplan nicht auf; unbekannt gilt als nein."""
    hit = cache.get(_key("get", f"{PREFIX}{key}/", ""))
    return bool(hit) and hit[1][0] == 503


def _result(status: int, data):
    if status == 404:
        raise NotFound()
    if status == 503:
        raise Maintenance(data or {})
    if status != 200:
        raise Unavailable(str(status))
    return data


def post(key: str, path: str, data: dict, *, preview: str | None = None) -> Response:
    return _request("POST", f"{PREFIX}{key}/{path}", data=data, preview=preview)


def fetch_file(path: str, *, preview: str | None = None, stream_from: int = 0) -> Response:
    """Datei (Bild) aus HUBIplan; ``path`` ist der Pfad ab der Wurzel von HUBIplan.

    Hochgeladene Dateien (/media/…) liefert auf dem Server Caddy aus, nicht das
    Backend: Dafür gilt HUBIPLAN_MEDIA_URL.

    Ohne Vorschau bleibt eine Kopie (bis ``STALE_IMAGE_MAX_BYTES``) im Zwischenspeicher
    „bilder“. Sie wird nur ausgeliefert, wenn HUBIplan nicht erreichbar ist (Ausrollen);
    ob ein Bild gezeigt werden darf, entscheidet sonst immer HUBIplan.
    """
    base = settings.HUBIPLAN_MEDIA_URL if path.startswith("/media/") else None
    store = None if preview else caches["bilder"]
    ck = _key("datei", path)
    try:
        res = _request("GET", path, preview=preview, base=base, stream_from=stream_from)
    except Unavailable:
        stale = store.get(ck) if store is not None else None
        if stale is not None:
            return stale
        raise
    if res.status == 404:
        if store is not None:
            store.delete(ck)
        raise NotFound(path)
    if res.status in (429, 502, 504) and store is not None:
        stale = store.get(ck)
        if stale is not None:
            return stale
    if res.stream is not None:
        return res  # groß: weder ganz im Speicher noch im Zwischenspeicher
    if res.status != 200 or len(res.body) > MAX_FILE_BYTES:
        raise Unavailable(f"{path} {res.status}")
    if store is not None and len(res.body) <= settings.STALE_IMAGE_MAX_BYTES:
        # Nur anlegen, nicht bei jedem Abruf neu schreiben: geänderte Bilder bekommen in
        # HUBIplan eine neue Adresse (Fassung bzw. Zeitstempel im Pfad)
        store.add(ck, res)
    return res
