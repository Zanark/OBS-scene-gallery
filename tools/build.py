"""Build OBS packs, illustrated manuals and a no-server static gallery."""

import argparse
import copy
import hashlib
import html
import json
import os
from pathlib import Path
import random
import re
import sys
import tempfile
import uuid
import zipfile

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from Streaming.catalog import GAME_CAPTURE_NAME, GAME_CAPTURE_SETTINGS, LEGACY_NOTES, PACKS, SLOT_BINDINGS, geometry
from tools.gaming_art import ART_LABELS, illustration

ASSET_PREFIX = "__GALLERY_ASSETS__/"
W, H = 1920, 1080
FONTS = Path(os.environ.get("WINDIR", "C:\\Windows")) / "Fonts"
LEGACY = ROOT / "legacy" / "kardboard-code.json"
STREAM_SUFFIX = " · Stream layout"
VTUBER_WINDOW = "KardboardCode Camera Preview:Main HighGUI class:python.exe"


def font(size, face="segoeui.ttf"):
    return ImageFont.truetype(str(FONTS / face), max(8, int(size)))


def uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"https://zanark.github.io/OBS-scene-gallery/{name}"))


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
    key, name, phase, hook, _, slots, mode = scene
    T = pack["theme"]
    img = bg.copy()
    title = name.removeprefix("Workshop ")
    if slots:
        glass(img, (28, 24, 1892, 100), T)
        d = ImageDraw.Draw(img)
        d.text((58, 62), title, font=font(40, "segoeuib.ttf"), fill=T["text"], anchor="lm")
        px = 58 + d.textlength(title, font=font(40, "segoeuib.ttf")) + 24
        pw = d.textlength(phase, font=font(19, "segoeuib.ttf")) + 32
        d.rounded_rectangle((px, 44, px + pw, 80), 18, fill=T["accent"])
        d.text((px + pw / 2, 62), phase, font=font(19, "segoeuib.ttf"), fill=T["pill_text"], anchor="mm")
        if len(slots) == 2:
            d.text((px + pw + 24, 62), hook, font=font(24), fill=T["muted"], anchor="lm")
        d.text((1862, 62), f'{pack["brand"]}   {number:02d} / {total:02d}', font=font(21, "segoeuib.ttf"), fill=T["muted"], anchor="rm")
        for label, rect in zip(slots, rects):
            glass(img, box_of(rect), T)
            x, y, w, h = rect
            d = ImageDraw.Draw(img)
            d.text((x + w / 2, y + h / 2 - 18), label, font=font(40, "segoeuib.ttf"), fill=T["muted"], anchor="mm")
            d.text((x + w / 2, y + h / 2 + 30), "Window capture  /  choose a window in OBS", font=font(22), fill=T["muted"], anchor="mm")
        if len(slots) == 1:
            rail = (1532, 124, 1892, 576)
            glass(img, rail, T)
            d = ImageDraw.Draw(img)
            d.text((1560, 160), phase, font=font(20, "segoeuib.ttf"), fill=T["accent"])
            y = 200
            for line in wrap_lines(d, hook, font(32, "segoeuib.ttf"), 304):
                d.text((1560, y), line, font=font(32, "segoeuib.ttf"), fill=T["text"])
                y += 42
            if key == "route-map":
                for idx, label in enumerate(("01  SELECT", "02  STUDY", "03  PRACTICE", "04  VERIFY")):
                    top = y + 24 + idx * 62
                    d.rounded_rectangle((1560, top, 1864, top + 48), 14, outline=T["accent"], width=2)
                    d.text((1580, top + 24), label, font=font(22, "segoeuib.ttf"), fill=T["text"], anchor="lm")
            if key == "badge-vault":
                for idx in range(5):
                    cx, cy = 1590 + idx * 62, y + 70
                    d.polygon([(cx, cy - 26), (cx + 26, cy), (cx, cy + 26), (cx - 26, cy)], outline=T["accent"], width=3)
                    d.polygon([(cx, cy - 10), (cx + 10, cy), (cx, cy + 10), (cx - 10, cy)], fill=T["accent"])
    else:
        glass(img, (28, 28, 1096, 1052), T)
        d = ImageDraw.Draw(img)
        d.text((88, 104), f'{pack["brand"]}   /   {phase}', font=font(28, "segoeuib.ttf"), fill=T["accent"])
        y = 300
        for line in wrap_lines(d, title, font(128, "georgiab.ttf"), 940):
            d.text((82, y), line, font=font(128, "georgiab.ttf"), fill=T["text"])
            y += 150
        for line in wrap_lines(d, hook, font(46), 940):
            d.text((88, y + 20), line, font=font(46), fill=T["text"])
            y += 60
        d.rounded_rectangle((88, y + 70, 300, y + 76), 3, fill=T["accent"])
        d.text((88, y + 104), pack["tagline"], font=font(30), fill=T["muted"])
        d.text((88, 992), f"{number:02d} / {total:02d}", font=font(24, "segoeuib.ttf"), fill=T["muted"], anchor="lm")
    glass(img, box_of(avatar_rect), T)
    return img


