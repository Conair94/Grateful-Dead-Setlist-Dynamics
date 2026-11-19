"""Evaluate temporal rotations and a matched within-set order randomization control."""
import argparse
from datetime import date
import json
from pathlib import Path

import numpy as np
from sklearn.cluster import KMeans
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.metrics import adjusted_rand_score

from setlist.corpus import read_dataset
from setlist.io import write_json


def check(directory):
    result = json.loads((directory / 'discovery.json').read_text())
    rows = json.loads((directory / 'neighbors.json').read_text())
    dates, day = np.unique([s['date'] for s in rows], return_inverse=True)
    labels = [s['cluster'] for s in rows]
    ref = ['1971-10-19', '1979-04-22', '1990-09-07']
    ordinal = np.array([date.fromisoformat(d).toordinal() for d in dates])
    peak_days = [date.fromisoformat(d).toordinal() for d in result['shifts']['32']['peaks']]
    index = np.searchsorted(dates, ref)
    hits, aris = [], []
    periods = np.searchsorted(ref, dates, side='right')
    for j in range(len(dates)):
        hits.append(sum(any(abs(ordinal[i] - d) <= 90 for d in peak_days) for i in (index+j) % len(dates)))
        aris.append(adjusted_rand_score(labels, np.roll(periods, j)[day]))
    write_json(directory / 'rotation-check.json',
               {'observed_90d_hits': hits[0], 'fraction_rotations_as_many': float(np.mean(np.array(hits)>=hits[0])),
                'fraction_rotations_as_high_ari': float(np.mean(np.array(aris)>=aris[0]-1e-12)),
                'rotations': len(dates), 'ari_95th_rotated': np.quantile(aris, .95)}, pretty=True)

    corpus = read_dataset()
    assert corpus['manifest']['source_sha256'] == result['source_sha256']
    shows = sorted((s for s in corpus['shows'] if s['sequence_eligible'] and
                    any(len(group['entries']) >= 2 for group in s['sets'])), key=lambda s: s['show_id'])
    sets = [[[e['song_id'] for e in group['entries']] for group in s['sets']] for s in shows]
    reference = np.searchsorted(ref, [s['date'] for s in shows], side='right')
    def score(seed):
        docs = []
        rng = np.random.default_rng(seed)
        for show in sets:
            pairs = {}
            for group in show:
                ordered = rng.permutation(group) if seed is not None else group
                pairs.update({f'{a}>{b}': 1 for a, b in zip(ordered, ordered[1:])})
            docs.append(pairs)
        x = TfidfTransformer().fit_transform(DictVectorizer().fit_transform(docs))
        labels = KMeans(result['combined']['k'], n_init=10, random_state=42).fit_predict(x)
        return adjusted_rand_score(reference, labels)
    write_json(directory / 'transition-control.json', {'shows':len(shows), 'k':result['combined']['k'],
               'observed_ari':score(None), 'within_set_shuffle_ari': [score(i) for i in range(10)]}, pretty=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    check(parser.parse_args().directory)
