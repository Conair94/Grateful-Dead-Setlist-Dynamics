"""Source-linked, date-grouped sequences with training-only vocabulary and transforms."""
from collections import defaultdict
from dataclasses import dataclass, field
import random
from pathlib import Path

from pipeline.provenance import feature_status, load_feature_catalog
from setlist.corpus import classify_sets, read_dataset
from setlist.io import ROOT, SOURCE_DB, sha256

PAD, START, SET_BREAK, ENCORE_BREAK, END, UNKNOWN = (
    '<PAD>', '<START>', '<SET_BREAK>', '<ENCORE_BREAK>', '<END>', '<NEW_SONG>')
STRUCTURAL = [PAD, START, SET_BREAK, ENCORE_BREAK, END]
ERA_BUCKETS = ['1965-1969', '1970-1974', '1975-1979', '1980-1984', '1985-1989', '1990-1995']


def era_bucket(year):
    return ERA_BUCKETS[min(5, max(0, (year - 1965) // 5))]


def era_token(bucket):
    return f'<ERA_{bucket}>'


def split_shows(shows, mode='temporal', seed=42, train=.8, val=.1):
    """Keep same-date events together; ratios apply to date groups, not prefixes."""
    if mode not in ('random', 'temporal', 'era-stratified') or not 0 < train < 1 or not 0 < val < 1 - train:
        raise ValueError('Invalid split mode or fractions')
    groups = defaultdict(list)
    for show in sorted(shows, key=lambda s: (s['date'], s.get('show_id', ''))):
        groups[show['date']].append(show)
    strata = defaultdict(list)
    for day in sorted(groups):
        stratum = era_bucket(int(day[:4])) if mode == 'era-stratified' else 'all'
        strata[stratum].append(day)
    if not strata or any(len(dates) < 3 for dates in strata.values()):
        raise ValueError('Each represented stratum needs at least three distinct dates')
    rng = random.Random(seed)
    parts = ([], [], [])
    for dates in strata.values():
        if mode != 'temporal':
            rng.shuffle(dates)
        n_train = min(len(dates) - 2, max(1, int(len(dates) * train)))
        n_val = min(len(dates) - n_train - 1, max(1, int(len(dates) * val)))
        partitions = (dates[:n_train], dates[n_train:n_train + n_val], dates[n_train + n_val:])
        for part, days in zip(parts, partitions):
            part.extend(show for day in days for show in groups[day])
    return parts


@dataclass
class SetlistCorpus:
    vocab: list
    token_to_id: dict
    shows: list
    n_songs: int
    titles: dict
    splits: dict
    manifest: dict
    feature_names: list = field(default_factory=list)
    features: object = None
    feature_manifest: dict = field(default_factory=dict)

    @property
    def vocab_size(self):
        return len(self.vocab)

    @property
    def first_song_id(self):
        # The explicit unknown/new-song class is included in song-target metrics.
        return self.token_to_id[UNKNOWN]

    @property
    def output_ids(self):
        return [self.token_to_id[t] for t in [SET_BREAK, ENCORE_BREAK, END, UNKNOWN]] + list(range(self.first_song_id + 1, self.vocab_size))

    def decode(self, ids):
        return [self.titles.get(self.vocab[i], self.vocab[i]) for i in ids]


def load_corpus(db_path=SOURCE_DB, refined_dir=ROOT / 'data/refined', with_features=False,
                split='temporal', seed=42, vocabulary='training', calendar='era'):
    if calendar not in ('era', 'year'):
        raise ValueError('Calendar prefix must be era or year')
    if vocabulary not in ('training', 'catalog'):
        raise ValueError('Vocabulary policy must be training or catalog')
    if vocabulary == 'catalog' and split == 'temporal':
        raise ValueError('Full-catalog vocabulary is only available for retrospective random splitting')
    data = read_dataset(db_path)
    raw_shows = []
    for show in data['shows']:
        if not show['sequence_eligible']:
            continue
        bucket = era_bucket(int(show['date'][:4]))
        prefix = era_token(bucket) if calendar == 'era' else f"<YEAR_{show['date'][:4]}>"
        tokens = [prefix, START]
        for i, group in enumerate(show['sets']):
            if i:
                tokens.append(ENCORE_BREAK if group['role'] == 'encore' else SET_BREAK)
            tokens.extend(r['song_id'] for r in group['entries'])
        tokens.append(END)
        raw_shows.append({'show_id': show['show_id'], 'date': show['date'], 'tokens': tokens})
    train, val, test = split_shows(raw_shows, mode=split, seed=seed)
    titles = {s['song_id']: s['title'] for s in data['songs']}
    train_ids = {t for show in train for t in show['tokens'] if t in titles}
    known = sorted(train_ids if vocabulary == 'training' else titles)
    calendar_tokens = [era_token(b) for b in ERA_BUCKETS]
    if calendar == 'year':
        calendar_tokens = sorted({s['tokens'][0] for s in train}) + ['<YEAR_UNSEEN>']
    vocab = STRUCTURAL + calendar_tokens + [UNKNOWN] + known
    token_to_id = {token: i for i, token in enumerate(vocab)}
    splits = {}
    for name, part in [('train', train), ('validation', val), ('test', test)]:
        splits[name] = [{**show, 'source_tokens': show['tokens'],
                         'tokens': [token_to_id.get(t, token_to_id[UNKNOWN]) for t in show['tokens']]}
                        for show in part]
        if calendar == 'year':
            for show in splits[name]:
                show['tokens'][0] = token_to_id.get(show['source_tokens'][0], token_to_id['<YEAR_UNSEEN>'])
    manifest = {**data['manifest'], 'split': split, 'seed': seed, 'vocabulary_policy': vocabulary, 'calendar': calendar,
                'target_policy': 'next recorded token; NEW_SONG for unseen identities; no PAD/START/era outputs',
                'split_ids': {name: [s['show_id'] for s in part] for name, part in splits.items()},
                'split_dates': {name: {'first': min(s['date'] for s in part), 'last': max(s['date'] for s in part), 'shows': len(part)}
                                for name, part in splits.items()},
                'unseen_targets': {name: sum(t in titles and t not in train_ids for s in part for t in s['source_tokens'])
                                   for name, part in splits.items()}}
    corpus = SetlistCorpus(vocab, token_to_id, [s for part in splits.values() for s in part],
                           len(known), titles, splits, manifest)
    if with_features:
        attach_features(corpus, refined_dir)
    return corpus


def attach_features(corpus, directory):
    """Use reviewed, dated recordings available by the training cutoff; fit on training titles."""
    import numpy as np
    cutoff = corpus.manifest['split_dates']['train']['last']
    catalog = load_feature_catalog(directory)
    records = {}
    files = {p.name: sha256(p) for p in sorted(Path(directory).glob('*.json'))}
    training_ids = {t for s in corpus.splits['train'] for t in s['source_tokens'] if t in corpus.titles}
    for song_id in sorted(training_ids):
        d = catalog.get(corpus.titles[song_id], {})
        versions = d.get('raw_versions', [])
        if feature_status(d) != 'verified' or any(v['recording_date'] > cutoff for v in versions):
            continue
        # Recompute from verified versions instead of reusing whole-catalog normalization.
        keys = sorted(set.intersection(*(set(v.get('features', {})) for v in versions)))
        raw = {k: float(np.mean([v['features'][k] for v in versions])) for k in keys
               if all(isinstance(v['features'][k], (int, float)) and np.isfinite(v['features'][k]) for v in versions)}
        if raw:
            records[song_id] = raw
    if not records:
        raise ValueError('No reviewed, dated audio features meet the training cutoff; use the default symbolic model')
    names = sorted(set.intersection(*(set(r) for r in records.values())))
    if not names:
        raise ValueError('Verified features have no common numeric descriptors')
    raw = np.array([[records[s][k] for k in names] for s in sorted(records)], dtype=np.float64)
    mean, std = raw.mean(axis=0), raw.std(axis=0)
    std = np.where(std > 1e-8, std, 1.)
    matrix = np.zeros((corpus.vocab_size, len(names) + 1), dtype=np.float32)
    for song_id, row in zip(sorted(records), raw):
        matrix[corpus.token_to_id[song_id], :-1] = (row - mean) / std
        matrix[corpus.token_to_id[song_id], -1] = 1.
    corpus.features = matrix
    corpus.feature_names = names + ['feature_available']
    corpus.feature_manifest = {'files_sha256': files, 'cutoff': cutoff, 'fit_song_ids': sorted(records),
                              'mean': mean.tolist(), 'std': std.tolist(), 'feature_names': corpus.feature_names}
