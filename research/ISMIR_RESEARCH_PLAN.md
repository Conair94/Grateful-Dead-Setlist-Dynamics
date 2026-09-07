# ISMIR research plan: setlist construction across shows and within shows

> **Brainstorming reference:** the user has deferred research-topic selection. These are provisional options, not chosen hypotheses or scheduled experiments. Current engineering behavior is documented in [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md); descriptions of the original prototype below refer to the audit baseline.

Status: proposed study, not a completed result. Sources and repository inspected **2026-09-07**. This plan replaces the June 2026 ISMIR package. [Research directions](RESEARCH_AVENUES.md) is the current overview of both paper tracks.

## Recommendation and venue

Develop a **small-data, rotation-aware probabilistic model of setlist construction**, testing whether the history of previous concerts improves next-song prediction after accounting for changing repertoire and position within a show. The strongest prospective contribution is a rigorous separation of these mechanisms, supported by a reusable benchmark. Adding a transformer or a recency feature alone is insufficient novelty. Publication depends on the experiments and a fuller literature review.

This fits ISMIR's computational musicology, playlist generation, metadata, and evaluation/dataset topics. Its 2026 review criteria explicitly include scientific quality and reusable insights, so audio analysis is not a prerequisite. The 2026 full-paper deadline was **April 27, 2026**, following abstracts on April 20; that cycle has closed. Its review is double blind, and it has an AI-use policy. Recheck the target year's instructions before preparing a submission. [Official 2026 CFP](https://ismir2026.ismir.net/authors/call-for-papers).

The society lists **ISMIR 2027, London, September 12–16, 2027**. The linked conference site could not be retrieved during this review; **2027 submission deadlines, format, and policies remain unverified**. Treat 2027 as the working target, not a confirmed submission schedule. [ISMIR society](https://ismir.net/).

An optional nearer milestone is the 2026 Late-Breaking Demo: the posted deadline is **September 25, 2026, AoE**, with rolling acceptance and an earlier close possible at 75 posters. It accepts two content pages plus an optional reference page, without anonymization. It could solicit feedback on the public resource, but the call explicitly excludes these abstracts from the official proceedings; it would not fulfill the intended full research paper. This plan does not include a submission. [Official LBD call](https://ismir2026.ismir.net/call-for-late-breaking-demo).

## What already exists, and where novelty could remain

The following are primary sources, not an exhaustive systematic review. Their implications for this project are our assessment.

| Nearest work | What is already established | Remaining question here |
|---|---|---|
| Rodriguez, Gintautas, and Pepe, *A Grateful Dead Analysis* (2009 journal publication; 2008 preprint) | Analysis of 1,590 concert setlists and approximately 2.6 million last.fm events. | A versioned chronological benchmark and new modeling result; never claim the first computational Grateful Dead study. [Paper](https://arxiv.org/abs/0807.2466). |
| McFee and Lanckriet, *The Natural Language of Playlists* (ISMIR 2011) | Playlist sequences as probabilistic language models, objective likelihood evaluation, combinations of predictors. | Across-concert exposure and repertoire drift, under historically available information. [Author-hosted paper](https://eceweb.ucsd.edu/~gert/papers/nlp.pdf). |
| McFee and Lanckriet, *Hypergraph Models of Playlist Dialects* (ISMIR 2012) | Context-dependent playlist modeling already has a substantial history. | Show-history mechanisms beyond merely conditioning a playlist model on an era token. [Author-hosted paper](https://brianmcfee.net/papers/ismir2012_dialect.pdf). |
| Bittner et al., *Automatic Playlist Sequencing and Transitions* | Graph-based ordering of existing playlists and optimized audio transitions. | Selecting and ordering a changing repertoire over successive performances, rather than reordering a supplied song set. [Authors' institutional page](https://research.atspotify.com/publications/automatic-playlist-sequencing-and-transitions/). |
| Kang and McAuley, *Self-Attentive Sequential Recommendation* (2018); Ren et al., *RepeatNet* (AAAI 2019) | Attention-based next-item prediction and explicit repeat/explore recommendation. | Distinguishing suppression after recent concerts from within-show motifs and reprises. Adapt these as comparison models. [SASRec](https://arxiv.org/abs/1808.09781), [RepeatNet](https://ojs.aaai.org/index.php/AAAI/article/view/4408). |
| Anderson et al., *The Dynamics of Repeat Consumption* (WWW 2014); Mei and Eisner, *The Neural Hawkes Process* (NeurIPS 2017) | Recency-dependent repeat choice; event-history excitation and inhibition. | A concert-exposure clock, missing-history treatment, and interactions with set structure; inhibition itself is not new. [Repeat-consumption paper](https://www.cs.utoronto.ca/~ashton/pubs/repeat-consumption-www2014.pdf), [Neural Hawkes](https://papers.nips.cc/paper_files/paper/2017/hash/6463c88460bd63bbe256e495c63aa40b-Abstract.html). |
| Pauws et al., *Fast Generation of Optimal Music Playlists using Local Search* (ISMIR 2006) | Playlist construction with local and global constraints. | Estimating historically supported soft constraints with uncertainty, rather than simply adding no-repeat rules. [Proceedings paper](https://ismir2006.ismir.net/PAPERS/ISMIR0631_Paper.pdf). |
| Schweiger et al., *Does Track Sequence in User-generated Playlists Matter?* (ISMIR 2021) | Sequential feature consistency compared with position-independent pairs. | Show- and era-preserving order nulls for live performance, distinguishing order from song selection. [Proceedings paper](https://archives.ismir.net/ismir2021/paper/000077.pdf). |

Public prediction applications also exist: the author's [PanicPlaybook documentation](https://brseale.github.io/PanicPlaybook-Docs/) describes Widespread Panic forecasting using historical performances and random forests. A useful prediction website is therefore an artifact contribution, not evidence of a new scientific task. Search adjacent recommendation, repeat-consumption, performance-programming, and setlist literature again before any “first” claim.

## Three candidate papers

| Rank | Candidate contribution | Feasibility / defensibility | Main failure risk |
|---|---|---|---|
| **1** | **Two-clock setlist construction:** estimate cross-show recurrence and within-show sequencing together under repertoire drift. | High feasibility with symbolic data; medium novelty until controlled comparisons establish a reusable mechanism. | A simple recent-frequency model explains the gain; recency is already known. |
| **2** | **An uncertainty-aware historical benchmark:** quantify how missing shows, candidate availability, and changing repertoire alter conclusions about prediction. | Highest feasibility; defensible as an evaluation/dataset paper if corrections and insights are substantial. | A cleaned corpus alone does not supply the sophisticated ML result sought here. |
| **3** | **Hierarchical program grammar:** learn reusable motifs, set boundaries, and permitted reprises with probabilistic constrained generation. | Medium feasibility; potentially stronger structural contribution. | Sparse motifs, unreliable set labels, and subjective generation evaluation; generic grammar/constraint methods already exist. |

Start with candidate 1, build candidate 2's benchmark as shared infrastructure, and defer candidate 3 unless error analysis demonstrates that grammar is the limiting factor. The cultural paper can use descriptive findings and contextual interpretation without repeating the ML paper's principal experiments.

## Corpus and prototype: what can presently support a paper

Read-only SQL inspection found **2,300 show records, 1,968 with song rows, 37,551 performance rows, and 489 song records**, spanning 1965–1995. The 332 empty shows are missing observations, not zero-song concerts; populated shows are not automatically complete. Effective sample size is nearer concerts or tour blocks than 37,551 independent examples. A roughly 530,000-parameter transformer therefore needs strong regularization and small-model comparisons. Source: [database](../data/raw/grateful_dead.db), [model](../models/setlist_forecasting/transformer.py).

The repository audit identified an ambiguous song-position collision, multiple populated show IDs on some dates, and a heuristic that calls every third-or-later set an epilogue. Preserve show IDs, retain raw annotations, and resolve or flag these cases in a derivative research view. Keep ordinary set breaks separate from an inferred encore. An uncertain ordering cannot silently become next-song ground truth. Source: [corpus loader](../models/setlist_forecasting/dataset.py).

The existing random split is valid for a retrospective interpolation question, but it mixes future and past concerts and cannot establish forecasting. The recorded transformer–bigram gap does not isolate long-range dependence: only the transformer uses the era token and position. Vocabulary and feature matrices are assembled before splitting. Audio normalization uses the whole feature catalog, with buckets based on song debut, and some recordings are by other performers. These are availability/provenance problems for historical prediction. Source: [training](../models/setlist_forecasting/train.py), [refinement](../pipeline/refiner.py), [recorded results](../models/setlist_forecasting/RESULTS.md).

The current feature ablation does **not** show that sound is irrelevant to musicians' decisions. Likewise, the random-to-temporal performance gap mixes repertoire change, cohort composition, and evaluation conditions; it is not a direct measure of stylistic nonstationarity. Existing results are exploratory, single-run evidence, not independently reproduced findings in this plan.

## Central hypothesis and mathematical contribution

**H1:** Given the observed prefix, time-varying repertoire frequency, and set position, cross-show recurrence history improves future-show predictive log likelihood. **H2:** counting intervening concert opportunities adds information beyond elapsed calendar days. **H3:** the recurrence effect varies by structural context and survives controls for canonical song pairs and missing history.

Let concert $j$ occur at $t_j$, with tokens $x_{j,1:L_j}$ comprising song IDs and observed structural boundaries. Let $\mathcal H_{j-1}$ contain earlier observed concerts; $z_{j,k}$ is the structural state inferable from the prefix. For candidate song $s$, define $d_j(s)$ as intervening concert opportunities since its last observed performance and $c_j(s)$ as elapsed days. Separate “never observed” from long absence, and flag gaps containing incomplete shows. The target is

$$
p_\theta(x_{j,k}\mid x_{j,<k},\mathcal H_{j-1},t_j),
$$

not the future audio or the completed show's song collection. Begin with an interpretable conditional choice model:

$$
\eta_{j,k}(s)=b_s(t_j)+g_s(d_j(s),c_j(s))
+u_{x_{j,k-1}}^\top v_s+w_s^\top\phi(z_{j,k},x_{j,<k})
+q_s(d_j(s),z_{j,k}),
$$

$$
p_\theta(s\mid\cdot)=\frac{\exp\eta_{j,k}(s)}
{\sum_{a\in\mathcal A_{j,k}}\exp\eta_{j,k}(a)}.
$$

Here $b$ models repertoire drift; $g$ models recurrence using pooled smooth functions with shrinkage for rare songs; $u^\top v$ captures transition structure; $\phi$ represents prefix-derived position/repetition; and $q$ tests recurrence–structure interactions. Structural tokens receive their own scores. $\mathcal A$ is a causally available candidate set with only defensible syntax masks. Use regularized negative log likelihood. Start without a neural residual; add one only if residual errors justify it.

The proposed methodological contribution is the **joint, exposure-aware decomposition and its evaluation**, not softmax, spline fitting, or attention. Derive its nested reductions to repertoire-only, recurrence-only, and Markov models. Fix centering/reference conventions to separate intercepts from recurrence functions; assess recovery and confounding in synthetic data before interpreting fitted curves. No identifiability theorem or improved performance has yet been established.

Observed concerts provide decision opportunities, not exact within-song event times. A continuous-time point process would need an explicit observation/exposure model; fitting one to arbitrary song timestamps would confound concert scheduling with song choice. An interpretable discrete-opportunity model is the appropriate starting point. Association with recurrence is not a causal explanation of the band's intentions.

## Evaluation contract

1. **Freeze provenance and exclusions.** Hash the database and derivative corpus; retain IDs, ordered positions, source fields, annotation confidence, and excluded-show reasons. Publish split manifests and the exact candidate-generation policy. Preserve raw data independently of research corrections.
2. **Use rolling chronological origins.** A provisional design is expanding training through 1977, validation in 1978–79, test in 1980–82; repeat through 1982/1983–84/1985–87 and 1987/1988–89/1990–92. Adjust boundaries only from coverage and documented tour grouping before viewing new metrics. Keep 1993–95 as an additional locked replication after development; existing results already examined those years, so it is not an untouched discovery test.
3. **Group related observations.** Keep an entire concert and all same-date concerts in one partition. Keep documented tours, or prespecified contiguous concert blocks where tour annotations are unavailable, intact at boundaries. Report resulting dates and sample sizes. Never randomly divide prefixes from the same concert.
4. **Specify forecasting access.** In the main walk-forward evaluation, freeze fitted parameters at the chosen origin, then update history only after each earlier test concert finishes. This is legitimate online information. Report a secondary whole-tour forecast whose history stops before the tour. Never use later concerts from the evaluated tour for an earlier prediction.
5. **Fit everything within training.** Vocabulary, canonicalization learned from usage, normalizers, repertoire priors, motif extraction, and tuning belong inside folds. For strict historical prediction, use a training-known vocabulary plus an explicit unknown/new-song class; record debut coverage and conditional known-song metrics separately. Newly observed identities may enter an adaptive system only under a prespecified update rule shared by all models. A full-catalog retrospective task may also be reported, clearly labeled. Never use true last performance to decide retirement or retrospectively mask unavailable songs.
6. **Respect prefix availability.** Do not supply final set length, eventual song set, future segue labels, retrospective ratings, or current-performance audio to predict an unplayed song. Score boundaries as uncertain events; do not insert an oracle encore role. Audio experiments require dated, verified recordings and training-only transforms. Lead with symbolic features until this provenance is resolved.

Missing concerts complicate “shows since last played”: count known concert opportunities, track which have unknown setlists, and provide a sensitivity analysis restricted to well-observed blocks. Do not treat an unknown performance history as a definite absence. Do not globally ban repeats: reprises and split performances require representation and an evaluated soft penalty.

## Baselines, metrics, and minimum experiment package

All models receive the same candidate support and legitimate metadata. Required baselines are uniform; global and recent-window popularity; repertoire/era-conditioned popularity; smoothed variable-order Markov with set-position conditioning; nearest historical show/prefix retrieval; a regularized multinomial model with recent counts and both recurrence clocks; and a compact GRU or SASRec-style model with equivalent cross-show access. Include the existing transformer and an adapted repeat-aware model. Tune smoothing, windows, and model size on validation with comparable budgets. Exclude impossible PAD/START/era outputs consistently; otherwise a structural token can make song accuracy misleading.

Prespecify **show-averaged song NLL** as primary, with paired tour/block bootstrap intervals for model differences; also report token-weighted NLL/perplexity, top-1/top-5, MRR, calibration, boundary accuracy, and debut coverage. Use at least five training seeds for neural comparisons, separating seed variation from uncertainty across concerts. Stratify by era, rarity, recurrence gap, first song, set transitions, and observed repeats; avoid treating thousands of prefixes as independent significance tests.

Minimum package before a full-paper claim:

- Reproduce the existing comparison on frozen data and explain changes after baseline/candidate corrections.
- Run the three rolling origins with the strong baselines above; retain per-show predictions and runtime/parameter counts.
- Ablate repertoire drift, each clock, recurrence–structure interaction, within-show prefix, and recent-frequency controls. Compare the simpler additive model against the interaction model.
- Use era- and block-preserving nulls: reorder earlier shows while preserving each show's internal order, and shuffle songs within sets while preserving membership. Keep these as diagnostic nulls, not alternative training examples containing future history.
- Evaluate canonical-pair removal/reporting, ambiguous-set exclusion, missing-history sensitivity, and known-song versus debut cases.
- Demonstrate parameter/recovery behavior under synthetic stationary, drifting, and recurrence-generating processes; test a deliberately misspecified case.

Teacher-forced prediction does not establish convincing free-running generation. If generation becomes a paper claim, separately evaluate length and structure distributions, recurrence gaps, invalid outputs, and blinded expert assessments against strong baselines. Sampled plausibility is insufficient, and human preference does not identify historical decision mechanisms.

## Decision gates and publication scope

**Gate 1 — trustworthy benchmark:** resolve sequence ambiguity, quantify completeness, and reproduce all baseline metrics. Stop model comparisons if provenance or available information differs across models.

**Gate 2 — signal:** on validation, require recurrence to improve over repertoire plus recent-frequency controls across multiple periods. If it fails, retain the negative result and pivot toward candidate 2; do not escalate model size automatically.

**Gate 3 — contribution:** before new test runs, choose a practical effect threshold; a proposed planning value is a 2% relative reduction in mean song NLL. Seek consistent gains across origins and a paired interval excluding no improvement for the primary comparison. If only the simple recurrence baseline improves, publish that scoped empirical insight if substantial; withdraw claims of a novel complex architecture. If only familiar song pairs improve, narrow the claim accordingly.

**Gate 4 — generality:** a second independently curated artist corpus would test whether the mechanism transfers beyond one ensemble. Retrain within each artist and compare shared recurrence/structure features; disjoint song IDs make naive zero-shot identity prediction inappropriate. Cross-artist scope requires verified access and provenance. Performance audio is optional and belongs in a later study unless a small verified pilot demonstrates incremental value.

**Gate 5 — paper readiness:** release the benchmark, documented uncertainty, reproducible experiments, and a claim-to-evidence table; obtain expert feedback and recheck the 2027 CFP. Benchmark release, public visualization, and model-paper contributions should each be explicit. Complete the literature gap check before committing the title to novelty. A sensible provisional title is *Across Nights and Within Sets: Exposure-Aware Modeling of Live Music Programs*.
