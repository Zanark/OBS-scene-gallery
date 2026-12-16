# 04 / How can two layouts share one game?

Game Night needs one capture target and two decisions about how to present it. A **source** owns the selected game window. Each **scene item** is a placement of that source and owns its visibility, bounds and position. Both scenes point to the same source UUID, but enabling one item does not enable the other. The five holding scenes do not reference the game or any other live video source. [G1, G2, G6, G7]

```mermaid
flowchart TD
    W[Running game window] -->|bind once in Properties| S[Game Capture source]
    S -->|shared source UUID| A[Gameplay Clean item]
    S -->|shared source UUID| B[Gameplay + Facecam item]
    A --> C[Fit to 1920 x 1080 without an overlay]
    B --> D[Fit to 1920 x 1080 beneath the optional camera frame]
```

![Game Night default artwork with the generic facecam placeholder in the lower-left corner](../../docs/gaming/gameplay-facecam.webp)

*A generated preview, not a running game. When a matching 16:9 capture is enabled, the game replaces the fallback artwork from edge to edge, with the facecam frame above it.*

**Worked example.** Start a game and choose it in **Gameplay Clean → Game Capture → Properties**. Turn on the eye in Gameplay Clean. **Predict:** does switching to Gameplay + Facecam now show the game? [Check the answer](#game-visibility-answer) after making a prediction.

**Changed condition.** An ultrawide game does not fill a 16:9 frame in both directions. The fit is the smaller of the canvas-to-source width and height ratios, so the complete picture stays visible. A 2560 × 1080 game scales by 0.75 to 1920 × 810. The remaining 270 canvas pixels become 135 above and below. Crop intentionally if you prefer filling both dimensions; stretching would change the game's proportions.

**When something must stay off Program:** take Technical Pause or In the Lobby before opening private menus. Verify that Program has switched (particularly in Studio Mode), and check global audio separately. A capture-free scene does not mute a microphone or voice chat. The collection requests **Cut** so it does not rely on a fade to hide the previous scene. [G2, G5]

**Keep decoration out of the picture.** `tools/gaming_art.py` draws five original arcade motifs without opening the creator's asset folder. They appear in the fixed holding artwork, not above active gameplay. Gameplay + Facecam includes only a square frame as an image source; no camera is created or opened by the pack. To use it, place your own Video Capture Device above the frame, with top-left position `(36, 844)` and **Scale to inner bounds** at `320 × 180`. On a HUD-heavy game, move both layers together or use Gameplay Clean. [G1, G2, G7]

<a id="game-visibility-answer"></a>
**Answer:** No, not until you enable the eye in Gameplay + Facecam. The choice of game lives on the shared source; the eye belongs to each scene item. Two independent Game Capture sources would instead require binding and maintaining the game twice. [G2, G7]
