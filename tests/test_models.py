import json
from pathlib import Path
import tempfile
import unittest
try:
    import numpy as np
    import torch
except ImportError:
    raise unittest.SkipTest('Install the model extra to run neural/model checks')
from models.setlist_forecasting.dataset import load_corpus, split_shows, PAD, START, UNKNOWN
from models.setlist_forecasting.markov import UnigramModel, ContextModel
from models.setlist_forecasting.train import train_transformer, make_batch, count_records, paired_date_bootstrap
from models.setlist_forecasting.transformer import load_checkpoint
from tests.fixtures import database


class ModelTests(unittest.TestCase):
    def test_stratified_dates_stay_together_and_each_era_is_represented(self):
        shows = [{'date': f'{year}-01-{day:02}', 'show_id': f'{year}-{day}-{slot}'}
                 for year in (1968, 1977) for day in range(1, 21) for slot in (1, 2)]
        parts = split_shows(shows, 'era-stratified', seed=42)
        self.assertEqual(parts, split_shows(list(reversed(shows)), 'era-stratified', seed=42))
        dates = [{s['date'] for s in part} for part in parts]
        for days, expected in zip(dates, (16, 2, 2)):
            for year in ('1968', '1977'):
                self.assertEqual(sum(day.startswith(year) for day in days), expected)
        self.assertEqual(sum(map(len, dates)), len(set.union(*dates)))
        self.assertEqual(sum(map(len, parts)), len(shows))

    def test_year_prefix_is_context_only_including_unseen_year(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, conn = database(tmp)
            conn.execute("UPDATE shows SET show_date='1978-01-01' WHERE show_id='show-11'")
            conn.commit()
            conn.close()
            era = load_corpus(path)
            year = load_corpus(path, calendar='year')
            self.assertEqual(era.manifest['split_ids'], year.manifest['split_ids'])
            self.assertEqual([era.vocab[i] for i in era.output_ids], [year.vocab[i] for i in year.output_ids])
            self.assertEqual(year.splits['test'][-1]['tokens'][0], year.token_to_id['<YEAR_UNSEEN>'])
            self.assertNotIn('<YEAR_1978>', year.vocab)
            self.assertNotIn(year.token_to_id['<YEAR_1977>'], year.output_ids)

    def test_training_vocabulary_maps_unseen_identity_to_explicit_category(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, conn = database(tmp); conn.close()
            corpus = load_corpus(path)
            self.assertNotIn('new-song', corpus.token_to_id)
            self.assertIn(corpus.token_to_id[UNKNOWN],corpus.splits['test'][-1]['tokens'])
            self.assertEqual(corpus.splits['test'][-1]['source_tokens'][2],'new-song')
            self.assertEqual(corpus.splits['test'][-1]['show_id'],'show-11')
            with self.assertRaises(ValueError):load_corpus(path,vocabulary='catalog')

    def test_count_support_excludes_start_padding_and_era(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, conn = database(tmp); conn.close()
            corpus=load_corpus(path)
            model=UnigramModel(corpus.vocab_size,corpus.output_ids).fit(corpus.splits['train'])
            probs=model.next_distribution(corpus.splits['test'][0]['tokens'][:2])
            self.assertAlmostEqual(probs.sum(),1.)
            self.assertEqual(probs[corpus.token_to_id[START]],0.)
            self.assertEqual(probs[corpus.token_to_id[PAD]],0.)
            self.assertGreater(probs[corpus.token_to_id[UNKNOWN]],0.)
            self.assertTrue(np.isfinite([r['nll'] for r in count_records(model,corpus.splits['test'])]).all())

    def test_no_unverified_or_future_audio_enters_features(self):
        with tempfile.TemporaryDirectory() as tmp:
            path,conn=database(tmp);conn.close()
            features=Path(tmp)/'features';features.mkdir()
            with self.assertRaises(ValueError):load_corpus(path,features,with_features=True)
            data={'song_title':'Title','provenance':{'status':'verified','reviewer':'fixture'},
                  'raw_versions':[{'artist_verified':True,'source_url':'https://example.org/recording','recording_date':'1980-01-01','features':{'tempo':100}}]}
            p=features/'song.json';p.write_text(json.dumps(data))
            with self.assertRaises(ValueError):load_corpus(path,features,with_features=True)
            data['raw_versions'][0]['recording_date']='1970-01-01';p.write_text(json.dumps(data))
            corpus=load_corpus(path,features,with_features=True)
            self.assertEqual(corpus.feature_manifest['fit_song_ids'],['song'])
            self.assertEqual(corpus.features[corpus.token_to_id[UNKNOWN]].sum(),0.)
            self.assertEqual(corpus.features[corpus.token_to_id['song'],-1],1.)

    def test_seeded_training_causal_attention_and_reload(self):
        torch.set_num_threads(1)
        with tempfile.TemporaryDirectory() as tmp:
            path,conn=database(tmp);conn.close();corpus=load_corpus(path)
            config={'d_model':16,'n_heads':2,'n_layers':1,'d_ff':32,'dropout':.1,'max_len':32}
            trained=[]
            for _ in range(2):
                trained.append(train_transformer(corpus,corpus.splits['train'],corpus.splits['validation'],'cpu',epochs=1,seed=3,model_config=config))
            self.assertTrue(all(torch.equal(a,b) for a,b in zip(trained[0].parameters(),trained[1].parameters())))
            model=trained[0].eval()
            x,_=make_batch(corpus.splits['test'],model.pad_id,'cpu')
            with torch.no_grad():
                initial=model(x)
                changed=x.clone();changed[:,-1]=corpus.token_to_id[UNKNOWN]
                self.assertTrue(torch.allclose(initial[:,:-1],model(changed)[:,:-1]))
                self.assertEqual(torch.softmax(initial,-1)[...,corpus.token_to_id[START]].sum().item(),0.)
            target=Path(tmp)/'checkpoint.pt'
            torch.save({'format_version':2,'config':model.config,'state_dict':model.state_dict(),'feature_matrix':None},target)
            restored,_=load_checkpoint(target)
            with torch.no_grad():self.assertTrue(torch.equal(initial,restored(x)))
            with self.assertRaises(ValueError):model.generate([1],4,temperature=0)

    def test_paired_uncertainty_uses_identical_show_pairs(self):
        rows=[{'show_id':'a','date':'1977-01-01','target':12,'nll':1.}]
        self.assertEqual(paired_date_bootstrap(rows,rows,11)['ci95'],[0.,0.])
        with self.assertRaises(ValueError):paired_date_bootstrap(rows,[],11)
