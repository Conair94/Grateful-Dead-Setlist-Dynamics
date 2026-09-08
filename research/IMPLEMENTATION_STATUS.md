# Audit fixes and validation

**Implemented 2026-09-07.** This is the current engineering status; [REPOSITORY_AUDIT.md](REPOSITORY_AUDIT.md) records the baseline findings at `0cc5b39`. Research-topic selection is deferred to a later user-led brainstorming session.

| Audit item | Implemented behavior | Remaining evidence or decision |
| --- | --- | --- |
| P1-1: conflicting order | One shared adapter detects collisions, retains raw rows in the explorer and excludes ambiguous shows from sequence analysis | Historical adjudication of 1986-04-13 remains unresolved |
| P1-2: ingestion | Separate working copy, foreign keys, response validation, transactional reconciliation, distinct empty/failure/invalid statuses and retained payload history | Upstream refresh was not executed; historical fetch lineage cannot be reconstructed automatically |
| P1-3: encore heuristics | Shared source set ordinals; encore roles require sourced annotations; full third/fourth sets stay distinct | Curated set-role evidence is still absent |
| P1-4: coverage/identity | All 2,300 shows in explorer, 1,967 eligible sequences in graph/models, coverage/exclusion manifests, original IDs/positions and event-ID links/CSV | Nonempty shows may still be incomplete; same-day chronological order is not asserted |
| P1-5: audio claims | No artist-free search fallback; stable URLs/metadata, provenance gate, new-directory refinement without debut-era normalization, opt-in unverified display | Existing recordings need actual review; no replacement downloads or emotion-model validation were performed |
| P1-6: evaluation | Date-grouped chronological default; training-only identities plus NEW_SONG; shared legal output support; context-matched count baseline; validation-only smoothing; known/new metrics and paired date intervals | Rolling origins, tour-level uncertainty, multiple seeds and scientific experiments await research decisions |
| P1-7: preservation/release | Verified local snapshot/restore command and manifest; source card and access/rebuild instructions | Off-machine backup, public database distribution rights, license/citation decisions remain open |
| P2-1: paths/network | Root-resolved CLI defaults, explicit paths, read-only consumers, missing-file failures, bounded requests/timeouts | Live API behavior was mocked in regression tests |
| P2-2: run/override reproducibility | Seeded minibatch RNG, unique run directories, exact input/code/split manifests, full inference checkpoint configuration, override-before-skip and isolated cleanup | Exact cross-device numerical determinism and optimizer-resume support are not claimed |
| P2-3: public UI | Safe text rendering, visible coverage/errors, event links, source inspection, opt-in descriptors, pinned local D3 | Further product design is flexible |
| P2-4: performance | One ordered bulk source read, ordered working-copy index, linear neighbor initialization, frame-coalesced graph updates and gzip delivery | Wider device/tour-scale profiling is optional follow-up |
| P2-5: maintenance | Package extras, observed platform constraints, fresh core install, regression suite, CI and contribution guide; tracked bytecode removed | Full audio installation remains untested; clean Linux model installations passed in CI |

## Validation evidence

- **25 Python regression tests** passed, including transactional refresh, failed/empty response preservation, source protection, collision handling, same-day identity, backup/restore, causal attention, legal outputs, deterministic seeded training and checkpoint reload.
- **5 JavaScript tests** cover event links, role labels, CSV escaping, linear neighbor equivalence, and compressed-data fallback/errors. Application JavaScript syntax checks pass.
- Fresh Python 3.13 core installation succeeded in an isolated virtual environment. Full model tests ran in the existing macOS arm64 environment; model versions are recorded under `requirements/`.
- [GitHub CI for implementation commit `fe11699`](https://github.com/Conair94/Grateful-Dead-Setlist-Dynamics/actions/runs/34171853494) passed clean Linux model installations and the full checks on Python **3.11 and 3.13**. The [GitHub Pages deployment](https://github.com/Conair94/Grateful-Dead-Setlist-Dynamics/actions/runs/34171852479) also completed successfully.
- Corrected count baselines ran on the full source corpus. The split contains **1,577 training, 194 validation and 196 test shows**, with **610 unseen-identity targets** among 3,520 test song targets. These counts differ intentionally from the old split.
- A **one-epoch full-corpus transformer smoke run** completed with finite loss/metrics and saved the run artifacts. This checks execution, not convergence or publishability.
- Browser checks verified graph loading/all-time rendering, missing-show display, descriptor opt-in, and a second same-day show's ID surviving reload, with no observed console errors on those paths.
- Graph JSON is approximately **17.17 MB uncompressed / 1.26 MB gzip**; explorer JSON approximately **2.14 MB / 0.50 MB**. Compressed delivery offsets the added lineage/coverage fields. These are file sizes, not a claim about every network/browser latency.
- Cross-export identity, gzip parity, Python syntax, documentation links and Git whitespace are checked by the final verification pass.

The source database hash remains:

```text
fdb63ca5b03a23cefb647c7d55f33695173c1e4cc77a8c8bc74d83590e27cb73
```

Existing descriptor snapshots and `Legacy Files/` are preserved. Runtime changes do not retroactively validate the June model results or select a paper topic.
