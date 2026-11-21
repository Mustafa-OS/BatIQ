"""Replaceable object-storage adapter (local filesystem implementation).

Every artifact belongs to exactly one session directory, so deleting a session
is a single recursive delete. Media is served only through short-lived,
HMAC-signed URLs (``/api/v1/media/{session}/{name}?exp=&sig=``).
"""

from __future__ import annotations

import gzip
import hashlib
import hmac
import json
import os
import re
import shutil
import time
from pathlib import Path
from typing import Any, BinaryIO

ARTIFACTS = {
    "proxy.mp4": "video/mp4",
    "poster.jpg": "image/jpeg",
    "pose.npz": "application/octet-stream",
    "landmarks.json.gz": "application/json",
    "analysis.json": "application/json",
}
PUBLIC_MEDIA = {"proxy.mp4", "poster.jpg"}
_SID = re.compile(r"^[0-9a-f]{32}$")


class UploadTooLarge(Exception):
    pass


class LocalStorage:
    def __init__(self, root: Path, signing_key: bytes, ttl_s: int, base_url: str = "") -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self._key = signing_key
        self.ttl_s = ttl_s
        self.base_url = base_url.rstrip("/")

    # -- paths -------------------------------------------------------------------------
    def session_dir(self, sid: str) -> Path:
        if not _SID.match(sid):
            raise ValueError("invalid session id")
        return self.root / sid

    def path(self, sid: str, name: str) -> Path:
        if name not in ARTIFACTS and not re.fullmatch(r"source\.[a-z0-9]{2,5}", name):
            raise ValueError(f"unknown artifact {name!r}")
        return self.session_dir(sid) / name

    def exists(self, sid: str, name: str) -> bool:
        try:
            return self.path(sid, name).exists()
        except ValueError:
            return False

    # -- writes ------------------------------------------------------------------------
    def write_upload(self, sid: str, src: BinaryIO, ext: str, max_bytes: int, chunk: int = 1 << 20) -> tuple[Path, int]:
        d = self.session_dir(sid)
        d.mkdir(parents=True, exist_ok=True)
        dst = self.path(sid, f"source.{ext}")
        tmp = dst.with_suffix(dst.suffix + ".part")
        n = 0
        with open(tmp, "wb") as fh:
            while True:
                b = src.read(chunk)
                if not b:
                    break
                n += len(b)
                if n > max_bytes:
                    fh.close()
                    tmp.unlink(missing_ok=True)
                    raise UploadTooLarge(n)
                fh.write(b)
        os.replace(tmp, dst)
        return dst, n

    def write_json(self, sid: str, name: str, obj: Any, gz: bool = False) -> Path:
        p = self.path(sid, name)
        p.parent.mkdir(parents=True, exist_ok=True)
        data = json.dumps(obj, separators=(",", ":"), allow_nan=False).encode()
        tmp = p.with_suffix(p.suffix + ".part")
        tmp.write_bytes(gzip.compress(data, compresslevel=6) if gz else data)
        os.replace(tmp, p)
        return p

    def read_json(self, sid: str, name: str) -> Any:
        p = self.path(sid, name)
        raw = p.read_bytes()
        if name.endswith(".gz"):
            raw = gzip.decompress(raw)
        return json.loads(raw)

    def delete(self, sid: str, name: str) -> None:
        self.path(sid, name).unlink(missing_ok=True)

    def delete_session(self, sid: str) -> None:
        shutil.rmtree(self.session_dir(sid), ignore_errors=True)

    def usage_bytes(self, sid: str) -> int:
        d = self.session_dir(sid)
        return sum(p.stat().st_size for p in d.glob("*") if p.is_file()) if d.exists() else 0

    # -- signed URLs -------------------------------------------------------------------
    def _sig(self, sid: str, name: str, exp: int) -> str:
        msg = f"{sid}/{name}/{exp}".encode()
        return hmac.new(self._key, msg, hashlib.sha256).hexdigest()[:40]

    def signed_url(self, sid: str, name: str, ttl_s: int | None = None) -> tuple[str, int]:
        if name not in PUBLIC_MEDIA:
            raise ValueError("not a public media artifact")
        exp = int(time.time()) + int(ttl_s or self.ttl_s)
        return f"{self.base_url}/api/v1/media/{sid}/{name}?exp={exp}&sig={self._sig(sid, name, exp)}", exp

    def verify(self, sid: str, name: str, exp: int, sig: str) -> bool:
        if name not in PUBLIC_MEDIA or exp < int(time.time()):
            return False
        try:
            expected = self._sig(sid, name, exp)
        except ValueError:
            return False
        return hmac.compare_digest(expected, sig)
