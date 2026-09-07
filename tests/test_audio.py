import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch, MagicMock

from pipeline.coordinator import pending_songs, process_single_version, process_song_pipeline
from pipeline.provenance import feature_status, output_filename, source_id
from pipeline.refiner import refine
from pipeline.audio_fetcher.youtube_searcher import search_youtube_live


class AudioTests(unittest.TestCase):
    def test_search_never_falls_back_to_another_artist(self):
        downloader=MagicMock()
        downloader.__enter__.return_value=downloader
        downloader.extract_info.return_value={'entries':[
            {'id':'wrong','title':'Other Band Title live','view_count':1000},
            {'id':'right-low','title':'Grateful Dead Title live','view_count':10},
            {'id':'right-high','title':'Grateful Dead Title live','view_count':20}]}
        module=SimpleNamespace(YoutubeDL=MagicMock(return_value=downloader))
        with patch.dict(sys.modules,{'yt_dlp':module}):
            result=search_youtube_live('Title',top_n=1)
        self.assertEqual(result[0]['id'],'right-high')
        self.assertFalse(result[0]['artist_verified'])
        self.assertEqual(downloader.extract_info.call_count,1)

    def test_override_is_not_filtered_as_already_done(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp,'old.json').write_text(json.dumps({'song_title':'Title'}))
            self.assertEqual(pending_songs(['Title'],tmp,{}),[])
            self.assertEqual(pending_songs(['Title'],tmp,{'Title':['https://example.org/audio']}),['Title'])
            self.assertEqual(pending_songs(['Title'],tmp,{},refresh=True),['Title'])

    def test_stable_ids_and_collision_resistant_filenames(self):
        self.assertEqual(source_id('https://example.org/a'),source_id('https://example.org/a'))
        self.assertNotEqual(output_filename('A/B'),output_filename('A_B'))
        self.assertNotIn('/',output_filename('../A/B'))

    def test_cleanup_on_extractor_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            def download(url,path,folder):
                Path(path).write_bytes(b'audio');return str(path)
            module=SimpleNamespace(extract_mood_features=MagicMock(side_effect=RuntimeError('fixture failure')))
            with patch.dict(sys.modules,{'pipeline.mood_extractor.essentia_processor':module}), patch('pipeline.coordinator.download_audio',side_effect=download):
                with self.assertRaises(RuntimeError):process_single_version({'link':'https://example.org/a','title':'Title'},'Title',tmp)
            self.assertEqual(list(Path(tmp).iterdir()),[])

    def test_refiner_preserves_legacy_input_and_removes_debut_normalization(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'source';source.mkdir()
            p=source/'legacy.json';p.write_text(json.dumps({'song_title':'Title','era':'1965-1969','average_features':{'tempo':90},'normalized_features':{'tempo':2}}))
            before=p.read_bytes();output=Path(tmp)/'refined'
            review=refine(source,output)
            self.assertEqual(review[0]['feature_status'],'unverified')
            result=json.loads(next(output.glob('*_refined.json')).read_text())
            self.assertNotIn('normalized_features',result)
            self.assertEqual(p.read_bytes(),before)
            with self.assertRaises(ValueError):refine(source,output)

    def test_provenance_requires_reviewer_date_artist_and_url(self):
        data={'provenance':{'status':'verified','reviewer':'fixture'},'raw_versions':[{'artist_verified':True,'recording_date':'not-a-date','source_url':'https://example.org/a'}]}
        self.assertEqual(feature_status(data),'unverified')
        data['raw_versions'][0]['recording_date']='1977-05-08'
        self.assertEqual(feature_status(data),'verified')

    def test_skip_does_not_count_as_processed(self):
        self.assertEqual(process_song_pipeline('Title',overrides={'Title':['SKIP']}),'SKIPPED_UNFINDABLE')
