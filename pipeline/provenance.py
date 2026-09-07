"""Explicit provenance gates; search-title matching is not artist verification."""
import hashlib
from datetime import date
import json
import re
from pathlib import Path


def source_id(url):
    return hashlib.sha256(url.encode()).hexdigest()[:24]


def output_filename(title, suffix='features'):
    safe = re.sub(r'[^\w.() -]', '_', title).replace(' ', '_').strip('.') or 'untitled'
    return f'{safe}_{hashlib.sha256(title.encode()).hexdigest()[:12]}_{suffix}.json'


def feature_status(data):
    provenance = data.get('provenance', {})
    if provenance.get('status') == 'excluded':
        return 'excluded'
    versions = data.get('raw_versions', [])
    try:
        for version in versions:
            date.fromisoformat(version.get('recording_date') or '')
    except (TypeError, ValueError):
        return 'unverified'
    if (provenance.get('status') == 'verified' and provenance.get('reviewer')
            and versions and all(v.get('artist_verified') is True and v.get('source_url')
                                 and v.get('recording_date') for v in versions)
            and not data.get('outlier_flag')):
        return 'verified'
    return 'unverified'


def load_feature_catalog(directory):
    result = {}
    for path in sorted(Path(directory).glob('*.json')):
        data = json.loads(path.read_text())
        if not isinstance(data, dict) or not data.get('song_title'):
            continue
        title = data['song_title']
        if title in result:
            raise ValueError(f'Duplicate feature title: {title}; select one versioned feature directory')
        result[title] = data
    return result
