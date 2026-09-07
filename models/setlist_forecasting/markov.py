"""Smoothed count baselines sharing exactly the same valid target support."""
from collections import Counter, defaultdict
import numpy as np


class UnigramModel:
    name = 'unigram'

    def __init__(self, vocab_size, output_ids=None, alpha=.1):
        if alpha <= 0:
            raise ValueError('Smoothing must be positive')
        self.vocab_size = vocab_size
        self.output_ids = list(range(vocab_size)) if output_ids is None else list(output_ids)
        self.alpha = alpha

    def distribution(self, counts):
        probs = np.zeros(self.vocab_size, dtype=np.float64)
        for tok in self.output_ids:
            probs[tok] = counts.get(tok, 0) + self.alpha
        return probs / probs.sum()

    def fit(self, shows):
        counts = Counter(t for s in shows for t in s['tokens'][2:])
        self.probs = self.distribution(counts)
        return self

    def next_distribution(self, prefix):
        return self.probs


class MarkovModel(UnigramModel):
    name = 'markov-bigram'

    def fit(self, shows):
        super().fit(shows)
        self.transitions = defaultdict(Counter)
        for s in shows:
            for a, b in zip(s['tokens'][1:], s['tokens'][2:]):
                self.transitions[a][b] += 1
        self.rows = {a: self.distribution(counts) for a, counts in self.transitions.items()}
        return self

    def next_distribution(self, prefix):
        return self.rows.get(prefix[-1], self.probs)


class ContextModel(MarkovModel):
    """Backoff bigram conditioned on era, observed set number and prefix position."""
    name = 'context-bigram'

    def __init__(self, vocab_size, output_ids, break_ids, alpha=.1, strength=10.):
        super().__init__(vocab_size, output_ids, alpha)
        self.break_ids, self.strength = set(break_ids), strength

    def context(self, prefix):
        boundaries = [i for i, t in enumerate(prefix) if t in self.break_ids]
        position = len(prefix) - (boundaries[-1] + 1 if boundaries else 2)
        return prefix[0], len(boundaries), min(position // 4, 5), prefix[-1]

    def fit(self, shows):
        super().fit(shows)
        self.contexts = defaultdict(Counter)
        self.eras = defaultdict(Counter)
        for s in shows:
            for i in range(2, len(s['tokens'])):
                self.contexts[self.context(s['tokens'][:i])][s['tokens'][i]] += 1
                self.eras[s['tokens'][0]][s['tokens'][i]] += 1
        self.era_probs = {era: self.distribution(counts) for era, counts in self.eras.items()}
        return self

    def next_distribution(self, prefix):
        backoff = .5 * super().next_distribution(prefix) + .5 * self.era_probs.get(prefix[0], self.probs)
        counts = self.contexts.get(self.context(prefix), {})
        probs = self.strength * backoff
        for tok, count in counts.items():
            probs[tok] += count
        return probs / probs.sum()
