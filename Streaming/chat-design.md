# Live chat on a 1080p stream

**Design:** give chat a fixed column and roll individual messages upward as new ones arrive. Do not put an interactive Twitch/YouTube pop-out or a horizontal ticker over the game or text. The overlay is for viewers; the streamer keeps a separate moderation dock. The [gallery demo](https://zanark.github.io/OBS-scene-gallery/chat-preview.html) renders the same message code over every chat-ready layout, using distinct fictional Twitch/YouTube event fixtures. The remaining layouts have active examples but deliberately omit chat. In OBS, chat starts hidden and requires your own widget URL.

## What goes on screen

| Collection | Show rolling chat | Keep clean |
|---|---|---|
| Certz Desk | **Expedition Comms:** Base Camp, Field Notes, Route Map, Study Desk, Lab Arena and Badge Vault. The capture starts at the top margin without a banner. | Practice Round keeps both windows and Campfire remains a quiet break. |
| KardboardCode Workshop | **Workshop Chat:** Intro, Closing Time, Whiteboard, Notes and LC-Daily. LC-Daily places chat below the calendar, beside the square host, without narrowing the question. | CodeSpace and Focus Desk keep the workspace clear; Coffee Break stays quiet. The 11 imported layouts have no chat added; only their live avatar placements are reframed. |
| Game Night | **Party Chat:** Starting Soon, In the Lobby, GG / Stream End, and the separate Gameplay + Chat. The holding cards put arcade art next to, not behind, chat. | Gameplay Clean and Gameplay + Facecam keep the full game; Be Right Back and Technical Pause have no chat item. |

This puts chat in **15 of 24 authored streaming layouts** (6 Certz Desk, 5 Workshop, 4 Game Night). The 11 preserved original layouts are additional. Recording has no released packs.

### Worked geometry

For **Gameplay + Chat**, use a game rectangle at `(28,117)` sized `1504 x 846` (exact 16:9). Start a `336 px` rail at `x=1556`, with a `24 px` gutter. At `1280 x 720` playback that leaves the game about `1003 x 564` and makes the rail `224 px` wide; a `27 px` OBS font becomes `18 px` in the video. Keep the no-chat scene as one button away when the game needs every pixel. A cert study scene already has a right rail: reassign its content rather than shrink the application capture. On holding screens move the artwork alongside the board, never beneath the message text.

The square glass backing and small, unboxed label are part of the stage plate: gold checkpoint diamond, mint code brackets or cyan pixel speech bubble. There is no header bar above the scene. The `312 x 552` transparent viewport sits inside that rail. The widget uses the pack's lightweight Segoe, Consolas or Oxanium lettering and shows up to three lines per message, with a soft fade at the upper edge and no scrollbar.

```mermaid
flowchart TD
    A[Platform chat and moderation events] --> B[Creator-owned widget feed]
    B --> C[Validate and normalize message and moderation events]
    C --> D[Bounded list of recent messages]
    D --> E[Clip and roll toward newest line in the Browser Source]
    E --> F[One shared OBS source in the scenes that allocate a rail]
```

The renderer batches due messages on a browser frame and appends the batch at the bottom. It measures the previous newest row before and after the append, then animates that distance upward over `180 ms`. Idle chat does not move; reduced motion uses an instant update. The renderer caps pending and displayed history at 30 each and the deduplication set at 256 IDs. The supplied widget supports optional display delay; a deletion removes the message whether it is pending or already rendered. A user purge removes that author's current pending and visible messages, not later messages. It uses text nodes, not HTML or remote emote images. It does not duplicate provider filters or promise recovery from dropped events. Removing a message from the overlay cannot remove frames already recorded or sent.

## Integration options and choice

| Route | What it provides | Cost or limitation |
|---|---|---|
| **Hosted widget URL.** [Streamlabs Chat Box](https://support.streamlabs.com/hc/en-us/articles/52815318480283-How-to-Set-Up-a-Chat-Box-Overlay) or a comparable service | Fastest path: copy the creator-owned widget URL into an [OBS Browser Source](https://obsproject.com/kb/browser-source). The documented Streamlabs options include display lifetime, delay and chatter/word filters. | Least control over exact rolling motion, message deletion behavior and provider uptime. Rehearse on the actual service and channel. |
| **Hosted custom widget — included for the designed look.** [StreamElements custom widget](https://docs.streamelements.com/overlays/custom-widget) and [event reference](https://docs.streamelements.com/overlays/events) | Paste the bundled HTML/CSS/JS while the service handles account connection. The reference shows Twitch and YouTube events with a common `msgId`, `userId`, and `text`, and documents message deletion and user purges. | Requires a creator-owned account/overlay and a provider rehearsal. Do not assume both platforms deliver identical moderation events or that multiple chats are merged by default. |
| **Direct platform adapters** | [Twitch EventSub](https://dev.twitch.tv/docs/eventsub/reference/chat/) has chat messages, message deletion, user clear and room clear. [YouTube's streaming chat guide](https://developers.google.com/youtube/v3/live/streaming-live-chat) describes finding the active broadcast's chat ID and streaming updates. | Adds OAuth/token expiry, reconnect logic, per-platform moderation mapping and ongoing maintenance. Not justified for the first pack revision; keep credentials in a private local service if this route is needed. |

Each pack ships **one shared `Live Chat` Browser Source**. Every chat-ready scene references it at a different placement. Set the private URL once; open the eye separately for each layout. Use Add Existing if you extend the pack. Browser Source audio is routed into OBS and muted, webpage control is set to None, and both refresh-on-activation and shutdown-when-hidden are off. Do not share a configured export without stripping the URL.

The source starts at `312 x 552` for a narrow hosted chat-box URL. StreamElements [recommends matching the overlay size to the Browser Source](https://docs.streamelements.com/selive/guides/overlays-and-alerts); a full `1920 x 1080` custom overlay does not reliably behave as a `312 x 552` page. Place the widget at the overlay's upper-left and use a `1920 x 1080` Browser Source. The included **absolute Crop/Pad filter**, shared by all scene items, shows only the upper-left `312 x 552`. [Setup steps](chat/SETUP.txt) apply to both routes.

## Before going live

1. Rehearse a labeled fixture with slow arrivals, a burst, emoji, a long unbroken token, duplicate delivery, one deleted message and a user purge. Check wrap, order, bounded memory, contrast and readable playback at 720p. Test that deleting an event queued for display prevents it from reappearing later.
2. Connect a test channel through your chosen provider. Verify real arrivals, moderation, reconnect behavior and the configured delay. Switch chat scene → clean scene → chat scene, and confirm the same behavior in Studio Mode if you use it.
3. Make a short private recording. Confirm that the HUD, terminal and important controls stay visible, and that solo recording or clean layouts omit chat. Regular simultaneous OBS recording uses the broadcast picture, including any visible chat. Prefer Cut when chat or private content must disappear immediately. Removing a visual source is not an audio mute.

Evidence scope: the first-party links document provider interfaces. The gallery exercises those event shapes with synthetic messages; it is not proof of account-specific provider delivery, moderation or reconnect behavior.
