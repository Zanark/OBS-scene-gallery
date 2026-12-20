# 06 / Design the show before drawing the overlay

The [Layout Atlas](https://zanark.github.io/OBS-scene-gallery/atlas/) turns observed broadcast choices into original scene routes. The [research ledger](https://zanark.github.io/OBS-scene-gallery/atlas/research.html) links every reviewed source and identifies which frames informed each pack. No captured frame is used in the distributed assets.

## What did a frame tell us?

An overhead view can show tool position, a board needs stable edges, and room for guest reactions is different from room for notation. Static frames cannot tell us whether the OBS source is native, the camera switches smoothly, or the microphone sounds good. The ledger records that methodological boundary. An apparent co-stream duplicate and unverified replay items are excluded from the qualifying count.

```mermaid
flowchart TD
    A[Observed broadcast composition] --> B[Identify primary content and what cannot be covered]
    B --> C[Give each show beat a separate scene]
    C --> D[Generate the import graph and fictional examples separately]
    D --> E[Verify geometry, packaging and public asset links]
```

**Worked example.** Split Clock's first scene has a 4:3 game beside splits. It does not imitate a streamer's illustrated border. It instead preserves a generic rule: move the timer rather than hiding a game edge. Its practice scene has two independently selected game views; the debrief gives more space to the splits.

**Changed condition.** A racing sim uses a 16:9 cockpit. Paddock Sheet keeps it full canvas, places an optional telemetry card away from the core HUD, and moves detailed work into replay and stint scenes. A native OBS scene item can change position without creating a second capture of the same source.

**Predict.** Can a layout look good in a gallery but still show a private desktop on import? **Answer:** yes, if the pictured fixture and the real source binding are conflated. These imports deliberately leave windows and accounts unbound; fictional images are gallery/manual evidence only.

## Rebuild

`python tools\build_layout_atlas.py --out docs` builds the packs independently of the older gallery. `--research` takes a vetted metadata-only JSON index shaped like `Streaming\layout_atlas_sources.json`. Actual sampled images are not inputs to the production build. `python tools\verify_layout_atlas.py --out docs` checks pack preparation payloads, native-source graph shape, composition signatures, PDFs and local links. Source names, scene order and rectangles live in `Streaming\layout_atlas.py`. The render-only illustrations are in `tools\atlas_program_art.py`.
