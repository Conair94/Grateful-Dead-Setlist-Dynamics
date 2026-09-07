# Grateful Dead Setlist Dynamics

A public exploration tool and research codebase for Grateful Dead setlists. The SQLite source corpus is the durable core; visualizations and models are replaceable consumers.

**Status (2026-09-07):** the repository audit and engineering fixes are implemented. Research questions for SWPACA/Grateful Dead studies and ISMIR remain open for a later brainstorming session. The paper plans are options, not committed project specifications.

## Start here

| Document | Purpose |
| --- | --- |
| [Project tracker](PROJECT_TRACKER.md) | Current state and remaining work |
| [Implementation status](research/IMPLEMENTATION_STATUS.md) | Audit findings, implemented fixes, validation and limits |
| [Original audit](research/REPOSITORY_AUDIT.md) | Evidence from the pre-fix repository |
| [Dataset card](research/DATASET_CARD.md) | Source schema, coverage, provenance and derived-view contract |
| [Maintainer guide](CONTRIBUTING.md) | Setup, tests, backup/restore, ingestion, exports and feature review |
| [Research options](research/RESEARCH_AVENUES.md) | Provisional cultural and mathematical paper ideas |

## Public tools

- **Transition Graph:** source-linked transitions, era filtering, source set ordinals, comparisons and illustrative walks. It excludes missing, ambiguous-order or explicitly partial sequences and reports exclusions.
- **Show Explorer:** all **2,300 source show records**, including **332 without setlist rows**. Stable event links distinguish multiple shows on one date; CSV downloads preserve original IDs, positions, completeness and uncertainty.
- **Catalog descriptors:** optional song-average acoustic estimates. Existing performer/date provenance is unverified, so viewing them requires an explicit checkbox. Recording sources are inspectable. These are not measured emotional mood or that night's performance features.

Preview the bundled site without third-party Python dependencies or a database:

```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open [the local graph](http://127.0.0.1:8000/) or [Show Explorer](http://127.0.0.1:8000/explorer.html). D3 is vendored; compressed JSON has an automatic plain-JSON fallback.

## Source data and safe commands

The local source database has **2,300 shows, 489 catalog identities, and 37,551 setlist rows**. Its content and checksum were preserved during the fixes. Nonempty setlists are not necessarily complete. One conflicting song position remains unresolved and is flagged; its show is displayed but excluded from graph/model sequences. The current shared view supplies **1,967 eligible sequences**.

The database at `data/raw/grateful_dead.db` is intentionally ignored by Git. A fresh clone contains the public derived artifacts but needs an independently supplied source snapshot or an authorized API rebuild for source-based research. The [dataset card](research/DATASET_CARD.md) and [maintainer guide](CONTRIBUTING.md) explain access and provenance limits.

Run from the repository root (direct `Processing/` script paths also work from other directories):

```bash
python3 -m Processing.audit_database
python3 -m Processing.snapshot_database
python3 -m Processing.export_graph_data
python3 -m Processing.export_show_data
```

The first two inspect or back up local source data; exporters intentionally replace derived website JSON and gzip companions. Readers never create missing databases. Scraping defaults to `data/working/grateful_dead.db` and refuses the preserved source path.

## Development and modeling

Python 3.11+ is required. Core installation:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
# Optional modeling and DataFrame/graph analysis:
python -m pip install -e '.[model,analysis]'
python -m unittest discover -s tests -v
node --test tests/view-utils.test.cjs
python -m Processing.verify_repository
```

The forecasting CLI defaults to date-grouped chronological splits, training-only song identities, an explicit new-song class, and symbolic input. Count models and the transformer share valid target support. It saves unique run directories, source/split/configuration manifests, predictions, metrics, paired date-cluster intervals and reloadable inference checkpoints. See the [model guide](models/setlist_forecasting/README.md).

```bash
python -m models.setlist_forecasting.train --counts-only
python -m models.setlist_forecasting.train --epochs 60
```

Historical results are preserved but are not directly comparable with the corrected protocol. New smoke-test metrics do not establish a paper result. Audio acquisition requires the optional audio dependencies plus working Essentia and FFmpeg; follow the maintainer guide before running it.

## Repository layout

```text
setlist/                     shared read-only source views and artifact I/O
Processing/                  acquisition, backup/restore, exports and checks
pipeline/                    recording acquisition, provenance and refinement
models/setlist_forecasting/   sequence models and experiment runner
research/                    audit evidence, data card and provisional paper plans
data/raw/                    preserved local source database (ignored)
data/working/, snapshots/    local acquisition copy and backups (ignored)
data/processed/, refined/    historical descriptor snapshots
docs/                        static website, vendor assets and generated JSON
tests/                       database, model, pipeline and frontend regressions
Legacy Files/                retained historical material
```

No new code/data licensing terms are imposed. Source attribution, dataset distribution permissions and final publication scope require separate decisions. The [SWPACA](research/SWPACA_RESEARCH_PLAN.md) and [ISMIR](research/ISMIR_RESEARCH_PLAN.md) notes remain available for later discussion.
