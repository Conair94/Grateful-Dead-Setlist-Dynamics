# Maintenance and development

The source database is preserved at `data/raw/grateful_dead.db`. Changes to acquisition or representation must retain stable source IDs and make uncertainty explicit. Keep `Legacy Files/` and the historical descriptor snapshots intact. Research-topic selection is deferred; engineering changes should not silently commit the project to a paper hypothesis.

## Environment and checks

Use Python 3.11+ in an editable checkout:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[model,analysis]'
python -m unittest discover -s tests -v
node --test tests/view-utils.test.cjs
node --check docs/app.js
node --check docs/explorer.js
python -m Processing.verify_repository
```

Core-only installation (`pip install -e .`) needs Requests; exporters, snapshots and source readers use the standard library. Model tests are explicitly skipped when NumPy/PyTorch are absent. CI installs the model extra and runs the full suite with synthetic databases on Python 3.11 and 3.13, without API credentials or the untracked primary database.

[Validated macOS dependencies](requirements/validated-macos-py313.txt) record the transitive versions tested in the existing Python 3.13/arm64 model environment. They are a platform-specific constraint set, not a universal lock. A separate fresh virtual environment validated the core install with resolved versions in [the installation record](requirements/validated-core-py313.txt). Use `pip install -c requirements/validated-macos-py313.txt -e '.[model,analysis]'` on the recorded platform. Full clean installation of the audio stack was not tested.

## Backup, restore and source access

With the existing source present:

```bash
python -m Processing.snapshot_database
python -m Processing.audit_database
```

Snapshots live under `data/snapshots/<sha256>/` and include an integrity/count/hash manifest. Snapshot creation performs a temporary restore check. Backups and working databases are ignored by Git. To restore, provide a **new** destination:

```bash
python -m Processing.snapshot_database --restore-from data/snapshots/<sha256> --restore-to data/working/restored.db
```

The restore command refuses an existing destination. Copy the local snapshot directory to your chosen backup storage as part of normal project maintenance; this tooling does not establish an off-machine backup or a publicly redistributable release. Snapshot/export commands require a standalone database without a WAL so that the file hash identifies the actual input.

A fresh clone can serve the committed website immediately. To obtain source data, supply the separately retained snapshot with the dataset-card checksum or perform an authorized GratefulStats acquisition. API output may change; rebuilding from today's service does not guarantee the historical snapshot. No credentials are committed.

## Acquisition and schema evolution

Set `GRATEFUL_STATS_API_KEY` and `GRATEFUL_STATS_API_USER_ID` in your environment, then:

```bash
python -m Processing.scraper --start-year 1977 --end-year 1977
# Explicit refresh revisits previously successful responses:
python -m Processing.scraper --start-year 1977 --end-year 1977 --refresh
```

The default target is a separate working database, initialized from the source if available. The scraper refuses the preserved source path. Writer connections enable foreign keys; validated nonempty responses reconcile within transactions. Identical responses preserve row IDs. Empty, failed or malformed responses retain existing entries and record distinct statuses. Successful empty responses are not repeatedly requested without `--refresh`. Every returned detail payload is retained in `acquisitions`, with `fetch_status` linking the last attempt; historical source data without such records still has unknown acquisition lineage.

Working schema migration 1 adds acquisition history, fetch status and the ordered occurrence index. It works on a copied legacy schema and does not assert new uniqueness over the unresolved source collision. Fresh working databases receive stronger field checks. Application validation rejects malformed identities/order before reconciliation. Restore the previous snapshot to a new working path to roll back; do not mutate a preserved snapshot in place.

## Shared annotations and exports

`setlist/corpus.py` is the shared adapter for graph, explorer and model inputs. It uses source song IDs, orders ties deterministically for display, and excludes ambiguous, invalid, missing or documented-partial shows from sequence analysis. An absence of detected problems is not a completeness certification.

Record contextual notes in `data/annotations.json`. Set roles are keyed by source set ID and require `role`, `source_url` and `reason`; allowed roles are `encore`, `regular` and `unknown`. Completeness assertions of `partial` or `complete` also require source evidence. The ledger currently records one unresolved collision and contains no asserted encore roles. Do not fill it using set lengths alone.

```bash
python -m Processing.export_graph_data --db data/raw/grateful_dead.db
python -m Processing.export_show_data --db data/raw/grateful_dead.db
python -m Processing.verify_repository
```

Both exporters accept explicit `--output` paths and generate deterministic gzip companions. `shows.json` retains all source shows; graph/model sequences share eligibility rules. Update the schema adapter, scraper, both exporters, fixtures and documentation together when evolving the data contract. Report changed counts/exclusions and keep the original assertions recoverable.

## Audio acquisition, refresh and review

Install `.[audio]`, Essentia and FFmpeg for the target platform. Check `python -c 'import essentia.standard'` and `ffmpeg -version` before processing. Essentia packaging varies by platform; the project does not install it automatically.

```bash
python -m pipeline.coordinator --limit 3
python -m pipeline.coordinator --limit 3 --refresh
python -m pipeline.refiner --input-dir data/processed --output-dir data/refined-review-001
```

New acquisitions default to the separate `data/processed_v2/` directory. Overrides are considered before skipping already processed titles. Existing URL arrays and `['SKIP']` entries remain supported; an override may instead contain objects with `url`, `title`, `artist_verified` and `recording_date`. Refresh/override processing replaces files only in the selected new acquisition directory. Search never drops the artist constraint and ranks matching candidates by available view counts, but title matching does not count as identity verification.

Each saved version retains a stable URL-derived ID, original URL, acquisition time, recording date if supplied, selection method, extractor version and audio policy. Worker directories are isolated and cleaned on failure. Manual URL entry alone does not mark the aggregate verified. Refinement writes to a new directory, preserves source vectors, removes old debut-era normalization, and produces a review manifest.

For research eligibility, a named reviewer must set aggregate `provenance.status` to `verified` and `provenance.reviewer`, and every retained version must have `artist_verified: true`, a source URL and a valid ISO recording date. Resolve outlier flags with evidence before approval. Existing historical artifacts fail this gate and stay unverified. Current display percentiles are descriptive raw catalog ranks; predictive transforms are fitted inside training folds using reviewed recordings available before the cutoff.

## Reproducible model runs

See the [model guide](models/setlist_forecasting/README.md). Keep model outputs in a new run directory. The manifest records input/annotation/source-code hashes, exact split IDs, candidate policy, package versions, seeds, configuration and selected baseline parameters. A run with changed source files fails rather than silently claiming reproducibility. Count smoothing is selected on validation; test results do not select it.

Checkpoints are self-describing inference artifacts, not optimizer-resume checkpoints. Date-cluster bootstrap intervals preserve same-day grouping; tour-level dependence and multi-seed scientific evaluation remain research work. Never compare new metrics directly with the June tables without accounting for changed eligibility, vocabulary and target support.

## Public resource and review

The static site uses vendored D3 with its upstream license, text-safe imported labels, explicit load/error states and event-ID links. Legacy date links select the first matching event; newly shared links use the stable event ID. CSV includes provenance status and excludes unverified acoustic values unless the user opts in. Source recording links never assert permission to download or redistribute audio.

Before a change is pushed, run the suite and export verifier, check the source checksum, and verify affected UI paths locally. Do not commit credentials, working databases, raw backup files, audio downloads, bytecode or experiment checkpoints. Preserve audit history and update `PROJECT_TRACKER.md` with completed work and known limits.
