# Dataset card and preservation plan

**Snapshot inspected: 2026-09-07.** This describes the current local corpus, including limitations. This card distinguishes the preserved source schema from the implemented version-2 research view and working-copy additions. The database is the project's durable core; visualizations and models are replaceable consumers.

## Identity, access, and intended use

The corpus contains Grateful Dead show metadata and ordered setlist assertions acquired through the GratefulStats API by [Processing/scraper.py](../Processing/scraper.py). The local primary artifact is `data/raw/grateful_dead.db`. It is excluded from Git; neither a downloadable immutable database release nor a formal dataset DOI has been established. A fresh clone includes derived feature/website JSON but cannot reproduce the primary database from those artifacts alone.

Use the corpus for exploratory computational musicology, critical studies of setlist documentation, and reproducible sequence-model research once relevant quality controls are applied. It does not directly observe a musician's intentions, audience experience, complete performance audio, or the band's real-time decision process. Setlist rows are source assertions, not independently verified performance annotations.

Current database SHA-256:

```text
fdb63ca5b03a23cefb647c7d55f33695173c1e4cc77a8c8bc74d83590e27cb73
```

See [audit evidence](audit/2026-09-07.json) and the [audit report](REPOSITORY_AUDIT.md). Acquisition dates, API response versions, original responses, and item-level correction histories cannot be recovered reliably from the current schema. File modification time is not an acquisition timestamp.

## Units and current schema

| Table | Unit / keys | Stored fields and meanings |
| --- | --- | --- |
| `shows` | One source event, `show_id TEXT PRIMARY KEY` | `show_date` is text, currently ISO-like midnight timestamps; `venue_id`, `venue_name`, `city`, `state`, `country` are source metadata. Midnight does not establish actual start time or same-day event order. |
| `songs` | One source catalog identity, `song_id TEXT PRIMARY KEY` | `title TEXT`; a source label may denote a song, improvised passage, tuning, or other entry. Do not equate 489 catalog identities with 489 conventional compositions. |
| `show_songs` | One ordered source entry, local autoincrement integer `id` | `show_id` and `song_id` reference the two parent tables; `set_id` is a source set identifier; `set_sequence` and `song_sequence` are numeric order fields; `title` duplicates the source title; `segue` is a stored boolean-like value. |

`idx_show_id` and `idx_song_id` index the occurrence table. The preserved source schema has no unique occurrence/position constraint, explicit `NOT NULL` requirements for these fields, set table, completeness status, source-lineage table, schema-version table, or annotation-confidence field. Foreign-key declarations exist, the repaired scraper enables enforcement on its separate working-copy connection. The audited data itself has no orphan references.

Order entries by show identity, set ordinal, and within-set ordinal. The known position collision needs an explicit uncertainty/correction policy; arbitrary tie-breaking is not a historical correction. The row integer is local to this database snapshot and should not be treated as a globally stable source identifier. Do not join shows on date or catalog identities on sanitized filenames.

The exporter interprets `segue` as a transition from the current row to the next row within a set. The source API's precise annotation convention and coverage should be validated before treating this as a performance-level segue label. Current counts are 4,973 true and 32,578 false. A stored false value does not prove a documented pause where annotation coverage is unknown.

## Coverage and exclusions

There are **2,300 shows, 1,968 populated shows, 489 song IDs, and 37,551 rows**, with show dates from **1965-05-05 through 1995-07-09**. The earliest populated date is 1966-01-07. The explorer now retains all 2,300 source shows. The graph and model adapter exclude rowless and ambiguous sequences, recording the reasons; 1,967 shows are currently eligible.

| Period | Show records | No setlist rows | With at least one row |
| --- | ---: | ---: | ---: |
| 1965 | 11 | 11 | 0 |
| 1966 | 99 | 81 | 18 |
| 1967 | 114 | 96 | 18 |
| 1968 | 126 | 102 | 24 |
| 1969 | 136 | 21 | 115 |
| 1970 | 144 | 21 | 123 |
| 1971–1995 | 1,670 | 0 | 1,670 |
| **Total** | **2,300** | **332** | **1,968** |

These are counts within this source corpus, not coverage against an independently established universe of concerts. A populated show may still be partial; 33 have fewer than five rows. Do not assume all later shows are complete or that early missingness is random. Unknown rows can reflect incomplete source documentation, failed acquisition, or other causes that the stored database does not distinguish.

There are **20 dates with multiple populated show IDs**. Retain these identities in exports and split manifests; actual within-day order requires additional evidence. There are **378 shows with repeated song IDs**. Reprises, split songs, recurring Drums/Jam entries, and data errors must be distinguished before imposing constraints.

**Known order issue:** 1986-04-13, show `3886770d-b630-406c-ba86-b8d92135bbe2`, set 1, position 6 has Peggy O and Supplication Jam. Raw rows are preserved. Initial sequence benchmarks should flag/exclude uncertain transitions or the show, document the denominator, and run a sensitivity analysis after adjudication.

## Derived data and transformations

