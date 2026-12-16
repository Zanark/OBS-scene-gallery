"""Streaming scene order, stage geometry and operator copy."""

PACKS = {
    "certz-desk": {
        "name": "Certz Desk | Badge Expedition",
        "brand": "CERTZ DESK",
        "tagline": "Study the map. Practice the skill. Earn the badge.",
        "typeface": "light",
        "cover": "study-desk",
        "colors": ("#0A1A33", "#14396B", "#F5CB76", "#5BC8F5", "#F2F6FF"),
        "theme": {
            "base": ("#0A1A33", "#163E74"),
            "blobs": [(0.12, 0.18, 0.34, "#2E6BD1", 150), (0.88, 0.82, 0.40, "#5BC8F5", 85), (0.82, 0.08, 0.24, "#F5CB76", 55), (0.30, 0.98, 0.30, "#6A4FD8", 80)],
            "tint": (255, 255, 255, 26), "rim": (255, 255, 255, 72), "shadow": (0, 0, 0, 120), "highlight": 0.10, "grain": 0.035,
            "text": "#F2F6FF", "muted": "#AFC2E4", "accent": "#F5CB76", "pill_text": "#0A1A33",
        },
        "scenes": [
            ("base-camp", "Base Camp", "STARTING SOON", "The expedition begins shortly.", "Open while you check levels and queue the first topic.", (), "portrait"),
            ("route-map", "Route Map", "TODAY'S ROUTE", "Pick a credential. Set a checkpoint.", "Show a public credential roadmap or a prepared topic list.", ("Public roadmap",), "avatar"),
            ("study-desk", "Study Desk", "LEARN THE SKILL", "One concept, one visible example.", "Capture cleaned-up study notes; explain one objective at a time.", ("Study notes",), "avatar"),
            ("lab-arena", "Lab Arena", "PRACTICE LAB", "Build it. Break it. Explain it.", "Use a public training or disposable sandbox window. Hide secret values and account details.", ("Lab window",), "avatar"),
            ("practice-round", "Practice Round", "KNOWLEDGE CHECK", "Make a prediction before the reveal.", "Use original or permitted mock questions and separate answers. Never capture a live or proctored exam.", ("Practice prompt", "Answer workspace"), "avatar"),
            ("badge-vault", "Badge Vault", "MILESTONE REVEAL", "Put verified progress on the record.", "Show the public credential record when earned. Otherwise leave the frame on the progress placeholder.", ("Public badge record",), "avatar"),
            ("campfire", "Campfire", "BE RIGHT BACK", "A short rest before the next checkpoint.", "Switch here for breaks; separately mute audio and confirm meters.", (), "poses"),
            ("field-notes", "Field Notes", "STREAM WRAP", "One lesson logged. One next step set.", "Recap the lesson and announce the next milestone; then end the stream in OBS.", (), "avatar"),
        ],
    },
    "kardboard-code": {
        "name": "KardboardCode | Workshop Edition",
        "brand": "KARDBOARDCODE",
        "tagline": "A late-night workshop for thinking in public.",
        "typeface": "mono",
        "cover": "lc-daily",
        "colors": ("#0F2A22", "#2CC58C", "#F1BE80", "#4CE9A5", "#F4FFF9"),
        "theme": {
            "base": ("#4CE9A5", "#2CC58C"),
            "blobs": [(0.10, 0.10, 0.34, "#C4FFE6", 170), (0.88, 0.86, 0.38, "#F1BE80", 120), (0.80, 0.12, 0.28, "#16A374", 120), (0.28, 0.95, 0.30, "#9AF7D2", 130)],
            "tint": (255, 255, 255, 44), "rim": (255, 255, 255, 150), "shadow": (6, 70, 46, 70), "highlight": 0.16, "grain": 0.03,
            "text": "#0F2A22", "muted": "#24594A", "accent": "#0E6B52", "pill_text": "#F4FFF9",
        },
        "scenes": [
            ("intro", "Workshop Intro", "WORKSHOP OPENING", "Pull up a chair. We are going live.", "A workshop take on your Intro. Your earlier Intro is included with its live feed reframed to a square.", (), "portrait"),
            ("lc-daily", "Workshop LC-Daily", "DAILY PROBLEM", "Read the prompt. Map the constraints.", "Keep the question primary and the challenge calendar secondary. Use permitted public material.", ("Problem statement", "Challenge calendar"), "avatar"),
            ("codespace", "Workshop CodeSpace", "LIVE SOLVE", "Work the problem on the bench.", "Put the prompt beside the editor. Increase editor font size before going live.", ("Problem statement", "Code editor"), "avatar"),
            ("whiteboard", "Workshop Whiteboard", "DESIGN SKETCH", "Draw the constraints before the boxes.", "Capture a clean design canvas. Use the avatar rail for commentary.", ("Whiteboard window",), "avatar"),
            ("notes", "Workshop Notes", "REVIEW & RECAP", "Leave the next session a good note.", "Capture a clean notes window with notifications and private tabs hidden.", ("Notes window",), "avatar"),
            ("focus", "Workshop Focus Desk", "QUIET BUILD", "Fewer panels. More room for the work.", "Use the large slot for one terminal, editor or study window.", ("Focus window",), "avatar"),
            ("coffee", "Workshop Coffee Break", "BE RIGHT BACK", "Even cardboard needs a coffee break.", "Cut away from all capture windows while you take a break; mute audio separately.", (), "poses"),
            ("closing", "Workshop Closing Time", "STREAM WRAP", "Box up the work. Save the next step.", "Summarize what shipped and end the stream in OBS.", (), "avatar"),
        ],
    },
    "gaming": {
        "name": "Game Night",
        "brand": "GAME NIGHT",
        "tagline": "Play takes the whole screen.",
        "typeface": "gaming",
        "cover": "gameplay-chat",
        "colors": ("#101724", "#1B2942", "#76EEFF", "#FFD079", "#F4F7FF"),
        "theme": {
            "base": ("#101724", "#1B2942"),
            "blobs": [(0.14, 0.18, 0.38, "#177E94", 128), (0.90, 0.92, 0.36, "#45458C", 126), (0.88, 0.16, 0.21, "#37B4D8", 54)],
            "tint": (255, 255, 255, 20), "rim": (200, 206, 255, 85), "shadow": (0, 0, 0, 120), "highlight": 0.08, "grain": 0.025,
            "text": "#F4F7FF", "muted": "#BCCBDD", "accent": "#76EEFF", "pill_text": "#101724",
        },
        "scenes": [
            ("starting-soon", "Starting Soon", "PRE-STREAM", "Loading the next session.", "Start here while opening the game and checking audio. This scene does not contain a capture source.", (), "controller"),
            ("gameplay", "Gameplay Clean", "LIVE PLAY", "Full screen. No overlays.", "Use this for HUD-heavy games, cutscenes, or when you want nothing in front of the game.", ("Game Capture",), None),
            ("gameplay-facecam", "Gameplay + Facecam", "LIVE PLAY", "Full-screen play with a square camera slot.", "Use this when you want a facecam. Move the frame and camera together if they cover the HUD, or use Gameplay Clean.", ("Game Capture",), None),
            ("gameplay-chat", "Gameplay + Chat", "LIVE PLAY", "The whole game, with chat beside it.", "Keep the game's HUD unobstructed while talking with chat. Share the same game window as Gameplay Clean, then turn on the chat source in this scene.", ("Game Capture",), None),
            ("lobby", "In the Lobby", "BETWEEN MATCHES", "Finding the next match.", "Switch here for matchmaking or party setup if you do not want to show the game's menus, friend list, or invites.", (), "handheld"),
            ("brb", "Be Right Back", "INTERMISSION", "Taking a quick break.", "Cut away from the game, mute audio separately, then check Program and the mixer before stepping away.", (), "arcade"),
            ("technical-pause", "Technical Pause", "SIGNAL CHECK", "One moment while the game comes back.", "Keep this on Program while changing capture settings or restarting the game. Use Studio Mode to check the game in Preview before returning.", (), "cartridge"),
            ("stream-end", "GG / Stream End", "STREAM WRAP", "Good game. Thanks for playing along.", "Use this to sign off without showing the game. End the actual stream in OBS after the sign-off.", (), "trophy"),
        ],
    },
}

