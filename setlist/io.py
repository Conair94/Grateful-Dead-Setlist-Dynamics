"""Repository paths and safe artifact/database I/O."""
from contextlib import contextmanager
import hashlib
import gzip
import json
import os
from pathlib import Path
import sqlite3
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DB = ROOT / 'data/raw/grateful_dead.db'
WORKING_DB = ROOT / 'data/working/grateful_dead.db'


def sha256(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


@contextmanager
def read_database(path=SOURCE_DB):
    path = Path(path).resolve(strict=True)
    conn = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA query_only = ON')
    conn.execute('BEGIN')
    try:
        yield conn
    finally:
        conn.close()


def write_json(path, value, *, pretty=False):
    """Replace a derived artifact only after valid JSON has been fully written."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_path = tempfile.mkstemp(prefix='.' + path.name, dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(value, stream, ensure_ascii=False, allow_nan=False,
                      indent=2 if pretty else None, separators=None if pretty else (',', ':'))
            stream.write('\n')
        os.replace(temp_path, path)
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def compress_json(path):
    """Deterministic gzip companion, decoded explicitly by the static client."""
    path = Path(path)
    path.with_suffix(path.suffix + '.gz').write_bytes(gzip.compress(path.read_bytes(), mtime=0))
