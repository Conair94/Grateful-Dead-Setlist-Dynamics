"""Load source-linked entries into a DataFrame without creating or modifying a database."""
import argparse
from pathlib import Path
import sys

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from setlist.io import SOURCE_DB, read_database


def load_data(db_path=SOURCE_DB):
    import pandas as pd
    with read_database(db_path) as conn:
        return pd.read_sql_query('''SELECT s.show_id, s.show_date, s.venue_name, s.city, s.state,
            ss.id AS source_row_id, ss.set_id, ss.set_sequence, ss.song_sequence,
            ss.song_id, ss.title, ss.segue
            FROM shows s JOIN show_songs ss ON s.show_id=ss.show_id
            ORDER BY s.show_date, s.show_id, ss.set_sequence, ss.song_sequence, ss.id''', conn)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=SOURCE_DB)
    args = parser.parse_args()
    print(load_data(args.db).head(10).to_string(index=False))
