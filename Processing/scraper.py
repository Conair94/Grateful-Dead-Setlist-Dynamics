"""Refresh a working SQLite copy with validated, transactional API responses."""
import argparse
from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import sqlite3
import sys
import time

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import requests
from setlist.io import SOURCE_DB, WORKING_DB, read_database

BASE_URL = 'https://api.gratefulstats.com/deadapi/v2/'
RATE_LIMIT_DELAY = 7
REQUEST_TIMEOUT = (10, 60)
logger = logging.getLogger(__name__)


def valid_id(value):
    return isinstance(value, str) and bool(value.strip())


def get_headers():
    key = os.environ.get('GRATEFUL_STATS_API_KEY')
    user = os.environ.get('GRATEFUL_STATS_API_USER_ID')
    if not key or not user:
        raise ValueError('Set GRATEFUL_STATS_API_KEY and GRATEFUL_STATS_API_USER_ID')
    return {'apiKey': key, 'apiUserId': user}


def validate_keys():
    response = requests.get(BASE_URL + 'keytest/validatekey', headers=get_headers(), timeout=REQUEST_TIMEOUT)
    time.sleep(RATE_LIMIT_DELAY)
    return response.ok and any(s in response.text.lower() for s in ['key works', 'key valid'])


def fetch_data(endpoint, max_retries=3):
    headers = get_headers()
    for attempt in range(max_retries):
        try:
            response = requests.get(BASE_URL + endpoint, headers=headers, timeout=REQUEST_TIMEOUT)
            time.sleep(RATE_LIMIT_DELAY)
            if response.ok:
                try:
                    return response.json()
                except ValueError:
                    logger.error('Non-JSON response for %s', endpoint)
                    return None
            if response.status_code != 429 and response.status_code < 500:
                logger.error('HTTP %s for %s', response.status_code, endpoint)
                return None
            retry_after = response.headers.get('Retry-After', '')
            delay = min(60, max(RATE_LIMIT_DELAY, int(retry_after))) if retry_after.isdigit() else min(60, 10 * (attempt + 1))
        except requests.RequestException:
            logger.warning('Request failed for %s (attempt %s)', endpoint, attempt + 1)
            delay = RATE_LIMIT_DELAY
        if attempt + 1 < max_retries:
            time.sleep(delay)
    return None


def setup_database(db_path=WORKING_DB):
    path = Path(db_path).resolve()
    if path == SOURCE_DB.resolve():
        raise ValueError('The preserved source database is read-only; use data/working/ or --db with another path')
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute('PRAGMA foreign_keys = ON')
    conn.executescript('''
        CREATE TABLE IF NOT EXISTS shows (
            show_id TEXT PRIMARY KEY NOT NULL, show_date TEXT, venue_id TEXT,
            venue_name TEXT, city TEXT, state TEXT, country TEXT);
        CREATE TABLE IF NOT EXISTS songs (song_id TEXT PRIMARY KEY NOT NULL, title TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS show_songs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            show_id TEXT NOT NULL REFERENCES shows(show_id), set_id TEXT NOT NULL,
            set_sequence INTEGER NOT NULL CHECK(set_sequence > 0),
            song_sequence INTEGER NOT NULL CHECK(song_sequence > 0),
            song_id TEXT NOT NULL REFERENCES songs(song_id), title TEXT NOT NULL,
            segue BOOLEAN CHECK(segue IN (0, 1)));
        CREATE INDEX IF NOT EXISTS idx_show_id ON show_songs(show_id);
        CREATE INDEX IF NOT EXISTS idx_song_id ON show_songs(song_id);
        CREATE INDEX IF NOT EXISTS idx_show_order ON show_songs(show_id, set_sequence, song_sequence, id);
        CREATE TABLE IF NOT EXISTS acquisitions (
            id INTEGER PRIMARY KEY, endpoint TEXT NOT NULL, fetched_at TEXT NOT NULL,
            status TEXT NOT NULL, response_json TEXT, error TEXT);
        CREATE TABLE IF NOT EXISTS fetch_status (
            show_id TEXT PRIMARY KEY REFERENCES shows(show_id), status TEXT NOT NULL,
            last_attempt TEXT NOT NULL, acquisition_id INTEGER REFERENCES acquisitions(id));
        CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, description TEXT NOT NULL);
        INSERT OR IGNORE INTO schema_migrations VALUES (1, 'Working-copy acquisition history and ordered index');
    ''')
    conn.commit()
    return conn


def record_acquisition(conn, endpoint, status, payload, error=None, show_id=None):
    now = datetime.now(timezone.utc).isoformat()
    result = conn.execute('''INSERT INTO acquisitions(endpoint, fetched_at, status, response_json, error)
        VALUES (?, ?, ?, ?, ?)''', (endpoint, now, status, json.dumps(payload, allow_nan=False) if payload is not None else None, error))
    if show_id is not None:
        conn.execute('''INSERT INTO fetch_status VALUES (?, ?, ?, ?)
            ON CONFLICT(show_id) DO UPDATE SET status=excluded.status,
            last_attempt=excluded.last_attempt, acquisition_id=excluded.acquisition_id''',
            (show_id, status, now, result.lastrowid))


