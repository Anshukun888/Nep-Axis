from pathlib import Path

from django.contrib.staticfiles import finders
from django.contrib.staticfiles.storage import StaticFilesStorage


class VersionedStaticFilesStorage(StaticFilesStorage):
    """Adds the time of the last change to each file's address, such as base.css?v=1766000000.

    Without it, browsers keep showing an old copy after the file has changed.
    """

    def url(self, name):
        url = super().url(name)
        path = finders.find(name) if name else None
        return f"{url}?v={int(Path(path).stat().st_mtime)}" if path else url