| Artifact | Derivation and current contract | Limits |
| --- | --- | --- |
| `data/processed/*_features.json` | Preserved historical title-level descriptors, 486 files | Other performers appear in version titles; source/extractor/date lineage is incomplete. |
| `data/refined/*_refined.json` | Preserved historical consensus/debut-era normalization, 486 files with 51 normalized descriptors each | Historical z-scores do not establish recording-bias correction and are not used by current model preprocessing. |
| New refinement directories | Raw version averages and an explicit review manifest; no debut-era normalization | Named performer/date review is required before research use. Historical files are not overwritten. |
| `docs/data/graph_data.json` | 493 nodes and 42,803 source-linked edges from 1,967 eligible recorded sequences | Structural edges are artificial sequence boundaries, not all song-to-song transitions. Exclusion and coverage manifests are embedded. |
| `docs/data/shows.json` | All 2,300 shows, 489 original catalog identities, source row/set IDs and positions, uncertainty and feature status | Only 1,968 shows have rows; nonempty does not mean complete. |
| Default model corpus | 1,967 eligible sequences, 46,737 input tokens; training vocabulary of 454 song IDs plus NEW_SONG and structure/eras, 466 total tokens | Explicit unseen category is not exact debut identification. Default splitting keeps same-date shows together. |

Both public exports include deterministic gzip companions. New event links use show IDs, with legacy date links resolving to the first match. CSV retains original IDs, positions, role/completeness/feature status and missing/ambiguous-show information.

Missing historical feature titles remain **Forever Young, Sage And Spirit, Salt Lake City**. Twenty-one refined files retain no raw versions; 56 retain one, 144 two and 265 three. The historical refinement review manifest contains 40 entries; it is not evidence those cases were resolved.

The explorer shows raw-value catalog percentiles for integrated EBU128 loudness, estimated BPM, algorithmic danceability, spectral centroid and loudness range. **No measured mood, valence or arousal variables exist.** Every occurrence of one title receives the same catalog vector. Existing provenance is unverified, and the viewer must opt in before these values are plotted or downloaded; recording-source metadata is inspectable. This does not validate performer identity or imply a night-specific emotional trajectory.

All consumers now obtain set semantics from one shared adapter. Source set ordinals remain distinct, including third/fourth sets. An encore role requires an annotation with a source URL and reason; none are currently asserted. The annotation ledger records the unresolved 1986-04-13 collision without changing its source rows. That show is displayed in deterministic row-ID order with a warning and excluded from graph/model sequences.

## Analysis contract for new work

1. Specify the unit: source show, source song identity, source entry, recording, or human interpretation. A catalog title, a performed passage, and an audio file are different units.
2. Freeze input hashes and include/exclude manifests, retaining show IDs and reasons. Keep same-date shows together when defining temporal splits.
3. Separate raw assertions from corrected/normalized views. Record who changed a label, source evidence, previous value, reason, and transformation version; permit multiple defensible readings.
4. Report missingness and uncertainty in every career-wide comparison. Unknown setlists are not observed absences; no data-driven retirement date may be borrowed from the test future.
5. Fit features, vocabularies, normalizers, repertoire priors, and learned aliases only from allowed training information for forecasting. If a retrospective full-catalog setting is used, label it separately.
6. Do not claim unique musical practices from one-band data, culture or emotion from acoustic proxies, or causal intention from predictive association. Use qualitative evidence for cultural interpretation.

See the distinct [SWPACA](SWPACA_RESEARCH_PLAN.md) and [ISMIR](ISMIR_RESEARCH_PLAN.md) protocols for sampling and evaluation.

## Implemented preservation and working-copy evolution

The acquired source remains immutable. `Processing/snapshot_database.py` creates a checksum-addressed local backup and verifies a temporary restore; that workflow has been run on the preserved snapshot. Off-machine backup remains separate.

The scraper defaults to `data/working/grateful_dead.db`, copying the source if needed and applying working schema migration 1: acquisition payload/history, per-show fetch status and an ordered occurrence index. Writer foreign keys are enabled. Validated identical imports preserve row IDs; changed nonempty responses reconcile transactionally; empty, malformed or failed responses retain existing rows and record their distinct outcomes. The original source database is explicitly rejected as a writer target.

`setlist/corpus.py` provides versioned research/export views with source IDs, deterministic ordering, coverage, exclusions and sourced annotations from `data/annotations.json`. It rejects WAL-bearing or concurrently changing inputs whose contents cannot be identified by the recorded main-file checksum. Input and annotation hashes travel with exports/model runs.

Future schema migrations must continue updating acquisition, shared adapters, exporters and regression fixtures together. Historical adjudication, audio review and comprehensive completeness assertions remain evidence work; the code does not manufacture them. See [maintenance instructions](../CONTRIBUTING.md) and [implementation status](IMPLEMENTATION_STATUS.md).

## Distribution, attribution, and release checklist

No code/data license was found in the repository and no GratefulStats redistribution permission was verified in this audit. Public visibility of existing JSON does not establish a license for a new dataset release. Record separate terms and attribution for upstream setlists, archival objects, audio, derived features, and original code; do not assume one license covers all layers. The [cultural research plan](SWPACA_RESEARCH_PLAN.md) links checked archival policies. No new licensing terms are imposed here.

Before advertising a reproducible public dataset release, complete:

- A named version with immutable file hashes, schema and transformation versions, counts, coverage, changelog, and permitted download/access route.
- Source attribution and verified redistribution status; a separate project citation distinguishing this curation from upstream compilation.
- **Completed locally:** a backed-up snapshot and demonstrated restore, plus credentials-free instructions explaining which artifacts a fresh clone can reproduce. Off-machine backup and public source access remain open.
- A correction process that requests show/source IDs, evidence, and disputed fields and retains decision history.
- Machine-readable inclusion/split manifests and a limitations statement alongside any benchmark.

The evidence command is safe for an idle standalone snapshot:

```bash
# From the repository root; prints evidence and does not repair data.
python3 Processing/audit_database.py
# To retain a new audit, redirect to a NEW dated evidence file.
```

The command fails if the database is absent, detects a main-file hash change during inspection, and refuses an existing WAL. It does not make a backup, verify upstream truth, or establish redistribution rights.
