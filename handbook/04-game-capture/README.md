# 04 / How can three layouts share one game?

Game Night needs one capture target and three ways to present it. A **source** owns the selected game window. Each **scene item** is a placement of that source and owns its visibility, bounds and position. All three gameplay scenes point to the same source UUID, but enabling one item does not enable the others. The five holding scenes do not reference the game or a camera. Three of them offer chat; Be Right Back and Technical Pause do not. [G1, G2, G6, G7]

```mermaid
flowchart TD
    W[Running game window] -->|bind once in Properties| S[Game Capture source]
    S -->|shared source UUID| A[Gameplay Clean item]
    S -->|shared source UUID| B[Gameplay + Facecam item]
    S -->|shared source UUID| R[Gameplay + Chat item]
    A --> C[Fit to 1920 x 1080 without an overlay]
    B --> D[Fit to 1920 x 1080 beneath the optional camera frame]
    R --> E[Fit to 1504 x 846 with chat alongside]
```

![Game Night default artwork with the generic facecam placeholder in the lower-left corner](../../docs/gaming/gameplay-facecam.webp)

*A generated preview, not a running game. When a matching 16:9 capture is enabled, the game replaces the fallback artwork from edge to edge, with the facecam frame above it.*

**Worked example.** Start a game and choose it in **Gameplay Clean → Game Capture → Properties**. Turn on the eye in Gameplay Clean. **Predict:** does switching to Gameplay + Facecam now show the game? [Check the answer](#game-visibility-answer) after making a prediction.

**Changed condition.** An ultrawide game does not fill a 16:9 frame in both directions. The fit is the smaller of the canvas-to-source width and height ratios, so the complete picture stays visible. A 2560 × 1080 game scales by 0.75 to 1920 × 810. The remaining 270 canvas pixels become 135 above and below. Crop intentionally if you prefer filling both dimensions; stretching would change the game's proportions.

**When something must stay off Program:** take Technical Pause before opening private menus; it has neither the game nor the chat source. In the Lobby can hide the game while keeping the audience conversation on screen if you enabled it. Verify that Program has switched (particularly in Studio Mode), and check global audio separately. A capture-free scene does not mute a microphone or voice chat. The collection requests **Cut** so it does not rely on a fade to hide the previous scene. [G2, G5]

**Keep decoration out of the picture.** `tools/gaming_art.py` draws five original arcade motifs without opening the creator's portrait. Game Night uses Oxanium lettering and no KC image or device. Gameplay + Facecam ships just a square placeholder. Place your own Video Capture Device above it at `(36, 724)`, set **Scale to outer bounds** to `320 × 320`, and enable **Crop to Bounding Box**. On a HUD-heavy game, move both layers together or use Gameplay Clean. [G1, G2, G7]

<a id="game-visibility-answer"></a>
**Answer:** No, not until you enable the eye in Gameplay + Facecam. The choice of game lives on the shared source; the eye belongs to each scene item. Two independent Game Capture sources would instead require binding and maintaining the game twice. [G2, G7]
