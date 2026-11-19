"""Compare trained calendar prefixes using identical test openings and generation seeds."""
import argparse
from collections import Counter
import json
from pathlib import Path

import torch

from models.setlist_forecasting.dataset import END, UNKNOWN, load_corpus
from models.setlist_forecasting.transformer import load_checkpoint
from setlist.io import write_json


def evaluate(batch, pilot):
    corpus = load_corpus(split='era-stratified', calendar='year')
    shows = {s['show_id']: s for s in corpus.splits['test']}
    first = {}
    for show in corpus.splits['train']:
        for token in show['source_tokens']:
            if token in corpus.titles:
                first[token] = min(first.get(token, show['date']), show['date'])
    model, checkpoint = load_checkpoint(batch / 'year/checkpoint.pt')
    assert checkpoint['vocab'] == corpus.vocab
    assert checkpoint['manifest']['split_ids'] == corpus.manifest['split_ids']
    previous = json.loads((pilot / 'completions.json').read_text())
    totals = {name: Counter() for name in ('era', 'year')}
    per_show = []
    for row in previous:
        if row['model'] != 'transformer':
            continue
        show = shows[row['show_id']]
        assert row['date'] == show['date'] and row['prefix'][1:] == show['source_tokens'][1:len(row['prefix'])]
        prefix = show['tokens'][:len(row['prefix'])]
        torch.manual_seed(row['seed'])
        generated = model.generate(prefix, corpus.token_to_id[END], max_new=40)[len(prefix):]
        record = {k: row[k] for k in ('show_id','date','k','draw','seed')}
        record['generated_year'] = [corpus.vocab[t] for t in generated]
        for name, seq in [('year', record['generated_year']), ('era', row['generated'])]:
            songs = [t for t in seq if t in first]
            counts = {'known_songs': len(songs), 'later_first_seen': sum(first[t] > show['date'] for t in songs),
                      'over_five_years_later': sum(int(first[t][:4]) - int(show['date'][:4]) > 5 for t in songs),
                      'unknown': seq.count(UNKNOWN)}
            record[name] = counts
            totals[name].update(counts)
        per_show.append(record)
    write_json(batch / 'year-samples.json', per_show)
    write_json(batch / 'year-sample-metrics.json', {'totals': totals, 'paired_draws': len(per_show)}, pretty=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('batch', type=Path)
    parser.add_argument('pilot', type=Path)
    args = parser.parse_args()
    evaluate(args.batch, args.pilot)
