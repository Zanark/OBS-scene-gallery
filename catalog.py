"""Source of truth for scene order, stage geometry and operator copy."""

PACKS = {
    "certz-desk": {
        "name": "Certz Desk | Badge Expedition",
        "brand": "CERTZ DESK",
        "tagline": "Study the map. Practice the skill. Earn the badge.",
        "colors": ("#091421", "#142638", "#F5CB76", "#75E5BB", "#FFF4DB"),
        "art": "observatory",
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
        "colors": ("#101715", "#1C2B25", "#F1BE80", "#74E9B5", "#FFF1DA"),
        "art": "workshop",
        "scenes": [
            ("intro", "Intro", "WORKSHOP OPENING", "Pull up a chair. We are going live.", "A new warm-lit take on the legacy Intro, with no external music widget.", (), "portrait"),
            ("lc-daily", "LC-Daily", "DAILY PROBLEM", "Read the prompt. Map the constraints.", "Keep the question primary and the challenge calendar secondary. Use permitted public material.", ("Problem statement", "Challenge calendar"), "avatar"),
            ("codespace", "CodeSpace", "LIVE SOLVE", "Work the problem on the bench.", "Put the prompt beside the editor. Increase editor font size before going live.", ("Problem statement", "Code editor"), "avatar"),
            ("whiteboard", "Whiteboard", "DESIGN SKETCH", "Draw the constraints before the boxes.", "Capture a clean design canvas. Use the avatar rail for commentary.", ("Whiteboard window",), "avatar"),
            ("notes", "Notes", "REVIEW & RECAP", "Leave the next session a good note.", "Capture a clean notes window with notifications and private tabs hidden.", ("Notes window",), "avatar"),
            ("focus", "Focus Desk", "QUIET BUILD", "Fewer panels. More room for the work.", "Use the large slot for one terminal, editor or study window.", ("Focus window",), "avatar"),
            ("coffee", "Coffee Break", "BE RIGHT BACK", "Even cardboard needs a coffee break.", "Cut away from all capture windows while you take a break; mute audio separately.", (), "poses"),
            ("closing", "Closing Time", "STREAM WRAP", "Box up the work. Save the next step.", "Summarize what shipped and end the stream in OBS.", (), "avatar"),
        ],
    },
}

def geometry(slug, scene_id, slots):
    if slug == "certz-desk" and scene_id == "badge-vault":
        return [(240, 235, 980, 660)], (1370, 410, 410, 410)
    if slug == "certz-desk" and scene_id == "route-map":
        return [(80, 310, 1200, 590)], (1390, 424, 420, 400)
    if slug == "kardboard-code" and scene_id == "lc-daily":
        return [(80, 220, 1060, 620), (1180, 220, 660, 300)], (1310, 575, 370, 310)
    if slug == "kardboard-code" and scene_id == "codespace":
        return [(80, 220, 550, 630), (670, 220, 1170, 630)], (1560, 862, 186, 128)
    if len(slots) == 2:
        return [(80, 220, 850, 620), (970, 220, 870, 620)], (1560, 852, 186, 140)
    if slots:
        return [(80, 220, 1260, 700)], (1390, 399, 420, 400)
    return [], (1250, 230, 535, 690)
