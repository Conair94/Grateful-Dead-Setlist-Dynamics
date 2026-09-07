from pathlib import Path
from Processing.scraper import setup_database


def database(folder, n=12):
    path = Path(folder) / 'fixture.db'
    conn = setup_database(path)
    for i in range(n):
        show, song = f'show-{i}', 'new-song' if i == n - 1 else 'song'
        conn.execute('INSERT INTO shows(show_id,show_date,venue_name) VALUES(?,?,?)',
                     (show, f'1977-01-{i + 1:02d}', 'Test Venue'))
        conn.execute('INSERT OR IGNORE INTO songs VALUES (?, ?)', (song, 'New Title' if song == 'new-song' else 'Title'))
        conn.execute('''INSERT INTO show_songs(show_id,set_id,set_sequence,song_sequence,song_id,title,segue)
            VALUES(?,?,1,1,?,?,0)''', (show, 'set-' + show, song, 'New Title' if song == 'new-song' else 'Title'))
    conn.commit()
    return path, conn
