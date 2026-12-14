"""Statische Dateien beim Einsammeln (collectstatic): CSS verkleinert (Leistung 14.12.2026).

Danach wie bisher: Namen mit Prüfsumme und vorgepackte Fassungen (WhiteNoise). Die Quellen
im Repo bleiben lesbar und kommentiert."""

from __future__ import annotations

from django.core.files.base import ContentFile
from whitenoise.storage import CompressedManifestStaticFilesStorage

from .hilfen.css import verkleinern


class Speicher(CompressedManifestStaticFilesStorage):
    def post_process(self, paths, dry_run=False, **options):
        if not dry_run:
            for name in paths:
                if name.endswith(".css"):
                    with self.open(name) as datei:
                        css = datei.read().decode("utf-8")
                    klein = verkleinern(css)
                    if klein != css:
                        self.delete(name)
                        self.save(name, ContentFile(klein.encode("utf-8")))
                    # Prüfsumme und gepackte Fassungen aus der verkleinerten Datei
                    paths[name] = (self, name)
        yield from super().post_process(paths, dry_run, **options)
