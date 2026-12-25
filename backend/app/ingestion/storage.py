from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from app.ingestion.errors import StorageIntegrityError, UnsafeFilenameError

_SHA256_HEX = re.compile(r"^[0-9a-f]{64}$")
_PRIVATE_FILE_MODE = 0o600
_PRIVATE_DIR_MODE = 0o700


@dataclass(frozen=True)
class StoredBlob:
    sha256: str
    size_bytes: int
    storage_path: str


def sha256_hex(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


class PrivateBlobStore:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True, mode=_PRIVATE_DIR_MODE)
        try:
            os.chmod(self.root, _PRIVATE_DIR_MODE)
        except OSError:
            pass

    def _resolve(self, storage_path: str) -> Path:
        if not isinstance(storage_path, str) or not _SHA256_HEX.fullmatch(storage_path):
            raise UnsafeFilenameError("storage path is not a valid checksum identifier")
        target = (self.root / storage_path).resolve()
        if target.parent != self.root.resolve():
            raise UnsafeFilenameError("storage path escapes the private directory")
        return target

    def store(self, content: bytes) -> StoredBlob:
        checksum = sha256_hex(content)
        target = self._resolve(checksum)
        if target.exists():
            if sha256_hex(target.read_bytes()) != checksum:
                raise StorageIntegrityError("existing stored blob failed checksum verification")
            return StoredBlob(sha256=checksum, size_bytes=len(content), storage_path=checksum)

        temp_path = self.root / f".{checksum}.{uuid4().hex}.tmp"
        fd = os.open(temp_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, _PRIVATE_FILE_MODE)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
            try:
                os.chmod(temp_path, _PRIVATE_FILE_MODE)
            except OSError:
                pass
            try:
                os.replace(temp_path, target)
            except PermissionError:
                # Windows refuses to replace a file that another request has open.
                if not target.exists() or sha256_hex(target.read_bytes()) != checksum:
                    raise
                temp_path.unlink(missing_ok=True)
        except BaseException:
            temp_path.unlink(missing_ok=True)
            raise
        return StoredBlob(sha256=checksum, size_bytes=len(content), storage_path=checksum)

    def read(self, storage_path: str) -> bytes:
        return self._resolve(storage_path).read_bytes()
