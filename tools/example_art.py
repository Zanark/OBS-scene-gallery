"""Original sample program content for the gallery; never included in the OBS sources."""

from PIL import Image, ImageDraw, ImageOps

CHAT_EXAMPLES = {
    "twitch": [
        ("PixelPilot", "What are we doing next?"),
        ("MapReader", "That walkthrough helped."),
        ("CoOpCat", "Ready for round two!"),
        ("ArcadeFox", "Trying this alongside the stream."),
        ("PixelPilot", "Can we see one more example?"),
        ("LootLoop", "Nice! Keep going."),
    ],
    "youtube": [
        ("NotebookNora", "Watching from the study desk today."),
        ("CircuitCam", "I like how you broke that down."),
        ("QuietCoder", "Saving this checkpoint for later."),
        ("ReplayRoom", "That last bit just clicked."),
        ("NotebookNora", "What should I practice next?"),
        ("DemoDrew", "Thanks for showing the full run!"),
    ],
}

WINDOW_EXAMPLES = {
    "roadmap": ("Cloud fundamentals", ("01  Pick a skill", "02  Read the objective", "03  Try a tiny example", "04  Log the result")),
    "study": ("Identity and access", ("Start with the task, not the role.", "List only the actions you need.", "Verify with a read-only test.", "Write down the result.")),
    "lab": ("Disposable practice lab", ("$ run learning-check", "Read configuration     OK", "Validate test access   OK", "Record sample result   OK")),
    "practice prompt": ("Choose the smallest permission", ("A teammate needs to read a dashboard.", "They never need to edit its settings.", "What would you grant, and why?")),
    "answer workspace": ("Worked answer", ("Grant the read-only role.", "Verify that reading succeeds.", "Verify that editing is denied.")),
    "badge": ("Badge practice log", ("Cloud basics checkpoint", "Three practice objectives reviewed", "Illustration only; not a credential")),
    "problem": ("Unique parcel labels", ("Given a row of parcel labels,", "return the first one that repeats.", 'Example: ["AX", "BX", "AX"]', 'Result: "AX"')),
    "question": ("Unique parcel labels", ("Given a row of parcel labels,", "return the first one that repeats.", 'Example: ["AX", "BX", "AX"]', 'Result: "AX"')),
    "editor": ("parcel_labels.py", ("def first_repeat(labels):", "    seen = set()", "    for label in labels:", "        if label in seen:", "            return label", "        seen.add(label)")),
    "codespace": ("parcel_labels.py", ("def first_repeat(labels):", "    seen = set()", "    for label in labels:", "        if label in seen:", "            return label", "        seen.add(label)")),
    "notes": ("Workshop notebook", ("Today: notice repeated labels.", "Try the empty input next.", "Check order before optimizing.", "Keep one example for the recap.")),
    "focus": ("Focus session", ("One small task", "Write the first example.", "Run it, then check the edge case.", "Leave a note for the next stream.")),
    "full page": ("Focus session", ("One small task", "Write the first example.", "Run it, then check the edge case.", "Leave a note for the next stream.")),
}


