# From artwork to a safe broadcast

Edition 02 · Windows OBS scene packs · evidence cutoff: December 16, 2026.

**New streamer?** Start with the [Certz Desk PDF](../docs/certz-desk/manual.pdf), [KardboardCode Workshop PDF](../docs/kardboard-code/manual.pdf), or [Game Night PDF](../docs/gaming/manual.pdf). They are the illustrated operating edition: start-to-finish setup, clickable scene index, a guide to each element, and recovery examples. [The gallery](../docs/index.html) is the responsive, offline-readable scene catalogue when opened locally with its assets.

**Maintaining the collection?** Read [01: Scene stack](01-scene-stack/README.md), [02: Packaging and publication](02-build-and-release/README.md), [03: Building on an existing collection](03-building-on-a-collection/README.md), [04: Sharing a game across layouts](04-game-capture/README.md), and [05: Rolling chat](05-rolling-chat/README.md). They explain how an authored stage becomes something OBS can load, what the pack preserves, and where the streamer's configuration begins.

The [Streaming chat design](../Streaming/chat-design.md) is the scene map and provider research; the [Recording category](../Recording/README.md) is separate and has no released packs.

| Evidence ID | Source and scope |
|---|---|
| G1 | [`Streaming/catalog.py`](../Streaming/catalog.py): scene order, purpose, labels, frame dimensions; no capture content. |
| G2 | [`tools/build.py`](../tools/build.py): generators and initial source state; previews model the default compositor, not live OBS output. |
| G3 | [`web/Prepare-Windows.ps1`](../web/Prepare-Windows.ps1) and [`web/prepare.html`](../web/prepare.html): local rebinding, without writing into OBS settings. |
| G4 | [`ARTWORK.md`](../ARTWORK.md): included media scope; not proof of first-stream or third-party rights. |
| G5 | [OBS Scene Collections](https://obsproject.com/kb/scene-collections): scene collections are separate from profiles; capture/audio setup still belongs to the operator. |
| G6 | [OBS Game Capture](https://obsproject.com/kb/game-capture-source) and [OBS 32.2.2 `game-capture.c`](https://github.com/obsproject/obs-studio/blob/32.2.2/plugins/win-capture/game-capture.c): Windows support, specific-window mode and serialized settings. |
| G7 | [`tools/verify.py`](../tools/verify.py) and [`tools/verify_obs.py`](../tools/verify_obs.py): packaged source graph and native load checks; no qualification of a particular game, microphone, or live broadcast. |
| G8 | [`Streaming/chat`](../Streaming/chat), [`tools/build.py`](../tools/build.py) `live_chat`, [OBS Browser Source](https://obsproject.com/kb/browser-source), and [StreamElements event reference](https://docs.streamelements.com/overlays/events): implementation and documented provider messages; not proof of live account delivery. |
| G9 | [`tools/example_art.py`](../tools/example_art.py), [`web/chat-preview.js`](../web/chat-preview.js) and [`tools/verify.py`](../tools/verify.py) `check_gallery`: fictional occupied views, exact layout routes and separate Twitch/YouTube fixtures. |
