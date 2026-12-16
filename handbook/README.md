# From artwork to a safe broadcast

Edition 01 · Windows OBS scene packs · evidence cutoff: December 16, 2026.

**New streamer?** Start with the [Certz Desk PDF](../docs/certz-desk/manual.pdf) or [KardboardCode PDF](../docs/kardboard-code/manual.pdf). They are the illustrated operating edition: start-to-finish setup, clickable scene index, a guide to each element, and recovery examples. [The gallery](../docs/index.html) is the responsive, offline-readable scene catalogue when opened locally with its assets.

**Maintaining the collection?** Read [01: Scene stack](01-scene-stack/README.md), [02: Packaging and publication](02-build-and-release/README.md) and [03: Building on an existing collection](03-building-on-a-collection/README.md). Together they explain how an authored stage becomes something OBS can safely load, how the creator's own KardboardCode collection is carried into the pack intact, and where the streamer's configuration begins.

| Evidence ID | Source and scope |
|---|---|
| G1 | [`catalog.py`](../catalog.py): scene order, purpose, labels, frame dimensions; no capture content. |
| G2 | [`tools/build.py`](../tools/build.py): generators and initial source state; previews model the default compositor, not live OBS output. |
| G3 | [`web/Prepare-Windows.ps1`](../web/Prepare-Windows.ps1) and [`web/prepare.html`](../web/prepare.html): local rebinding, without writing into OBS settings. |
| G4 | [`ARTWORK.md`](../ARTWORK.md): included media scope; not proof of first-stream or third-party rights. |
| G5 | [OBS Scene Collections](https://obsproject.com/kb/scene-collections): scene collections are separate from profiles; capture/audio setup still belongs to the operator. |
