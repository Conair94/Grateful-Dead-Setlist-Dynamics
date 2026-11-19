"""Evaluate recorded next entries and free-running completions from real opening songs."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean

import numpy as np
import torch

from models.setlist_forecasting.dataset import END, ENCORE_BREAK, SET_BREAK, era_bucket, load_corpus
from models.setlist_forecasting.markov import ContextModel
from models.setlist_forecasting.train import summarize
from models.setlist_forecasting.transformer import load_checkpoint
from setlist.io import sha256, write_json


def ordered_matches(actual, generated):
    """Length of a longest common subsequence, retaining repetitions and order."""
    row = [0] * (len(generated) + 1)
    for song in actual:
        previous = row.copy()
        for j, candidate in enumerate(generated, 1):
            row[j] = previous[j - 1] + 1 if song == candidate else max(previous[j], row[j - 1])
    return row[-1]


def sample_counts(model, prefix, seed, end, limit):
    rng = np.random.default_rng(seed)
    seq = list(prefix)
    for _ in range(limit):
        nxt = int(rng.choice(model.vocab_size, p=model.next_distribution(seq)))
        seq.append(nxt)
        if nxt == end:
            break
    return seq


def evaluate(run, draws=5):
    manifest = json.loads((run / 'manifest.json').read_text())
    corpus = load_corpus(db_path=manifest['arguments']['db'], split=manifest['split'], seed=manifest['seed'],
                         calendar=manifest.get('calendar', 'era'))
    for key in ('split_ids', 'source_sha256', 'annotations_sha256'):
        if corpus.manifest[key] != manifest[key]:
            raise ValueError(f'Corpus mismatch for {key}')
    neural, meta = load_checkpoint(run / 'checkpoint.pt')
    assert meta['vocab'] == corpus.vocab == manifest['vocab']
    assert neural.head.weight is neural.token_emb.weight and neural.song_features is None
    assert sum(p.numel() for p in neural.parameters()) == manifest['neural_training']['parameters']
    markov = ContextModel(corpus.vocab_size, corpus.output_ids,
                          [corpus.token_to_id[t] for t in (SET_BREAK, ENCORE_BREAK)],
                          alpha=manifest['selected_baselines']['context-bigram']['alpha']).fit(corpus.splits['train'])
    end = corpus.token_to_id[END]
    predictions = json.loads((run / 'predictions.json').read_text())
    models = ('transformer', 'context-bigram')
    by_show = {name: defaultdict(list) for name in models}
    for name in models:
        for row in predictions[name]:
            by_show[name][row['show_id']].append(row)
    by_era = {}
    for era in sorted({era_bucket(int(s['date'][:4])) for s in corpus.shows}):
        split_counts = {key: sum(era_bucket(int(s['date'][:4])) == era for s in shows)
                        for key, shows in corpus.splits.items()}
        songs = {name: summarize([r for r in predictions[name] if era_bucket(int(r['date'][:4])) == era],
                                 corpus.first_song_id)['song'] for name in models}
        by_era[era] = {'shows': split_counts, 'song_metrics': songs}

    summaries = {}
    records = []
    limit = 40
    shows = sorted(corpus.splits['test'], key=lambda s: (s['date'], s['show_id']))
    for k in (1, 2, 3):
        for name in models:
            immediate, suffix, scores = [], [], []
            for index, show in enumerate(shows):
                positions = [i for i, t in enumerate(show['tokens']) if t >= corpus.first_song_id]
                if len(positions) < 4:
                    continue
                cut = positions[k - 1] + 1
                prefix = show['tokens'][:cut]
                actual = show['source_tokens'][cut:]
                actual_songs = [t for t in actual if t in corpus.titles]
                saved = by_show[name][show['show_id']]
                assert len(saved) == len(show['tokens']) - 2 and saved[cut - 2]['position'] == cut
                immediate.append(saved[cut - 2])
                suffix.extend(saved[cut - 2:])
                for draw in range(draws):
                    seed = manifest['seed'] + 1000 * index + draw
                    if name == 'transformer':
                        torch.manual_seed(seed)
                        seq = neural.generate(prefix, end, max_new=limit)
                    else:
                        seq = sample_counts(markov, prefix, seed, end, limit)
                    generated = [corpus.vocab[t] for t in seq[cut:]]
                    songs = [corpus.vocab[t] for t in seq[cut:] if t >= corpus.first_song_id]
                    # Actuals retain their source identities. NEW_SONG cannot match a title by accident.
                    matches = ordered_matches(actual_songs, songs)
                    offset = 3 - k
                    score = {
                        'ordered_song_f1': 2 * matches / (len(songs) + len(actual_songs)),
                        'fourth_song_correct': len(songs) > offset and songs[offset] == actual_songs[offset],
                        'exact_suffix': actual == generated,
                        'sampled_end': seq[-1] == end,
                        'absolute_song_count_error': abs(len(songs) - len(actual_songs)),
                    }
                    scores.append(score)
                    records.append(dict(show_id=show['show_id'], date=show['date'], model=name, k=k,
                                        draw=draw, seed=seed, prefix=show['source_tokens'][:cut],
                                        actual=actual, generated=generated, **score))
            summaries[f'{name}/{k}'] = {
                'shows': len(immediate), 'draws': len(scores),
                'next_entry': summarize(immediate, corpus.first_song_id),
                'suffix_teacher_forced': summarize(suffix, corpus.first_song_id),
                'generated': {key: mean(row[key] for row in scores) for key in scores[0]}}
    # Pair draws within shows and keep all draws and same-day shows in the same bootstrap block.
    differences = {}
    for k in (1, 2, 3):
        paired = defaultdict(list)
        sample = [[r for r in records if r['k'] == k and r['model'] == name] for name in models]
        for a, b in zip(*sample, strict=True):
            assert (a['show_id'], a['seed']) == (b['show_id'], b['seed'])
            paired[a['date']].append(a['ordered_song_f1'] - b['ordered_song_f1'])
        sums = np.array([sum(block) for block in paired.values()])
        sizes = np.array([len(block) for block in paired.values()])
        rng = np.random.default_rng(manifest['seed'])
        idx = rng.integers(len(sizes), size=(1000, len(sizes)))
        boot = sums[idx].sum(axis=1) / sizes[idx].sum(axis=1)
        differences[k] = {'mean': sums.sum() / sizes.sum(), 'dates': len(sizes),
                          'ci95': np.quantile(boot, [.025, .975]).tolist()}
    write_json(run / 'completion-metrics.json', {
        'score_script_sha256': sha256(__file__), 'draws_per_prompt': draws, 'max_new_entries': limit,
        'by_era': by_era, 'by_prompt': summaries, 'paired_ordered_f1_difference': differences}, pretty=True)
    write_json(run / 'completions.json', records)

    def titles(tokens):
        names = {END: '[end]', SET_BREAK: '[set break]', ENCORE_BREAK: '[encore break]'}
        return ' → '.join(corpus.titles.get(t, names.get(t, t)) for t in tokens)

    lines = ['# Completing real openings', '', 'First draw for each model, starting from the same recorded songs. '
             'Each example uses the first eligible test date in its era with at least four songs. '
             f"The {manifest.get('calendar', 'era')} and show start are included in every prompt.", '']
    for era in by_era:
        candidates = [r for r in records if era_bucket(int(r['date'][:4])) == era and r['draw'] == 0]
        show_id = candidates[0]['show_id']
        for k in (1, 2, 3):
            a, b = [r for r in candidates if r['show_id'] == show_id and r['k'] == k]
            lines += [f"## {a['date']} · {k} opening song(s)", '', f"**Given** {titles(a['prefix'][2:])}", '',
                      f"**Recorded continuation** {titles(a['actual'])}", '']
            for row in (a, b):
                tail = '' if row['sampled_end'] else ' [length cap]'
                lines.extend([f"**{row['model']}** {titles(row['generated'])}{tail}", ''])
    (run / 'completion-examples.md').write_text('\n'.join(lines))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    evaluate(parser.parse_args().run)