COMMON_NOTES = [
    ("Picture the stack", "OBS draws scene items bottom to top: the stage plate (gradient and frosted panels), window sources, square host tile, optional live avatar and chat. There is no header bar above the capture. Gallery previews model the stack; they are not screenshots of a running broadcast."),
    ("Changed condition: you moved the folder", "Run preparation again from the new extracted folder. For an existing customized collection, use File > Check for Missing Files instead so you keep your edits. OBS stores an absolute file path after preparation."),
    ("Quick check: the source is black", "Check the source eye and Properties. Confirm the selected window still exists and is not minimized; a browser tab change renames the window, so reselect it. Try another Windows capture method. Mac/Linux users must replace Window Capture with their platform's source."),
    ("Quick check: is a break private?", "Not automatically. Break scenes omit desktop-capture slots, but global audio may still be audible. Switch scenes, mute, then confirm program output and audio meters with a short local recording before your first broadcast."),
    ("Extend without breaking the original", "Duplicate the collection or a scene, change one source at a time, and rehearse. The packs do not include a profile, stream key or credential."),
]

PACKS["certz-desk"].update({
    "intro": "Windows OBS: extract the whole pack, run Prepare-Windows.ps1 (or open Prepare.html), then Scene Collection > Import. Use a 1920 x 1080 canvas. The optional KC VTuber feed is pre-bound to the KardboardCode Camera Preview window; every capture starts hidden.",
    "summary": "Eight original scenes for a badge-collecting certification journey, with KardboardCode host art.",
    "new_heading": "Badge Expedition scenes",
    "notes": [COMMON_NOTES[0], ("Worked example: share a lab safely", "Select Lab Arena, open the Lab window capture and choose one clean sandbox window. Turn on its eye and check the preview, then switch to Campfire and confirm the screen is gone. Never capture a live or proctored exam.")] + COMMON_NOTES[1:],
})
PACKS["kardboard-code"].update({
    "intro": "This pack uses your existing scenes, source bindings, filters and audio devices, plus eight Workshop scenes. The shipped copies crop the VTuber feeds to square. Extract, prepare, then Scene Collection > Import on a 1920 x 1080 canvas.",
    "summary": "Built on 11 KardboardCode originals, with their live avatar placements reframed to 1:1, plus 8 Workshop layouts reusing LeetCode, Paint, Obsidian, VTuberFeed and PNGTuber+ sources.",
    "new_heading": "Workshop Edition scenes (new, wired to your sources)",
    "notes": [COMMON_NOTES[0], ("What was changed on import", "Video layouts were scaled by 0.75 to 1080p; Stream layouts started at 1080p. The pack reframes the VTuber items to square without altering the underlying captures, filters or original collection files. Private music-widget URLs were blanked and one image replaced. On another PC, choose your own devices in Settings > Audio.")] + COMMON_NOTES[1:],
})

