# Research directions and decision map

> **Brainstorming reference:** the user has deferred research-topic selection. These are provisional options, not chosen hypotheses or scheduled experiments. Current engineering behavior is documented in [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md); descriptions of the original prototype below refer to the audit baseline.

**Updated 2026-09-07.** This replaces the June 2026 ranked list as the current research entry point. It separates a cultural paper, a methods paper, and their shared public dataset. Older feature-specific design notes remain historical context.

## Recommended pair of papers

| | Cultural / SWPACA track | Mathematical / ISMIR track |
| --- | --- | --- |
| Working topic | **What Counts as a Song? Fan Classification and the Making of the Grateful Dead Setlist** | **Across Nights and Within Sets: Exposure-Aware Modeling of Live Music Programs** |
| Central question | How do catalogers' decisions about songs, jams, themes, and boundaries shape cultural memory and what researchers count? | Does recurrence across concerts explain next-song choice beyond repertoire drift, recent frequency, and within-show order? |
| Primary evidence | Source assertions, cataloging policies, archival artifacts, oral history, close listening, and representation comparisons | Frozen symbolic corpus; chronological predictions; nested probabilistic models; matched baselines, ablations, and uncertainty |
| Contribution if supported | A culturally grounded account of setlist documentation and a transparent record of interpretive decisions | An empirically supported modeling/evaluation contribution with reusable insights about recurrent musical programs |
| Initial decision | Can a bounded source comparison support three substantive case histories? | Does a simple recurrence model add validation signal beyond strong controls across periods? |
| Full design | [SWPACA plan](SWPACA_RESEARCH_PLAN.md) | [ISMIR plan](ISMIR_RESEARCH_PLAN.md) |

The plans include alternatives and prior art. In particular, earlier computational Grateful Dead studies and playlist/recurrence models rule out easy “first dataset” or “first sequence model” claims. Both directions are hypotheses to investigate; sophistication and acceptance must follow evidence.

## Shared foundation

The [dataset card](DATASET_CARD.md) defines the current data and limitations. The [repository audit](REPOSITORY_AUDIT.md) explains why the first work should preserve raw IDs and assertions, resolve or flag uncertain order and set roles, distinguish missing from observed data, and freeze reproducible research views. The [tracker](../PROJECT_TRACKER.md) orders implementation work and acceptance criteria.

The papers may share a versioned corpus, provenance/correction ledger, coverage tables, and public explorer. They should have distinct central claims and evidence. The cultural paper needs cultural interpretation supported by sources; ML surprise is not a measure of artistic value. The ML paper needs a controlled methodological result; a useful website or a neural model beating a weak bigram is insufficient by itself.

## Alternatives worth retaining

- **Cultural alternatives:** repetition and listener expectation; canon formation through tape circulation and reception; uneven archival visibility. Choose one if the classification pilot lacks suitable evidence.
- **ML alternatives:** a benchmark showing how historical uncertainty and candidate availability change conclusions; a hierarchical sequence grammar representing motifs, boundaries, and reprises. Pivot only when the initial pilot identifies a stronger contribution.
- **Descriptive companion analyses:** repertoire diversity, transition stability, recurrence curves, and sensitivity to label conventions. Hold corpus/coverage conventions explicit; calendar or musician eras are interpretive comparisons, not automatically ground-truth change points.

## Deferred ideas and why

Per-performance audio, calibrated emotion estimates, cross-artist transfer, embedding-space comparisons, and setlist generation remain possible later projects. They are not prerequisites for the recommended first papers. Existing audio files have identity/provenance issues; new classifiers alone will not solve them. Song-average features cannot establish how one performance evolved across decades.

Community ratings and model surprise may support a carefully scoped reception study, but their correlation cannot identify “magic,” musician intent, or causal audience effects. Cross-band work needs a verified source and shared measurement policy; disjoint song identities make naive zero-shot transfer inappropriate. Retirement/survival analyses need censoring and reappearance treatment, not a last-observed-date label borrowed from future records.

## First work session after this audit

1. Preserve a recoverable source snapshot and start the sourced correction/coverage ledger.
2. Define the research view and prospective evaluation information contract before changing models.
3. Begin the cultural source inventory while repairing baseline support and run manifests.
4. Run the bounded cultural and recurrence pilots; apply their decision gates before expanding scope.

Current venue facts, uncertainties, and primary-source citations are in the two paper plans. The next SWPACA details need reconfirmation; ISMIR 2027 is a working full-paper target with submission dates unverified. The optional 2026 ISMIR demo is a feedback opportunity, not a proceedings paper.
