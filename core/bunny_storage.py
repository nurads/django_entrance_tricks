"""
BunnyCDN Edge Storage backend for Django.

Uses BunnyCDN's native HTTP API (not FTP).  Files are uploaded/deleted
via the storage API and served publicly through the CDN pull zone.

Required env vars (set in .env):
    DJANGO_BUNNY_STORAGE_ZONE  — storage zone name (FTP username)
    DJANGO_BUNNY_API_KEY       — storage zone FTP/API password
    DJANGO_BUNNY_BASE_URL      — public pull-zone URL, e.g. https://entrance-tricks.b-cdn.net/

Optional:
    DJANGO_BUNNY_REGION        — storage region code (default: de)
                                 de=Frankfurt, ny=New York, la=Los Angeles,
                                 sg=Singapore, se=Stockholm, br=São Paulo,
                                 jh=Johannesburg, syd=Sydney
"""

import mimetypes
from urllib.parse import urljoin

import requests
from django.core.exceptions import ImproperlyConfigured
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible

_REGION_HOSTS = {
    "de": "storage.bunnycdn.com",
    "ny": "ny.storage.bunnycdn.com",
    "la": "la.storage.bunnycdn.com",
    "sg": "sg.storage.bunnycdn.com",
    "se": "se.storage.bunnycdn.com",
    "br": "br.storage.bunnycdn.com",
    "jh": "jh.storage.bunnycdn.com",
    "syd": "syd.storage.bunnycdn.com",
}


@deconstructible
class BunnyStorage(Storage):
    """Django storage backend for BunnyCDN Edge Storage (HTTP API)."""

    def __init__(
        self, storage_zone: str, api_key: str, region: str = "de", base_url: str = ""
    ):
        if not storage_zone or not api_key:
            raise ImproperlyConfigured(
                "BunnyStorage requires DJANGO_BUNNY_STORAGE_ZONE and DJANGO_BUNNY_API_KEY."
            )
        self.storage_zone = storage_zone
        self.api_key = api_key
        self.region = region
        self._base_url = base_url.rstrip("/") + "/"

        host = _REGION_HOSTS.get(region, f"{region}.storage.bunnycdn.com")
        self._api_root = f"https://{host}/{storage_zone}/"

    # ── internal helpers ──────────────────────────────────────────────────

    def _headers(self, content_type: str | None = None) -> dict:
        h = {"AccessKey": self.api_key, "Accept": "*/*"}
        if content_type:
            h["Content-Type"] = content_type
        return h

    def _endpoint(self, name: str) -> str:
        return self._api_root + name.lstrip("/")

    # ── Storage interface ─────────────────────────────────────────────────

    def _save(self, name: str, content) -> str:
        content_type, _ = mimetypes.guess_type(name)
        # Use Django's open() to guarantee the file pointer is at position 0,
        # then read all bytes so requests sends a plain bytes body (no chunking quirks).
        content.open()
        data = content.read()
        content.close()
        resp = requests.put(
            self._endpoint(name),
            data=data,
            headers=self._headers(content_type or "application/octet-stream"),
            timeout=60,
        )
        resp.raise_for_status()
        return name

    def _open(self, name: str, mode: str = "rb"):
        resp = requests.get(self._endpoint(name), headers=self._headers(), timeout=30)
        resp.raise_for_status()
        return ContentFile(resp.content, name=name)

    def delete(self, name: str) -> None:
        resp = requests.delete(
            self._endpoint(name), headers=self._headers(), timeout=30
        )
        if resp.status_code not in (200, 404):
            resp.raise_for_status()

    def exists(self, name: str) -> bool:
        # stream=True avoids downloading the file body just to check presence.
        resp = requests.get(
            self._endpoint(name), headers=self._headers(), timeout=10, stream=True
        )
        resp.close()
        return resp.status_code == 200

    def url(self, name: str) -> str:
        if not self._base_url:
            raise ImproperlyConfigured("DJANGO_BUNNY_BASE_URL is not configured.")
        return urljoin(self._base_url, name.lstrip("/"))

    def size(self, name: str) -> int:
        resp = requests.get(
            self._endpoint(name), headers=self._headers(), timeout=10, stream=True
        )
        content_length = resp.headers.get("Content-Length", 0)
        resp.close()
        return int(content_length) if resp.status_code == 200 else 0

    def listdir(self, path: str):
        """Return (dirs, files) for the given path (BunnyCDN JSON listing)."""
        resp = requests.get(
            self._endpoint(path.rstrip("/") + "/"),
            headers=self._headers(),
            timeout=30,
        )
        resp.raise_for_status()
        items = resp.json()
        dirs = [i["ObjectName"] for i in items if i.get("IsDirectory")]
        files = [i["ObjectName"] for i in items if not i.get("IsDirectory")]
        return dirs, files
