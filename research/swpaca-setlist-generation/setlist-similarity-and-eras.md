# Can the setlists tell us when the band changed?

Run paths under `models/runs/` refer to the local experiment archive. The linked reports and figures are included here.

**One historical boundary emerged exactly.** The largest repertoire shifts include October 19, 1971, Keith Godchaux’s first show. The primary detector missed Brent Mydland’s and Vince Welnick’s first shows. Individual concerts grouped by setlist often came from the same period, but there was considerable overlap and the number of groups depended on how similarity was measured.

We used three externally dated personnel changes as a reproducible historical comparison. They divide the performances into pre-Keith, Keith, Brent and Vince periods. Pigpen overlapped with Keith, and Bruce Hornsby played during the Vince years. These are broad reference periods. The six fixed calendar buckets in the forecasting tokenizer play no role here. [Keith Godchaux, October 19, 1971](https://www.dead.net/show/october-19-1971) · [Brent Mydland, April 22, 1979](https://www.dead.net/features/year/1979) · [Vince Welnick, September 7, 1990](https://www.dead.net/features/tapers-section/february-01-february-07-2016)

## What makes two shows near each other?

We encoded each eligible show twice. One vector records which songs appeared anywhere in the show. The other records directed pairs of consecutive songs within a set. A recorded set break interrupts a pair. Each distinct song or pair counts once per performance, and inverse document frequency gives uncommon entries more weight. For shows with both types of features, the similarity is 75% song cosine similarity plus 25% pair cosine similarity. The concatenated vector is normalized so a show without an adjacent pair still has unit length. Similarity runs from zero for disjoint repertoire to one for identical vectors. Euclidean distance between the vectors is √(2 − 2 × similarity). Different performances can share a vector. The representation ignores absolute set position, repetitions of the same pair, and the audio.

The nearest different-date neighbor of **March 18, 1977** was **April 30, 1977** (0.380). They share eleven songs, including Estimated Prophet, Terrapin Station and Saint Stephen, and the directed pairing Scarlet Begonias → Fire on the Mountain. May 2, 1981 ranked third at 0.358. A neighbor can cross years. The index stores the five closest different-date shows for all 1,967 eligible records. To look up any show, supply a date or show ID. Add a second date or ID to score a particular pair.

```bash
.venv/eras/bin/python research/swpaca-setlist-generation/compare_setlists.py \
  models/runs/five-models/discovery 1977-03-18
```

## Grouping concerts without dates

We fitted K-means to the unit vectors in opaque show-ID order, with ten initializations per candidate and seed 42. We chose among 2–12 groups using mean cosine silhouette. Calendar dates, the chronological order of shows, personnel, venues, era tokens and the reference labels were absent from this fit. This is descriptive clustering of the complete eligible corpus.

The winning 11 groups had **silhouette 0.057** (weak separation). One 188-show group fell wholly in the Vince period, another 164-show group wholly in the Brent period, and a 159-show group wholly in the Keith period. Other groups crossed boundaries. Overall agreement with the four reference periods was **0.301 adjusted Rand index**, where one is identical partitioning and zero is expected chance agreement. Repeating K-means at the selected group count with seed 137 gave 0.663 agreement between fits. Using repertoire alone selected **two** groups and scored 0.279 against the reference. Thus the historical signal is considerably clearer than the exact number of musical periods.

Only 0 of 499 shuffles of 20-date reference-label blocks matched the observed agreement (Monte Carlo p = 0.002). A stricter descriptive check rotated the entire historical label sequence over the 1,947 observed dates, retaining its long runs. About 4.2% of offsets scored at least as highly. The second comparison illustrates how much agreement can arise from broad temporal drift.

## When did the setlists shift?

Only at this stage did we put the vectors in date order. Same-day shows contributed a single mean vector. At each eligible boundary we compared the preceding 32 performance dates with the following 32 using squared distance between the two means. To set a threshold, we shuffled contiguous eight-date blocks 199 times and took the 95th percentile of the maximum score per shuffle. We retained above-threshold peaks at least 32 dates apart. The dates below identify the first observed date on the right side of each comparison.

| Observed shift | Interpretation |
| --- | --- |
| 1967-11-11 | Early repertoire shift in a period with sparse documentation |
| **1971-10-19** | Exact match to Keith’s first performance. Jack Straw rose from 0 shows in the left window to 29 in the right, Tennessee Jed from 0 to 29, and Hard to Handle fell from 24 to 0. |
| 1972-06-17 | Another shift within the Keith period |
| 1975-03-23 | Largest score. The left window ended October 20, 1974. The right window extended through September 23, 1976 across the hiatus. |

With a ±90-day match rule the primary procedure recovered one of three personnel boundaries. In a circular-offset check, 14.9% of placements of the three boundaries matched at least one detected shift within 90 days. Window choice matters: with 16 dates per side no shift cleared the corresponding threshold; with 64, six did, including September 6, 1979, 137 days after Brent’s arrival. The 1990 transition stayed below threshold. These windows measure changes in documented repertoire over unequal stretches of calendar time. The results cannot date a change in playing style independently of repertoire or catalogue practice.

![Groups by performance year and setlist shifts over time](results/five-models/era-discovery.png)

The SQLite snapshot covers 2,300 source shows, of which 1,967 have eligible sequences. Especially in the early period, an apparent shift can reflect what got documented. As a follow-up control, we clustered the 1,964 shows with at least one within-set transition using **only directed pairs**, fixing the group count at 11. Actual ordering scored 0.092 against the historical periods. In ten runs that shuffled songs within each set, scores ranged from −0.022 to +0.012. The shuffles preserved each show's repertoire, repetitions and set lengths. Song order carries historical information, while the stronger repertoire-only score indicates how much the changing songbook contributes. [Order-shuffle results](results/five-models/transition-control.json)

[Discovery script](discover_eras.py) · Neighbor index (`models/runs/five-models/discovery/neighbors.json`) · Assignments, thresholds and sensitivity results (`models/runs/five-models/discovery/discovery.json`) · [Reproduction commands](reproduce-five-models.sh)
