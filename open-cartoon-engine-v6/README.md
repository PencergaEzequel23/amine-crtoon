# Open Cartoon Engine / v6 research library

**Start by opening `OPEN-ME.html` in any browser.** The offline search/filter page contains 98 curated entries (58 source pages or search extracts reviewed, 40 additional candidates) covering studio pipelines, artist-made assets, NPR, character motion, 2D/3D, world generation, editing and community examples. The earlier v4 links and v5 archive are preserved separately. A source being reviewed does not mean its full repo, film or license was audited.

## What's included and what isn't

- `SKILL.md`: active Claude research/production skill with anti-wiggle and continuity gates, explicit quality expectations and no remote generative API requirement.
- `research/ENGINE-DESIGN.md`: original architecture and engineering roadmap; `BENCHMARKS.md`: 12 proposed film tests; `CATALOG.md`, `catalog.json`, `catalog.csv` and `prior-v4-links.csv`: resource catalog and historical links.
- `tools/corpus.py`: local Git source collector, explicit execution, UTF-8 code/doc selection, preserved license/notice files, exact commit + file hashes, maximum retained-byte budget. It is not a general web scraper, complete build checkout, full license audit, or model trainer.
- `tools/search_corpus.py`: local full-text search; snippets are bounded with path and line ranges to avoid loading the entire corpus into Claude.
- `tools/scene_gate.py`, `contracts/scene-contract.md`, `examples/letter-handoff.json`: proposed strict v6 metadata contract; no new render adapter. The example is NOT a rendered film.
- `tests/`: 14 passing offline unit tests and results. They test source filtering, text budget, FTS indexing, shot state and track validation. Not a benchmark of video quality.
- `archive/`: unchanged full v5 ZIP plus the earlier anime source failure example. No new third-party source snapshots, software binaries, trained model weights or paid assets are included.

Internet lookup was available but GitHub cloning and archive download failed in the execution environment. TikTok/Facebook blocked automated research; public YouTube metadata, Reddit discussions and official technical sources were accessible. The target of ~1 GB of substantive code and documentation is not yet physically downloaded. No fake padding. The package is mostly original research text and code plus the legacy archive; the expanded local corpus is designed to be text/code only.

## Install the small active skill

Use the companion `open-cartoon-engine-v6-skill.zip` as the Claude custom Skill. If using Claude Code, extract its `open-cartoon-engine/` directory into your configured skills directory. Store the full research ZIP separately in a local project/workspace. Disable older animation skills to avoid conflicting rules. Check your Claude upload limits and permissions; the 1 GiB corpus belongs on local disk and should be queried, not pasted into the model context. The compact ZIP includes the same catalog, tools and design docs but excludes legacy binary archive; copy the `archive/` directory into it if desired.

## Build a real local source corpus

Requirements: internet, Git, Python 3.10+ with SQLite FTS5, and sufficient free disk. No API key. On Windows use `py -3` instead of `python` if necessary. Run these from the extracted folder. The downloader does NOT install or execute any downloaded code.

```sh
python tools/corpus.py
```

The default plan is 17 core repositories. Review each source and its terms. When ready, explicitly start:

```sh
python tools/corpus.py --execute --text-budget-mib 1024 --per-repo-mib 160
python tools/search_corpus.py --db corpus-index.sqlite build corpus
python tools/search_corpus.py --db corpus-index.sqlite query "skinning weight retarget animation blending" --limit 5
```

A 1024 MiB ceiling means at most 1 GiB of retained source bytes, not a guarantee that this selection reaches it. Temporary shallow clones can consume more network bandwidth and disk; the index has additional overhead. Full upstream checkouts are not retained. Files >2 MiB, binary files, LFS pointers, symlinks and common dependency directories are skipped. Some useful source may be excluded. `corpus/manifest.jsonl` records successes, failures, commit hashes and each copied file's SHA-256. Completed repositories are not fetched again by default; use a new output folder for a refreshed corpus. Run one collector at a time.

After verifying the license and source, explicitly add another catalog repository, e.g.:

```sh
python tools/corpus.py --repo R023 --allow-manual --execute --text-budget-mib 1024
```

Check `research/catalog.csv` for current IDs before selecting them; if you want a different repository, use its exact ID. `--allow-manual` is not a license grant. Do not bypass restrictions or collect data with prohibited terms. Keep manual downloaded art separate with its original license and source attribution. The collector refuses repositories without a readable root license/notice, but it cannot determine every component's terms. Preserve and review all relevant notices before redistribution.

## Acquire actual artwork (high-priority next step)

1. Morevna: open the project source page and pick a project with editable layered art and permitted reuse. Study X-sheets, line/color layers, facial replacements, rig structure and camera arrangement. Exclude music unless separately licensed. Retain credit for any reuse.
2. Mesh2Motion: inspect its app and source assets repositories. Choose a single style-compatible rig and hand-authored motions (reach, walk, stop, sit) with reviewed terms; do not download unrelated or restricted mocap automatically.
3. Blender Studio: choose a permitted shot/character/set pack and examine animation and lighting files. Some content may require access/subscription; do not assume every asset is downloadable or reusable. Disable embedded script execution until reviewed.
4. Infinigen: clone source and study the indoor scene/constraint pipeline. Install only after environment and dependency review. Cache generated rooms, then stylize materials and line art. It does not create finished cartoon films by itself.
5. VTracer: vectorize authorized drawings selectively; retain layered raster art where it looks better. Tracing cannot create new poses or hidden anatomy. Register source and license for every derivative.

## Local checks

```sh
python -m unittest discover -s tests -v
python tools/scene_gate.py examples/letter-handoff.json
python tools/search_corpus.py --db research-index.sqlite build research
python tools/search_corpus.py --db research-index.sqlite query "face shading pose contact room" --limit 4
```

There is no new integrated Blender or OpenToonz engine in this release. The engineering plan and tested metadata tools are a foundation for one. Do not promise a Veo-quality movie before actual art acquisition, renderer integration and blind visual evaluation.
