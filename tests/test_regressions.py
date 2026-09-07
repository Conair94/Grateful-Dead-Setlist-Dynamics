"""Regression coverage for the failures reproduced in the September audit."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from Processing import scraper
from Processing.export_show_data import classify_sets
from models.setlist_forecasting.dataset import split_shows


class AuditRegressions(unittest.TestCase):
    def test_reimport_reconciles_instead_of_duplicating(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = scraper.setup_database(Path(tmp) / 'fixture.db')
            conn.execute("INSERT INTO shows(show_id) VALUES ('show')")
            conn.commit()
            payload = [{'sets': [{'setId': 'set', 'sequence': 1, 'songs': [
                {'songId': 'song', 'title': 'Title', 'songSequence': 1, 'segue': False}
            ]}]}]
            with patch.object(scraper, 'fetch_data', return_value=payload):
                scraper.scrape_show_details('show', conn)
                scraper.scrape_show_details('show', conn)
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM show_songs').fetchone()[0], 1)
            self.assertEqual(conn.execute('PRAGMA foreign_keys').fetchone()[0], 1)
            conn.close()

    def test_third_set_is_not_an_asserted_encore(self):
        self.assertEqual(classify_sets([8, 12, 16]), ['set1', 'set2', 'set3'])
        self.assertEqual(classify_sets([8, 2]), ['set1', 'set2'])

    def test_same_date_events_stay_together(self):
        shows = [{'show_id': str(i), 'date': f'1977-01-{i // 2 + 1:02d}'} for i in range(12)]
        for mode in ['random', 'temporal']:
            parts = split_shows(shows, mode=mode, train=.6, val=.2)
            dates = [{s['date'] for s in part} for part in parts]
            self.assertFalse(dates[0] & dates[1] or dates[1] & dates[2] or dates[0] & dates[2])


if __name__ == '__main__':
    unittest.main()
