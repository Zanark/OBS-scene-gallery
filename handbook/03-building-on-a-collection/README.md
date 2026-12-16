# 03 / How do you build on a collection without losing it?

A streamer's existing OBS collection is a record of many small decisions: which browser tab is the "question" window, how many pixels of browser chrome to crop, where the VTuber sits so it doesn't cover the code. A redesign that recreates scenes from scratch throws those decisions away. The KardboardCode pack therefore treats the creator's collection as its **base layer** and adds the Workshop scenes on top. [L1, L2]

```mermaid
flowchart TD
    V[KardboardCode_Video.json: 8 scenes, 2560 x 1440] --> I[tools/import_legacy.py]
    S[KardboardCode_Stream.json: 3 scenes, 1920 x 1080] --> I
    I --> N[legacy/kardboard-code.json: public-safe snapshot]
    N --> B[tools/build.py merges snapshot and Workshop scenes]
    B --> P[KardboardCode pack: 19 scenes, one source graph]
    N --> L[tools/prepare_local.py restores private values on the creator's machine]
```

## What the importer keeps and what it changes

The importer is a *copy with three exceptions*, not a translation. Every source keeps its UUID, type, settings, filters and hotkey map. Every scene item keeps its order, visibility, lock, crop, alignment and bounds mode. [L1]

1. **Canvas scale.** The Video collection was authored on a 2560 × 1440 canvas. The streaming profile is 1920 × 1080. Item position, scale and bounds are multiplied by 0.75. Crops are left alone because they are in *source* pixels, not canvas pixels. The Stream collection is already 1080p and is copied unscaled.
2. **Name collision.** Both collections have scenes named Intro, LC-Daily and CodeSpace with the same UUIDs. The newer Video versions keep the original names. The Stream layouts become `… · Stream layout`, with a UUID derived from the original so the lineage stays traceable.
3. **Private values.** Browser-source URLs embed a personal Spotify/Amuse widget token, and one image used an absolute `C:\Users\…` path. Both are removed from the public snapshot and listed by source UUID in `removedPrivateValues`.

**Why share sources instead of copying them?** OBS sources are referenced, not embedded: one `LeetCode Question` source can appear in several scenes, each with its own crop and transform. The Workshop scenes reference the *same* sources (`SLOT_BINDINGS` in `Streaming/catalog.py`), so choosing the window once updates every scene that uses it. The crop is copied per item from the first original scene that used that source. [L2]

## Verification as a join

`tools/verify.py` re-reads the original JSON files and joins them to the shipped collection by source UUID and scene name. For each original item, it asserts that the name, source UUID, visibility, lock and crop are equal, and that the position, scale and bounds equal the original × the expected factor. With *s* sources and *i* items, that is a dictionary build in O(s) and a linear O(i) comparison. If an original file changed since the snapshot, its SHA-256 no longer matches the provenance record, and the check tells you to re-run the importer. [L3]

`tools/verify_obs.py` then loads the prepared pack in a real libobs instance. OBS snaps item positions to half-pixels, so a scaled 412.125 loads as 412.0. The native check therefore allows ±0.5 px, while the JSON check stays exact. Browser sources load as typed placeholders because `obs-browser` only runs inside the OBS app. Their settings still round-trip. [L4]

**Worked example.** You add a new `Graph Notes` window to the Obsidian scene in OBS and want it in the gallery. Re-run `python tools\import_legacy.py`, then `python tools\build.py`. The new item appears in the preview and manual for that scene, and `verify.py` now compares one more item. Nothing in the Workshop scenes changes unless you bind a slot to the new source.

**Changed condition.** You rename `LeetCode Question` in OBS. The UUID stays the same, but `SLOT_BINDINGS` looks sources up by name, so the build fails with a `KeyError` instead of silently creating an empty capture. Update the binding to the new name.

**Predict.** After publishing, will a fan who imports the pack see your LeetCode problem? **Answer:** No. Window capture binds by window title, class and executable on the *importer's* machine. Without a matching Firefox tab the source is blank until they choose their own window. Your bindings help you; they expose only window titles, which you have already chosen to stream.

| Evidence ID | Source and scope |
|---|---|
| L1 | [`tools/import_legacy.py`](../../tools/import_legacy.py): sanitising snapshot; scale factor and suffix rule. |
| L2 | [`Streaming/catalog.py`](../../Streaming/catalog.py) `SLOT_BINDINGS` and [`tools/build.py`](../../tools/build.py) `build_pack`: shared-source Workshop items. |
| L3 | [`tools/verify.py`](../../tools/verify.py) `check_legacy`: item-by-item join against the original files. |
| L4 | [`tools/verify_obs.py`](../../tools/verify_obs.py): libobs load, type, filter-count and position checks. |
