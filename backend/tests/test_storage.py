from __future__ import annotations

import hashlib
import os
import sys

import pytest

from app.ingestion.errors import StorageIntegrityError, UnsafeFilenameError
from app.ingestion.storage import PrivateBlobStore

CONTENT = b"synthetic confidential treaty bytes"
CHECKSUM = hashlib.sha256(CONTENT).hexdigest()


def test_checksum_and_store_roundtrip(tmp_path):
    store = PrivateBlobStore(tmp_path / "blobs")
    blob = store.store(CONTENT)
    assert blob.sha256 == CHECKSUM
    assert blob.size_bytes == len(CONTENT)
    assert blob.storage_path == CHECKSUM
    assert store.read(blob.storage_path) == CONTENT
    assert store.root.is_dir()


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX 0600 file mode is not enforced on Windows")
def test_private_file_permissions(tmp_path):
    store = PrivateBlobStore(tmp_path / "blobs")
    blob = store.store(CONTENT)
    stored_file = store.root / blob.storage_path
    assert os.stat(stored_file).st_mode & 0o777 == 0o600
    assert os.stat(store.root).st_mode & 0o777 == 0o700


def test_duplicate_store_is_idempotent(tmp_path):
    store = PrivateBlobStore(tmp_path / "blobs")
    first = store.store(CONTENT)
    second = store.store(CONTENT)
    assert first == second
    assert len(list(store.root.iterdir())) == 1


def test_corrupt_existing_blob_detected(tmp_path):
    store = PrivateBlobStore(tmp_path / "blobs")
    store.store(CONTENT)
    (store.root / CHECKSUM).write_bytes(b"tampered")
    with pytest.raises(StorageIntegrityError):
        store.store(CONTENT)


@pytest.mark.parametrize("bad_path", ["../secret", "/etc/passwd", "abc", "A" * 64, "a" * 64 + ".txt", ""])
def test_invalid_storage_paths_rejected(tmp_path, bad_path):
    store = PrivateBlobStore(tmp_path / "blobs")
    with pytest.raises(UnsafeFilenameError):
        store.read(bad_path)
