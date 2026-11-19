# Setlist research and development

Start with `PROJECT_TRACKER.md` for current work. Use `research/swpaca-setlist-generation/README.md` for the conference project and `CONTRIBUTING.md` for setup, tests and data maintenance. Update the tracker when work changes project status or the next step.

Preserve the source corpus at `data/raw/grateful_dead.db`, its stable source IDs, and `Legacy Files/`. Use a separate working database for ingestion changes. For schema or acquisition changes, check the affected scraper and export paths together. Check audio dependencies before feature extraction and keep temporary audio in `data/temp/`. Run the relevant checks from the repository root.