def window_example(label, rect, face):
    """Draw a legible fictional window using the target's actual aspect ratio."""
    _, _, w, h = rect
    image = Image.new("RGB", (max(1, w), max(1, h)), "#12212A")
    d = ImageDraw.Draw(image)
    if w < 32 or h < 28:
        return image
    name = label.lower()
    scale = min(w / 860, h / 660)
    pad = max(6, round(58 * scale))
    ink, accent, subdued = "#E8F4F7", "#A9E9CC", "#9CB9C3"

    def line(text, x, y, size, tint=ink, strong=False):
        f = face(max(8, round(size * scale)), strong)
        if d.textlength(text, font=f) > w - x - 5:
            while len(text) > 1 and d.textlength(text + "...", font=f) > w - x - 5:
                text = text[:-1]
            text = text + "..."
        d.text((x, y), text, fill=tint, font=f, anchor="lt")

    if "streak" in name or name == "window capture 4":
        line("PRACTICE", pad, pad, 53, accent, True)
        line("07", pad, h // 3, 172, ink, True)
        return image
    if "calendar" in name:
        line("Practice calendar", pad, pad, 53, ink, True)
        top = max(pad + round(88 * scale), h // 4)
        step_x, step_y = (w - pad * 2) / 7, (h - top - pad) / 4
        for i in range(28):
            x, y = round(pad + (i % 7) * step_x), round(top + (i // 7) * step_y)
            d.rectangle((x, y, round(x + step_x - 2), round(y + step_y - 2)),
                        fill="#1C5149" if i in (0, 2, 4, 7, 9, 10, 13, 17) else "#21343D")
            line(str(i + 1), x + 3, y + 3, 43)
        return image
    if "whiteboard" in name or name == "window capture" or "graph" in name:
        line("A tiny design sketch", pad, pad, 49, ink, True)
        boxes = ("Request", "Check existing labels", "Return the first repeat")
        bh = max(10, (h - 3 * pad) // 6)
        y = pad + max(9, round(90 * scale))
        for i, text in enumerate(boxes):
            if y + bh >= h:
                break
            d.rectangle((pad, y, w - pad, y + bh), fill="#1B3941", outline="#6A9B96")
            line(text, pad * 2, y + max(3, bh // 4), 35, accent)
            if i < len(boxes) - 1:
                d.line((w // 2, y + bh, w // 2, y + bh * 1.5), fill=accent, width=2)
            y += round(bh * 1.55)
        return image
    if "music" in name or "spotify" in name or "amuse" in name:
        line("NOW PLAYING", pad, pad, 45, accent, True)
        line("Quiet Pixels", pad, h // 3, 72, ink, True)
        line("Fictional track / no audio", pad, h * 2 // 3, 31, subdued)
        return image
    title, lines = next((data for key, data in WINDOW_EXAMPLES.items() if key in name),
                        ("Stream notebook", ("Today: walk through an example.", "Try one change at a time.", "Share the result during recap.")))
    line("SAMPLE WORKSPACE", pad, pad, 25, accent, True)
    line(title, pad, pad * 2, 55, ink, True)
    y = pad * 3 + round(48 * scale)
    for i, text in enumerate(lines):
        if y >= h - pad:
            break
        line(text, pad, y, 35, accent if i == 0 else ink)
        y += max(10, round(58 * scale))
    if "badge" in name and w >= 460 and h >= 330:
        x, y, r = w * 4 // 5, h * 2 // 3, min(w, h) // 10
        d.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill="#805C28", outline="#F5CB76", width=4)
        d.polygon([(x, y - r // 2), (x + r // 2, y), (x, y + r // 2), (x - r // 2, y)], fill="#F5CB76")
    return image


def game_example(size, face):
    """A fictional arcade circuit with a visible race HUD and no captured game footage."""
    image = Image.new("RGB", (1600, 900), "#121B37")
    d = ImageDraw.Draw(image)
    d.ellipse((688, 142, 912, 366), fill="#F3A272")
    d.polygon([(0, 450), (160, 298), (280, 419), (468, 248), (628, 442), (827, 296),
               (1010, 438), (1240, 241), (1400, 367), (1600, 273), (1600, 900), (0, 900)], fill="#20325B")
    d.rectangle((0, 485, 1599, 899), fill="#172241")
    d.polygon([(710, 430), (890, 430), (1535, 900), (65, 900)], fill="#111A32", outline="#658AAA", width=5)
    d.line([(500, 900), (770, 430)], fill="#76EEFF", width=3)
    d.line([(1100, 900), (830, 430)], fill="#76EEFF", width=3)
    for y in (470, 520, 600, 712, 846):
        d.line((736, y, 864, y), fill="#477BA3", width=4)
    for x, y, r in ((775, 507, 8), (860, 545, 15), (736, 623, 21), (893, 679, 29)):
        d.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill="#FFD079")
    ship = [(800, 699), (910, 822), (837, 805), (800, 837), (763, 805), (690, 822)]
    d.polygon(ship, fill="#2C6AA5", outline="#9AF3FF", width=6)
    d.polygon([(800, 715), (824, 782), (800, 802), (776, 782)], fill="#E0FAFF")
    d.text((46, 34), "NEON CIRCUIT", font=face(46, True), fill="#F3F8FF", anchor="lt")
    d.text((48, 96), "SAMPLE GAMEPLAY", font=face(22), fill="#9AEAF9", anchor="lt")
    d.text((1550, 40), "LAP 02 / 03", font=face(40, True), fill="#F3F8FF", anchor="rt")
    d.text((1550, 96), "SCORE 02480", font=face(25), fill="#FFD079", anchor="rt")
    d.text((1550, 858), "BOOST  78%", font=face(31, True), fill="#F3F8FF", anchor="rb")
    return image.resize(size, Image.Resampling.LANCZOS)


def camera_example(size, face):
    edge = size[0]
    image = Image.new("RGB", size, "#294659")
    d = ImageDraw.Draw(image)
    d.ellipse((edge * .32, edge * .15, edge * .68, edge * .51), fill="#B5CDDD")
    d.rounded_rectangle((edge * .17, edge * .56, edge * .83, edge * .90), edge * .13, fill="#B5CDDD")
    d.text((edge / 2, edge * .95), "SAMPLE CAMERA", font=face(max(12, edge // 16), True),
           fill="#EBF7FF", anchor="mb")
    return image


def chat_example(image, viewport, face, accent, tint, platform):
    """Lay out a still of the demo messages; the interactive view uses the real widget."""
    x, y, w, h = viewport
    canvas = image.copy()
    panel = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(panel)
    body, author = face(27), face(21, True)
    bottom = h
    for name, text in reversed(CHAT_EXAMPLES[platform]):
        words = text.split()
        lines, line = [], ""
        for word in words:
            candidate = f"{line} {word}".strip()
            if line and d.textlength(candidate, font=body) > w - 24:
                lines.append(line)
                line = word
            else:
                line = candidate
        lines.append(line)
        top = bottom - 43 - 32 * len(lines)
        if top < 14:
            break
        d.rectangle((0, top, w - 1, bottom - 1), fill=tint)
        d.rectangle((0, top, 1, bottom - 1), fill=accent)
        d.text((12, top + 8), name, font=author, fill=accent, anchor="lt")
        for i, line in enumerate(lines):
            d.text((12, top + 35 + 32 * i), line, font=body, fill="#F4F7FF", anchor="lt")
        bottom = top - 6
    canvas.paste(panel, (x, y), panel)
    return canvas
