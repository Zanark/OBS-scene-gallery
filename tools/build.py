"""Build OBS packs, illustrated manuals and a no-server static gallery."""

import argparse
import copy
import hashlib
import html
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import uuid
import zipfile

from PIL import Image, ImageDraw, ImageFont, ImageOps
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from catalog import LEGACY_NOTES, PACKS, SLOT_BINDINGS, geometry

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


def draw_frame(pack, scene, number, total, rects, avatar_rect):
    key, name, phase, hook, _, slots, mode = scene
    dark, panel, gold, mint, cream = pack["colors"]
    art = Image.open(ROOT / "art" / f'{pack["art"]}.jpg').convert("RGB")
    art = Image.blend(art, Image.new("RGB", art.size, dark), .54 if slots else .32)
    d = ImageDraw.Draw(art)
    d.line((80, 66, 1840, 66), fill=gold, width=2)
    d.text((80, 83), f'{pack["brand"]}  /  {phase}', font=font(29, "segoeuib.ttf"), fill=gold)
    d.text((1840, 85), f"{number:02d} / {total:02d}", font=font(27), fill=gold, anchor="ra")
    title = name.removeprefix("Workshop ")
    if slots:
        d.text((76, 110), title, font=font(72, "georgia.ttf"), fill=cream)
        if key == "route-map":
            for idx, label in enumerate(("01 / SELECT", "02 / STUDY", "03 / PRACTICE", "04 / VERIFY")):
                x = 80 + 300 * idx
                d.rounded_rectangle((x, 217, x + 280, 278), radius=9, fill=dark, outline=gold, width=2)
                d.text((x + 20, 230), label, font=font(25, "segoeuib.ttf"), fill=cream)
        if key == "badge-vault":
            for offset in range(0, 630, 106):
                y = 247 + offset
                d.polygon([(143, y), (179, y + 34), (143, y + 68), (107, y + 34)], outline=gold, width=2)
                d.polygon([(143, y + 21), (158, y + 34), (143, y + 47), (128, y + 34)], fill=mint)
        for label, (x, y, w, h) in zip(slots, rects):
            d.rounded_rectangle((x - 3, y - 3, x + w + 3, y + h + 3), 8, fill=panel, outline=mint, width=2)
            for gy in range(y + 26, y + h - 15, 30):
                for gx in range(x + 24, x + w - 15, 30):
                    d.point((gx, gy), fill=mint)
            d.rectangle((x + 25, y + 22, x + 250, y + 57), fill=dark)
            d.text((x + 36, y + 27), "LIVE INPUT SLOT", font=font(19, "segoeuib.ttf"), fill=mint)
            d.text((x + w // 2, y + h // 2), label, font=font(37, "segoeuib.ttf"), fill=cream, anchor="mm")
            d.text((x + w // 2, y + h // 2 + 47), "Choose a window in OBS", font=font(23), fill=gold, anchor="mm")
        x, y, w, h = avatar_rect
        if w > 200:
            d.rounded_rectangle((x, y, x + w, y + h), 16, fill=dark, outline=gold, width=2)
            d.text((x + w // 2, y - 23), "HOST", font=font(23, "segoeuib.ttf"), fill=gold, anchor="ms")
    else:
        for radius in (115, 150, 200):
            d.arc((90 - radius, 360 - radius, 90 + radius, 360 + radius), 280, 65, fill=gold, width=2)
        d.text((115, 317), title, font=font(112, "georgia.ttf"), fill=cream)
        d.text((124, 478), hook, font=font(39), fill=cream)
        d.line((125, 581, 340, 581), fill=mint, width=5)
        d.text((125, 618), pack["tagline"], font=font(29), fill=gold)
    d.line((80, 1008, 1840, 1008), fill=gold, width=2)
    d.text((80, 1026), hook if slots else "OBS SCENE GALLERY", font=font(26), fill=cream)
    d.text((1840, 1026), "1920 x 1080   /   STREAM COLLECTION", font=font(20), fill=mint, anchor="ra")
    return art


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
            d.rectangle(box, fill=panel, outline=mint, width=3)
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
    total = len(pack["scenes"])

    if legacy:
        snapshot, by_name, crops = load_legacy()
        top_level.update(copy.deepcopy(snapshot["collection"]))
        with Image.open(ROOT / "art" / "workshop.jpg") as workshop:
            stand_in = ImageOps.fit(workshop.convert("RGB"), (1672, 941), Image.Resampling.LANCZOS)
        ImageDraw.Draw(stand_in).text((70, 820), "STARTING SOON", font=font(76, "georgiab.ttf"), fill=pack["colors"][4])
        stand_in.save(assets / "legacy-starting-soon.jpg", quality=90, optimize=True)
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
        frame = draw_frame(pack, scene, n, len(pack["scenes"]), rects, avatar_rect)
        plate = assets / f"{key}-stage.jpg"
        frame.save(plate, quality=91, optimize=True)
        pic = ROOT / "art" / ("avatar.png" if mode == "avatar" else f"{mode}.jpg")
        image = Image.open(pic).convert("RGBA")
        x, y, w, h = avatar_rect
        if mode == "portrait":
            image = ImageOps.fit(image, (w, h), Image.Resampling.LANCZOS)
        else:
            image.thumbnail((w, h), Image.Resampling.LANCZOS)
        x += (w - image.width) // 2
        y += (h - image.height) // 2
        host_file = assets / f"{key}-host.png"
        image.save(host_file, optimize=True)
        with Image.open(plate) as plate_image:
            frame = plate_image.convert("RGB")
        frame.paste(image, (x, y), image)
        preview = dest / f"{key}.webp"
        frame.resize((1280, 720), Image.Resampling.LANCZOS).save(preview, quality=88, method=6)
        stage = source(slug, f"{name} / Stage plate", "image_source", {"file": ASSET_PREFIX + plate.name})
        host = source(slug, f"{name} / Host art", "image_source", {"file": ASSET_PREFIX + host_file.name})
        items = [item(stage, 1), item(host, 2)]
        items[1]["pos"] = {"x": x, "y": y}
        sources.extend((stage, host))
        host_kind = "a static transparent seated avatar" if mode == "avatar" else "a static character portrait" if mode == "portrait" else "a static lineup of character poses"
        elements = [
            "Stage plate (shown, locked): background, title, labels, frame outlines and placeholder cues in one image. Unlock only to move or replace it."
            + {"route-map": " The four route markers are a pacing guide, not live progress.",
               "badge-vault": " The brass diamonds are decorative, not earned badges."}.get(key, ""),
            f"Host art (shown, locked): {host_kind}. Change Image properties to replace it; hide it when using a live avatar.",
        ]
        for label, rect in zip(slots, rects):
            if legacy:
                bound = by_name[SLOT_BINDINGS[label]]
                items.append(item(bound, len(items) + 1, rect, visible=False, locked=False, crop=crops[bound["name"]]))
                elements.append(f"{bound['name']} (hidden): your existing {label.lower()} capture, reused from your collection with its original crop and fitted inside the frame. Turn on the eye to show it.")
            else:
                capture = source(slug, f"{name} / {label}", "window_capture", {"window": ""})
                items.append(item(capture, len(items) + 1, rect, visible=False, locked=False))
                sources.append(capture)
                elements.append(f"{capture['name']} (hidden): open Properties, select a safe window for the {label.lower()} and turn on the eye. It fits inside its frame without stretching.")
        if legacy:
            for live in ("VTuberFeed", "PNGTuber+"):
                bound = by_name[live]
                items.append(item(bound, len(items) + 1, avatar_rect, visible=False, locked=False, crop=crops[live]))
            elements.append("VTuberFeed / PNGTuber+ (hidden): your KC camera VTuber window, or PNGTuber+ with its original chroma key. Show one and hide Host art.")
        else:
            live = source(slug, "KC VTuber feed (optional)", "window_capture", {"window": VTUBER_WINDOW})
            if n == 1:
                sources.append(live)
            items.append(item(live, len(items) + 1, avatar_rect, visible=False, locked=False, crop=(0, 0, 168, 105)))
            elements.append("KC VTuber feed (hidden): pre-bound to the KardboardCode Camera Preview window. Show it and hide Host art; on other setups pick your own avatar window.")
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
        add("Prepare-Windows.ps1", (ROOT / "web" / "Prepare-Windows.ps1").read_bytes())
        add("collection.template", template)
        add("manual.pdf", (dest / "manual.pdf").read_bytes())
        add("START-HERE.txt", (ROOT / "web" / "START-HERE.txt").read_bytes())
        for path in sorted(assets.iterdir()):
            add(f"assets/{path.name}", path.read_bytes())
    return entries, hashlib.sha256(archive.read_bytes()).hexdigest()


def build_gallery(out, packs):
    e = html.escape
    sections = []
    for slug, (entries, checksum) in packs.items():
        pack = PACKS[slug]
        groups = []
        for group, heading in (("legacy", "Your existing collection, imported intact"), ("new", pack["new_heading"])):
            members = [(n, entry) for n, entry in enumerate(entries, 1) if entry["group"] == group]
            if not members:
                continue
            cards = "".join(
                f'<article id="{slug}-{entry["key"]}"><a href="{slug}/{entry["key"]}.webp">'
                f'<img src="{slug}/{entry["key"]}.webp" width="1280" height="720" loading="lazy" alt="{e(entry["name"])} OBS scene preview"></a>'
                f'<div><p class="eyebrow">{n:02d} / {e(entry["phase"])}</p><h3>{e(entry["name"])}</h3><p>{e(entry["how"])}</p></div></article>'
                for n, entry in members
            )
            groups.append(f'<h3 class="group">{e(heading)}</h3><div class="grid">{cards}</div>')
        swatches = "".join(f'<span style="--swatch:{e(color)}">{e(color)}</span>' for color in pack["colors"])
        sections.append(
            f'<section class="collection" id="{slug}" aria-labelledby="{slug}-title"><header>'
            f'<p class="eyebrow">1080P / {len(entries)} SCENES / WINDOWS OBS</p>'
            f'<h2 id="{slug}-title">{e(pack["name"])}</h2><p>{e(pack["tagline"])}</p><p>{e(pack["summary"])}</p>'
            f'<div class="actions"><a class="download" href="{slug}.zip" download>Download OBS pack</a>'
            f'<a href="{slug}/manual.pdf">Illustrated PDF manual</a></div>'
            f'<div class="swatches" aria-label="Color palette">{swatches}</div>'
            f'<details><summary>ZIP checksum</summary><code>{checksum}</code></details></header>'
            + "".join(groups) + '</section>'
        )
    template = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    (out / "index.html").write_text(template.replace("<!-- PACKS -->", "\n".join(sections)), encoding="utf-8")
    (out / "gallery.css").write_bytes((ROOT / "web" / "gallery.css").read_bytes())
    with Image.open(ROOT / "art" / "observatory.jpg") as hero:
        hero.resize((1440, 810), Image.Resampling.LANCZOS).save(out / "hero.webp", quality=86, method=6)
    (out / ".nojekyll").touch()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "docs")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="obs-gallery-") as directory:
        scratch = Path(directory)
        build_gallery(args.out, {slug: build_pack(args.out, slug, pack, scratch) for slug, pack in PACKS.items()})
