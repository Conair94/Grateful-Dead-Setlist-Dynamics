# How much of a Grateful Dead show can you predict from its opening songs?

**Across 202 held-out shows drawn from all six eras, the transformer assigned better probabilities to the recorded next song on average. The context-conditioned Markov model put the right song in its top five more often.** Over 3,810 song entries, pooled log loss was 3.286 versus 3.358 nats and top-five accuracy was 51.2% versus 52.8%. The plain bigram scored 3.898 and 42.1%, and the frequency model scored 5.208 and 7.9%. All models ranked the same legal next entries, including set breaks and the end of the record.

Within each era, seed 42 shuffled complete performance dates into approximately 80% training, 10% validation and 10% test. The partitions contain 1,571, 194 and 202 shows on 1,555, 192 and 200 disjoint dates. A held-out show can have a neighboring tour date in training. This answers a retrospective reconstruction question. The earlier chronological run measured forecasting into a later period. Here only nine test song entries map to NEW_SONG.

The transformer’s show-mean loss advantage over context Markov was 0.058 nats (paired 95% date-bootstrap interval for the advantage 0.0004 to 0.1153). The interval covers sampling across test dates for one training seed. The six era-specific estimates below use the same validation-selected models.

| Held-out era | Train / validation / test shows | Song entries | Transformer loss / top five | Context Markov loss / top five |
| --- | --- | --- | --- | --- |
| 1965-1969 | 138 / 18 / 19 | 195 | 4.185 / 30.8% | 3.869 / 46.2% |
| 1970-1974 | 318 / 38 / 40 | 837 | 3.722 / 40.6% | 3.895 / 40.9% |
| 1975-1979 | 209 / 26 / 27 | 538 | 3.262 / 51.7% | 3.100 / 57.1% |
| 1980-1984 | 289 / 36 / 37 | 764 | 3.026 / 55.8% | 3.100 / 58.0% |
| 1985-1989 | 283 / 35 / 36 | 674 | 3.101 / 56.8% | 3.254 / 57.0% |
| 1990-1995 | 334 / 41 / 43 | 802 | 3.032 / 57.7% | 3.179 / 55.4% |

## Can the models finish a show from its opening?

The same 197 held-out shows had at least four songs. We gave each model the era, show start, and first one, two or three documented songs. The five shorter shows still count toward the overall benchmark. The next-song columns below use the models' saved probabilities before revealing anything else. For free-running completion, each model sampled five remaining setlists per prompt using only its own generated entries, with repetitions allowed, temperature 1 and a cap of 40 new entries. Prompt songs receive no credit.

| Model | Given songs | Next-song loss | Next-song top five | Generated fourth song correct | Generated suffix overlap | Mean length error (songs) |
| --- | --- | --- | --- | --- | --- | --- |
| transformer | 1 | 3.094 | 52.3% | 3.6% | 17.4% | 3.6 |
| context-bigram | 1 | 3.036 | 60.9% | 3.2% | 13.0% | 9.3 |
| transformer | 2 | 3.417 | 42.6% | 4.6% | 17.1% | 3.5 |
| context-bigram | 2 | 3.558 | 47.7% | 3.7% | 12.9% | 8.9 |
| transformer | 3 | 3.399 | 42.6% | 6.7% | 17.0% | 3.5 |
| context-bigram | 3 | 3.833 | 42.1% | 8.5% | 12.9% | 8.8 |

“Generated fourth song correct” asks the same question across all three prompts. Longer openings brought both models closer to that target. “Generated suffix overlap” rewards shared songs in the right relative order, allowing other songs in between. It is twice the length of the longest shared subsequence divided by the combined length of the generated and recorded song sequences. This gives a score of 100% for identical song sequences. Boundaries are excluded from overlap. For the stricter exact match we included every song, boundary and ending.

The transformer recovered more of the actual order and came closer to the recorded length at all three prompt lengths. Its overlap advantage was about four percentage points throughout (paired date-bootstrap intervals in the metrics file). Three opening songs still left most of the night unresolved. **None of the 5,910 draws reproduced the entire recorded continuation.** Agreement with one historical performance measures reconstruction. The musical plausibility of other continuations would need a listening judgment. [Examples from every era](../../models/runs/swpaca-era-prefix-seed42/completion-examples.md) · [Full completion metrics](../../models/runs/swpaca-era-prefix-seed42/completion-metrics.json)

## Two nights with Scarlet Begonias

On June 9, 1976, after Cold Rain and Snow → Cassidy → Scarlet Begonias, the documented fourth song was **The Music Never Stopped**. The transformer's first draw continued **Big Railroad Blues → New Minglewood Blues → Tennessee Jed**. Markov drew **Fire on the Mountain → The Promised Land → set break**. Both had the right opening in hand, and both took the show somewhere else.

On March 18, 1977, Fire on the Mountain *did* follow Scarlet Begonias. Here the transformer assigned it 79.1%, against Markov's 35.2%. Later, after Terrapin Station, both missed confidently. The transformer gave Drums 82.3%, and Markov gave Playing in the Band 59.7%. The next recorded entry was L'alhambra, unseen in training. Drums came one entry later. [Song-by-song replay](../../models/runs/swpaca-era-prefix-seed42/replay.md) · [Era-only samples](../../models/runs/swpaca-era-prefix-seed42/samples.md)

**Next experiment.** Give the same transformer the show's calendar year alongside its era and rerun the opening-song test. The 1966 sample included Standing on the Moon, whose earliest appearance in the training partition was in 1989. Measure how often completions reach for later repertoire and whether finer dating improves held-out song loss. A first documented appearance is a corpus observation.

**Run record.** Same curated SQLite snapshot, tokenizer and symbolic architecture as the chronological pilot. This partition produced 34,215 training targets and 478 known song IDs in a 490-token vocabulary. The tied embeddings grew by 768 parameters, bringing the runtime count to 26,336. Seed 42, two CPU threads on the i7-11700, one layer, width 32, two heads, feed-forward width 64 and 64 positions. Epoch one took 0.53 s. Training with validation took 424.27 s. Epoch 854 had the selected validation show-mean song loss of 3.2002, and early stopping fired at epoch 862. Validation selected smoothing of 0.1 for frequency and bigram, 0.01 for context Markov. Nine model and regression tests passed. Saved test scores were verified against all 4,338 recorded targets for each model. [Manifest and split IDs](../../models/runs/swpaca-era-prefix-seed42/manifest.json) · [Selected checkpoint](../../models/runs/swpaca-era-prefix-seed42/checkpoint.pt) · [Training and evaluation commands](../../models/runs/swpaca-era-prefix-seed42/reproduce.sh)