GAME_CAPTURE_NAME = "Game Capture / Choose your game"
GAME_CAPTURE_SETTINGS = {
    "capture_mode": "window", "window": "", "priority": 1,
    "capture_cursor": False, "capture_overlays": False, "capture_audio": False,
}

PACKS["gaming"].update({
    "intro": "Windows OBS: extract this pack, run Prepare-Windows.ps1 (or open Prepare.html), then use Scene Collection > Import on a 1920 x 1080 canvas. In Gameplay Clean, open the hidden Game Capture source, choose your running game, then turn on the source eye. Add or select your audio in OBS.",
    "summary": "Eight unbranded scenes with original controller, handheld, arcade, cartridge and trophy art. Play edge to edge, add an optional facecam frame, or give rolling chat its own rail. No camera device, game or account is bundled or preselected.",
    "new_heading": "Game Night scenes",
    "notes": [
        ("Worked example: bind one game", "Open the game before choosing it in Game Capture > Properties. Keep Capture specific window and select the game, not its launcher. All three Gameplay scenes share the target. The eye is per scene: turn it on in each layout you plan to use."),
        ("When the game stays black", "Confirm the game is rendering and the source eye is on. Try borderless windowed mode. For an incompatible game, use Window Capture for the game window instead; on other platforms add a native capture source. Rehearse locally before streaming."),
        ("Changed condition: a different aspect ratio", "A 16:9 game fills the canvas in Gameplay Clean and Gameplay + Facecam, and the 16:9 panel beside chat in Gameplay + Chat. An ultrawide or 4:3 game can leave bars. Crop only if you intend to lose part of the picture."),
        ("What the break screen does not mute", "The five holding scenes have no game or camera captures. Be Right Back and Technical Pause also omit chat. A scene switch does not turn off global audio, including microphones or voice chat. Check Program and the mixer."),
        COMMON_NOTES[1],
    ],
})

SLOT_BINDINGS = {
    "Problem statement": "LeetCode Question",
    "Challenge calendar": "LeetCode Calendar",
    "Code editor": "LeetCode CodeSpace",
    "Whiteboard window": "Window Capture",
    "Notes window": "Zettlekasten",
    "Focus window": "Full Page",
}

