import gzip
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from Processing import scraper
from Processing.export_graph_data import export_graph_data
from Processing.export_show_data import export
from Processing.snapshot_database import snapshot, restore
from setlist.corpus import read_dataset
from setlist.io import SOURCE_DB, read_database, sha256
from tests.fixtures import database


class DataTests(unittest.TestCase):
    def test_missing_read_never_creates_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'absent.db'
            with self.assertRaises(FileNotFoundError):
                with read_database(path): pass
            self.assertFalse(path.exists())

    def test_source_write_guard(self):
        with self.assertRaises(ValueError): scraper.setup_database(SOURCE_DB)

    def test_read_connection_rejects_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, conn = database(tmp); conn.close()
            with read_database(path) as ro:
                with self.assertRaises(Exception): ro.execute('DELETE FROM shows')

    def test_export_identity_coverage_and_ambiguous_sequence_exclusion(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, conn = database(tmp)
            conn.execute("INSERT INTO shows(show_id,show_date) VALUES('empty','1965-01-01')")
            conn.execute("UPDATE shows SET show_date='1977-01-01' WHERE show_id='show-1'")
            conn.execute("INSERT INTO show_songs(show_id,set_id,set_sequence,song_sequence,song_id,title,segue) VALUES('show-2','set-show-2',1,1,'song','Title',0)")
            conn.commit(); conn.close()
            before = sha256(path)
            data = read_dataset(path)
            self.assertEqual(data['manifest']['shows'], 13)
            self.assertEqual(data['manifest']['sequence_eligible_shows'], 11)
            graph = export_graph_data(path, Path(tmp) / 'graph.json')
            explorer = export(path, Path(tmp) / 'no-features', Path(tmp) / 'shows.json')
            self.assertEqual(len(explorer['shows']), 13)
            self.assertEqual({e['show_id'] for e in graph['edges']}, {s['id'] for s in explorer['shows'] if s['sequence_eligible']})
            self.assertNotIn('show-2', {e['show_id'] for e in graph['edges']})
            self.assertEqual(len({e['show_id'] for e in graph['edges'] if e['date'] == '1977-01-01'}), 2)
            self.assertEqual(json.loads(gzip.decompress((Path(tmp) / 'graph.json.gz').read_bytes())), graph)
            self.assertEqual(sha256(path), before)

    def test_encore_requires_a_sourced_annotation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, conn = database(tmp); conn.close()
            annotation = Path(tmp) / 'annotations.json'
            annotation.write_text(json.dumps({'schema_version':1,'sets':{'set-show-0':{'role':'encore'}}}))
            with self.assertRaises(ValueError):read_dataset(path, annotation)
            annotation.write_text(json.dumps({'schema_version':1,'sets':{'set-show-0':{'role':'encore','source_url':'https://example.org/source','reason':'fixture'}}}))
            self.assertEqual(read_dataset(path, annotation)['shows'][0]['sets'][0]['role'], 'encore')

    def test_failed_empty_and_invalid_fetches_preserve_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, conn = database(tmp)
            old = conn.execute('SELECT * FROM show_songs').fetchall()
            for payload, status in [(None,'failed'),([{'sets':[]}],'success_empty'),([{'sets':'bad'}],'invalid')]:
                with patch.object(scraper,'fetch_data',return_value=payload): scraper.scrape_show_details('show-0',conn)
                self.assertEqual(conn.execute('SELECT * FROM show_songs').fetchall(), old)
                self.assertEqual(conn.execute("SELECT status FROM fetch_status WHERE show_id='show-0'").fetchone()[0],status)
            self.assertEqual(conn.execute('SELECT COUNT(*) FROM acquisitions').fetchone()[0],3)
            conn.close()

    def test_import_rolls_back_a_rejected_response(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, conn = database(tmp)
            payload=[{'sets':[{'setId':'x','sequence':1,'songs':[{'songId':'song','title':'Changed','songSequence':1}, {'songId':'other','title':'Other','songSequence':1}]}]}]
            with patch.object(scraper,'fetch_data',return_value=payload): self.assertFalse(scraper.scrape_show_details('show-0',conn))
            self.assertEqual(conn.execute("SELECT title FROM songs WHERE song_id='song'").fetchone()[0],'Title')
            for field, value in [('songId', []), ('songId', 123), ('songSequence', True)]:
                malformed = copy.deepcopy(payload)
                malformed[0]['sets'][0]['songs'] = [malformed[0]['sets'][0]['songs'][0]]
                malformed[0]['sets'][0]['songs'][0][field] = value
                with self.subTest(field=field, value=value), patch.object(scraper,'fetch_data',return_value=malformed):
                    self.assertFalse(scraper.scrape_show_details('show-0',conn))
                    self.assertEqual(conn.execute("SELECT title FROM songs WHERE song_id='song'").fetchone()[0],'Title')
            conn.close()

    def test_missing_set_ordinals_and_reused_set_identity_are_excluded(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, conn = database(tmp)
            conn.execute("UPDATE show_songs SET set_sequence=3 WHERE show_id='show-0'")
            conn.execute("INSERT INTO show_songs(show_id,set_id,set_sequence,song_sequence,song_id,title,segue) VALUES('show-1','set-show-1',2,1,'song','Title',0)")
            conn.commit(); conn.close()
            shows = {s['show_id']: s for s in read_dataset(path)['shows']}
            self.assertIn('set_sequence_gap', shows['show-0']['issues'])
            self.assertIn('ambiguous_set_identity', shows['show-1']['issues'])
            self.assertFalse(shows['show-0']['sequence_eligible'])
            self.assertFalse(shows['show-1']['sequence_eligible'])

    def test_snapshot_restore_verified_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, conn = database(tmp); conn.close()
            folder = snapshot(path, Path(tmp)/'backups')
            dest = Path(tmp)/'restore.db'
            restore(folder,dest)
            self.assertEqual(sha256(path),sha256(dest))
            with self.assertRaises(FileExistsError):restore(folder,dest)
            self.assertTrue(json.loads((folder/'manifest.json').read_text())['restore_verified'])

    def test_requests_have_timeout_and_bounded_client_failure(self):
        response = type('Response',(),{'ok':False,'status_code':404,'headers':{}})()
        with patch.object(scraper,'get_headers',return_value={'apiKey':'test'}), patch.object(scraper.requests,'get',return_value=response) as request, patch.object(scraper.time,'sleep'):
            self.assertIsNone(scraper.fetch_data('missing'))
            request.assert_called_once()
            self.assertEqual(request.call_args.kwargs['timeout'],scraper.REQUEST_TIMEOUT)
