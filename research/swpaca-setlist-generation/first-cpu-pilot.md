# Does the show so far help predict the next song?

Run paths under `models/runs/` refer to the local experiment archive. The linked reports and figures are included here.

**November 18, 2026.** On 196 held-out shows from 1993–1995, the tiny transformer put better odds on familiar songs and recognized recorded set boundaries more reliably. It left so little probability for repertoire introduced after the training cutoff that its overall song log loss was effectively tied with the context-conditioned Markov model. Training and validation took **196.93 seconds** on the homelab Intel Core i7-11700 using two CPU threads. Epoch one took 0.49 seconds.

| Model | Validation song loss, mean by show | Test song loss, pooled | Test song top five |
| --- | ---: | ---: | ---: |
| Frequency | 5.5395 | 6.2020 | 7.24% |
| Bigram | 4.1925 | 4.9717 | 30.48% |
| Context-conditioned bigram | 3.9601 | **4.8086** | 33.01% |
| Transformer | **3.9087** | 4.8139 | **33.47%** |

Loss is the negative natural log of the probability assigned to the recorded target, so lower is better. Top five ranks all legal next entries, including boundaries. The training vocabulary maps every unseen song identity to one NEW_SONG outcome. On the 2,910 known-song targets, loss was **3.8459 vs 3.9580** (transformer vs context Markov). On the 610 unseen-song targets it was **9.4318 vs 8.8663**. Neither model put NEW_SONG in its top five on any of those 610 entries. For the 544 recorded breaks and endings, loss was **0.8291 vs 1.7332**.

Validation selected count smoothing of 1.0 for frequency and 0.1 for both bigrams. It selected transformer epoch 400, and training stopped at 408 after eight epochs without sufficient improvement. Each selected model received one test pass. The paired difference in show-mean song loss was +0.0049 nats for transformer minus context Markov (95% date-bootstrap interval −0.0374 to +0.0467, 1,000 resamples). This interval describes variation across test dates for this seed.

## Hearing the forecast change

At the Dean Smith Center in Chapel Hill on March 24, 1993, the odds shifted from anticipating a set ending to guessing the next opener. Later, both models anticipated Not Fade Away one song early. Each cell below shows the model's first choice and its probability before the next entry was revealed. [Replay every entry with both top fives and odds on the actual answer](results/first-pilot/replay.md).

| Last revealed | Transformer favorite | Context Markov favorite | Recorded next |
| --- | --- | --- | --- |
| Let It Grow | Set break 82.1% | Set break 31.1% | Set break |
| First set break | Scarlet Begonias 16.7% | Iko Iko 13.8% | Here Comes Sunshine |
| Crazy Fingers | Drums 17.7% | Drums 13.6% | Drums |
| Drums | The Wheel 18.1% | Space 20.9% | Spanish Jam |
| Goin' Down the Road Feeling Bad | Not Fade Away 38.9% | Not Fade Away 14.3% | Throwing Stones |
| Throwing Stones | Not Fade Away 49.6% | Not Fade Away 38.1% | Not Fade Away |

Two other shows make the contribution of earlier entries visible. On December 10, 1993 and October 5, 1994, Drums occupied the same position in set two and Space followed both times. The context Markov model gave Space 20.9% both times. The transformer gave it 39.5% after Corrina → Terrapin Station → Drums, and 12.3% after Playing in the Band → Uncle John's Band → Drums. The complete prefixes differed, so these odds cannot isolate the effect of one song.

**A confident miss.** On October 1, 1994 both models gave Drums a majority after Terrapin Station (79.8% transformer, 52.9% Markov). The recorded next entry was Jam, at 0.056% and 0.224% respectively. Across the 3,520 song targets, the transformer missed 130 times with at least 50% on its first choice, versus eight for context Markov. These counts include forecasts of a break when a song followed.

**Generation.** The 1975–1979 transformer draw opened its second set with Scarlet Begonias → Fire on the Mountain → Terrapin Station. Its first set repeated Greatest Story Ever Told back to back. The paired Markov draw reached five sets and hit the length cap. The six samples preserve repetitions and stopping reasons. Earlier-era samples are demonstrations pending an era-stratified evaluation. [Read both models' setlists for all three era prompts](results/first-pilot/samples.md).

**Next experiment.** Teach the model how much probability to reserve for unseen repertoire. Within training, use successive historical cutoffs to label entries whose identities were absent at each cutoff. Fit a probability for NEW_SONG from those examples, preserving the relative odds among the other outcomes. Compare that single change with the original at reserved chronological cutoffs. It directly tests whether the known-song gain survives once both familiar and unfamiliar songs receive realistic odds.

## Run record

The frozen SQLite snapshot matched SHA-256 `fdb63ca5b03a23cefb647c7d55f33695173c1e4cc77a8c8bc74d83590e27cb73`. Same-date shows stayed together. Training ended June 23, 1990 (1,577 shows, 34,592 targets). Validation ran through March 22, 1993 (194 shows, 4,147 targets). The test period ran from March 24, 1993 to July 9, 1995 (196 shows, 4,064 targets). Only 28 training shows carried the 1990–1995 era prompt.

The training-only vocabulary had 466 entries. The symbolic transformer used one layer, width 32, two attention heads, feed-forward width 64 and 64 positions. Input and output embeddings shared weights. The instantiated model had 25,568 trainable parameters. Training used seed 42, dropout 0.3, batch size 32, AdamW at 0.0003, weight decay 0.01, gradient clipping at 1 and label smoothing 0.05. Eight model and regression tests passed in the isolated Python 3.11.16 environment with PyTorch 2.15.0+cpu and NumPy 2.4.6.

From the repository root, the exact training invocation was

```bash
OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 .venv/cpu/bin/python -m models.setlist_forecasting.train \
  --architecture tiny --split temporal --vocabulary training --no-features --device cpu \
  --seed 42 --epochs 1000 --run-dir models/runs/swpaca-tiny-cpu-20261118
```

For a repeat, supply a fresh output path to [reproduce.sh](reproduce-first-pilot.sh). The local run directory (`models/runs/swpaca-tiny-cpu-20261118`) contains the selected checkpoint, validation history, ranked test predictions, metrics, split IDs, input and source hashes, package versions, test and training logs, and the trainer patch against `40dadf7`. To regenerate the replay and samples from the saved run, execute

```bash
OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 .venv/cpu/bin/python models/runs/swpaca-tiny-cpu-20261118/illustrate.py
```
