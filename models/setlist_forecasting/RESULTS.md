# Setlist Forecasting — exploratory historical results

**Audit qualification (2026-09-07):** Numeric tables below preserve the reported June runs. The unigram and Markov values were reproduced during the audit; transformer runs were not rerun. These are historical estimates from the pre-fix protocol. Output support, splitting, vocabulary and run recording have since been repaired; see the [implementation status](../../research/IMPLEMENTATION_STATUS.md). These changes do not retroactively validate or directly reproduce the old figures. See the [audit](../../research/REPOSITORY_AUDIT.md) and [new evaluation plan](../../research/ISMIR_RESEARCH_PLAN.md).

Run 2026-06-12, seed 42, 200 max epochs with early stopping (patience 8).
Transformer: 3 layers, d_model=128, 4 heads, dropout 0.3, ~530k params.
Scored on held-out shows under teacher forcing; "song" scope = positions where
the true next token is an actual song (the hard part — ~1 of 489), "all" scope
includes break/end targets as well as songs; era-to-START is excluded. Both scopes retain the full output vocabulary. Lower perplexity is better.

## Random split (80/10/10 shows shuffled across eras)

Measures how well the band's overall distribution is modeled.

| model | scope | top-1 | top-5 | perplexity |
|---|---|---|---|---|
| unigram | song | 0.000 | 0.044 | 191.9 |
| markov bigram | song | 0.187 | 0.438 | 45.7 |
| **transformer** | **song** | **0.267** | **0.579** | **19.5** |
| unigram | all | 0.000 | 0.161 | 149.7 |
| markov bigram | all | 0.251 | 0.494 | 34.4 |
| **transformer** | **all** | **0.340** | **0.624** | **14.5** |

The recorded transformer song perplexity is lower than the recorded bigram value (19.5 versus 45.7), with higher top-5 accuracy. This comparison does not isolate long-range context: the transformer also has era and positional information that the bigram lacks. The unigram's zero random-split top-1 accuracy reflects an invalid `<START>` prediction, not a sound estimate of a song-popularity baseline. The website's filtered, rule-constrained walk is related to, but not identical to, the smoothed bigram used here.

## Feature ablation (random split, audio embeddings on vs off)

| variant | song top-5 | song ppl |
|---|---|---|
| with audio features | 0.579 | 19.5 |
| **without** audio features | 0.586 | 19.6 |

These two historical single-run scores are close and do not establish a reliable benefit from the supplied audio vectors. They also do not establish that sound is irrelevant to song choice or that the model learned the musicians' decision process. There are no multi-seed intervals or equivalence tests. The vectors are title-level catalog averages with performer/provenance problems and debut-era normalization; performance-specific audio could pose a different question.

## Temporal split (train ≤ 1990-06, test 1993–1995)

Shows are split chronologically: training ends 1990-06-10, validation ends 1993-03-20, and test runs 1993-03-21–1995-07-09. Full-catalog vocabulary and feature preprocessing prevent describing this as a strict historical-availability benchmark without further qualifications.

| model | scope | top-1 | top-5 | perplexity |
|---|---|---|---|---|
| markov bigram | song | 0.117 | 0.306 | 159.1 |
| transformer | song | 0.177 | 0.426 | 106.7 |
| transformer | all | 0.264 | 0.492 | 63.2 |

Reported scores worsen relative to random splitting. The audit found that **621 of 3,558 temporal-test song targets (17.45%) belong to 26 identities absent from training**. The gap mixes debut/candidate effects, repertoire change, time-period composition, and possible drift. It is not a direct scalar measure of nonstationarity or proof of generalization of a musical grammar.

## Era-conditioned generation (qualitative)

Sampling with `<ERA_1975-1979>`, temperature 0.9, within-show repeat masking
(random-split model):

```
Jack Straw → They Love Each Other → Looks Like Rain → Dire Wolf →
Passenger → Althea → It's All Over Now → Brown Eyed Women →
The Music Never Stopped
-- Set Break --
Drums → The Other One → Dark Star → Ship Of Fools → Sugar Magnolia
-- Encore --
U.S. Blues
```

This is an illustrative historical sample, not blinded validation or evidence of historical plausibility for a particular year. Repeat masking is an imposed sampling rule, not a learned convention; the database contains reprises and repeated passage labels. Generation quality, boundary validity, and exact-year repertoire availability have not been systematically evaluated.

## Reproduction status after the fixes

The tables describe code at commit `0cc5b39` and the preserved input snapshot. The audit reran the old count models before changing the protocol; the original transformer environment and full run manifests are unavailable. Current commands use a different eligibility/split/vocabulary/target contract and will not reproduce these historical tables directly.

The fixed implementation completed a full-corpus count comparison and one-epoch neural smoke run. Those verify execution only; consult the [current model guide](README.md) for commands and evaluation semantics. New converged experiments await research-topic selection.
