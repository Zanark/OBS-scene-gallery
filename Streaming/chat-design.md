# Live chat on a 1080p stream

**Recommendation:** give chat a fixed column and roll individual messages upward as new ones arrive. Do not put an embedded Twitch/YouTube chat page or a horizontal ticker over the game or text. The overlay is for viewers; the streamer should keep a separate moderation dock. The [interactive gallery prototype](https://zanark.github.io/OBS-scene-gallery/chat-preview.html) demonstrates the layout, bursts and removal with sample text. It is not a feature already installed in the packs.

## What goes on screen

| Collection | Show rolling chat | Keep clean |
|---|---|---|
| Certz Desk | Base Camp and Field Notes get a conversation board. Route Map, Study Desk, Lab Arena and Badge Vault get a side rail. Keep the route steps and badge markers in a separate header or small strip, not behind chat. | Practice Round needs both windows; Campfire remains a quiet break. |
| KardboardCode Workshop | Intro and Closing Time get a conversation board. Whiteboard and Notes get a rail. In LC-Daily, put chat below the challenge calendar and move or hide the host card so the question stays wide. | CodeSpace and Focus Desk keep the workspace clear; Coffee Break stays quiet. Leave the 11 imported original layouts intact rather than changing the creator's base. |
| Game Night | Starting Soon, In the Lobby and GG get a conversation board, with an arcade illustration beside it. Add a dedicated **Gameplay + Chat** variant. | Keep edge-to-edge Gameplay Clean and the existing Facecam variant unchanged; omit chat on BRB and Technical Pause. |

This puts chat in **15 of 25 authored streaming layouts**, including the proposed Gameplay + Chat variant, without retrofitting the 11 imported originals or adding chat to Recording.

### Worked geometry

For **Gameplay + Chat**, use a game rectangle at `(28,117)` sized `1504 x 846` (exact 16:9). Start a `336 px` rail at `x=1556`, with a `24 px` gutter. At `1280 x 720` playback that leaves the game about `1003 x 564` and makes the rail `224 px` wide; a `27 px` OBS font becomes `18 px` in the video. Keep the no-chat scene as one button away when the game needs every pixel. A cert study scene already has a right rail: reassign its content rather than shrink the application capture. On holding screens move the artwork alongside the board, never beneath the message text.

Use the existing square glass rim and theme-specific accent as the frame, with an opaque-enough backing for text contrast. The deck, workshop and arcade styles can differ in their header and accent without changing the reader's job. Reserve space for the label, a quiet connection state and about four to six visible messages; use short display names, two to three lines per message, strong contrast and no scrollbar in Program output.

```mermaid
flowchart TD
    A[Platform chat and moderation events] --> B[Creator-owned widget feed]
    B --> C[Validate and normalize message and moderation events]
    C --> D[Bounded list of recent messages]
    D --> E[Clip and roll toward newest line in the Browser Source]
    E --> F[One shared OBS source in the scenes that allocate a rail]
```

In the renderer, append new messages at the bottom, move the stack upward once per batch, and clip against the viewport. Start with a `150–200 ms` transition, no continuous scroll when idle and an instant update for reduced motion. Batch bursts instead of starting one animation per event. Bound state to about 30 recent messages; show only what fits, delete moderated messages immediately, wrap long tokens and clamp length so a pasted paragraph cannot consume the entire rail. Normalize stable message and author IDs; ignore duplicate events. Use text nodes rather than interpreting usernames or messages as HTML. No default sound alerts or invented chat on stream; an offline demo, if added, must clearly label its example text. Professional moderation still matters: removal from the overlay cannot remove frames already broadcast or recorded.

## Integration options and choice

| Route | What it provides | Cost or limitation |
|---|---|---|
| **Hosted widget URL.** [Streamlabs Chat Box](https://support.streamlabs.com/hc/en-us/articles/52815318480283-How-to-Set-Up-a-Chat-Box-Overlay) or a comparable service | Fastest path: copy the creator-owned widget URL into an [OBS Browser Source](https://obsproject.com/kb/browser-source). The documented Streamlabs options include display lifetime, delay and chatter/word filters. | Least control over exact rolling motion, message deletion behavior and provider uptime. Rehearse on the actual service and channel. |
| **Hosted custom widget — preferred for the designed look.** [StreamElements custom widget](https://docs.streamelements.com/overlays/custom-widget) and [event reference](https://docs.streamelements.com/overlays/events) | Own the HTML/CSS and motion while the service handles account connection. The reference shows Twitch and YouTube message shapes and documents deletion events for a message or author. | Requires a creator-owned account/overlay and a provider rehearsal. Do not assume both platforms deliver identical moderation events or that multiple chats are merged by default. |
| **Direct platform adapters** | [Twitch EventSub](https://dev.twitch.tv/docs/eventsub/reference/chat/) has chat messages, message deletion, user clear and room clear. [YouTube's streaming chat guide](https://developers.google.com/youtube/v3/live/streaming-live-chat) describes finding the active broadcast's chat ID and streaming updates. | Adds OAuth/token expiry, reconnect logic, per-platform moderation mapping and ongoing maintenance. Not justified for the first pack revision; keep credentials in a private local service if this route is needed. |

For the first prototype, create **one shared `Live Chat` Browser Source per collection** and reuse that source using Add Existing. Keep a single viewport size per collection so use of the same source does not require independent logins or inject differently sized text during cuts. Give the holding layouts a larger surrounding board, not a stretched widget. Start with OBS's recommended transparent CSS, no OBS control permissions beyond what the widget needs, and no refresh-on-activation or shutdown-when-hidden so switching away does not intentionally reload the chat page. Verify this behavior in OBS rather than assuming it. Keep the source hidden until it is configured. Put the URL in OBS locally, never in the distributed template, gallery, or issue; a provider URL can grant access to an overlay. Keep recording layouts physically free of the source, not merely hidden by default.

## Prototype acceptance

1. Rehearse a labeled fixture with slow arrivals, a burst, emoji, a long unbroken token, duplicate delivery, one deleted message and a user purge. Check wrap, order, bounded memory, contrast and readable playback at 720p. Test that deleting an event queued for display prevents it from reappearing later.
2. Connect a test channel through the chosen provider. Verify a real received message, removal, pause/reconnect behavior and any delivery delay before claiming live moderation support. Switch chat scene → full-page scene → chat scene with both regular and Studio Mode transitions; confirm no flash, unrelated service chrome or unjustified reload.
3. Make a short private recording. Confirm the HUD, terminal and important controls stay visible, and that chat never appears in Recording, BRB, sensitive scenes, or the bare gameplay layout. Prefer Cut when chat or private content must disappear immediately. Muting or removing a visual source is not an audio mute.

Evidence scope: the links document the platform capabilities and the current `Streaming/catalog.py` defines the source layouts. Dimensions, timing and defaults above are proposed starting values, not verified OBS rendering or live account behavior.
