"""Print reproducible database/feature evidence as JSON; never repair source data.

Run from any directory: python3 /path/to/Processing/audit_database.py
Uses only the Python standard library. A missing database fails without creating it.
Audit a quiescent snapshot: the SHA-256 identifies the main database file, not a WAL.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sqlite3


ROOT = Path(__file__).resolve().parents[1]


def audit(db_path, refined_dir):
    db_path = Path(db_path).resolve(strict=True)
    refined_dir = Path(refined_dir).resolve(strict=True)
    if not refined_dir.is_dir():
        raise ValueError("refined_dir must be a directory")
    if Path(str(db_path) + "-wal").exists():
        raise ValueError("Audit a standalone SQLite snapshot without an active WAL")
    before = hashlib.sha256(db_path.read_bytes()).hexdigest()
    conn = sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON")

    def rows(sql):
        return [dict(row) for row in conn.execute(sql)]

    try:
        evidence = {
            "database_sha256": before,
            "database_bytes": db_path.stat().st_size,
            "schema": rows("SELECT type, name, sql FROM sqlite_master "
                           "WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"),
            "integrity_check": rows("PRAGMA integrity_check"),
            "foreign_key_violations": rows("PRAGMA foreign_key_check"),
            "counts": rows("""
                SELECT (SELECT COUNT(*) FROM shows) AS shows,
                       (SELECT COUNT(*) FROM songs) AS songs,
                       (SELECT COUNT(*) FROM show_songs) AS setlist_rows,
                       (SELECT COUNT(DISTINCT show_id) FROM show_songs) AS populated_shows
            """)[0],
            "date_range": rows("SELECT MIN(show_date) AS first, "
                               "MAX(show_date) AS last FROM shows")[0],
            "coverage_by_year": rows("""
                SELECT substr(show_date, 1, 4) AS year, COUNT(*) AS shows,
                       SUM(NOT EXISTS (SELECT 1 FROM show_songs ss
                           WHERE ss.show_id = sh.show_id)) AS empty_shows
                FROM shows sh GROUP BY year ORDER BY year
            """),
            "position_collisions": rows("""
                SELECT ss.show_id, sh.show_date, ss.set_sequence, ss.song_sequence,
                       COUNT(*) AS rows_at_position,
                       GROUP_CONCAT(ss.title, ' | ') AS titles
                FROM show_songs ss JOIN shows sh USING(show_id)
                GROUP BY ss.show_id, ss.set_sequence, ss.song_sequence
                HAVING COUNT(*) > 1 ORDER BY ss.show_id, ss.set_sequence, ss.song_sequence
            """),
            "dates_with_multiple_populated_shows": rows("""
                SELECT substr(show_date, 1, 10) AS date, COUNT(*) AS shows
                FROM shows sh WHERE EXISTS
                    (SELECT 1 FROM show_songs ss WHERE ss.show_id = sh.show_id)
                GROUP BY date HAVING COUNT(*) > 1 ORDER BY date
            """),
            "null_setlist_fields": rows("""
                SELECT SUM(show_id IS NULL) AS show_id, SUM(song_id IS NULL) AS song_id,
                       SUM(set_id IS NULL) AS set_id,
                       SUM(set_sequence IS NULL) AS set_sequence,
                       SUM(song_sequence IS NULL) AS song_sequence,
                       SUM(segue IS NULL) AS segue FROM show_songs
            """)[0],
            "invalid_dates": rows("""
                SELECT show_id, show_date FROM shows
                WHERE show_date IS NULL OR date(substr(show_date,1,10)) IS NULL
                      OR substr(show_date,1,4) NOT BETWEEN '1965' AND '1995'
                ORDER BY show_id
            """),
            "duplicate_song_titles": rows("""
                SELECT title, COUNT(*) AS n FROM songs
                GROUP BY title HAVING COUNT(*) > 1 ORDER BY title
            """),
            "title_mismatch_rows": rows("""
                SELECT COUNT(*) AS n FROM show_songs ss JOIN songs s USING(song_id)
                WHERE ss.title != s.title OR ss.title IS NULL
            """)[0]["n"],
            "sequence_gap_sets": rows("""
                SELECT show_id, set_sequence FROM show_songs
                GROUP BY show_id, set_sequence
                HAVING MIN(song_sequence) != 1
                    OR MAX(song_sequence) != COUNT(DISTINCT song_sequence)
                ORDER BY show_id, set_sequence
            """),
            "long_third_or_later_sets": rows("""
                SELECT COUNT(*) AS sets, SUM(n) AS rows FROM
                    (SELECT COUNT(*) AS n FROM show_songs
                     GROUP BY show_id, set_sequence
                     HAVING set_sequence >= 3 AND COUNT(*) > 2)
            """)[0],
            "repeated_song_groups": rows("""
                SELECT COUNT(DISTINCT show_id) AS shows, COUNT(*) AS show_song_groups
                FROM (SELECT show_id, song_id FROM show_songs
                      GROUP BY show_id, song_id HAVING COUNT(*) > 1)
            """)[0],
            "shows_with_fewer_than_five_rows": rows("""
                SELECT COUNT(*) AS n FROM (SELECT show_id FROM show_songs
                    GROUP BY show_id HAVING COUNT(*) < 5)
            """)[0]["n"],
            "segue_counts": rows("SELECT segue, COUNT(*) AS n FROM show_songs "
                                 "GROUP BY segue ORDER BY segue"),
            "ordered_show_query_plan": rows("""
                EXPLAIN QUERY PLAN SELECT song_id, set_sequence, song_sequence
                FROM show_songs WHERE show_id = 'audit-example'
                ORDER BY set_sequence, song_sequence
            """),
        }
        titles = {row[0] for row in conn.execute("SELECT title FROM songs")}
    finally:
        conn.close()

    features = []
    feature_digest = hashlib.sha256()
    for path in sorted(refined_dir.glob("*_refined.json")):
        blob = path.read_bytes()
        feature_digest.update(path.name.encode() + b"\0" + blob + b"\0")
        features.append(json.loads(blob))
    feature_titles = Counter(d["song_title"] for d in features)
    evidence["refined_features"] = {
        "files": len(features),
        "sha256_sorted_filenames_and_contents": feature_digest.hexdigest(),
        "missing_catalog_titles": sorted(titles - feature_titles.keys()),
        "extra_titles": sorted(feature_titles.keys() - titles),
        "duplicate_titles": sorted(t for t, n in feature_titles.items() if n > 1),
        "normalized_feature_count_distribution": dict(sorted(Counter(
            len(d.get("normalized_features", {})) for d in features).items())),
        "raw_version_count_distribution": dict(sorted(Counter(
            len(d.get("raw_versions", [])) for d in features).items())),
        "mood_valence_arousal_keys": sorted({
            k for d in features for k in d.get("average_features", {})
            if any(term in k.lower() for term in ["mood", "valence", "arousal"])
        }),
        "titles_with_nonfinite_features": sorted({
            d["song_title"] for d in features
            for field in ["average_features", "normalized_features"]
            for value in d.get(field, {}).values()
            if isinstance(value, (int, float)) and not math.isfinite(value)
        }),
    }
    after = hashlib.sha256(db_path.read_bytes()).hexdigest()
    if before != after:
        raise RuntimeError("Database changed during audit; repeat on a stable snapshot")
    evidence["database_hash_unchanged"] = True
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=ROOT / "data/raw/grateful_dead.db")
    parser.add_argument("--refined-dir", type=Path, default=ROOT / "data/refined")
    args = parser.parse_args()
    print(json.dumps(audit(args.db, args.refined_dir), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
