# Generating believable Grateful Dead setlists

The [accepted proposal](proposal.md) treats song ordering as a possible musical grammar. Its examples give the project a starting point while the paper question remains open. The first priorities are to recover and document more of the 1965–1995 record, train small language models whose predictions we can explain, and continue the [literature search](reading-notes.md). The [earlier SWPACA plan](../SWPACA_RESEARCH_PLAN.md) supplies background on fan documentation and disputed musical boundaries.

## Starting corpus

On November 18, 2026, the homelab checkout at `40dadf7` contained the tracked GratefulStats SQLite database. Its SHA-256 matched the [dataset card](../DATASET_CARD.md) and SQLite's integrity check passed. The README and dataset card describe the database as missing from a fresh clone. Correct the setup instructions and reconcile the intended distribution policy with what Git already tracks.

The source contains 2,300 show records, 37,551 entries and 489 catalog IDs. The [sequence adapter](../../setlist/corpus.py) admits 1,967 shows. Of the others, 332 lack entries and April 13, 1986 has two entries in the same position. Even eligible shows have unknown completeness. Coverage varies sharply by period. For 1965–69, only 175 of 486 source shows qualify. For 1975–79, all 262 qualify. Compare generated shows against held-out examples from the same era and carry those coverage counts into the interpretation.

The [existing tokenizer](../../models/setlist_forecasting/dataset.py) already represents an era, a show start, ordered song IDs, recorded set boundaries and an end. Reprises survive as repeated IDs. The source has 4,973 entries with a positive segue flag, which the tokenizer currently omits. The annotation file contains no sourced encore labels. Before adding tokens, inspect how the source marks a familiar pairing, a reprise and a final set. Decide which distinctions the paper needs and document what their absence means.

## Work to start together

**Corpus recovery.** Start a show-by-show review queue with the 332 empty records, concentrating first on 1965–69, and the April 13, 1986 ordering collision. Compare a sample of already populated shows from the same periods to detect partial lists. Cross-match dates, venues and early/late performances against another catalog to find shows missing even from our event inventory. Record an event ID, source URL or recording identifier, original labels and order, conflicting readings, completeness status, and the evidence for each proposed correction. Preserve the original SQLite snapshot and build the reviewed view from those assertions. Track shows recovered, partially recovered and still unknown by year. Keep model predictions out of the historical record.

**Explanatory language models.** Begin on the frozen snapshot while the review queue is open. Compare a song-frequency model, a model that sees the preceding song, and the existing model that also sees era and position in the set. For the first neural pilot, train the existing causal transformer on the same split, save its seed and checkpoint, and show what each model predicts at the same point in one held-out concert. Report whole-show samples alongside next-song probabilities. Rerun on the curated snapshot with shared show IDs held in the same partitions, and report newly recovered shows separately so a change of coverage is visible.

**First worked example.** On the existing chronological training split (1,577 shows through June 23, 1990), a frequency model assigns Space 198 of 34,592 next-token outcomes (0.57%). An unsmoothed bigram model assigns Space 183 of 1,278 outcomes immediately after Drums (14.3%). In the subsequent validation period, Space actually follows 138 of 193 Drums entries (71.5%). The first two figures illustrate what knowing the previous song buys us. The third gives us a historical question. Sample recordings and catalog entries across periods to investigate changes in performance, repertoire and labeling before interpreting the difference. These counts include show endings and set breaks as possible outcomes. Adjacency here means consecutive entries, without requiring a segue flag.

To reproduce the example, run this Python snippet at the repository root.

```python
from collections import Counter
from models.setlist_forecasting.dataset import load_corpus

corpus = load_corpus()
drums, = (key for key, title in corpus.titles.items() if title == "Drums")
space, = (key for key, title in corpus.titles.items() if title == "Space")
for partition in ("train", "validation"):
    targets, after_drums = Counter(), Counter()
    for show in corpus.splits[partition]:
        tokens = show["source_tokens"]
        targets.update(tokens[2:])
        after_drums.update(b for a, b in zip(tokens[1:], tokens[2:]) if a == drums)
    print(partition, targets[space], targets.total(), after_drums[space], after_drums.total())
```

