"""Preserve and verify a standalone SQLite snapshot, or restore it to a NEW path."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from setlist.io import ROOT, SOURCE_DB, read_database, sha256, write_json


def verify(path):
    with read_database(path) as conn:
        if conn.execute('PRAGMA integrity_check').fetchone()[0] != 'ok' or conn.execute('PRAGMA foreign_key_check').fetchall():
            raise ValueError('Snapshot integrity or foreign-key check failed')
        return {table: conn.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
                for table in ['shows', 'songs', 'show_songs']}


def snapshot(source=SOURCE_DB, destination=ROOT / 'data/snapshots'):
    source = Path(source).resolve(strict=True)
    if Path(str(source) + '-wal').exists():
        raise ValueError('Create a standalone checkpointed copy before snapshotting a WAL database')
    digest = sha256(source)
    folder = Path(destination) / digest
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / 'grateful_dead.db'
    if not target.exists():
        with target.open('xb') as stream, source.open('rb') as original:
            shutil.copyfileobj(original, stream)
    if sha256(target) != digest or sha256(source) != digest:
        raise ValueError('Snapshot hash mismatch or concurrent source change')
    counts = verify(target)
    # A restore is verified independently before recording success.
    with tempfile.TemporaryDirectory() as tmp:
        restored = Path(tmp) / 'restored.db'
        shutil.copyfile(target, restored)
        if sha256(restored) != digest or verify(restored) != counts:
            raise ValueError('Restore verification failed')
    manifest = {'schema_version': 1, 'sha256': digest, 'bytes': target.stat().st_size,
                'counts': counts, 'restore_verified': True,
                'distribution': 'local backup; upstream redistribution status unresolved'}
    write_json(folder / 'manifest.json', manifest, pretty=True)
    return folder


def restore(folder, destination):
    folder, destination = Path(folder), Path(destination)
    manifest = json.loads((folder / 'manifest.json').read_text())
    source = folder / 'grateful_dead.db'
    if sha256(source) != manifest['sha256'] or verify(source) != manifest['counts']:
        raise ValueError('Snapshot does not match its manifest')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('xb') as stream, source.open('rb') as original:
        shutil.copyfileobj(original, stream)
    if sha256(destination) != manifest['sha256']:
        raise ValueError('Restored hash mismatch')
    verify(destination)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=SOURCE_DB)
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'data/snapshots')
    parser.add_argument('--restore-from', type=Path)
    parser.add_argument('--restore-to', type=Path)
    args = parser.parse_args()
    if bool(args.restore_from) != bool(args.restore_to):
        parser.error('--restore-from and --restore-to must be used together')
    print(restore(args.restore_from, args.restore_to) if args.restore_from else snapshot(args.db, args.output_dir))


if __name__ == '__main__':
    main()
