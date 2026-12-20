"""Build OBS packs, illustrated manuals and a no-server static gallery."""

import argparse
import base64
import copy
from functools import partial
import hashlib
import html
import json
import os
from pathlib import Path
import random
import re
import sys
import tempfile
from urllib.parse import urlencode
import uuid
import zipfile

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from Streaming.catalog import (
    CHAT_SIZE, CHAT_STYLES, CHAT_TOPS, GAME_CAPTURE_NAME, GAME_CAPTURE_SETTINGS,
    HOST_INSET, HOST_SOURCES, LEGACY_NOTES, PACKS, SLOT_BINDINGS, TYPE_FAMILIES,
    chat_rail, chat_viewport, geometry, square_legacy_host,
)
from tools.gaming_art import ART_LABELS, illustration
from tools.example_art import CHAT_EXAMPLES, camera_example, chat_example, game_example, window_example

ASSET_PREFIX = "__GALLERY_ASSETS__/"
W, H = 1920, 1080
FONTS = Path(os.environ.get("WINDIR", "C:\\Windows")) / "Fonts"
STREAMING = ROOT / "Streaming"
LEGACY = STREAMING / "legacy" / "kardboard-code.json"
CHAT = STREAMING / "chat"
CHAT_FILES = ("widget.html", "widget.css", "widget.js", "SETUP.txt")
OXANIUM = STREAMING / "art" / "Oxanium.ttf"
FONT_LICENSE = STREAMING / "art" / "OFL-Oxanium.txt"
STREAM_SUFFIX = " · Stream layout"
VTUBER_WINDOW = "KardboardCode Camera Preview:Main HighGUI class:python.exe"
GALLERY_URL = "https://zanark.github.io/OBS-scene-gallery/"


def font(size, face="segoeui.ttf"):
    return ImageFont.truetype(str(FONTS / face), max(8, int(size)))


def scene_font(pack, size, emphasis=False):
    family = pack["typeface"]
    if family == "gaming":
        face = ImageFont.truetype(str(OXANIUM), int(size))
        face.set_variation_by_axes([650 if emphasis else 450])
        return face
    regular, strong = ("segoeuil.ttf", "segoeuisl.ttf") if family == "light" else ("consola.ttf", "consolab.ttf")
    return font(size, strong if emphasis else regular)


def widget_css(gaming):
    css = (CHAT / "widget.css").read_bytes()
    if not gaming:
        return css
    encoded = base64.b64encode(OXANIUM.read_bytes())
    return (b'@font-face { font-family: Oxanium; font-weight: 200 800; '
            b'src: url(data:font/ttf;base64,' + encoded + b') format("truetype"); }\n' + css)


def uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, GALLERY_URL + name))


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def abgr(value):
    return (value & 255, (value >> 8) & 255, (value >> 16) & 255)


def source(slug, name, kind, settings):
    return {
        "name": name, "uuid": uid(f"{slug}/{name}"), "id": kind, "versioned_id": kind,
        "settings": settings, "enabled": True, "muted": False, "volume": 1.0,
    }


def item(src, number, rect=None, visible=True, locked=True, crop=(0, 0, 0, 0)):
    x, y, w, h = rect or (0, 0, 0, 0)
    left, top, right, bottom = crop
    return {
        "name": src["name"], "source_uuid": src["uuid"], "id": number, "visible": visible,
        "locked": locked, "align": 5, "rot": 0.0, "pos": {"x": x, "y": y},
        "scale": {"x": 1.0, "y": 1.0}, "bounds_type": 2 if rect else 0,
        "bounds_align": 0, "bounds_crop": False, "bounds": {"x": w, "y": h},
        "crop_left": left, "crop_top": top, "crop_right": right, "crop_bottom": bottom,
    }


def live_host_item(src, number, rect, crop):
    it = item(src, number, inset_rect(rect, HOST_INSET), visible=False, locked=False, crop=crop)
    it.update(bounds_type=3, bounds_crop=True)
    return it


