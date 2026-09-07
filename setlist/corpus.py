"""Deterministic source views; no historical corrections are inferred here."""
from collections import Counter, defaultdict
from datetime import date
import hashlib
import json
from pathlib import Path

from .io import ROOT, SOURCE_DB, read_database, sha256

VIEW_VERSION = '2'
ANNOTATIONS = ROOT / 'data/annotations.json'


def classify_sets(set_lens):
    """Ordinal labels only. Length does not establish an encore."""
    return [f'set{i + 1}' for i in range(len(set_lens))]


def read_dataset(db_path=SOURCE_DB, annotations_path=ANNOTATIONS):
    db_path = Path(db_path).resolve(strict=True)
    if Path(str(db_path) + '-wal').exists():
        raise ValueError('Export a standalone checkpointed snapshot; a main-file hash cannot identify WAL contents')
    source_hash = sha256(db_path)
    annotations = {'schema_version': 1, 'shows': {}, 'sets': {}}
    annotation_hash = None
    if annotations_path is not None:
        annotation_bytes = Path(annotations_path).read_bytes()
        annotation_hash = hashlib.sha256(annotation_bytes).hexdigest()
        annotations = json.loads(annotation_bytes)
        if annotations.get('schema_version') != 1:
            raise ValueError('Unsupported annotation schema')
    with read_database(db_path) as conn:
        songs = [dict(r) for r in conn.execute('SELECT song_id, title FROM songs ORDER BY song_id')]
        shows = [dict(r) for r in conn.execute('SELECT * FROM shows ORDER BY show_date, show_id')]
        entries = [dict(r) for r in conn.execute('''SELECT * FROM show_songs
            ORDER BY show_id, set_sequence, song_sequence, id''')]
    catalog = {s['song_id'] for s in songs}
    show_ids = {s['show_id'] for s in shows}
    if (len(catalog) != len(songs) or len(show_ids) != len(shows)
            or any(not isinstance(identity, str) or not identity.strip() for identity in catalog | show_ids)):
        raise ValueError('Source identities must be non-null and unique')
    grouped = defaultdict(list)
    for row in entries:
        if row['show_id'] not in show_ids or row['song_id'] not in catalog:
            raise ValueError(f"Orphan source entry {row['id']}")
        grouped[row['show_id']].append(row)
    coverage = defaultdict(lambda: {'shows': 0, 'populated': 0, 'sequence_eligible': 0})
    exclusions = []
    for show in shows:
        date_text = (show['show_date'] or '').split('T')[0]
        issues = []
        try:
            date.fromisoformat(date_text)
        except ValueError:
            issues.append('invalid_date')
        show['date'] = date_text
        rows = grouped[show['show_id']]
        positions = Counter((r['set_sequence'], r['song_sequence']) for r in rows)
        if any(n > 1 for n in positions.values()):
            issues.append('ambiguous_order')
        if any(not isinstance(r[k], int) or r[k] < 1 for r in rows
               for k in ['set_sequence', 'song_sequence']):
            issues.append('invalid_order')
        sets = defaultdict(list)
        for row in rows:
            sets[row['set_sequence']].append(row)
        ordinals = list(sets)
        if ordinals and all(isinstance(n, int) and n > 0 for n in ordinals) and ordinals != list(range(1, max(ordinals) + 1)):
            issues.append('set_sequence_gap')
        source_set_ordinals = defaultdict(set)
        for row in rows:
            source_set_ordinals[row['set_id']].add(row['set_sequence'])
        if any(len(values) > 1 for values in source_set_ordinals.values()):
            issues.append('ambiguous_set_identity')
        show['sets'] = []
        for ordinal, set_rows in sets.items():
            set_ids = {r['set_id'] for r in set_rows}
            if len(set_ids) != 1 or any(not isinstance(identity, str) or not identity.strip() for identity in set_ids):
                issues.append('ambiguous_set_identity')
            positions_in_set = {r['song_sequence'] for r in set_rows}
            if all(isinstance(p, int) for p in positions_in_set) and positions_in_set != set(range(1, max(positions_in_set) + 1)):
                issues.append('sequence_gap')
            set_id = set_rows[0]['set_id']
            assertion = annotations.get('sets', {}).get(set_id)
            role = 'unknown'
            if assertion:
                if assertion.get('role') not in ['encore', 'regular', 'unknown'] or not assertion.get('source_url') or not assertion.get('reason'):
                    raise ValueError(f'Unsourced or invalid set annotation: {set_id}')
                role = assertion['role']
            show['sets'].append({'id': set_id, 'ordinal': ordinal,
                                 'type': 'epilogue' if role == 'encore' else f'set{ordinal}',
                                 'role': role, 'role_status': 'sourced' if assertion else 'unverified',
                                 'assertion': assertion, 'entries': set_rows})
        note = annotations.get('shows', {}).get(show['show_id'], {})
        completeness = note.get('completeness', 'unknown') if rows else 'no_rows'
        if completeness not in ['unknown', 'partial', 'complete', 'no_rows']:
            raise ValueError('Invalid completeness annotation')
        if completeness in ['partial', 'complete'] and not note.get('source_url'):
            raise ValueError('Completeness assertion requires a source URL')
        if completeness == 'partial':
            issues.append('documented_partial')
        if not rows:
            issues.append('no_rows')
        show.update(issues=sorted(set(issues)), completeness=completeness,
                    annotation=note, sequence_eligible=not issues)
        year = date_text[:4] if 'invalid_date' not in issues else 'unknown'
        coverage[year]['shows'] += 1
        coverage[year]['populated'] += bool(rows)
        coverage[year]['sequence_eligible'] += show['sequence_eligible']
        if issues:
            exclusions.append({'show_id': show['show_id'], 'date': date_text, 'reasons': show['issues']})
    if sha256(db_path) != source_hash:
        raise ValueError('Database changed during export; retry with a stable snapshot')
    manifest = {'view_version': VIEW_VERSION, 'source_sha256': source_hash,
                'annotations_sha256': annotation_hash,
                'shows': len(shows), 'populated_shows': sum(bool(s['sets']) for s in shows),
                'sequence_eligible_shows': sum(s['sequence_eligible'] for s in shows),
                'songs': len(songs), 'rows': len(entries),
                'coverage_by_year': dict(sorted(coverage.items())), 'excluded_from_sequences': exclusions,
                'set_role_policy': 'source ordinals; encore only with a sourced annotation',
                'completeness_policy': 'nonempty does not establish complete'}
    return {'songs': songs, 'shows': shows, 'manifest': manifest}
