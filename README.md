# OBS Scene Gallery

Collections are organized into [Streaming](Streaming/README.md) and [Recording](Recording/README.md). All three existing 1080p packs are Streaming releases. No dedicated Recording pack is published yet. [Browse the gallery](https://zanark.github.io/OBS-scene-gallery/).

| Collection | Download | Manual |
|---|---|---|
| **Certz Desk: Badge Expedition** — a starting camp, route map, study and lab layouts, practice, badge reveal, break and wrap | [ZIP](docs/certz-desk.zip) | [Illustrated PDF](docs/certz-desk/manual.pdf) |
| **KardboardCode: Workshop Edition** — your existing `KardboardCode_Video` and `KardboardCode_Stream` collections imported intact (11 scene layouts with their original sources, crops, filters and window bindings), plus 8 new Workshop scenes wired to those same LeetCode, Paint, Obsidian, VTuberFeed and PNGTuber+ sources | [ZIP](docs/kardboard-code.zip) | [Illustrated PDF](docs/kardboard-code/manual.pdf) |
| **Game Night** — unbranded, full-screen Windows Game Capture with an optional facecam frame and five original arcade-themed holding screens | [ZIP](docs/gaming.zip) | [Illustrated PDF](docs/gaming/manual.pdf) |

![Game Night Starting Soon with an original controller illustration in a square glass panel](docs/gaming/starting-soon.webp)

*Game Night keeps its original arcade illustrations on the holding screens. A 16:9 capture fills the canvas in Gameplay Clean; Gameplay + Facecam adds a small frame for a camera you set up yourself.*

![Certz Desk Base Camp, with expedition title and standalone host art](docs/certz-desk/base-camp.webp)

*Base Camp is a holding scene: no study window is visible by default.*

![KardboardCode CodeSpace with two window slots and a compact host](docs/kardboard-code/codespace.webp)

*Workshop CodeSpace keeps the original two-pane problem/editor idea. Its hidden slots are your existing `LeetCode Question` and `LeetCode CodeSpace` captures, reused with their original crops.*

![Your original LC-Daily layout, imported and drawn from its saved positions](docs/kardboard-code/legacy-lc-daily-stream.webp)

*An imported layout preview: positions, crops and visibility come from your collection; the window contents are labelled stand-ins.*

Extract the ZIP, use `Prepare.html` or `Prepare-Windows.ps1` to generate the import JSON, and import that JSON via **Scene Collection → Import**. Set a 1920 × 1080 base canvas. For **Game Night**, launch your game, select it in **Gameplay Clean → Game Capture → Properties**, and turn on the source eye. The choice carries over to **Gameplay + Facecam**; enable that scene's eye separately.

The original KardboardCode collection files are read, never modified. The Video collection's 2560 × 1440 layouts are scaled by 0.75 to 1080p. Before publishing, the importer blanks the private Spotify/Amuse widget URLs and replaces one absolute image path. On the creator's machine, `python tools\prepare_local.py` restores both into the locally prepared JSON. No pack includes a profile or stream key.

To refresh the imported base after editing your OBS collection, run `python tools\import_legacy.py` and rebuild.

Start with the [maintainer's handbook](handbook/README.md) to understand the scene stack, the publishing boundary, and how to add a pack. See [ARTWORK.md](ARTWORK.md) for what the published packs include.
