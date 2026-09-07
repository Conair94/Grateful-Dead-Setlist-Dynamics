"""Export all source shows, coverage, identities and explicitly qualified catalog descriptors."""
import argparse
from bisect import bisect_left, bisect_right
from collections import defaultdict
import math
from pathlib import Path
import sys

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.provenance import feature_status, load_feature_catalog
from setlist.corpus import classify_sets, read_dataset
from setlist.io import ROOT, SOURCE_DB, write_json, compress_json

FEATURE_MAP = {
    'loudness': 'lowlevel.loudness_ebu128.integrated', 'tempo': 'rhythm.bpm',
    'danceability': 'rhythm.danceability', 'brightness': 'lowlevel.spectral_centroid.mean',
    'dynamics': 'lowlevel.loudness_ebu128.loudness_range',
}


def load_refined_features(refined_dir):
    out = {}
    for title, data in load_feature_catalog(refined_dir).items():
        raw = {label: round(float(data['average_features'][key]), 3)
               for label, key in FEATURE_MAP.items()
               if isinstance(data.get('average_features', {}).get(key), (int, float))
               and math.isfinite(data['average_features'][key])}
        if raw:
            out[title] = {'raw': raw, 'status': feature_status(data),
                          'sources': [{'title': v.get('title', ''),
                                       'url': v.get('source_url') or (f"https://www.youtube.com/watch?v={v['id']}" if v.get('id') and not v['id'].startswith('manual_') else None),
                                       'recording_date': v.get('recording_date')}
                                      for v in data.get('raw_versions', [])]}
    return out


def percentile_ranks(features):
    """Descriptive raw-value ranks; never presented as recording-bias correction."""
    groups = defaultdict(list)
    for item in features.values():
        if item['status'] != 'excluded':
            for key, val in item['raw'].items():
                groups[key].append(val)
    groups = {key: sorted(values) for key, values in groups.items()}
    return {title: {key: round((bisect_left(groups[key], val) + bisect_right(groups[key], val)) / (2 * len(groups[key])), 4)
                    for key, val in item['raw'].items()}
            for title, item in features.items() if item['status'] != 'excluded'}


def export(db_path=SOURCE_DB, refined_dir=ROOT / 'data/refined', output_path=ROOT / 'docs/data/shows.json'):
    dataset = read_dataset(db_path)
    features = load_refined_features(refined_dir)
    pct = percentile_ranks(features)
    songs, index = [], {}
    for song in dataset['songs']:
        title = song['title']
        index[song['song_id']] = len(songs)
        item = {'id': song['song_id'], 't': title, 'feature_status': 'missing'}
        if title in features:
            item.update(feature_status=features[title]['status'], sources=features[title]['sources'])
            if title in pct:
                item.update(raw=features[title]['raw'], pct=pct[title])
        songs.append(item)
    shows = []
    for show in dataset['shows']:
        shows.append({'id': show['show_id'], 'date': show['date'],
                      'venue': show['venue_name'] or '', 'city': show['city'] or '',
                      'state': show['state'] or '', 'country': show['country'] or '',
                      'completeness': show['completeness'], 'issues': show['issues'],
                      'sequence_eligible': show['sequence_eligible'], 'annotation': show['annotation'],
                      'sets': [{'id': group['id'], 'ordinal': group['ordinal'], 'type': group['type'],
                                'role': group['role'], 'role_status': group['role_status'],
                                'songs': [[index[r['song_id']], r['segue'], r['id'], r['song_sequence']]
                                          for r in group['entries']]}
                               for group in show['sets']]})
    result = {'manifest': {**dataset['manifest'],
                           'feature_policy': 'raw catalog percentiles; unverified descriptors require explicit opt-in; not performance mood'},
              'features': list(FEATURE_MAP), 'songs': songs, 'shows': shows}
    write_json(output_path, result)
    compress_json(output_path)
    print(f'Exported {len(shows)} source shows and {len(songs)} catalog identities to {output_path}')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=SOURCE_DB)
    parser.add_argument('--refined-dir', type=Path, default=ROOT / 'data/refined')
    parser.add_argument('--output', type=Path, default=ROOT / 'docs/data/shows.json')
    args = parser.parse_args()
    export(args.db, args.refined_dir, args.output)


if __name__ == '__main__':
    main()
