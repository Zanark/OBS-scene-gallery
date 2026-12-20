# OBS Scene Gallery

Collections are organized into [Streaming](Streaming/README.md) and [Recording](Recording/README.md). Pick a collection card on the [gallery homepage](https://zanark.github.io/OBS-scene-gallery/) to open its scenes, Twitch and YouTube examples, download, and manual. All three current 1080p packs are Streaming releases; no dedicated Recording pack is published yet.

[Vertical previews](https://zanark.github.io/OBS-scene-gallery/vertical/) shows five 9:16 collections, with fictional Twitch and YouTube examples for every scene. The portrait pages are previews, not downloadable OBS setups.

| Collection | Download | Manual |
|---|---|---|
| **[Certz Desk: Badge Expedition](https://zanark.github.io/OBS-scene-gallery/certz-desk/)** — a starting camp, route map, study and lab layouts, practice, badge reveal, break and wrap | [ZIP](docs/certz-desk.zip) | [Illustrated PDF](docs/certz-desk/manual.pdf) |
| **[KardboardCode: Workshop Edition](https://zanark.github.io/OBS-scene-gallery/kardboard-code/)** — 11 imported layouts with original source bindings and filters and square VTuber views, plus 8 Workshop scenes wired to the same LeetCode, Paint and Obsidian sources | [ZIP](docs/kardboard-code.zip) | [Illustrated PDF](docs/kardboard-code/manual.pdf) |
| **[Game Night](https://zanark.github.io/OBS-scene-gallery/gaming/)** — unbranded Windows Game Capture with clean, facecam and side-chat layouts, plus five original arcade-themed holding screens | [ZIP](docs/gaming.zip) | [Illustrated PDF](docs/gaming/manual.pdf) |

![Game Night Starting Soon with an original controller illustration in a square glass panel](docs/gaming/starting-soon.webp)

*Game Night keeps its original arcade illustrations on the holding screens. Gameplay Clean fills the canvas; Gameplay + Chat gives chat its own rail so it cannot cover the HUD.*

![Certz Desk Base Camp, with expedition title and standalone host art](docs/certz-desk/base-camp.webp)

*Base Camp uses lightweight Segoe lettering and the supplied KC portrait in a square. No study window is visible by default.*

![KardboardCode CodeSpace with two window slots and a compact host](docs/kardboard-code/codespace.webp)

*Workshop CodeSpace uses Consolas and gives the two capture panes the height that used to be spent on a header bar. The optional live host fills the same square as the portrait.*

![Your original LC-Daily layout, imported and drawn from its saved positions](docs/kardboard-code/legacy-lc-daily-stream.webp)

*An imported layout preview: capture bindings and visibility come from your collection. The live host was reframed to 1:1, and the KC portrait represents it in the gallery.*

Extract the ZIP, use `Prepare.html` or `Prepare-Windows.ps1` to generate the import JSON, and import that JSON via **Scene Collection → Import**. Set a 1920 × 1080 base canvas. For **Game Night**, launch your game, select it in **Gameplay Clean → Game Capture → Properties**, and turn on the source eye. The game choice carries over to the other gameplay layouts; enable each scene's eye separately.

**See the scenes in use:** Every gallery card has a [Twitch and YouTube example](https://zanark.github.io/OBS-scene-gallery/chat-preview.html) and an **Import state** view. The examples use fictional gameplay, study and coding material. Chat-ready examples scroll sample messages; clean layouts show the same chat-free picture on both platforms.

**Show your own chat:** Paste your chat-box URL into the shared **Live Chat** source in OBS and enable the eye in the scenes you want. Or use the included StreamElements widget in the ZIP's `chat` folder. No pack ships a widget URL, account or sample messages in the OBS collection. See [the chat design and provider tradeoffs](Streaming/chat-design.md).

The original KardboardCode collection files are read, never modified. The Video collection's 2560 × 1440 layouts are scaled by 0.75 to 1080p. Before publishing, the importer blanks the private Spotify/Amuse widget URLs and replaces one absolute image path. On the creator's machine, `python tools\prepare_local.py` restores both into the locally prepared JSON. No pack includes a profile or stream key.

To refresh the imported base after editing your OBS collection, run `python tools\import_legacy.py` and rebuild.

Start with the [maintainer's handbook](handbook/README.md) to understand the scene stack, the publishing boundary, and how to add a pack. See [ARTWORK.md](ARTWORK.md) for what the published packs include.
