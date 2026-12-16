# 05 / Where does rolling chat belong?

By the end of this chapter you can place a chat source without covering the game and predict why a moderator's deletion must touch both pending and visible messages.

Chat differs from a host card: it moves, changes length and originates outside OBS. Put it in a fixed rail rather than allowing a burst of messages to change the composition. The stage plate owns the square frosted backing and label. The Browser Source owns only transparent message rows; the platform dock remains the moderator's interface. [G1, G8]

```mermaid
flowchart TD
    P[Creator-owned provider] -->|message or deletion event| W[Widget: bounded queue and display list]
    W -->|one transparent overlay| B[Shared Browser Source and Crop/Pad filter]
    B -->|one placement per chat-ready scene| C[Program: game panel beside chat rail]
    N[Chat-free scene has no chat placement] --> C
```

![Study Desk with its wide capture, Expedition Comms rail and separate host card](../../docs/certz-desk/study-desk.webp)

*The rendered import preview, not a live stream. The rail is reserved, but no messages or credentials are loaded until the operator configures and shows the source.*

## What stays the same when you switch?

The URL, renderer, mute state and crop live on one **source**. The transform and eye live on each **item**. If you paste one URL and enable the eye in Study Desk, Route Map gets the URL but still has its own eye. Practice Round has no chat item to show. Switching to it leaves the two windows available and cannot show chat from that scene. Set Cut when chat must leave Program immediately rather than fading out.

For a narrow hosted chat-box URL, use a `312 x 552` Browser Source. A custom widget on a full `1920 x 1080` provider overlay still needs a `1920 x 1080` source to match it. Put the widget at `(0,0)` in the provider editor. The **shared** absolute Crop/Pad filter takes only the upper-left `312 x 552` pixels. This is cheaper to maintain than dragging a crop into position in each scene. It clips presentation, not what the provider's page can read. No OBS control permission is granted to the page. [G8]

## Worked example: a message is removed before it appears

Set a two-second delay in the supplied widget. Two messages, `A` and `B`, arrive in that order. Their stable IDs and author IDs enter `pending`; a browser frame publishes all messages that are due. Before the two seconds elapse, a moderator removes `A`. The widget deletes `A` from pending and keeps its ID in the bounded recent-ID set, so a replay cannot revive it while that ID remains cached. The next frame that can show `B` places it at the bottom. When later messages arrive, the old bottom row is used to measure how far the stack should move up. A straight timer-driven ticker would move idle text when there is nothing new to read. [G8]

There are at most 30 pending and 30 displayed messages and 256 remembered message IDs. Looking up one message is a map operation; removing one author's messages scans both bounded lists. Longer bodies are clipped to three lines without expanding the viewport. The widget shows plain text, never HTML supplied by chatters. It does not duplicate provider-side word filtering, network recovery or moderation delivery. [G8]

**Changed condition — [predict](#rolling-chat-answer).** The moderator deletes `B` after it was already shown and is visible in a stream VOD. Does removing it from the widget also remove the VOD frames? What if you need to stream with chat while simultaneously making a clean recording?

<a id="rolling-chat-answer"></a>
**Answer:** The widget removes `B` from future frames only. OBS cannot use a later chat event to retract frames it already recorded or sent. Standard OBS recording uses the same Program view as streaming; switch to a clean scene for a recording, or arrange a separate clean recording output when both are needed. Neither a crop nor switching scenes is a substitute for muting a microphone.

[Provider choices, scene inventory and live rehearsal steps](../../Streaming/chat-design.md)

[Try the same Study Desk layout with Twitch sample events](https://zanark.github.io/OBS-scene-gallery/chat-preview.html?scene=certz-desk-study-desk&platform=twitch) or [with YouTube sample events](https://zanark.github.io/OBS-scene-gallery/chat-preview.html?scene=certz-desk-study-desk&platform=youtube). These examples use occupied sample capture slots and the real widget renderer. No provider account is connected.
