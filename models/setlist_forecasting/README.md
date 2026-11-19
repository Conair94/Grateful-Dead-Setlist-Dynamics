# Setlist forecasting implementation

This is a reproducible sequence-modeling foundation. Research-topic selection is deferred; the [ISMIR notes](../../research/ISMIR_RESEARCH_PLAN.md) are provisional ideas rather than an implementation specification.

## Data and information contract

The shared `setlist` adapter supplies 1,967 currently eligible shows with original show/song IDs. Missing, ambiguous-order, invalid or explicitly partial shows are excluded with reasons. Nonempty records still have unknown completeness. Source set ordinals are preserved; only a sourced annotation produces an encore token.

Each sequence contains a fixed calendar-era token, START, song IDs and recorded set boundaries, then END. END means the end of the recorded sequence, not a verified complete performance. The leading era token supplies known calendar context; set lengths or future audio are not input features.

The default temporal split keeps every show on a date together. For the preserved snapshot:

| Partition | Shows | Dates |
| --- | ---: | --- |
| Train | 1,577 | 1966-01-07–1990-06-23 |
| Validation | 194 | 1990-06-24–1993-03-22 |
| Test | 196 | 1993-03-24–1995-07-09 |

Song vocabulary is fitted on training only: 454 known song IDs plus an explicit `<NEW_SONG>` category, with 466 total input tokens including structure/eras. There are 610 unseen-identity targets among 3,520 test song targets. NEW_SONG predicts an unknown category, not the exact identity of a debut; known-song and new-song metrics are separate. No adaptive vocabulary updates are implemented.

`--split era-stratified` shuffles dates within each represented calendar-era bucket using the run seed, then assigns approximately 80%/10%/10% of its dates to training, validation and test. Each era needs at least three dates. This estimates retrospective within-era performance and keeps all entries and shows on the same date together.

`--split random` is retrospective interpolation. `--vocabulary catalog` is an explicit retrospective option supported with random or era-stratified splitting. Neither setting is labeled historical forecasting. Show IDs and source target identities are retained in split/prediction files regardless of vocabulary policy.

## Models and evaluation

Unigram, smoothed bigram, and a backoff bigram conditioned on era, observed set count and prefix position provide the count baselines. Smoothing is selected from 0.01/0.1/1.0 using validation show-mean song NLL. The default transformer uses three layers, 128-dimensional embeddings, four heads, tied weights, dropout 0.3 and a fixed 128-token context. Its attention is causal. The `--architecture tiny` preset uses one layer, width 32, two heads, feed-forward width 64 and a 64-token context. The medium preset uses two layers, width 48, four heads, feed-forward width 96 and 64 positions. The number of tied embedding parameters depends on the training vocabulary.

Use `--calendar year` to replace the era token with an input-only concert-year token. The split still uses the same date groups and era strata. Years absent from the training partition receive a dedicated unseen-year input. The original `--calendar era` behavior is the default.

All models share the same valid output support: song IDs, NEW_SONG, recorded breaks and END. PAD, START and era tokens have zero predictive probability. Training and evaluation both omit era-to-START and padding. Label smoothing applies only to legal targets. Song-only metrics select song-target positions without an oracle restriction of the next-token distribution.

Outputs include pooled NLL/perplexity, top-1/top-5 and show-mean NLL for all, song, known-song and new-song targets. Paired date-cluster bootstrap intervals compare show-mean song NLL against the context baseline. Date grouping is not tour-level independence; multi-seed, rolling-origin and tour/block protocols remain later research work.

## Run and inspect

Install the model extra and run from the repository root:

```bash
python -m pip install -e '.[model]'
python -m models.setlist_forecasting.train --counts-only
python -m models.setlist_forecasting.train --epochs 60
python -m models.setlist_forecasting.train --split random --epochs 60
```

The default device is CUDA, then MPS, then CPU according to availability; `--device cpu` overrides it. `--run-dir` must name a new directory. Otherwise a unique timestamped directory is created under ignored `models/runs/`. An optional `--save` path must also be new. `--no-features` remains accepted, but symbolic input is already the default.

Each run saves `manifest.json`, `metrics.json`, `predictions.json`, and, for neural training, `checkpoint.pt`. The manifest records source/annotation/code hashes, exact split IDs and dates, vocabulary policy, selected baseline smoothing, arguments, dependency versions, device, seed and training settings. Source changes during a run cause a failure. Each training call seeds Torch/Python and uses a local seeded NumPy generator; cross-device bitwise identity is not guaranteed.

Reload an inference checkpoint with its stored configuration:

```python
from models.setlist_forecasting.transformer import load_checkpoint
model, metadata = load_checkpoint('models/runs/<run>/checkpoint.pt', device='cpu')
```

Checkpoints capture the best validation model and are not optimizer-resume artifacts. Old checkpoints without complete configuration are rejected with a migration message. Generation allows observed reprises by default; optional repeat masking is an explicit constraint, not a learned fact.

## Optional audio

`--features --refined-dir <directory>` requires reviewed versions with verified artist identity, stable source URLs and valid recording dates no later than the training cutoff. The extractor recomputes raw averages from retained versions and fits normalization only on training song identities, recording its means, scales and file hashes. A separate availability indicator distinguishes missing features from a zero z-score. If no eligible vectors exist, the command fails clearly.

The historical feature catalog is unverified, so the current default model does not use it. See the [review procedure](../../CONTRIBUTING.md) before enabling this option. Existing debut-era z-scores are never used by the repaired model.

[Historical results](RESULTS.md) preserve the original numbers with qualifications. The September full-corpus one-epoch run verified execution and saving; it was not trained to convergence and is not a paper result.