**Literature and presentation.** Pair one historical reading with each pilot example. For a nontechnical audience, play through a show on paper: reveal the prefix, invite a guess, then reveal the documented continuation and each model's odds. Evidence about what listeners actually expected can come from a dated review, listening notes or an interview. Derived sequence tables, transition counts and metrics should carry the source snapshot, coverage, definitions and permitted sharing terms.

## Corpus size and first model experiment

Running the current tokenizer on the frozen snapshot gives these unpadded counts. A song or named passage occupies one token regardless of the number of words in its title. The remaining tokens encode era, show start, set boundaries and show end. Era and start supply context, so each show contributes two fewer prediction targets than tokens.

| Default chronological partition | Shows | Song or passage tokens | All tokens | Next-token targets |
| --- | ---: | ---: | ---: | ---: |
| Train | 1,577 | 30,447 | 37,746 | 34,592 |
| Validation | 194 | 3,565 | 4,535 | 4,147 |
| Test | 196 | 3,520 | 4,456 | 4,064 |
| Total | 1,967 | 37,532 | 46,737 | 42,803 |

The training vocabulary has 466 entries, including 454 known song IDs. The median show has 24 tokens and the longest has 41. Start with a symbolic causal transformer using tied input and output embeddings, one layer, width 32, two attention heads, feed-forward width 64 and 64 positions. This gives 25,568 parameters for the current vocabulary. A second candidate with two layers, width 48, four heads and feed-forward width 96 has 63,456. The training runner's current symbolic default has 473,728. These sizes follow from the architecture. Choose among them empirically using the same splits and the context-conditioned bigram as a comparison. Check held-out song log loss and calibration of the displayed probabilities across seeds.

## Model interface

Every model should be accessible through a graphical interface built on the existing GitHub Pages site. In live odds mode, select an era and enter or replay a show one entry at a time. Update the ranked probabilities after each song or boundary and show how much probability the model assigns to a break, ending or unknown song. In whole-show mode, select an era and generate a readable setlist with set boundaries. Offer the same prompts across models so a listener can compare them.

Evaluate multi-era generation on held-out shows within each era, keeping all performances on one date together. The existing chronological split is useful for historical forecasting, but all its validation and test shows are from the 1990–1995 bucket, and only 28 shows from that bucket appear in training. An era-by-era comparison needs its own split and training vocabulary.

## Decisions from the corpus discussion

The author has high confidence in the original curator's work and describes the aim as going from “98% to 99.9% if possible.” Those figures express an aspiration. Use the existing corpus for exploratory training while cross-checking it against Deadhead archives. Start with known gaps and conflicts and sample apparently complete shows across eras. Report how many shows gained documented material and, separately, how often a checked song, position or boundary agreed across sources. Report findings from targeted cases separately from the cross-era sample.

Keep the original entry alongside each additional source's reading, citation and access date. Track which fields agree or conflict (for example, identity, order, segue or set boundary), which remain unchecked, and whether catalogs credit the same upstream list. A disagreement can remain open. A correction should point to the evidence for the preferred reading.

A partial show can supply training examples within a verified, uninterrupted passage. An unknown gap ends that passage. Resume with a fresh context on the other side and use show-start, set-break and show-end targets only where the evidence establishes them. Keep all fragments of a show in the same partition. Reserve whole-show evaluation for shows with verified boundaries and coverage. Implementing passage-level eligibility is a change to the current adapter, which excludes explicitly partial shows.

The author has a 4 TB local drive and would eventually like to hold one recording of every obtainable show for analysis within songs. A later feasibility study can inventory recordings by show ID, identify what can be downloaded and retained, measure file sizes and coverage on a small sample, and assess track alignment for the intended analyses. The current work concerns documented setlists.

## First brainstorming session

The author's starting hypothesis is that many concertgoers have a strong intuitive feel for how a Grateful Dead performance unfolds, even when they find it difficult to put that feeling into words. The aim is to use language models to bring that internal grammar into view. An open question is which expectations listeners recognize from song order alone and which need cues from the performance itself.

