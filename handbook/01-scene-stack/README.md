# 01 / What goes on air when you switch scenes?

An OBS *collection* is the set of scenes and sources. A scene arranges those sources on a canvas; the streaming profile controls a different layer, including output settings. These kits ship a collection, not an account or encoding profile.

```mermaid
flowchart TD
    P[Stage plate: gradient background, title strip and frosted panels] --> W[Window inputs: hidden until you enable them]
    W --> H[Host card: static character on its own frosted card]
    H --> V[Optional live host: hidden until you enable it]
    V --> O[OBS program output]
```

The arrows show drawing order, not file dependencies. The host card sits above the windows so a corner avatar is not covered when you enable the editor. The plates are plain gradients with soft glows and fine grain, with no photographs behind the panels, so the captured windows stay the subject; every panel uses the full canvas with 28 px margins. The stage and static host are locked so an accidental click-drag during rehearsal won't move them. A hidden input still has a pre-positioned rectangle but contributes no picture. The operator owns its choice of window and visibility. Audio has its own path to program output and is not filtered by this diagram. [G1, G2, G5]

![Practice Round imports with both live captures hidden](../../docs/certz-desk/practice-round.webp)

*Practice Round uses two empty slots so a prepared question and a separate explanation can be rehearsed without a live exam.*

**Try it.** In Practice Round, select an original mock question as the left window and an editor as the right window. Turn on the first input, ask for a prediction, and turn on the second only during the explanation. If your editor has a tall window, OBS fits the whole input inside the box. Resize the editor wider or increase its font instead of stretching it.

**Changed condition.** If the task requires a minimizable private browser, use an explicitly shareable practice window instead. An OBS crop is not a robust privacy boundary: the window contents may change. Test the program image, then test the holding scene and mute any unwanted global audio.

**Predict.** The host remains visible when you turn on a window input. Why? **Answer:** Different sources own the artwork and capture layers; turning on one does not turn off the other. The same separation lets you hide static host art when you enable a live host. [G2]
