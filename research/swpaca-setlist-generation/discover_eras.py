"""Unsupervised show similarity, retrospective clustering and date-ordered change detection."""
import argparse
from collections import Counter
import csv
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from scipy import sparse
from sklearn.cluster import KMeans
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import normalize

from setlist.corpus import read_dataset
from setlist.io import sha256, write_json


def setlist_vectors(sets):
    songs, pairs = [], []
    for performance in sets:
        songs.append({s: 1 for group in performance for s in group})
        pairs.append({f'{a}>{b}': 1 for group in performance for a, b in zip(group, group[1:])})
    matrices, names = [], []
    for documents in (songs, pairs):
        encoder = DictVectorizer()
        counts = encoder.fit_transform(documents)
        matrices.append(TfidfTransformer().fit_transform(counts))
        names.extend(encoder.get_feature_names_out().tolist())
    combined = normalize(sparse.hstack([np.sqrt(.75) * matrices[0], .5 * matrices[1]], format='csr'))
    return combined, matrices[0], names


def classify(matrix, seed=42):
    # Fit without dates, in stable opaque show-ID order. k is chosen by internal separation.
    similarity = (matrix @ matrix.T).toarray()
    dist = np.clip(1 - similarity, 0, 1)
    np.fill_diagonal(dist, 0)
    candidates = []
    for k in range(2, 13):
        assignment = KMeans(k, random_state=seed, n_init=10).fit_predict(matrix)
        candidates.append((silhouette_score(dist, assignment, metric='precomputed'), k, assignment))
    score, k, labels = max(candidates, key=lambda fit: fit[0])
    return labels, similarity, {'k': k, 'silhouette': score, 'grid': {n: s for s, n, _ in candidates}}