The idea began at a Dead & Company show. The author remembers hearing either “Wharf Rat” or “Row Jimmy,” describing it to a friend as a blue-green song, and predicting a red song would come next. “The Other One” followed. It felt red to the author, who also remembers the stage lights turning red. The prediction concerned a quality that several possible songs might share. This personal recollection motivates the study of the Grateful Dead's 1965–1995 setlists. Color associations and the role of live performance cues are possible questions for later papers.

Asked what would have surprised him, the author named “Dark Star” and, more tentatively, “Eyes of the World,” describing the alternative direction as green-purple. He leaves open how much the association owes to musical qualities, promotional imagery or other experiences. What drew him toward postmodern accounts of grammar was the experience of recognizing several possible directions a show could take and already having a feel for which one was coming.

Two listeners might describe an anticipated turn differently and still agree about which continuations would feel natural. The author sees that agreement as a clue to a shared grammar. Measuring how expectations vary across individual listeners is a possible later study.

A second motivation comes from Dead and Phish fans tracking how long it has been since a song was last played. A candidate time-series study would use the gap in documented shows since a song's last appearance as a baseline. It could ask whether the return was unusual given that song's own history and the repertoire active at the time, and separately whether its placement was surprising given the show so far. Estimate expectations using only earlier shows and flag gaps that span incomplete records. For discussion: what would listeners want such a method to surface that a list of the longest gaps would miss?

The proposed anomaly score should surface both a single startling transition and an accumulation of odd combinations. Once a language model predicts held-out setlists well, assign each observed next song a surprisal in bits, `-log2 P(song | show prefix, context)`. Keep those per-song contributions so a reader can see where a show's score came from. Calibrate candidate summaries against held-out shows of similar era and length. Compare a peak, an average and a combined score on examples of both kinds of surprise before choosing a formula. Whether the model should know the recent tour history when assigning probabilities is open.

1. Read the accepted abstract together. What should a Grateful Dead Studies audience learn about how a show was put together? Pick one historical example that makes that question tangible.
2. Define the generator's prompt. An era prompt asks whether the model can assemble a whole show in the idiom of a period. An opening sequence asks whether it can plausibly finish a particular show. Pick a primary task and the periods for which the archive supports it.
3. Define a believable setlist before viewing model output. Candidate criteria include repertoire available at the time, opener and closer choices, set lengths, familiar pairings, and a plausible departure from convention. Decide how a knowledgeable reader would score an unfamiliar but defensible show.
4. Agree what evidence would change our minds. Compare held-out real shows, generated shows from a context-conditioned Markov model, and transformer samples with the same prompts. Shuffle and conceal their origins during review. Check each sample against its nearest training show so memorized runs of songs are visible. Record model-imposed constraints such as a repeat ban separately from learned behavior.

The agreed starting point is to cross-check the corpus, continue the literature review, and compare the context-conditioned bigram with the 25,568-parameter transformer. The first interface should let a listener see next-song odds change through a show and generate whole setlists across eras. The 63,456-parameter model is a candidate second experiment.

Two questions are reserved for later brainstorming. Can a model identify an exceptional transition or an accumulation of unusual choices in a show? Can the sequence of setlists over time independently recover historically recognized eras? For the latter, one possible test is to infer boundaries from the music entries in chronological order and only then compare them with historical periodizations. Supplying the generator's era tokens during that test would give away the labels.

## Candidate milestones for GitHub

| Milestone | Evidence of completion |
| --- | --- |
| Choose the paper question | A tentative claim from the proposal compared with the pilot and readings, examples agreed, outline sketched |
| Establish a reproducible corpus | Verified snapshot and homelab model environment, coverage by period, documented token choices, saved split IDs |
| Generate comparison shows | Seeded count-model and transformer samples from the same prompts, with readable titles, set breaks and stopping reasons |
| Evaluate whole shows | Matched held-out comparisons, structural and repertoire checks, nearest-training-show overlap, blinded judgments and documented failures |
| Write the paper | Figures with coverage and uncertainty, paired close readings of real and generated shows, draft, revision and presentation materials |

The [forecasting guide](../../models/setlist_forecasting/README.md) describes existing training and evaluation. The default chronological test set spans March 1993 to July 1995. It supports a late-career forecasting question. An era-spanning retrospective generation study needs held-out shows within each chosen period. Keep dates together, report which repertoire the model saw, and distinguish the two experiments in the paper.
