# ruff: noqa: E501  (Zeichenpfade bleiben je Symbol eine Zeile)
"""Symbole für Kacheln, Knöpfe und Zahlen (HUBIplan webseite-individueller W6 d).

Selbst gezeichnet (kein Fremdsatz), lokal als SVG mit ``aria-hidden``; gleiche Zeichnungen wie in
HUBIplan (``symbols.tsx``). Unbekannte Schlüssel zeigen nichts.
"""

SYMBOLE = {
    "termin": "M4 6h16v14H4zM4 10h16M8 3v4M16 3v4",
    "uhr": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM12 7v5l3 2",
    "ort": "M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11zM12 7.5a2.5 2.5 0 1 0 0 5a2.5 2.5 0 1 0 0-5z",
    "telefon": "M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z",
    "mail": "M3 6h18v12H3zM3 7l9 6 9-6",
    "welt": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18",
    "musik": "M9 18V5l11-2v13M9 18a3 3 0 1 1-6 0a3 3 0 1 1 6 0zM20 16a3 3 0 1 1-6 0a3 3 0 1 1 6 0z",
    "scheibe": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM12 7a5 5 0 1 0 0 10a5 5 0 1 0 0-10zM12 11a1 1 0 1 0 0 2a1 1 0 1 0 0-2z",
    "pokal": "M8 4h8v5a4 4 0 0 1-8 0zM8 6H5a3 3 0 0 0 3 4M16 6h3a3 3 0 0 1-3 4M12 13v4M8 21h8M9 17h6",
    "fahne": "M5 21V4M5 4h11l-2 4 2 4H5",
    "herz": "M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.5-7 10-7 10z",
    "stern": "M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z",
    "person": "M12 4a4 4 0 1 0 0 8a4 4 0 1 0 0-8zM4 21a8 8 0 0 1 16 0",
    "gruppe": "M9 5a3 3 0 1 0 0 6a3 3 0 1 0 0-6zM2 20a7 7 0 0 1 14 0M16 5.5a3 3 0 0 1 0 5.5M18 14a6 6 0 0 1 4 6",
    "haus": "M3 11l9-7 9 7M5 10v10h14V10M10 20v-6h4v6",
    "info": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM12 11v6M12 7.5v.5",
    "frage": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.8.4-1 1-1 1.7v.5M12 17v.5",
    "dokument": "M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6",
    "download": "M12 4v11M7 10l5 5 5-5M5 20h14",
    "kamera": "M4 8h3l2-3h6l2 3h3v11H4zM12 10a3.5 3.5 0 1 0 0 7a3.5 3.5 0 1 0 0-7z",
    "bild": "M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4M15.5 8.5h.01",
    "zeitung": "M4 5h13v14H6a2 2 0 0 1-2-2zM17 9h3v8a2 2 0 0 1-2 2M7 9h7M7 13h7M7 16h4",
    "glocke": "M6 16v-5a6 6 0 0 1 12 0v5l2 2H4zM10 20a2 2 0 0 0 4 0",
    "euro": "M17 6a7 7 0 1 0 0 12M4 10h9M4 14h9",
    "geschenk": "M4 9h16v4H4zM5 13h14v8H5zM12 9v12M12 9c-2-4-6-4-6-1s4 1 6 1c2 0 6 2 6-1s-4-3-6 1",
    "krone": "M3 8l4 4 5-7 5 7 4-4-2 11H5z",
    "medaille": "M8 3l4 6 4-6M12 9a6 6 0 1 0 0 12a6 6 0 1 0 0-12z",
    "ball": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM12 8l4 3-1.5 4.5h-5L8 11zM12 3v5M16 11l4.5-1.5M14.5 15.5l2.5 4M9.5 15.5l-2.5 4M8 11L3.5 9.5",
    "trommel": "M4 8c0-2 16-2 16 0v8c0 2-16 2-16 0zM4 8c0 2 16 2 16 0M7 3l3 5M17 3l-3 5",
    "trompete": "M3 10h3v4H3zM6 11h10l5-4v10l-5-4H6M9 14v3M12 14v3",
    "baum": "M12 3l6 8h-3l4 6H5l4-6H6zM12 17v4",
    "sonne": "M12 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8zM12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4",
    "auto": "M5 16v-4l2-5h10l2 5v4M3 16h18v3H3zM7 19v1M17 19v1M5 12h14",
    "wegweiser": "M12 3v18M12 5h7l2 2-2 2h-7M12 11H5l-2 2 2 2h7",
    "essen": "M7 3v8M5 3v5a2 2 0 0 0 4 0V3M7 11v10M16 3c-2 1-3 4-3 7h3v11",
    "getraenk": "M6 6h10v13a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2zM16 9h2a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2h-2M6 10h10",
    "zelt": "M3 20L12 4l9 16zM9 20l3-6 3 6",
    "wappen": "M12 3l8 3v6c0 4.5-3.5 8-8 9-4.5-1-8-4.5-8-9V6z",
    "pfeil": "M4 12h15M13 6l6 6-6 6",
    "haken": "M4 12l5 5L20 6",
}
