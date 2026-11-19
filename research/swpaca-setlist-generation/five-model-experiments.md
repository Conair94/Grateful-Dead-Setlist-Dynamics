# Five next-song experiments on the same held-out shows

Run paths under `models/runs/` refer to the local experiment archive. The linked reports and figures are included here.

**The larger transformer won on validation song log loss and carried that advantage through to test.** It assigned better probabilities to the recorded songs than either original model. A 50/50 probability blend of the earlier tiny transformer and context Markov model nearly matched it. The context Markov model remains a strong comparison when only the opener has been revealed.

| Model | Validation loss, mean by show | Test loss, pooled | Test top five | Top five after 1 / 2 / 3 opening songs |
| --- | ---: | ---: | ---: | --- |
| Prior context Markov | 3.263 | 3.358 | 52.76% | 60.9 / 47.7 / 42.1% |
| Prior tiny transformer | 3.200 | 3.286 | 51.18% | 52.3 / 42.6 / 42.6% |
| **Larger transformer** | **3.034** | **3.121** | 54.91% | 54.8 / 48.7 / 48.7% |
| **Learned blend** | 3.051 | 3.141 | **54.93%** | 59.4 / 48.2 / 47.2% |
| Exact-year tiny transformer | 3.185 | 3.278 | 51.71% | 50.3 / 47.7 / 45.2% |
| Trigram with backoff | 3.249 | 3.356 | 52.55% | 57.9 / 48.7 / 42.1% |
| Set-position repertoire with backoff | 3.304 | 3.383 | 51.34% | 61.4 / 48.7 / 39.6% |

The test contains 202 previously reserved shows across all six calendar eras, with 3,810 song targets. The opening columns score the very next song using the same 197 shows at every prompt length. Era strata, date-grouped splits (1,571 / 194 / 202 shows), source snapshot, song identities, legal outcomes, seed and training-only song vocabulary match the prior experiment. The year model changes input IDs, so results were paired by show, position and original target identity. These results reuse an already examined test split. A fresh tour-blocked evaluation would estimate how well the selected model transfers to different runs of concerts.

When allowed to generate the rest of the show without further hints, the larger transformer reached **18.5%, 19.0% and 18.9% ordered-song overlap** from one, two and three opening songs. The prior tiny model scored 17.4%, 17.1% and 17.0%; context Markov scored about 13% throughout. The larger model’s remaining song count was off by about 3.4 on average, and none of its 2,955 draws reproduced the exact remainder. Overlap is twice the longest shared song subsequence divided by the combined lengths of the two continuations. [Generated and recorded completions](results/five-models/completion-examples.md)

## What changed

1. **Capacity.** Increased the symbolic causal transformer from one 32-wide layer to two 48-wide layers, four attention heads and feed-forward width 96. Context length stayed at 64. The 64,608-parameter model selected epoch 449, stopped at 457 and trained in 7 minutes 50 seconds. Compared with context Markov, the paired show-mean song loss improvement had a 95% date-bootstrap interval of 0.155 to 0.271 nats.
2. **Calendar information.** Replaced the era token with an exact concert-year token, retaining the tiny architecture. The 27,136-parameter model selected epoch 816, stopped at 824 and trained in 7 minutes 40 seconds. To test historical plausibility we sampled the same 2,955 held-out openings and seeds used for the earlier tiny model. The share of generated known-song entries whose first training appearance came after the show fell from 11.8% to 10.0%. Entries first seen more than five calendar years later stayed around 2.4% for both. A first training appearance can lag the first historical performance.
3. **Two-song memory.** Fitted last-two-entry counts backed by the existing context Markov distribution. Validation selected a backoff weight equivalent to 300 observations. The tiny change in test loss is consistent with a tie with Markov.
4. **Set position.** Fitted counts by era, observed set and four-entry position band, and smoothed those counts toward the context Markov distribution. Validation favored the strongest backoff in the grid (1,000), and this variant performed worse than the original on aggregate.
5. **Probability blend.** Fitted a single interpolation weight on validation in 0.1 increments using the existing seed-42 transformer checkpoint and a training-split context Markov model. Equal weights won. This added about five seconds of fitting and scoring time after the component models existed. The blend placed just one more of the 3,810 test songs in its top five than the larger transformer.

All settings were selected by validation show-mean song loss. The count-model backoff grid was 1, 3, 10, 30, 100, 300 and 1,000. The two neural fits retained seed 42, AdamW at 0.0003, eight-epoch patience and the two-thread CPU setting. Their reported wall times include validation and overlap on the same i7-11700 host. Ten model and regression tests passed.

[Full comparisons and bootstrap intervals](results/five-models/comparison.json) · [Year-conditioned samples](results/five-models/year-sample-metrics.json) · Model artifacts, fit grids, logs and checkpoints (`models/runs/five-models`) · [Reproduction commands](reproduce-five-models.sh) · [Independent era discovery](setlist-similarity-and-eras.md)