def render_host(plate, pack, avatar_rect, mode):
    """Avatar card cut from the finished plate, so it stays readable when placed over a capture."""
    x, y, w, h = avatar_rect
    card = plate.crop(box_of(avatar_rect))
    inset = 10 if w < 300 else 18
    iw, ih = w - 2 * inset, h - 2 * inset
    pic = Image.open(ROOT / "art" / ("avatar.png" if mode == "avatar" else f"{mode}.jpg")).convert("RGBA")
    if mode == "portrait":
        pic = ImageOps.fit(pic, (iw, ih), Image.Resampling.LANCZOS)
        card.alpha_composite(pic, (inset, inset))
    else:
        pic.thumbnail((iw, ih), Image.Resampling.LANCZOS)
        if mode == "poses":
            card.alpha_composite(pic, ((w - pic.width) // 2, (h - pic.height) // 2))
        else:
            card.alpha_composite(pic, ((w - pic.width) // 2, h - inset - pic.height))
    return card


def render_gameplay(bg, pack, scene):
    img = bg.copy()
    theme = pack["theme"]
    draw = ImageDraw.Draw(img)
    draw.text((W // 2, 426), pack["brand"], font=font(24, "segoeuib.ttf"), fill=theme["accent"], anchor="mm")
    draw.text((W // 2, 520), scene[1], font=font(84, "georgiab.ttf"), fill=theme["text"], anchor="mm")
    draw.text((W // 2, 620), "Select your game in OBS and turn on Game Capture.", font=font(30), fill=theme["muted"], anchor="mm")
    return img


def render_gaming_hold(bg, pack, scene, number, total):
    _, name, phase, hook, _, _, motif = scene
    theme = pack["theme"]
    img = bg.copy()
    glass(img, (28, 28, 1096, 1052), theme)
    glass(img, (1120, 28, 1892, 1052), theme)
    d = ImageDraw.Draw(img)
    d.rectangle((76, 80, 84, 119), fill=theme["accent"])
    d.text((106, 100), f'{pack["brand"]}  /  {phase}', font=font(24, "segoeuib.ttf"), fill=theme["accent"], anchor="lm")
    y = 316
    for line in wrap_lines(d, name, font(116, "georgiab.ttf"), 940):
        d.text((75, y), line, font=font(116, "georgiab.ttf"), fill=theme["text"])
        y += 132
    for line in wrap_lines(d, hook, font(42), 930):
        d.text((80, y + 38), line, font=font(42), fill=theme["muted"])
        y += 58
    d.line((80, 938, 1040, 938), fill=theme["rim"], width=2)
    d.text((80, 984), f"{number:02d} / {total:02d}", font=font(22, "segoeuib.ttf"), fill=theme["muted"], anchor="lm")
    label, chapter = ART_LABELS[motif]
    d.text((1186, 100), "ARCADE COLLECTION", font=font(22, "segoeuib.ttf"), fill=theme["muted"], anchor="lm")
    img.alpha_composite(illustration(motif), (1186, 220))
    d.text((1186, 970), label, font=font(30, "segoeuib.ttf"), fill=theme["text"], anchor="lm")
    d.text((1826, 970), chapter, font=font(21), fill=theme["accent"], anchor="rm")
    return img


def render_camera_frame(rect, theme):
    _, _, w, h = rect
    img = background(theme, (w, h))
    glass(img, (0, 0, w, h), theme, blur=10)
    d = ImageDraw.Draw(img)
    d.rectangle((8, 8, w - 9, h - 29), fill=theme["base"][0], outline=theme["base"][1], width=1)
    cx, cy = w // 2, (h - 20) // 2
    d.rectangle((cx - 23, cy - 13, cx + 9, cy + 10), outline=theme["accent"], width=2)
    d.line([(cx + 9, cy - 7), (cx + 22, cy - 13), (cx + 22, cy + 11), (cx + 9, cy + 5)], fill=theme["accent"], width=2)
    d.text((14, h - 14), "FACECAM  /  OPTIONAL", font=font(15, "segoeuib.ttf"), fill=theme["muted"], anchor="lm")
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


def legacy_preview(pack, scene, lookup, assets):
    """Draw the imported layout. Window contents are labelled stand-ins, not screenshots."""
    dark, panel, gold, mint, cream = pack["colors"]
    stream_layout = scene["name"].endswith(STREAM_SUFFIX)
    canvas_image = Image.new("RGB", (W, H), "black")
    d = ImageDraw.Draw(canvas_image)
    avatar = Image.open(ROOT / "art" / "avatar.png").convert("RGBA")
    for it in scene["settings"]["items"]:
        if not it["visible"]:
            continue
        src = lookup[it["source_uuid"]]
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
        elif kind == "browser_source":
            d.rounded_rectangle(box, 18, fill=dark, outline=gold, width=4)
            cx, cy = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
            d.text((cx, cy - 22), "MUSIC WIDGET", font=font(34, "segoeuib.ttf"), fill=gold, anchor="mm")
            d.text((cx, cy + 24), "paste your widget URL", font=font(24), fill=cream, anchor="mm")
        elif src["name"] in ("VTuberFeed", "PNGTuber+"):
            fitted = avatar.copy()
            fitted.thumbnail((max(1, int(w)), max(1, int(h))), Image.Resampling.LANCZOS)
            canvas_image.paste(fitted, (int(x + (w - fitted.width) / 2), int(y + h - fitted.height)), fitted)
        else:
            d.rectangle(box, fill=dark, outline=cream, width=3)
            exe = src["settings"].get("window", "").rsplit(":", 1)[-1] or "window"
            cx = (max(box[0], 0) + min(box[2], W)) // 2
            cy = (max(box[1], 0) + min(box[3], H)) // 2
            d.text((cx, cy - 22), src["name"], font=font(38, "segoeuib.ttf"), fill=cream, anchor="mm")
            d.text((cx, cy + 24), f"window capture  /  {exe}", font=font(24), fill=gold, anchor="mm")
    d.rounded_rectangle((1290, 1018, 1900, 1066), 10, fill=dark)
    d.text((1595, 1042), "YOUR COLLECTION  /  LAYOUT PREVIEW", font=font(22, "segoeuib.ttf"), fill=mint, anchor="mm")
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
        desc = "your KC camera VTuber preview window (python.exe)."
    elif src["name"] == "PNGTuber+":
        desc = "PNGTuber+ window, with your original Chroma Key filter."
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


def manual(path, pack, entries):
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

    page("OBS Field Manual", "EDITION 01", "field-manual")
    pdf.drawImage(str(entries[0]["preview"]), 160, 383, 400, 225)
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
    if y - 26 - (rows - 1) * 15 < 46:
        raise ValueError(f"contents overflow: {pack['name']}")
    pdf.showPage()

    for idx, entry in enumerate(entries, 1):
        page(entry["name"], f"{idx:02d} / {entry['phase']}", entry["key"])
        pdf.drawImage(str(entry["preview"]), 72, 299, 576, 324)
        y = wrapped(pdf, entry["caption"], 40, 282, 640, 9.5, step=13)
        y = wrapped(pdf, entry["how"], 40, y - 2, 640, 13, "Times-Bold", 16)
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(40, y - 2, "Scene items, bottom to top:")
        y -= 16
        for line in entry["elements"]:
            y = wrapped(pdf, "- " + line, 40, y, 640, 9.5, step=12.5) - 2
        if y < 44:
            raise ValueError(f"manual copy overflows: {entry['name']}")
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
        draw.text((110, 420), "Starting soon", font=font(110, "georgiab.ttf"), fill=pack["theme"]["text"], anchor="lm")
        draw.text((116, 540), pack["tagline"], font=font(36), fill=pack["theme"]["muted"], anchor="lm")
        stand_in.convert("RGB").save(assets / "legacy-starting-soon.jpg", quality=90, optimize=True)
        sources.extend(copy.deepcopy(snapshot["sources"]))
        lookup = {s["uuid"]: s for s in sources}
        total += len(snapshot["scene_order"])
        for name in snapshot["scene_order"]:
            scene = by_name[name]
            key = "legacy-" + slugify(name.replace(STREAM_SUFFIX, " stream"))
            preview = dest / f"{key}.webp"
            legacy_preview(pack, scene, lookup, assets).resize((1280, 720), Image.Resampling.LANCZOS).save(preview, quality=88, method=6)
            base = name.replace(STREAM_SUFFIX, "")
            stream_layout = name.endswith(STREAM_SUFFIX)
            how = LEGACY_NOTES["stream" if stream_layout else base].format(scene=base)
            order.append({"name": name})
            entries.append({
                "key": key, "name": name, "phase": "STREAM LAYOUT" if stream_layout else "YOUR COLLECTION",
                "how": how, "preview": preview, "group": "legacy",
                "caption": "Imported from your KardboardCode collection with its original sources, crops and window bindings. Preview is a layout drawing: windows are labelled stand-ins and assume full-screen windows.",
                "elements": [legacy_element(it, lookup[it["source_uuid"]]) for it in scene["settings"]["items"]],
            })

    for n, scene in enumerate(pack["scenes"], 1):
        key, name, phase, hook, how, slots, mode = scene
        rects, avatar_rect = geometry(slug, key, slots)
        gameplay = gaming and bool(slots)
        if gameplay:
            plate_image = render_gameplay(bg, pack, scene)
        elif gaming:
            plate_image = render_gaming_hold(bg, pack, scene, n, len(pack["scenes"]))
        else:
            plate_image = render_plate(pack, bg, scene, n, len(pack["scenes"]), rects, avatar_rect)
        plate = assets / f"{key}-stage.jpg"
        plate_image.convert("RGB").save(plate, quality=92, optimize=True)
        preview_image = plate_image.copy()
        stage = source(slug, f"{name} / Stage plate", "image_source", {"file": ASSET_PREFIX + plate.name})
        items = [item(stage, 1)]
        sources.append(stage)
        if avatar_rect is not None:
            if gaming:
                card = render_camera_frame(avatar_rect, pack["theme"])
                card_name, suffix = "Facecam frame", "frame"
            else:
                card = render_host(plate_image, pack, avatar_rect, mode)
                card_name, suffix = "Host art", "host"
            card_file = assets / f"{key}-{suffix}.png"
            card.save(card_file, optimize=True)
            preview_image.alpha_composite(card, avatar_rect[:2])
            host = source(slug, f"{name} / {card_name}", "image_source", {"file": ASSET_PREFIX + card_file.name})
            sources.append(host)
        elements = [
            "Stage plate (shown, locked): gradient background, title strip, frosted panels and placeholder labels in one image. Unlock only to move or replace it."
            + {"route-map": " The four route markers are a pacing guide, not live progress.",
               "badge-vault": " The gold diamonds are decorative, not earned badges."}.get(key, ""),
        ]
        if gameplay:
            elements[0] = "Stage plate (shown, locked): the fallback artwork beneath the game. A 16:9 capture covers the whole plate."
        elif gaming:
            label, _ = ART_LABELS[mode]
            elements[0] = f"Stage plate (shown, locked): the holding message and original {label.lower()} illustration are baked into the artwork. No device or live video is used."
        for label, rect in zip(slots, rects):
            if gameplay:
                items.append(item(game, len(items) + 1, rect, visible=False, locked=False))
                elements.append(f"{GAME_CAPTURE_NAME} (hidden): start the game, pick its window in Properties, and turn on the eye. Both gameplay scenes share this target, but each has its own visibility.")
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
                    "Add your Video Capture Device above the frame. In Edit Transform, set top-left alignment, "
                    f"position ({x + 8}, {y + 8}) and Scale to inner bounds at {w - 16} x {h - 36}. "
                    "Mute the camera's audio if you already use a separate mic."
                )
            else:
                host_kind = "a static transparent seated avatar" if mode == "avatar" else "a static character portrait" if mode == "portrait" else "a static lineup of character poses"
                elements.append(f"Host art (shown, locked, above the captures): {host_kind} on its own frosted card. Change Image properties to replace it; hide it when using a live avatar.")
        if legacy:
            for live in ("VTuberFeed", "PNGTuber+"):
                bound = by_name[live]
                items.append(item(bound, len(items) + 1, inset_rect(avatar_rect, 8), visible=False, locked=False, crop=crops[live]))
            elements.append("VTuberFeed / PNGTuber+ (hidden): your KC camera VTuber window, or PNGTuber+ with its original chroma key. Show one and hide Host art.")
        elif not gaming:
            live = source(slug, "KC VTuber feed (optional)", "window_capture", {"window": VTUBER_WINDOW})
            if n == 1:
                sources.append(live)
            items.append(item(live, len(items) + 1, inset_rect(avatar_rect, 8), visible=False, locked=False, crop=(0, 0, 168, 105)))
            elements.append("KC VTuber feed (hidden): pre-bound to the KardboardCode Camera Preview window. Show it and hide Host art; on other setups pick your own avatar window.")
        preview = dest / f"{key}.webp"
        preview_image.convert("RGB").resize((1280, 720), Image.Resampling.LANCZOS).save(preview, quality=90, method=6)
        src = source(slug, name, "scene", {"custom_size": False, "id_counter": len(items), "items": items})
        sources.append(src)
        order.append({"name": name})
        entries.append({
            "key": key, "name": name, "phase": phase, "how": how, "preview": preview, "elements": elements,
            "group": "new", "caption": "Preview shows the imported default: no live capture is enabled.",
        })

    initial = order[0]["name"]
    collection = {
        "name": pack["name"], "current_scene": initial, "current_program_scene": initial,
        "scene_order": order, "sources": sources, "groups": [], **top_level, "version": 1,
    }
    template = json.dumps(collection, indent=2, ensure_ascii=True) + "\n"
    manual(dest / "manual.pdf", pack, entries)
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
        note = (
            b" To add a facecam, follow the transform instructions on the\nGameplay + Facecam page in the manual."
            if gaming else
            b" KardboardCode keeps its original window bindings and its music-widget\nsources with blank URLs: paste your own widget URL into each browser source."
        )
        if b"\r\n" in start_here:
            note = note.replace(b"\n", b"\r\n")
        add("START-HERE.txt", start_here.replace(b"__PACK_NOTE__", note))
        for path in sorted(assets.iterdir()):
            add(f"assets/{path.name}", path.read_bytes())
    return entries, hashlib.sha256(archive.read_bytes()).hexdigest()


def build_gallery(out, packs):
    e = html.escape

    def asset_url(path):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        return f"{path.relative_to(out).as_posix()}?v={digest}"

    sections = []
    for slug, (entries, checksum) in packs.items():
        pack = PACKS[slug]
        groups = []
        for group, heading in (("legacy", "Your existing collection, imported intact"), ("new", pack["new_heading"])):
            members = [(n, entry) for n, entry in enumerate(entries, 1) if entry["group"] == group]
            if not members:
                continue
            cards = []
            for n, entry in members:
                preview_url = asset_url(entry["preview"])
                cards.append(
                    f'<article id="{slug}-{entry["key"]}"><a href="{preview_url}">'
                    f'<img src="{preview_url}" width="1280" height="720" loading="lazy" alt="{e(entry["name"])} OBS scene preview"></a>'
                    f'<div><p class="eyebrow">{n:02d} / {e(entry["phase"])}</p><h3>{e(entry["name"])}</h3><p>{e(entry["how"])}</p></div></article>'
                )
            groups.append(f'<h3 class="group">{e(heading)}</h3><div class="grid">{"".join(cards)}</div>')
        swatches = "".join(f'<span style="--swatch:{e(color)}">{e(color)}</span>' for color in pack["colors"])
        sections.append(
            f'<section class="collection" id="{slug}" aria-labelledby="{slug}-title"><header>'
            f'<p class="eyebrow">1080P / {len(entries)} SCENES / WINDOWS OBS</p>'
            f'<h2 id="{slug}-title">{e(pack["name"])}</h2><p>{e(pack["tagline"])}</p><p>{e(pack["summary"])}</p>'
            f'<div class="actions"><a class="download" href="{slug}.zip?v={checksum[:16]}" download>Download OBS pack</a>'
            f'<a href="{asset_url(out / slug / "manual.pdf")}">Illustrated PDF manual</a></div>'
            f'<div class="swatches" aria-label="Color palette">{swatches}</div>'
            f'<details><summary>ZIP checksum</summary><code>{checksum}</code></details></header>'
            + "".join(groups) + '</section>'
        )
    template = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    (out / "index.html").write_text(template.replace("<!-- PACKS -->", "\n".join(sections)), encoding="utf-8")
    for name in ("gallery.css", "chat-preview.html", "chat-preview.css", "chat-preview.js"):
        (out / name).write_bytes((ROOT / "web" / name).read_bytes())
    background(PACKS["certz-desk"]["theme"], (1440, 810)).convert("RGB").save(out / "hero.webp", quality=88, method=6)
    (out / ".nojekyll").touch()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "docs")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="obs-gallery-") as directory:
        scratch = Path(directory)
        build_gallery(args.out, {slug: build_pack(args.out, slug, pack, scratch) for slug, pack in PACKS.items()})