def local_shifts(gram, windows):
    # For each possible first date of a new regime, squared distance between window centroids.
    integral = np.pad(gram.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    result = {}
    for w in windows:
        j = np.arange(w, len(gram) - w + 1)
        left, right = j - w, j + w
        left_sum = integral[j, j] - 2 * integral[left, j] + integral[left, left]
        right_sum = integral[right, right] - 2 * integral[j, right] + integral[j, j]
        cross = integral[j, right] - integral[left, right] - integral[j, j] + integral[left, j]
        result[w] = (j, (left_sum + right_sum - 2 * cross) / w**2)
    return result


def detect(day_vectors, dates):
    gram = (day_vectors @ day_vectors.T).toarray()
    windows = (16, 32, 64)
    observed = local_shifts(gram, windows)
    rng = np.random.default_rng(42)
    blocks = [np.arange(i, min(i + 8, len(dates))) for i in range(0, len(dates), 8)]
    maxima = {w: [] for w in windows}
    for _ in range(199):
        order = np.concatenate([blocks[i] for i in rng.permutation(len(blocks))])
        for w, (_, values) in local_shifts(gram[np.ix_(order, order)], windows).items():
            maxima[w].append(values.max())
    results = {}
    for w, (j, values) in observed.items():
        threshold = np.quantile(maxima[w], .95)
        peaks = []
        for i in np.argsort(-values, kind='stable'):
            if values[i] <= threshold:
                break
            if all(abs(j[i] - p) >= w for p in peaks):
                peaks.append(int(j[i]))
        results[w] = {'threshold': threshold, 'peaks': [dates[i] for i in sorted(peaks)],
                      'scores': dict(zip((dates[i] for i in j), values))}
    return results


def run(dest):
    dest.mkdir(parents=True, exist_ok=False)
    corpus = read_dataset()
    shows = sorted((s for s in corpus['shows'] if s['sequence_eligible']), key=lambda s: s['show_id'])
    sets = [[[e['song_id'] for e in group['entries']] for group in s['sets']] for s in shows]
    vectors, songs, feature_names = setlist_vectors(sets)
    labels, similarity, fit = classify(vectors)
    bag_labels, _, bag_fit = classify(songs)
    second = KMeans(fit['k'], n_init=10, random_state=137).fit_predict(vectors)
    fit['seed_stability_ari'] = adjusted_rand_score(labels, second)
    sparse.save_npz(dest / 'show-vectors.npz', vectors)
    write_json(dest / 'vector-index.json', {'show_ids': [s['show_id'] for s in shows],
                                           'feature_names': feature_names})
    show_dates = np.array([s['date'] for s in shows])
    dates, day = np.unique(show_dates, return_inverse=True)
    day_map = sparse.csr_matrix((1 / np.bincount(day)[day], (day, np.arange(len(day)))),
                                shape=(len(dates), len(shows)))
    shifts = detect(day_map @ vectors, dates)
    # External reference enters only after all assignments, window scores and peaks have been fixed.
    reference = ['1971-10-19', '1979-04-22', '1990-09-07']
    period = np.searchsorted(reference, show_dates, side='right')
    fit['ari'] = adjusted_rand_score(period, labels)
    bag_fit['ari'] = adjusted_rand_score(period, bag_labels)
    period_by_day = np.searchsorted(reference, dates, side='right')
    rng = np.random.default_rng(42)
    blocks = [period_by_day[i:i+20] for i in range(0, len(dates), 20)]
    null = [adjusted_rand_score(labels, np.concatenate([blocks[i] for i in rng.permutation(len(blocks))])[day])
            for _ in range(499)]
    fit['null_ari_95th'] = float(np.quantile(null, .95))
    fit['null_p'] = (1 + sum(v >= fit['ari'] for v in null)) / (1 + len(null))
    neighbors = []
    for i, show in enumerate(shows):
        ranking = np.argsort(-similarity[i], kind='stable')
        others = [j for j in ranking if show_dates[j] != show_dates[i]][:5]
        neighbors.append({'show_id': show['show_id'], 'date': show['date'], 'cluster': int(labels[i])+1,
                          'neighbors': [{'show_id': shows[j]['show_id'], 'date': shows[j]['date'],
                                         'similarity': float(similarity[i,j])} for j in others]})
    write_json(dest / 'neighbors.json', neighbors)
    groups = []
    for lab in range(fit['k']):
        mask = labels == lab
        top = Counter(s for i in np.flatnonzero(mask) for s in {t for group in sets[i] for t in group})
        titles = {s['song_id']: s['title'] for s in corpus['songs']}
        groups.append({'cluster': lab+1, 'n': int(mask.sum()), 'period_counts': np.bincount(period[mask], minlength=4).tolist(),
                       'common_songs': [[titles[key], count] for key, count in top.most_common(5)]})
    for w, record in shifts.items():
        peaks = record['peaks']
        for ref in reference:
            nearest = min(peaks, key=lambda p: abs((date.fromisoformat(p)-date.fromisoformat(ref)).days)) if peaks else None
            days_off = (date.fromisoformat(nearest)-date.fromisoformat(ref)).days if nearest else None
            record.setdefault('reference_comparison', {})[ref] = {'nearest': nearest, 'days_later': days_off}
    write_json(dest / 'discovery.json', {'source_sha256': corpus['manifest']['source_sha256'],
               'annotations_sha256': corpus['manifest']['annotations_sha256'], 'script_sha256': sha256(__file__),
               'n_shows': len(shows), 'n_dates': len(dates), 'combined': fit, 'songs_only': bag_fit,
               'groups': groups, 'shifts': shifts}, pretty=True)
    years = np.array([int(d[:4]) for d in show_dates])
    bins = np.unique(years)
    shares = np.array([np.bincount(labels[years == y], minlength=fit['k']) / sum(years == y) for y in bins])
    fig, (ax, bx) = plt.subplots(2, 1, figsize=(10, 6), layout='constrained')
    ax.stackplot(bins, shares.T, labels=[f'C{i+1}' for i in range(fit['k'])], colors=plt.cm.tab20.colors[:fit['k']])
    ax.set(ylabel='Share of eligible shows', title='Groups learned from setlists alone', ylim=(0,1))
    ax.legend(loc='upper left', bbox_to_anchor=(1,1), fontsize=8, ncol=2)
    main = shifts[32]
    bx.plot([date.fromisoformat(d) for d in main['scores']], main['scores'].values(), color='#294d72')
    bx.axhline(main['threshold'], color='gray', linestyle=':', label='Block-shuffle threshold')
    for i, ref in enumerate(reference):
        bx.axvline(date.fromisoformat(ref), color='#ad5549', linestyle='--', label='Keyboard change' if i==0 else None)
    bx.scatter([date.fromisoformat(d) for d in main['peaks']], [main['scores'][d] for d in main['peaks']],
               color='#191919', s=18, label='Detected shift', zorder=3)
    bx.set(ylabel='Squared centroid distance', title='Change between the preceding and following 32 performance dates')
    bx.legend(fontsize=8)
    fig.savefig(dest / 'era-discovery.png', dpi=160)
    plt.close(fig)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    run(parser.parse_args().directory)
