# Grateful Dead Setlist Dynamics: project tracker

**Updated 2026-11-18.** The [accepted SWPACA proposal](research/swpaca-setlist-generation/proposal.md) is recorded as inspiration. Corpus recovery and explanatory language-model pilots can proceed together while the [reading notes](research/swpaca-setlist-generation/reading-notes.md) grow. The [conference research workspace](research/swpaca-setlist-generation/README.md) records the first Drums → Space baseline, open questions and candidate milestones through the paper.

The SQLite source corpus is the durable project asset. The homelab clone includes the tracked database and its checksum matches the September audit. Align the setup and distribution documentation with the checkout. The September paper ideas remain background for the accepted project.

## Completed work

- [x] Repository/data audit with reproducible evidence and a source dataset card.
- [x] Shared source adapter for graph, explorer and modeling, with stable IDs, coverage, ambiguity detection and sourced-only encore roles.
- [x] Safe working-copy ingestion: foreign keys, validated transactional refresh, acquisition history, bounded network calls and explicit paths.
- [x] Local snapshot/restore tool and an actual checksum/integrity/restore verification of the preserved database.
- [x] Corrected model support, date-grouped splits, training-only vocabulary, explicit new-song outcomes, context-conditioned baseline and validation tuning.
- [x] Seeded training, independent run directories, input/code/split/environment manifests, per-target metrics and self-describing inference checkpoints.
- [x] Conservative audio search, retained source URLs, refresh-aware overrides, isolated temporary files and a provenance gate.
- [x] New-directory refinement without debut-era normalization; historical features kept intact and unverified descriptors shown only with opt-in.
- [x] Explorer includes all 2,300 source shows; CSV/event links preserve identity and uncertainty. Source recording metadata is inspectable.
- [x] Safe imported text, visible error/coverage states, local pinned D3, compressed exports, bulk DB reads and linear graph neighbor initialization.
- [x] Regression tests, package extras, observed dependency profiles, fresh core installation, repository verifier and CI workflow.
- [x] Prior venue/literature research retained as provisional brainstorming material.

Detailed mapping of audit findings to changes and remaining limits: [implementation status](research/IMPLEMENTATION_STATUS.md). Operating instructions: [CONTRIBUTING.md](CONTRIBUTING.md).

## Verified current state

| Component | Evidence |
| --- | --- |
| Source database | 2,300 shows, 1,968 populated, 489 catalog IDs, 37,551 rows; checksum unchanged |
| Shared sequence view | 1,967 eligible shows; 332 without rows and one ambiguous-order show excluded |
| Public artifacts | All 2,300 shows in explorer; 493 graph nodes and 42,803 source-linked edges |
| Default chronological model split | 1,577 / 194 / 196 shows; same-date events grouped; training-known vocabulary plus NEW_SONG |
| Automated verification | 25 Python and 5 JavaScript tests; syntax, local links, gzip parity and export-contract checks |
| Runtime verification | Full-corpus count comparison, one-epoch transformer smoke run and checkpoint reload checks |
| Browser checks | Graph/all-time rendering, descriptor opt-in, missing records and same-day event link/reload |
| Environment | Fresh core installation and clean Linux model CI on Python 3.11/3.13 passed; macOS model environment recorded; full audio installation not tested |
| Publication | Implementation commit `fe11699` pushed to `main`; repository CI and GitHub Pages deployment passed |

## Remaining work requiring evidence or a project decision

1. **Historical adjudication:** resolve or preserve the 1986-04-13 conflicting position with sources. Review actual completeness and set roles; code flags uncertainty without inventing facts.
2. **Audio provenance:** review performer identity, dates and source rights before approving existing vectors or collecting replacement recordings. No automated label can supply that evidence.
3. **Distribution:** decide code/data licensing, dataset citation and permitted database access/release. A local verified snapshot exists; an off-machine backup and publicly distributable database release remain separate tasks.
4. **Conference starting point:** cross-check the corpus and compare the context-conditioned bigram with a 25,568-parameter transformer. Plan for live next-song odds and multi-era generation on the existing site. Revisit anomaly detection and the independent rediscovery of historically recognized eras in a later brainstorming session.
5. **Scientific evaluation after selection:** choose stronger comparisons, rolling origins, multi-seed and tour-aware uncertainty, and any additional corpus/audio collection required by the eventual question. The fixed benchmark is an engineering foundation, not a completed paper result.

The [SWPACA plan](research/SWPACA_RESEARCH_PLAN.md), [ISMIR plan](research/ISMIR_RESEARCH_PLAN.md) and [research options](research/RESEARCH_AVENUES.md) remain inputs for later discussion. Recheck venue deadlines and rules when a target is selected.

## Maintenance boundaries

Keep acquired source snapshots immutable, ingest into separate working copies, and preserve `Legacy Files/`. Any schema change must update the scraper, shared adapter, both exporters and fixtures together. Extraction belongs in `pipeline/`, models in `models/`, source-view logic in `setlist/`, research notes in `research/`, and the static public site in `docs/`.

**Session record:** September 2026 audit and research documentation were followed by implementation, regression testing, environment/browser checks and requested repository publication. Earlier June model numbers remain explicitly historical; new protocol outputs are not directly comparable without accounting for changed eligibility, targets and vocabulary.