def scrape_shows_for_year(year, conn):
    endpoint = f'years/getyeardata/{year}'
    data = fetch_data(endpoint)
    shows = data.get('ShowsOneYear') if isinstance(data, dict) else None
    if not isinstance(shows, list) or any(not isinstance(s, dict) or not valid_id(s.get('showId')) for s in shows):
        with conn:
            record_acquisition(conn, endpoint, 'failed' if data is None else 'invalid', data, 'Missing or invalid ShowsOneYear')
        return []
    with conn:
        for show in shows:
            conn.execute('''INSERT INTO shows VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(show_id) DO UPDATE SET show_date=excluded.show_date,
                venue_id=excluded.venue_id, venue_name=excluded.venue_name,
                city=excluded.city, state=excluded.state, country=excluded.country''',
                tuple(show.get(k) for k in ['showId', 'showDate', 'venueId', 'venue', 'city', 'state', 'country']))
        record_acquisition(conn, endpoint, 'success', data)
    return shows


def validate_detail(data, show_id):
    if not valid_id(show_id):
        raise ValueError('Invalid show identity')
    if not isinstance(data, list) or len(data) != 1 or not isinstance(data[0], dict):
        raise ValueError('Expected one show detail object')
    detail = data[0]
    if detail.get('showId', show_id) != show_id or not isinstance(detail.get('sets'), list):
        raise ValueError('Mismatched identity or missing sets')
    entries, positions, set_ids, ordinals = [], set(), set(), set()
    for item in detail['sets']:
        if not isinstance(item, dict) or not valid_id(item.get('setId')) or not isinstance(item.get('songs'), list):
            raise ValueError('Invalid set identity or songs list')
        ordinal = item.get('sequence')
        if type(ordinal) is not int or ordinal < 1 or ordinal in ordinals or item['setId'] in set_ids:
            raise ValueError('Invalid or duplicate set ordinal/identity')
        ordinals.add(ordinal)
        set_ids.add(item['setId'])
        for song in item['songs']:
            if not isinstance(song, dict):
                raise ValueError('Invalid song object')
            position = song.get('songSequence')
            if type(position) is not int or position < 1 or (ordinal, position) in positions:
                raise ValueError('Invalid or ambiguous song order')
            if not valid_id(song.get('songId')) or not isinstance(song.get('title'), str) or not song['title'].strip():
                raise ValueError('Missing song identity or title')
            segue = song.get('segue')
            if segue not in (None, False, True, 0, 1):
                raise ValueError('Invalid segue value')
            positions.add((ordinal, position))
            entries.append((show_id, item['setId'], ordinal, position, song['songId'], song['title'], segue))
    return sorted(entries, key=lambda e: (e[2], e[3]))


def scrape_show_details(show_id, conn):
    endpoint = f'shows/getshowdatabyshowid/{show_id}'
    data = fetch_data(endpoint)
    try:
        if data is None:
            raise ValueError('Request failed; existing entries retained')
        entries = validate_detail(data, show_id)
    except ValueError as exc:
        with conn:
            record_acquisition(conn, endpoint, 'failed' if data is None else 'invalid', data, str(exc), show_id)
        return False
    with conn:
        # Empty source responses are recorded, but never erase previously acquired rows.
        if entries:
            for entry in entries:
                conn.execute('''INSERT INTO songs VALUES (?, ?) ON CONFLICT(song_id)
                    DO UPDATE SET title=excluded.title''', (entry[4], entry[5]))
                conn.execute('UPDATE show_songs SET title=? WHERE song_id=?', (entry[5], entry[4]))
            old = conn.execute('''SELECT show_id, set_id, set_sequence, song_sequence, song_id, title, segue
                FROM show_songs WHERE show_id=? ORDER BY set_sequence, song_sequence, id''', (show_id,)).fetchall()
            if old != entries:
                conn.execute('DELETE FROM show_songs WHERE show_id=?', (show_id,))
                conn.executemany('''INSERT INTO show_songs
                    (show_id, set_id, set_sequence, song_sequence, song_id, title, segue)
                    VALUES (?, ?, ?, ?, ?, ?, ?)''', entries)
        record_acquisition(conn, endpoint, 'success_nonempty' if entries else 'success_empty', data, show_id=show_id)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=WORKING_DB)
    parser.add_argument('--start-year', type=int, default=1965)
    parser.add_argument('--end-year', type=int, default=1995)
    parser.add_argument('--refresh', action='store_true', help='Revisit successfully fetched shows, including empty responses')
    args = parser.parse_args()
    if not 1965 <= args.start_year <= args.end_year <= 1995:
        parser.error('Years must satisfy 1965 <= start <= end <= 1995')
    if args.db.resolve() == SOURCE_DB.resolve():
        parser.error('Use a working database; the preserved source must not be overwritten')
    logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
    if not validate_keys():
        raise SystemExit('API key validation failed')
    # Initialize a separate working copy so all existing raw assertions remain recoverable.
    args.db.parent.mkdir(parents=True, exist_ok=True)
    if not args.db.exists() and SOURCE_DB.exists():
        with read_database(SOURCE_DB) as source:
            dest = sqlite3.connect(args.db)
            try:
                source.backup(dest)
            finally:
                dest.close()
    conn = setup_database(args.db)
    try:
        for year in range(args.start_year, args.end_year + 1):
            for show in scrape_shows_for_year(year, conn):
                status = conn.execute('SELECT status FROM fetch_status WHERE show_id=?', (show['showId'],)).fetchone()
                if not args.refresh and status and status[0] in ('success_nonempty', 'success_empty'):
                    continue
                scrape_show_details(show['showId'], conn)
    finally:
        conn.close()


if __name__ == '__main__':
    main()