def hex_rgb(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


def background(theme, size=(W, H)):
    """Plain diagonal gradient with soft colour glows and fine static grain; no subjects."""
    w, h = size
    ramp = Image.linear_gradient("L")
    mask = Image.blend(ramp.resize(size), ramp.rotate(90).resize(size), 0.5)
    img = Image.composite(Image.new("RGB", size, theme["base"][1]), Image.new("RGB", size, theme["base"][0]), mask)
    small = img.resize((w // 4, h // 4)).convert("RGBA")
    sw, sh = small.size
    for fx, fy, fr, color, alpha in theme["blobs"]:
        layer = Image.new("RGBA", small.size, (0, 0, 0, 0))
        r = fr * sw
        ImageDraw.Draw(layer).ellipse((fx * sw - r, fy * sh - r, fx * sw + r, fy * sh + r), fill=hex_rgb(color) + (alpha,))
        small = Image.alpha_composite(small, layer.filter(ImageFilter.GaussianBlur(r * 0.55)))
    img = small.resize(size, Image.Resampling.BICUBIC).convert("RGB")
    noise = Image.frombytes("L", size, random.Random(11).randbytes(w * h))
    return Image.blend(img, Image.merge("RGB", (noise, noise, noise)), theme["grain"]).convert("RGBA")


def glass(img, box, theme, blur=42):
    """Frosted panel: blurred backdrop, light tint, top highlight, thin rim and soft shadow."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    pad = 44
    sx0, sy0, sx1, sy1 = max(0, x0 - pad), max(0, y0 - pad), min(img.width, x1 + pad), min(img.height, y1 + pad)
    shadow = Image.new("RGBA", (sx1 - sx0, sy1 - sy0), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rectangle((x0 - sx0, y0 - sy0 + 12, x1 - sx0 - 1, y1 - sy0 + 11), fill=theme["shadow"])
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(20)), (sx0, sy0))
    region = img.crop(box).filter(ImageFilter.GaussianBlur(blur))
    region = Image.alpha_composite(region, Image.new("RGBA", (w, h), theme["tint"]))
    shine = Image.linear_gradient("L").resize((w, h)).point(lambda v: int((255 - v) * theme["highlight"]))
    region = Image.alpha_composite(region, Image.merge("RGBA", (*[Image.new("L", (w, h), 255)] * 3, shine)))
    img.paste(region, (x0, y0))
    rim = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(rim).rectangle((0, 0, w - 1, h - 1), outline=theme["rim"], width=2)
    img.alpha_composite(rim, (x0, y0))


def wrap_lines(draw, text, face, width):
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if draw.textlength(candidate, font=face) > width and line:
            lines.append(line)
            line = word
        else:
            line = candidate
    return lines + ([line] if line else [])


def inset_rect(rect, inset):
    x, y, w, h = rect
    return (x + inset, y + inset, w - 2 * inset, h - 2 * inset)


def box_of(rect, inset=0):
    x, y, w, h = rect
    return (x + inset, y + inset, x + w - inset, y + h - inset)


def render_plate(pack, bg, scene, number, total, rects, avatar_rect):
    _, name, phase, hook, _, slots, _ = scene
    T = pack["theme"]
    face = partial(scene_font, pack)
    img = bg.copy()
    title = name.removeprefix("Workshop ")
    if slots:
        for label, rect in zip(slots, rects):
            glass(img, box_of(rect), T)
            x, y, w, h = rect
            d = ImageDraw.Draw(img)
            d.text((x + w / 2, y + h / 2 - 19), label, font=face(43, True), fill=T["text"], anchor="mm")
            d.text((x + w / 2, y + h / 2 + 32), "Window capture / choose a window in OBS", font=face(24), fill=T["muted"], anchor="mm")
    else:
        glass(img, (28, 28, 1096, 1052), T)
        d = ImageDraw.Draw(img)
        d.text((88, 104), f'{pack["brand"]}   /   {phase}', font=face(29, True), fill=T["accent"])
        y = 326
        title_face = face(118)
        for line in wrap_lines(d, title, title_face, 940):
            d.text((84, y), line, font=title_face, fill=T["text"], anchor="lt")
            y += 136
        for line in wrap_lines(d, hook, face(40), 920):
            d.text((88, y), line, font=face(40), fill=T["text"], anchor="lt")
            y += 57
        d.text((88, y + 32), pack["tagline"], font=face(27), fill=T["muted"], anchor="lt")
        d.text((88, 992), f"{number:02d} / {total:02d}", font=face(24), fill=T["muted"], anchor="lm")
    glass(img, box_of(avatar_rect), T)
    return img


def render_host(plate, avatar_rect):
    """Make the supplied portrait and its frosted rim one square foreground image."""
    _, _, w, h = avatar_rect
    card = plate.crop(box_of(avatar_rect))
    with Image.open(STREAMING / "art" / "avatar.png") as pic:
        portrait = ImageOps.fit(pic, (w - 2 * HOST_INSET, h - 2 * HOST_INSET), Image.Resampling.LANCZOS)
        card.alpha_composite(portrait.convert("RGBA"), (HOST_INSET, HOST_INSET))
    return card


def render_chat_rail(img, slug, pack, rail):
    x, y, w, h = rail
    title, accent, tint = CHAT_STYLES[slug]
    glass(img, box_of(rail), pack["theme"])
    img.alpha_composite(Image.new("RGBA", (w - 4, h - 4), hex_rgb(tint) + (197,)), (x + 2, y + 2))
    d = ImageDraw.Draw(img)
    cx, cy = x + 23, y + 29
    if slug == "certz-desk":
        d.polygon([(cx, cy - 9), (cx + 9, cy), (cx, cy + 9), (cx - 9, cy)], outline=accent, width=2)
    elif slug == "kardboard-code":
        d.line([(cx - 4, cy - 7), (cx - 10, cy), (cx - 4, cy + 7)], fill=accent, width=2)
        d.line([(cx + 4, cy - 7), (cx + 10, cy), (cx + 4, cy + 7)], fill=accent, width=2)
    else:
        d.rectangle((cx - 9, cy - 7, cx + 9, cy + 5), outline=accent, width=2)
        d.line([(cx - 4, cy + 5), (cx - 4, cy + 9), (cx, cy + 5)], fill=accent, width=2)
    d.text((x + 42, cy), title, font=scene_font(pack, 24, True), fill=accent, anchor="lm")


def render_gameplay(bg, pack, scene, rect, rail):
    img = bg.copy()
    theme = pack["theme"]
    if rail:
        glass(img, box_of(rect), theme)
    x = rect[0] + rect[2] // 2
    draw = ImageDraw.Draw(img)
    draw.text((x, 426), pack["brand"], font=scene_font(pack, 26, True), fill=theme["accent"], anchor="mm")
    draw.text((x, 520), scene[1], font=scene_font(pack, 90, True), fill=theme["text"], anchor="mm")
    draw.text((x, 620), "Select your game in OBS and turn on Game Capture.", font=scene_font(pack, 32), fill=theme["muted"], anchor="mm")
    return img


def render_gaming_hold(bg, pack, scene, number, total, rail):
    _, name, phase, hook, _, _, motif = scene
    theme = pack["theme"]
    face = partial(scene_font, pack)
    img = bg.copy()
    glass(img, (28, 28, 1532 if rail else 1096, 1052), theme)
    if not rail:
        glass(img, (1120, 28, 1892, 1052), theme)
    d = ImageDraw.Draw(img)
    d.rectangle((76, 80, 84, 119), fill=theme["accent"])
    d.text((106, 100), f'{pack["brand"]}  /  {phase}', font=face(27, True), fill=theme["accent"], anchor="lm")
    y = 316
    title_face = face(100 if rail else 116, True)
    for line in wrap_lines(d, name, title_face, 730 if rail else 940):
        d.text((75, y), line, font=title_face, fill=theme["text"], anchor="lt")
        y += 116 if rail else 132
    for line in wrap_lines(d, hook, face(42), 710 if rail else 930):
        d.text((80, y + 16), line, font=face(42), fill=theme["muted"], anchor="lt")
        y += 58
    d.text((80, 984), f"{number:02d} / {total:02d}", font=face(24, True), fill=theme["muted"], anchor="lm")
    label, chapter = ART_LABELS[motif]
    art_x = 836 if rail else 1186
    d.text((art_x, 100), "ARCADE COLLECTION", font=face(26, True), fill=theme["muted"], anchor="lm")
    img.alpha_composite(illustration(motif), (art_x, 220))
    d.text((art_x, 970), label, font=face(33, True), fill=theme["text"], anchor="lm")
    d.text((art_x + 640, 970), chapter, font=face(24), fill=theme["accent"], anchor="rm")
    return img


def render_camera_frame(rect, pack):
    _, _, w, h = rect
    theme = pack["theme"]
    img = background(theme, (w, h))
    glass(img, (0, 0, w, h), theme, blur=10)
    d = ImageDraw.Draw(img)
    d.rectangle((8, 8, w - 9, h - 9), fill=theme["base"][0], outline=theme["base"][1], width=1)
    cx, cy = w // 2, h // 2
    d.rectangle((cx - 23, cy - 13, cx + 9, cy + 10), outline=theme["accent"], width=2)
    d.line([(cx + 9, cy - 7), (cx + 22, cy - 13), (cx + 22, cy + 11), (cx + 9, cy + 5)], fill=theme["accent"], width=2)
    d.text((cx, cy + 44), "OPTIONAL FACECAM", font=scene_font(pack, 20, True), fill=theme["muted"], anchor="mm")
    return img


def natural_size(src, stream_layout, assets):
    settings = src["settings"]
    if src["id"] == "color_source":
        return settings.get("width", W), settings.get("height", H)
    if src["id"] == "image_source":
        with Image.open(assets / settings["file"].removeprefix(ASSET_PREFIX)) as image:
            return image.size
    if src["id"] == "browser_source":
        return settings.get("width", 800), settings.get("height", 600)
    if src["id"] == "text_gdiplus":
        face = font(settings.get("font", {}).get("size", 36), "consola.ttf")
        box = face.getbbox(settings.get("text", ""))
        return box[2] + 4, box[3] + 4
    if src["name"] in ("VTuberFeed", "PNGTuber+") or stream_layout:
        return 1920, 1080
    return 2560, 1440


def legacy_preview(pack, scene, lookup, assets, sample=False):
    """Draw the imported layout. Window contents are labelled stand-ins, not screenshots."""
    dark, _, gold, _, cream = pack["colors"]
    stream_layout = scene["name"].endswith(STREAM_SUFFIX)
    canvas_image = Image.new("RGB", (W, H), "black")
    d = ImageDraw.Draw(canvas_image)
    with Image.open(STREAMING / "art" / "avatar.png") as image:
        avatar = image.convert("RGB")
    for it in scene["settings"]["items"]:
        if not it["visible"]:
            continue
        src = lookup[it["source_uuid"]]
        if src["name"] in HOST_SOURCES:
            side = int(it["bounds"]["x"])
            preview = ImageOps.fit(avatar, (side, side), Image.Resampling.LANCZOS)
            canvas_image.paste(preview, (int(it["pos"]["x"]), int(it["pos"]["y"])))
            continue
        nw, nh = natural_size(src, stream_layout, assets)
        cw = max(1, nw - it["crop_left"] - it["crop_right"])
        ch = max(1, nh - it["crop_top"] - it["crop_bottom"])
        if it.get("bounds_type") == 2:
            bx, by = it["bounds"]["x"], it["bounds"]["y"]
            s = min(bx / cw, by / ch)
            w, h = cw * s, ch * s
            x, y = it["pos"]["x"] + (bx - w) / 2, it["pos"]["y"] + (by - h) / 2
        else:
            w, h = cw * abs(it["scale"]["x"]), ch * abs(it["scale"]["y"])
            x, y = it["pos"]["x"], it["pos"]["y"]
        box = tuple(int(v) for v in (x, y, x + w, y + h))
        kind = src["id"]
        if kind == "color_source":
            d.rectangle(box, fill=abgr(src["settings"].get("color", 0xFF000000)))
        elif kind == "image_source":
            with Image.open(assets / src["settings"]["file"].removeprefix(ASSET_PREFIX)) as pic:
                canvas_image.paste(pic.convert("RGB").resize((int(w), int(h))), box[:2])
        elif kind == "text_gdiplus":
            size = src["settings"].get("font", {}).get("size", 36) * it["scale"]["y"]
            d.text(box[:2], src["settings"].get("text", ""), font=font(size, "consola.ttf"),
                   fill=abgr(src["settings"].get("color", 0xFFFFFFFF)))
        elif sample and kind in ("browser_source", "window_capture"):
            content = "music" if kind == "browser_source" else src["name"]
            left, top, right, bottom = max(0, box[0]), max(0, box[1]), min(W, box[2]), min(H, box[3])
            if left < right and top < bottom:
                rect = (left, top, right - left, bottom - top)
                canvas_image.paste(window_example(content, rect, partial(scene_font, pack)), rect[:2])
        elif kind == "browser_source":
            d.rectangle(box, fill=dark, outline=gold, width=4)
            cx, cy = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
            d.text((cx, cy - 22), "MUSIC WIDGET", font=scene_font(pack, 34, True), fill=gold, anchor="mm")
            d.text((cx, cy + 24), "paste your widget URL", font=scene_font(pack, 24), fill=cream, anchor="mm")
        else:
            d.rectangle(box, fill=dark, outline=cream, width=3)
            exe = src["settings"].get("window", "").rsplit(":", 1)[-1] or "window"
            cx = (max(box[0], 0) + min(box[2], W)) // 2
            cy = (max(box[1], 0) + min(box[3], H)) // 2
            d.text((cx, cy - 22), src["name"], font=scene_font(pack, 38, True), fill=cream, anchor="mm")
            d.text((cx, cy + 24), f"window capture  /  {exe}", font=scene_font(pack, 24), fill=gold, anchor="mm")
    return canvas_image


def legacy_element(it, src):
    state = "shown" if it["visible"] else "hidden"
    settings = src["settings"]
    kind = src["id"]
    if kind == "color_source":
        r, g, b = abgr(settings.get("color", 0))
        desc = f"solid background colour #{r:02X}{g:02X}{b:02X}."
    elif kind == "image_source":
        desc = "starting-soon artwork. The public pack ships an original stand-in at the same size; the local ready-to-import copy relinks your own image."
    elif kind == "browser_source":
        desc = "music widget. Its private widget URL was removed before publishing; paste your own Spotify/Amuse widget URL in Properties."
    elif kind == "text_gdiplus":
        desc = f'text "{settings.get("text", "")}".'
    elif src["name"] == "VTuberFeed":
        desc = "your KC camera VTuber preview window (python.exe), cropped to a square without stretching."
    elif src["name"] == "PNGTuber+":
        desc = "PNGTuber+ window in a square view, with your original Chroma Key filter."
    else:
        title = settings.get("window", "").split(":", 1)[0]
        title = title if len(title) <= 46 else title[:45] + "..."
        desc = f'window capture bound to "{title}". Reselect it in Properties if it goes black.'
    return f"{it['name']} ({state}): {desc}"


def wrapped(pdf, text, x, y, width, size=12, face="Helvetica", step=17):
    line = ""
    pdf.setFont(face, size)
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if pdf.stringWidth(candidate, face, size) > width:
            pdf.drawString(x, y, line)
            line, y = word, y - step
        else:
            line = candidate
    if line:
        pdf.drawString(x, y, line)
    return y - step


def example_paths(dest, key, rail):
    base = dest / "examples" / f"{key}.webp"
    return base, {p: base.with_stem(f"{key}-{p}") if rail else base for p in CHAT_EXAMPLES}


def describe_legacy(name):
    base = name.replace(STREAM_SUFFIX, "")
    stream_layout = name.endswith(STREAM_SUFFIX)
    key = "legacy-" + slugify(name.replace(STREAM_SUFFIX, " stream"))
    phase = "STREAM LAYOUT" if stream_layout else "YOUR COLLECTION"
    how = LEGACY_NOTES["stream" if stream_layout else base].format(scene=base)
    return key, phase, how


def scene_examples(dest, slug, pack, key, image, rail=None):
    base, variants = example_paths(dest, key, rail)
    base.parent.mkdir(exist_ok=True)

    def save(frame, path):
        frame.convert("RGB").resize((1280, 720), Image.Resampling.LANCZOS).save(path, quality=89, method=6)

    save(image, base)
    if rail:
        _, accent, row = CHAT_STYLES[slug]
        for platform, path in variants.items():
            save(chat_example(image, chat_viewport(rail), partial(scene_font, pack), accent, row, platform), path)
    return variants


def example_query(slug, key, platform):
    return urlencode({"scene": f"{slug}-{key}", "platform": platform})


def manual(path, slug, pack, entries):
    pdf = canvas.Canvas(str(path), pagesize=(720, 780), invariant=True)
    pdf.setTitle(pack["name"] + " - OBS Field Manual")
    pdf.setAuthor("OBS Scene Gallery")
    ink, _, accent, _, paper = pack["colors"]

    def page(title, marker, key):
        pdf.bookmarkPage(key, fit="XYZ", left=0, top=780, zoom=0)
        pdf.addOutlineEntry(title, key)
        pdf.setFillColor(HexColor(paper))
        pdf.rect(0, 0, 720, 780, fill=1, stroke=0)
        pdf.setFillColor(HexColor(ink))
        pdf.rect(0, 635, 720, 145, fill=1, stroke=0)
        pdf.setFillColor(HexColor(accent))
        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(40, 738, f'{pack["brand"]}  /  {marker}')
        pdf.setFillColor(HexColor(paper))
        pdf.setFont("Times-Bold", 34 if len(title) < 30 else 26)
        pdf.drawString(40, 675, title)
        pdf.setFillColor(HexColor(ink))
        pdf.setFont("Helvetica", 10)
        pdf.drawRightString(680, 27, str(pdf.getPageNumber()))
        if key != "field-manual":
            pdf.drawString(40, 27, "Return to contents")
            pdf.linkRect("", "field-manual", (38, 22, 135, 40), relative=0)

    page("OBS Field Manual", "EDITION 02", "field-manual")
    pdf.drawImage(str(entries[0]["examples"]["twitch"]), 160, 383, 400, 225)
    y = wrapped(pdf, pack["tagline"], 40, 360, 640, 17, "Times-Bold", 22)
    y = wrapped(pdf, pack["intro"], 40, y - 2, 640, 11, step=15)
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(40, y - 6, "Click any scene to open its illustrated instructions:")
    rows = (len(entries) + 1) // 2
    for idx, entry in enumerate(entries):
        x = 40 + (idx // rows) * 330
        row = y - 26 - (idx % rows) * 15
        pdf.setFont("Helvetica", 10.5)
        pdf.drawString(x, row, f"{idx + 1:02d}   {entry['name']}")
        pdf.linkRect("", entry["key"], (x, row - 3, x + 310, row + 11), relative=0)
    chat_link = y - 49 - (rows - 1) * 15
    if chat_link < 46:
        raise ValueError(f"contents overflow: {pack['name']}")
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(40, chat_link, "Connect live chat")
    pdf.linkRect("", "chat-setup", (40, chat_link - 4, 140, chat_link + 10), relative=0)
    pdf.showPage()

    for idx, entry in enumerate(entries, 1):
        page(entry["name"], f"{idx:02d} / {entry['phase']}", entry["key"])
        pdf.drawImage(str(entry["examples"]["twitch"]), 72, 299, 576, 324)
        y = wrapped(pdf, "Fictional program example. " + entry["caption"], 40, 282, 640, 9.5, step=13)
        pdf.setFont("Helvetica-Bold", 9.5)
        for x, platform, name in ((40, "twitch", "Twitch example"), (155, "youtube", "YouTube example")):
            pdf.drawString(x, y, name)
            pdf.linkURL(f"{GALLERY_URL}chat-preview.html?{example_query(slug, entry['key'], platform)}",
                        (x, y - 3, x + 100, y + 10), relative=0)
        y = wrapped(pdf, entry["how"], 40, y - 19, 640, 13, "Times-Bold", 16)
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(40, y - 2, "Scene items, bottom to top:")
        y -= 16
        for line in entry["elements"]:
            y = wrapped(pdf, "- " + line, 40, y, 640, 9.5, step=12.5) - 2
        if y < 44:
            raise ValueError(f"manual copy overflows: {entry['name']}")
        pdf.showPage()

    page("Connect live chat", "OPERATING NOTES", "chat-setup")
    y = 604
    for title, body in (
        ("1 / Add your private widget URL",
         "Open Properties on the hidden Live Chat source in a chat-ready scene. Paste the URL of your own hosted chat box. Keep the Browser Source at 312 x 552 and leave the existing Crop/Pad filter, mute, shutdown and refresh settings alone. The shared URL carries to the other chat-ready scenes."),
        ("2 / Turn on the eye where you want chat",
         "Visibility belongs to each scene item. The source starts hidden, so importing the pack cannot show an account or sample messages. A scene without the source stays clean. Use a chat-free scene when recording; normal simultaneous OBS recording captures the same Program picture."),
        ("3 / Rehearse a message and a removal",
         "Test chat arrivals, a moderator removal, and a switch to a clean scene and back. Verify the Program view. Moderate in your platform dock; a deletion cannot erase video already sent. If the rail is empty, confirm the account, overlay URL, source eye and service activity."),
        ("Optional / Use the matching rolling widget",
         "Follow chat/SETUP.txt in the ZIP to paste the supplied HTML, CSS and JavaScript into a StreamElements Custom Widget. Set the OBS Browser Source to match its 1920 x 1080 overlay. The shared filter shows only the upper-left 312 x 552. Keep overlay URLs out of exports you share."),
    ):
        y = wrapped(pdf, title, 40, y, 640, 15, "Times-Bold", 20)
        y = wrapped(pdf, body, 40, y, 640, 11, step=15) - 12
    y = wrapped(pdf, f"{len(CHAT_TOPS[slug])} authored scenes in this pack include Live Chat.", 40, y, 640, 11)
    preview = next(entry for entry in entries if entry.get("chat"))
    preview_bottom = y - 164
    pdf.drawImage(str(preview["examples"]["twitch"]), 40, preview_bottom, 256, 144)
    wrapped(pdf, f"{preview['name']}: find the named chat rail in the stage preview. The invisible Browser Source sits inside this frame and does not overlap the capture.", 320, y - 39, 360, 11)
    if preview_bottom < 44:
        raise ValueError("chat setup overflows")
    pdf.showPage()

    page("When something changes", "OPERATING NOTES", "operating-notes")
    y = 604
    for title, body in pack["notes"]:
        y = wrapped(pdf, title, 40, y, 640, 15, "Times-Bold", 20)
        y = wrapped(pdf, body, 40, y, 640, 11, step=15) - 10
    if y < 44:
        raise ValueError("operating notes overflow")
    pdf.save()


def load_legacy():
    snapshot = json.loads(LEGACY.read_text(encoding="utf-8"))
    by_name = {s["name"]: s for s in snapshot["sources"]}
    crops = {}
    for s in snapshot["sources"]:
        if s["id"] == "scene":
            for it in s["settings"]["items"]:
                crops.setdefault(it["name"], tuple(it[k] for k in ("crop_left", "crop_top", "crop_right", "crop_bottom")))
    return snapshot, by_name, crops


def live_chat(slug, pack):
    w, h = CHAT_SIZE
    chat = source(slug, f'{pack["brand"]} / Live Chat', "browser_source", {
        "url": "", "is_local_file": False, "width": w, "height": h,
        "shutdown": False, "restart_when_active": False, "reroute_audio": True,
        "webpage_control_level": 0,
        "css": "body { background-color: transparent; margin: 0; overflow: hidden; }",
    })
    chat["muted"] = True
    chat["filters"] = [source(slug, f"Chat viewport / {w} x {h}", "crop_filter",
                              {"relative": False, "left": 0, "top": 0, "cx": w, "cy": h})]
    return chat


def build_pack(out, slug, pack, scratch):
    dest = out / slug
    dest.mkdir(exist_ok=True)
    assets = scratch / slug
    assets.mkdir(parents=True, exist_ok=True)
    sources, order, entries = [], [], []
    top_level = {"transitions": [], "quick_transitions": [], "current_transition": "Fade", "transition_duration": 300}
    legacy = slug == "kardboard-code"
    gaming = slug == "gaming"
    total = len(pack["scenes"])
    bg = background(pack["theme"])
    chat = live_chat(slug, pack)
    sources.append(chat)

    if gaming:
        top_level["current_transition"] = "Cut"
        game = source(slug, GAME_CAPTURE_NAME, "game_capture", GAME_CAPTURE_SETTINGS)
        sources.append(game)

    if legacy:
        snapshot, by_name, crops = load_legacy()
        top_level.update(copy.deepcopy(snapshot["collection"]))
        stand_in = background(pack["theme"], (1672, 941))
        glass(stand_in, (60, 300, 1100, 640), pack["theme"])
        draw = ImageDraw.Draw(stand_in)
        draw.text((110, 420), "Starting soon", font=scene_font(pack, 110, True), fill=pack["theme"]["text"], anchor="lm")
        draw.text((116, 540), pack["tagline"], font=scene_font(pack, 36), fill=pack["theme"]["muted"], anchor="lm")
        stand_in.convert("RGB").save(assets / "legacy-starting-soon.jpg", quality=90, optimize=True)
        imported = copy.deepcopy(snapshot["sources"])
        for src in imported:
            if src["id"] == "scene":
                src["settings"]["items"] = [
                    square_legacy_host(it) if it["name"] in HOST_SOURCES else it
                    for it in src["settings"]["items"]
                ]
        sources.extend(imported)
        lookup = {s["uuid"]: s for s in sources}
        total += len(snapshot["scene_order"])
        for name in snapshot["scene_order"]:
            scene = lookup[by_name[name]["uuid"]]
            key, phase, how = describe_legacy(name)
            preview = dest / f"{key}.webp"
            legacy_preview(pack, scene, lookup, assets).resize((1280, 720), Image.Resampling.LANCZOS).save(preview, quality=88, method=6)
            examples = scene_examples(dest, slug, pack, key, legacy_preview(pack, scene, lookup, assets, sample=True))
            order.append({"name": name})
            entries.append({
                "key": key, "name": name, "phase": phase, "how": how, "preview": preview, "examples": examples,
                "caption": "The original source bindings remain, with square VTuber bounds. The picture uses fictional captures and the supplied KC portrait.",
                "elements": [legacy_element(it, lookup[it["source_uuid"]]) for it in scene["settings"]["items"]],
            })

    for n, scene in enumerate(pack["scenes"], 1):
        key, name, phase, hook, how, slots, mode = scene
        rects, avatar_rect = geometry(slug, key, slots)
        rail = chat_rail(slug, key)
        gameplay = gaming and bool(slots)
        if gameplay:
            plate_image = render_gameplay(bg, pack, scene, rects[0], rail)
        elif gaming:
            plate_image = render_gaming_hold(bg, pack, scene, n, len(pack["scenes"]), rail)
        else:
            plate_image = render_plate(pack, bg, scene, n, len(pack["scenes"]), rects, avatar_rect)
        if rail:
            render_chat_rail(plate_image, slug, pack, rail)
        plate = assets / f"{key}-stage.jpg"
        plate_image.convert("RGB").save(plate, quality=92, optimize=True)
        preview_image = plate_image.copy()
        program = plate_image.copy()
        face = partial(scene_font, pack)
        for label, rect in zip(slots, rects):
            sample_rect = rect if gameplay else inset_rect(rect, 10)
            content = game_example(sample_rect[2:], face) if gameplay else window_example(label, sample_rect, face)
            program.paste(content, sample_rect[:2])
        stage = source(slug, f"{name} / Stage plate", "image_source", {"file": ASSET_PREFIX + plate.name})
        items = [item(stage, 1)]
        sources.append(stage)
        if avatar_rect is not None:
            if gaming:
                card = render_camera_frame(avatar_rect, pack)
                card_name, suffix = "Facecam frame", "frame"
            else:
                card = render_host(plate_image, avatar_rect)
                card_name, suffix = "Host art", "host"
            card_file = assets / f"{key}-{suffix}.png"
            card.save(card_file, optimize=True)
            preview_image.alpha_composite(card, avatar_rect[:2])
            program.alpha_composite(card, avatar_rect[:2])
            if gaming:
                camera = inset_rect(avatar_rect, 8)
                program.paste(camera_example(camera[2:], face), camera[:2])
            host = source(slug, f"{name} / {card_name}", "image_source", {"file": ASSET_PREFIX + card_file.name})
            sources.append(host)
        elements = [
            "Stage plate (shown, locked): quiet gradient, square frosted panels and capture placeholders in one image. No header bar. Unlock only to replace it.",
        ]
        if gameplay:
            elements[0] = (
                "Stage plate (shown, locked): a 16:9 game panel beside Party Chat. The game never sits beneath the rail."
                if rail else
                "Stage plate (shown, locked): the fallback artwork beneath the game. A 16:9 capture covers the whole plate."
            )
        elif gaming:
            label, _ = ART_LABELS[mode]
            elements[0] = f"Stage plate (shown, locked): the holding message and original {label.lower()} illustration are baked into the artwork. No device or live video is used."
        for label, rect in zip(slots, rects):
            if gameplay:
                items.append(item(game, len(items) + 1, rect, visible=False, locked=False))
                elements.append(f"{GAME_CAPTURE_NAME} (hidden): start the game, pick its window in Properties, and turn on the eye. All three gameplay scenes share this target, but each has its own visibility.")
            elif legacy:
                bound = by_name[SLOT_BINDINGS[label]]
                items.append(item(bound, len(items) + 1, inset_rect(rect, 10), visible=False, locked=False, crop=crops[bound["name"]]))
                elements.append(f"{bound['name']} (hidden): your existing {label.lower()} capture, reused from your collection with its original crop and fitted inside the frame. Turn on the eye to show it.")
            else:
                capture = source(slug, f"{name} / {label}", "window_capture", {"window": ""})
                items.append(item(capture, len(items) + 1, inset_rect(rect, 10), visible=False, locked=False))
                sources.append(capture)
                elements.append(f"{capture['name']} (hidden): open Properties, select a safe window for the {label.lower()} and turn on the eye. It fits inside its frame without stretching.")
        if avatar_rect is not None:
            host_item = item(host, len(items) + 1)
            host_item["pos"] = {"x": avatar_rect[0], "y": avatar_rect[1]}
            items.append(host_item)
            if gaming:
                x, y, w, h = avatar_rect
                elements.append(
                    "Facecam frame (shown, locked): a generic square frame; no camera is configured. "
                    "Add your Video Capture Device above the frame. In Edit Transform, use top-left alignment, "
                    f"position ({x + 8}, {y + 8}), Scale to outer bounds at {w - 16} x {h - 16}, and Crop to Bounding Box. "
                    "Mute the camera's audio if you already use a separate mic."
                )
            else:
                elements.append("Host art (shown, locked): the supplied KC portrait in a 1:1 square. Hide it when using a live avatar.")
        if legacy:
            for live in HOST_SOURCES:
                bound = by_name[live]
                items.append(live_host_item(bound, len(items) + 1, avatar_rect, crops[live]))
            elements.append("VTuberFeed / PNGTuber+ (hidden): your existing live sources cropped to 1:1. Show one and hide Host art. The original PNGTuber+ chroma key stays enabled.")
        elif not gaming:
            live = source(slug, "KC VTuber feed (optional)", "window_capture", {"window": VTUBER_WINDOW})
            if n == 1:
                sources.append(live)
            items.append(live_host_item(live, len(items) + 1, avatar_rect, crop=(0, 0, 168, 105)))
            elements.append("KC VTuber feed (hidden): choose the avatar window and show it instead of Host art. Scale to outer bounds and Crop to Bounding Box fill the square without stretching.")
        caption = "Live captures do not display this content. Configure and show your own sources in OBS."
        if rail:
            items.append(item(chat, len(items) + 1, chat_viewport(rail), visible=False))
            elements.append(f"{chat['name']} (hidden, locked, muted): one shared Browser Source. Follow Connect live chat, then turn on the eye in this scene. The square rail is part of the stage plate.")
            caption = "The OBS import keeps captures and chat hidden until configured and shown."
        preview = dest / f"{key}.webp"
        preview_image.convert("RGB").resize((1280, 720), Image.Resampling.LANCZOS).save(preview, quality=90, method=6)
        examples = scene_examples(dest, slug, pack, key, program, rail)
        src = source(slug, name, "scene", {"custom_size": False, "id_counter": len(items), "items": items})
        sources.append(src)
        order.append({"name": name})
        entries.append({
            "key": key, "name": name, "phase": phase, "how": how, "preview": preview, "elements": elements,
            "examples": examples, "caption": caption, "chat": rail is not None,
        })

    initial = order[0]["name"]
    collection = {
        "name": pack["name"], "current_scene": initial, "current_program_scene": initial,
        "scene_order": order, "sources": sources, "groups": [], **top_level, "version": 1,
    }
    template = json.dumps(collection, indent=2, ensure_ascii=True) + "\n"
    manual(dest / "manual.pdf", slug, pack, entries)
    launcher = (ROOT / "web" / "prepare.html").read_text(encoding="utf-8")
    payload = json.dumps(collection).replace("<", "\\u003c")
    prepare = launcher.replace("__PACK_PAYLOAD__", payload).replace("__PACK_SLUG__", slug)
    archive = out / f"{slug}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        def add(name, data):
            info = zipfile.ZipInfo(f"{slug}/{name}", (2026, 12, 16, 0, 0, 0))
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)

        add("Prepare.html", prepare)
        add("Prepare-Windows.ps1", (ROOT / "web" / "Prepare-Windows.ps1").read_bytes().replace(b"__PACK_SLUG__", slug.encode("ascii")))
        add("collection.template", template)
        add("manual.pdf", (dest / "manual.pdf").read_bytes())
        start_here = (ROOT / "web" / "START-HERE.txt").read_bytes()
        note = b""
        if gaming:
            note = b" To add a facecam, follow the transform instructions on the\nGameplay + Facecam page in the manual."
        if legacy:
            note = b" KardboardCode keeps its original window bindings and its music-widget\nsources with blank URLs: paste your own widget URL into each browser source."
        if b"\r\n" in start_here:
            note = note.replace(b"\n", b"\r\n")
        add("START-HERE.txt", start_here.replace(b"__PACK_NOTE__", note))
        _, accent, row = CHAT_STYLES[slug]
        for name in CHAT_FILES:
            content = widget_css(gaming) if name == "widget.css" else (CHAT / name).read_bytes()
            if name == "widget.html":
                face = html.escape(TYPE_FAMILIES[pack["typeface"]])
                content = (content.replace(b"__CHAT_ACCENT__", accent.encode()).replace(b"__CHAT_ROW__", row.encode())
                           .replace(b"__CHAT_FACE__", face.encode()))
            add(f"chat/{name}", content)
        if gaming:
            add("chat/OFL-Oxanium.txt", FONT_LICENSE.read_bytes())
        for path in sorted(assets.iterdir()):
            add(f"assets/{path.name}", path.read_bytes())


def gallery_entries(out, slug, pack):
    authored = [(key, name, phase, how, "new") for key, name, phase, _, how, *_ in pack["scenes"]]
    legacy = []
    if slug == "kardboard-code":
        snapshot, _, _ = load_legacy()
        for name in snapshot["scene_order"]:
            key, phase, how = describe_legacy(name)
            legacy.append((key, name, phase, how, "legacy"))
    dest = out / slug
    for key, name, phase, how, group in legacy + authored:
        rail = chat_rail(slug, key)
        base, examples = example_paths(dest, key, rail)
        yield {
            "key": key, "name": name, "phase": phase, "how": how, "group": group,
            "preview": dest / f"{key}.webp", "example_base": base, "examples": examples, "rail": rail,
        }


def build_gallery(out):
    e = html.escape
    packs = {slug: list(gallery_entries(out, slug, pack)) for slug, pack in PACKS.items()}

    def asset_url(path):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        return f"{path.relative_to(out).as_posix()}?v={digest}"

    def publish_text(name, text):
        (out / name).write_text(text, encoding="utf-8", newline="\n")

    (out / OXANIUM.name).write_bytes(OXANIUM.read_bytes())
    gallery_css = (ROOT / "web" / "gallery.css").read_text(encoding="utf-8")
    publish_text("gallery.css", gallery_css.replace("__OXANIUM__", asset_url(out / OXANIUM.name)))
    for name in ("chat-preview.css", "chat-preview.js"):
        publish_text(name, (ROOT / "web" / name).read_text(encoding="utf-8"))
    publish_text("chat-widget.css", widget_css(gaming=True).decode("utf-8").replace("\r\n", "\n"))
    publish_text("chat-widget.js", (CHAT / "widget.js").read_text(encoding="utf-8"))
    publish_text("chat-font-license.txt", FONT_LICENSE.read_text(encoding="utf-8"))
    scenes, groups = [], []
    for slug, entries in packs.items():
        _, accent, row = CHAT_STYLES[slug]
        face = TYPE_FAMILIES[PACKS[slug]["typeface"]]
        options = []
        for entry in entries:
            id_ = f"{slug}-{entry['key']}"
            rail = entry["rail"]
            style = ""
            if rail:
                x, y, w, h = chat_viewport(rail)
                style = (f"--rail-x:{x / W * 100:.4f}%;--rail-y:{y / H * 100:.4f}%;"
                         f"--rail-w:{w / W * 100:.4f}%;--rail-h:{h / H * 100:.4f}%;"
                         f"--chat-accent:{accent};--chat-row:{row};--chat-face:{face}")
            scenes.append({
                "id": id_, "name": entry["name"], "art": asset_url(entry["example_base"]), "style": style,
                "stills": {p: asset_url(path) for p, path in entry["examples"].items()},
            })
            options.append(f'<option value="{id_}">{e(entry["name"])}</option>')
        groups.append(f'<optgroup label="{e(PACKS[slug]["name"])}">{"".join(options)}</optgroup>')
    default = next(scene for scene in scenes if scene["id"] == "gaming-gameplay-chat")
    data = json.dumps({"default": default["id"], "scenes": scenes, "messages": CHAT_EXAMPLES}).replace("<", "\\u003c")
    demo = (ROOT / "web" / "chat-preview.html").read_text(encoding="utf-8")
    demo = (demo.replace("<!-- SCENE OPTIONS -->", "\n".join(groups)).replace("__SCENE_DATA__", data)
            .replace("__STAGE_NAME__", e(default["name"])).replace("__STAGE_ART__", e(default["art"]))
            .replace("__STAGE_STYLE__", e(default["style"])))
    for name in ("gallery.css", "chat-preview.css", "chat-preview.js", "chat-widget.css", "chat-widget.js"):
        demo = demo.replace(f'"{name}"', f'"{asset_url(out / name)}"')
    publish_text("chat-preview.html", demo)
    examples_url = asset_url(out / "chat-preview.html")

    collection_template = (ROOT / "web" / "collection.html").read_text(encoding="utf-8")
    collection_cards = []
    for slug, entries in packs.items():
        pack = PACKS[slug]
        archive = out / f"{slug}.zip"
        checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
        weight = 650 if pack["typeface"] == "gaming" else 400
        collection_style = (f"--collection-font: {TYPE_FAMILIES[pack['typeface']]}; "
                            f"--collection-accent: {CHAT_STYLES[slug][1]}; --collection-title-weight: {weight}")
        meta = f"1080P / {len(entries)} SCENES / {len(CHAT_TOPS[slug])} CHAT READY"
        has_legacy = any(entry["group"] == "legacy" for entry in entries)
        scene_heading = "h4" if has_legacy else "h3"
        groups = []
        for group, heading in (("new", pack["new_heading"]), ("legacy", "Your earlier layouts with square VTuber views")):
            members = [(n, entry) for n, entry in enumerate(entries, 1) if entry["group"] == group]
            if not members:
                continue
            cards = []
            for n, entry in members:
                preview_url = "../" + asset_url(entry["examples"]["twitch"])
                examples = [
                    f'<a href="../{e(examples_url + "&" + example_query(slug, entry["key"], platform))}">{label}</a>'
                    for platform, label in (("twitch", "Twitch example"), ("youtube", "YouTube example"))
                ]
                examples.append(f'<a href="../{asset_url(entry["preview"])}">Import state</a>')
                cards.append(
                    f'<article id="{slug}-{entry["key"]}"><a href="{preview_url}">'
                    f'<img src="{preview_url}" width="1280" height="720" loading="lazy" alt="{e(entry["name"])} with fictional program content"></a>'
                    f'<div><p class="eyebrow">{n:02d} / {e(entry["phase"])}'
                    f'{" / CHAT READY" if entry["rail"] else ""}</p><{scene_heading}>{e(entry["name"])}</{scene_heading}>'
                    f'<p>{e(entry["how"])}</p>'
                    f'<p class="actions">{"".join(examples)}</p></div></article>'
                )
            group_title = f'<h3 class="group">{e(heading)}</h3>' if has_legacy else ""
            groups.append(group_title + f'<div class="grid">{"".join(cards)}</div>')
        swatches = "".join(f'<span style="--swatch:{e(color)}">{e(color)}</span>' for color in pack["colors"])
        page = (collection_template.replace("__PACK__", e(pack["name"]))
                .replace("__SUMMARY__", e(pack["summary"])).replace("__SLUG__", slug)
                .replace("__TAGLINE__", e(pack["tagline"]))
                .replace("__PACK_STYLE__", e(collection_style)).replace("__META__", meta)
                .replace("__CSS__", "../" + asset_url(out / "gallery.css"))
                .replace("__ZIP__", "../" + asset_url(archive))
                .replace("__MANUAL__", "../" + asset_url(out / slug / "manual.pdf"))
                .replace("__CHECKSUM__", checksum).replace("__SWATCHES__", swatches)
                .replace("<!-- SCENES -->", "\n".join(groups)))
        page_path = out / slug / "index.html"
        publish_text(f"{slug}/index.html", page)
        cover = next(entry for entry in entries if entry["key"] == pack["cover"])
        collection_cards.append(
            f'<a class="collection-card" id="{slug}" href="{asset_url(page_path)}" style="{e(collection_style)}">'
            f'<img src="{asset_url(cover["examples"]["twitch"])}" width="1280" height="720" alt="">'
            f'<div><p class="eyebrow">{meta}</p><h3>{e(pack["name"])}</h3><p>{e(pack["tagline"])}</p>'
            f'<span class="collection-cta">View scenes <span aria-hidden="true">&rarr;</span></span></div></a>'
        )
    if (out / "arc" / "01-youtube.webp").is_file():
        # Published Arc screenshots are separate from the downloadable collection build.
        from tools.build_arc_preview_site import build as build_arc_previews
        collection_cards.extend(build_arc_previews(out))
    template = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    index = template.replace("<!-- PACKS -->", "\n".join(collection_cards))
    index = index.replace('"gallery.css"', f'"{asset_url(out / "gallery.css")}"')
    publish_text("index.html", index.replace("__CHAT_PREVIEW__", examples_url))
    background(PACKS["certz-desk"]["theme"], (1440, 810)).convert("RGB").save(out / "hero.webp", quality=88, method=6)
    (out / ".nojekyll").touch()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "docs")
    parser.add_argument("--gallery-only", action="store_true", help="Update the site using the packs and images already in --out.")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if not args.gallery_only:
        with tempfile.TemporaryDirectory(prefix="obs-gallery-") as directory:
            for slug, pack in PACKS.items():
                build_pack(args.out, slug, pack, Path(directory))
    build_gallery(args.out)
