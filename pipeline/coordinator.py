"""Acquire catalog descriptors with persistent source linkage and explicit refresh."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import importlib.metadata
import logging
import math
from pathlib import Path
import tempfile

from pipeline.audio_fetcher.youtube_searcher import download_audio, search_youtube_live
from pipeline.provenance import load_feature_catalog, output_filename, source_id
from setlist.io import ROOT, SOURCE_DB, read_database, write_json

logger = logging.getLogger(__name__)


def get_all_songs(db_path=SOURCE_DB):
    with read_database(db_path) as conn:
        return [row[0] for row in conn.execute('SELECT DISTINCT title FROM songs ORDER BY title')]


def get_output_filename(song_title):
    return output_filename(song_title)


def average_features(feature_list):
    keys = sorted({key for features in feature_list for key in features})
    result = {}
    for key in keys:
        values = [features[key] for features in feature_list
                  if isinstance(features.get(key), (int, float)) and math.isfinite(features[key])]
        if values:
            result[key] = sum(values) / len(values)
    return result


def check_for_outliers(versions):
    reasons = []
    for key, threshold in [('rhythm.bpm', 60), ('rhythm.danceability', .4)]:
        values = [v['features'][key] for v in versions if key in v['features']]
        if len(values) >= 2 and max(values) - min(values) > threshold:
            reasons.append(f'{key} spread exceeds review threshold {threshold}')
    return reasons or None


def process_single_version(video, song_title, temp_dir):
    from pipeline.mood_extractor.essentia_processor import extract_mood_features
    Path(temp_dir).mkdir(parents=True, exist_ok=True)
    # Every version owns its temporary directory, including exceptional exits.
    with tempfile.TemporaryDirectory(prefix='version-', dir=temp_dir) as folder:
        downloaded = download_audio(video['link'], Path(folder) / 'recording.wav', folder)
        features = extract_mood_features(downloaded)
        if not features:
            return None
        try:
            extractor_version = importlib.metadata.version('essentia')
        except importlib.metadata.PackageNotFoundError:
            import essentia
            extractor_version = getattr(essentia, '__version__', 'unknown')
        return {'id': source_id(video['link']), 'source_url': video['link'],
                'title': video['title'], 'views': video.get('viewCount', 0),
                'artist_verified': video.get('artist_verified', False),
                'recording_date': video.get('recording_date'),
                'selection_method': video.get('selection_method', 'manual_url_unverified'),
                'fetched_at': datetime.now(timezone.utc).isoformat(),
                'extractor': {'name': 'Essentia MusicExtractor', 'version': extractor_version},
                'audio_policy': 'bestaudio; WAV; no trimming', 'features': features}


def load_overrides(path):
    import json
    return json.loads(Path(path).read_text()) if Path(path).exists() else {}


def pending_songs(songs, output_dir, overrides, refresh=False):
    existing = load_feature_catalog(output_dir)
    return [s for s in songs if refresh or s not in existing or bool(overrides.get(s))]


def process_song_pipeline(song_title, artist='Grateful Dead', top_n=3,
                          temp_dir=ROOT / 'data/temp', output_dir=ROOT / 'data/processed_v2',
                          overrides=None, refresh=False):
    if Path(output_dir).resolve() in {(ROOT / 'data/processed').resolve(), (ROOT / 'data/refined').resolve()}:
        raise ValueError('Use a new output directory; historical feature snapshots are preserved')
    overrides = overrides if overrides is not None else load_overrides(ROOT / 'data/manual_overrides.json')
    manual = overrides.get(song_title, [])
    if any(isinstance(u, str) and u.upper() == 'SKIP' for u in manual):
        return 'SKIPPED_UNFINDABLE'
    if not refresh and not manual and song_title in load_feature_catalog(output_dir):
        return 'SKIPPED'
    if manual:
        videos = []
        for value in manual:
            item = {'url': value} if isinstance(value, str) else value
            videos.append({'id': source_id(item['url']), 'link': item['url'],
                           'title': item.get('title', f'Manual source: {song_title}'),
                           'artist_verified': item.get('artist_verified', False),
                           'recording_date': item.get('recording_date'),
                           'selection_method': 'manual_source'})
    else:
        videos = search_youtube_live(song_title, artist, top_n)
    videos = list({v['link']: v for v in videos}.values())
    if not videos:
        return None
    versions = []
    with ThreadPoolExecutor(max_workers=min(3, len(videos))) as pool:
        # map preserves input order regardless of worker completion order.
        futures = [pool.submit(process_single_version, v, song_title, temp_dir) for v in videos]
        for future in futures:
            try:
                result = future.result()
                if result:
                    versions.append(result)
            except Exception:
                logger.exception('Recording extraction failed for %s', song_title)
    if not versions:
        return None
    versions.sort(key=lambda v: v['source_url'])
    outliers = check_for_outliers(versions)
    data = {'song_title': song_title, 'artist': artist, 'num_versions_processed': len(versions),
            'average_features': average_features([v['features'] for v in versions]),
            'raw_versions': versions, 'outlier_flag': bool(outliers), 'outlier_reasons': outliers,
            'provenance': {'status': 'unverified', 'reason': 'A named reviewer must confirm artist and recording date before research use'}}
    write_json(Path(output_dir) / get_output_filename(song_title), data, pretty=True)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=SOURCE_DB)
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'data/processed_v2')
    parser.add_argument('--overrides', type=Path, default=ROOT / 'data/manual_overrides.json')
    parser.add_argument('--limit', type=int, default=3, help='Maximum songs; 0 means all')
    parser.add_argument('--artist', default='Grateful Dead')
    parser.add_argument('--refresh', action='store_true')
    args = parser.parse_args()
    if args.limit < 0:
        parser.error('Limit must be nonnegative')
    logging.basicConfig(level=logging.INFO)
    overrides = load_overrides(args.overrides)
    songs = pending_songs(get_all_songs(args.db), args.output_dir, overrides, args.refresh)
    if args.limit:
        songs = songs[:args.limit]
    outcomes = []
    for song in songs:
        try:
            result = process_song_pipeline(song, args.artist, output_dir=args.output_dir, overrides=overrides, refresh=args.refresh)
            status = 'processed' if isinstance(result, dict) else result or 'failed'
        except Exception:
            logger.exception('Song failed: %s', song)
            status = 'failed'
        outcomes.append({'song_title': song, 'status': status})
        write_json(args.output_dir / 'run_status.json', outcomes, pretty=True)
    print(f'Processed {sum(o["status"] == "processed" for o in outcomes)} of {len(songs)} selected songs')


if __name__ == '__main__':
    main()
