"""Fit the trigram, set-position, and neural/Markov interpolation experiments."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import json
from pathlib import Path
import time

import torch

from models.setlist_forecasting.dataset import ENCORE_BREAK, SET_BREAK, load_corpus
from models.setlist_forecasting.markov import ContextModel
from models.setlist_forecasting.train import count_records, summarize, paired_date_bootstrap
from models.setlist_forecasting.transformer import load_checkpoint
from setlist.io import sha256, write_json


class Backoff:
    def __init__(self, name, baseline):
        self.name = name
        self.baseline = baseline
        self.output_ids = baseline.output_ids
        self.counts = defaultdict(Counter)

    def key(self, prefix):
        if self.name == 'trigram':
            return tuple(prefix[-2:]) if len(prefix) > 2 else None
        return self.baseline.context(prefix)[:3]

    def fit(self, shows):
        for show in shows:
            tokens = show['tokens']
            for i in range(2, len(tokens)):
                key = self.key(tokens[:i])
                if key is not None:
                    self.counts[key][tokens[i]] += 1

    def next_distribution(self, prefix):
        probs = self.baseline.next_distribution(prefix) * self.weight
        for token, count in self.counts.get(self.key(prefix), {}).items():
            probs[token] += count
        return probs / probs.sum()


class Blend:
    def __init__(self, model, baseline):
        self.model = model
        self.baseline = baseline
        self.output_ids = baseline.output_ids

    @lru_cache(maxsize=12000)
    @torch.inference_mode()
    def neural(self, prefix):
        logits = self.model(torch.tensor([prefix]))[0, -1]
        return logits.softmax(-1).double().numpy()

    def next_distribution(self, prefix):
        probs = self.weight * self.neural(tuple(prefix)) + (1 - self.weight) * self.baseline.next_distribution(prefix)
        return probs / probs.sum()


def run(directory, pilot):
    base_manifest = json.loads((pilot / 'manifest.json').read_text())
    c = load_corpus(split='era-stratified', seed=42)
    assert c.manifest['split_ids'] == base_manifest['split_ids'] and c.vocab == base_manifest['vocab']
    assert c.manifest['source_sha256'] == base_manifest['source_sha256']
    assert c.manifest['annotations_sha256'] == base_manifest['annotations_sha256']
    alpha = base_manifest['selected_baselines']['context-bigram']['alpha']
    base = ContextModel(c.vocab_size, c.output_ids, [c.token_to_id[k] for k in (SET_BREAK, ENCORE_BREAK)], alpha=alpha)
    base.fit(c.splits['train'])
    neural, checkpoint = load_checkpoint(pilot / 'checkpoint.pt')
    assert checkpoint['manifest']['split_ids'] == c.manifest['split_ids']
    reference = json.loads((pilot / 'predictions.json').read_text())['context-bigram']
    for name in ('trigram', 'position', 'blend'):
        start = time.perf_counter()
        dest = directory / name
        dest.mkdir(parents=True, exist_ok=False)
        if name == 'blend':
            model = Blend(neural, base)
            grid = [i / 10 for i in range(11)]
        else:
            model = Backoff(name, base)
            model.fit(c.splits['train'])
            grid = [1, 3, 10, 30, 100, 300, 1000]
        scores = []
        for weight in grid:
            model.weight = weight
            rows = count_records(model, c.splits['validation'])
            scores.append(summarize(rows, c.first_song_id)['song']['show_mean_nll'])
        index = min(range(len(grid)), key=scores.__getitem__)
        model.weight = grid[index]
        rows = count_records(model, c.splits['test'], save_odds=True)
        write_json(dest / 'predictions.json', rows)
        write_json(dest / 'fit.json', {'name': name, 'weight': model.weight, 'alpha': alpha, 'seed': 42,
                   'validation_show_mean_song_nll': scores[index], 'grid': grid, 'validation_scores': scores,
                   'source': c.manifest, 'vocab': c.vocab, 'script_sha256': sha256(__file__),
                   'pilot_checkpoint_sha256': sha256(pilot / 'checkpoint.pt') if name == 'blend' else None,
                   'counts': [[k, sorted(v.items())] for k, v in model.counts.items()] if name != 'blend' else [],
                   'elapsed_seconds': time.perf_counter() - start})
        write_json(dest / 'metrics.json', {'scores': summarize(rows, c.first_song_id),
                   'minus_context': paired_date_bootstrap(rows, reference, c.first_song_id)}, pretty=True)
        print(name, model.weight, scores[index], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('pilot', type=Path)
    args = parser.parse_args()
    run(args.directory, args.pilot)