LEGACY_NOTES = {
    "Stream Starting Soon": "Your holding screen: full-frame artwork with the large music widget on the right.",
    "Intro": "Your intro: the KC camera VTuber feed, large and centred on the colour background.",
    "LC-Daily": "Your daily-problem view: enlarged streak counter beside the VTuber feed. Question, calendar and streak crops stay hidden, exactly as saved.",
    "CodeSpace": "Full-page LeetCode capture with the VTuber feed bottom-left. The split question/editor crops are kept, hidden.",
    "WhiteBoard": "Your Paint window over the colour background, for sketching an approach.",
    "brb": "Be-right-back card: the brb text with the large music widget.",
    "Browser": "CareerOS browser window with the VTuber feed in the corner; a ChatGPT window is placed but hidden.",
    "Obsidian": "Obsidian graph view beside a note, VTuber feed bottom-left.",
    "stream": "Your earlier 1080p stream layout of {scene}: PNGTuber+ in a square view with its original chroma key, plus a music widget.",
}

HOST_SOURCES = ("VTuberFeed", "PNGTuber+")
HOST_SOURCE_SIZE = (1920, 1080)
HOST_INSET = 8
TYPE_FAMILIES = {
    "light": '"Segoe UI Light", "Segoe UI", sans-serif',
    "mono": 'Consolas, "Courier New", monospace',
    "gaming": 'Oxanium, Bahnschrift, "Segoe UI", sans-serif',
}
CHAT_STYLES = {
    "certz-desk": ("EXPEDITION COMMS", "#F5CB76", "#172A46"),
    "kardboard-code": ("WORKSHOP CHAT", "#9EF7CC", "#153B31"),
    "gaming": ("PARTY CHAT", "#76EEFF", "#20334C"),
}
CHAT_TOPS = {
    "certz-desk": {"base-camp": 228, "route-map": 28, "study-desk": 28, "lab-arena": 28, "badge-vault": 28, "field-notes": 228},
    "kardboard-code": {"intro": 228, "lc-daily": 428, "whiteboard": 28, "notes": 28, "closing": 228},
    "gaming": {"starting-soon": 228, "gameplay-chat": 228, "lobby": 228, "stream-end": 228},
}
CHAT_SIZE = (312, 552)


def chat_rail(slug, scene_id):
    top = CHAT_TOPS[slug].get(scene_id)
    return (1556, top, 336, 624) if top is not None else None


def chat_viewport(rail):
    x, y, _, _ = rail
    return (x + 12, y + 60, *CHAT_SIZE)


def square_legacy_host(it):
    """Keep the original source crop; center-fill a square within the old placement."""
    w, h = HOST_SOURCE_SIZE
    w = (w - it["crop_left"] - it["crop_right"]) * abs(it["scale"]["x"])
    h = (h - it["crop_top"] - it["crop_bottom"]) * abs(it["scale"]["y"])
    side = max(1, round(min(w, h, 1080)))
    x, y = it["pos"]["x"], it["pos"]["y"]
    x = 0 if x <= 28 else round(min(1920 - side, x + (w - side) / 2))
    y = round(max(0, min(1080 - side, y + (h - side) / 2)))
    # OBS prefers saved relative transforms over the replacement absolute values.
    updated = {key: value for key, value in it.items()
               if key not in ("pos_rel", "scale_rel", "scale_ref", "bounds_rel")}
    return {
        **updated, "pos": {"x": x, "y": y}, "align": 5, "scale": {"x": 1.0, "y": 1.0},
        "bounds_type": 3, "bounds_align": 0, "bounds_crop": True, "bounds": {"x": side, "y": side},
    }


def geometry(slug, scene_id, slots):
    """Capture and host boxes (x, y, w, h) on the 1920 x 1080 canvas."""
    if slug == "gaming":
        if scene_id == "gameplay-chat":
            return [(28, 117, 1504, 846)], None
        if slots:
            return [(0, 0, 1920, 1080)], (28, 716, 336, 336) if scene_id == "gameplay-facecam" else None
        return [], None
    if slug == "kardboard-code" and scene_id == "lc-daily":
        return [(28, 28, 1180, 1024), (1232, 28, 660, 376)], (1232, 590, 300, 300)
    if scene_id == "codespace":
        return [(28, 28, 640, 1024), (692, 28, 1200, 1024)], (1704, 864, 188, 188)
    if len(slots) == 2:
        return [(28, 28, 922, 1024), (970, 28, 922, 1024)], (1704, 864, 188, 188)
    if chat_rail(slug, scene_id):
        if slots:
            return [(28, 28, 1504, 1024)], (1556, 696, 336, 336)
        return [], (1120, 334, 412, 412)
    if slots:
        return [(28, 28, 1480, 1024)], (1532, 360, 360, 360)
    return [], (1120, 154, 772, 772)
