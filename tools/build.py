"""Build OBS packs, illustrated manuals and a no-server static gallery."""

import argparse
import hashlib
import html
import json
import os
from pathlib import Path
import sys
import tempfile
import uuid
import zipfile

from PIL import Image, ImageDraw, ImageFont, ImageOps
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from catalog import PACKS, geometry

ASSET_PREFIX = "__GALLERY_ASSETS__/"
W, H = 1920, 1080
FONTS = Path(os.environ.get("WINDIR", "C:\\Windows")) / "Fonts"


def font(size, face="segoeui.ttf"):
    return ImageFont.truetype(str(FONTS / face), size)


def uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"https://zanark.github.io/OBS-scene-gallery/{name}"))


def source(slug, name, kind, settings):
    return {
        "name": name, "uuid": uid(f"{slug}/{name}"), "id": kind, "versioned_id": kind,
        "settings": settings, "enabled": True, "muted": False, "volume": 1.0,
    }


def item(src, number, rect=None, visible=True, locked=True):
    x, y, w, h = rect or (0, 0, 0, 0)
    return {
        "name": src["name"], "source_uuid": src["uuid"], "id": number, "visible": visible,
        "locked": locked, "align": 5, "rot": 0.0, "pos": {"x": x, "y": y},
        "scale": {"x": 1.0, "y": 1.0}, "bounds_type": 2 if rect else 0,
        "bounds_align": 0, "bounds_crop": False, "bounds": {"x": w, "y": h},
        "crop_left": 0, "crop_top": 0, "crop_right": 0, "crop_bottom": 0,
    }


def draw_frame(pack, scene, number, rects, avatar_rect):
    key, name, phase, hook, _, slots, mode = scene
    dark, panel, gold, mint, cream = pack["colors"]
    art = Image.open(ROOT / "art" / f'{pack["art"]}.jpg').convert("RGB")
    art = Image.blend(art, Image.new("RGB", art.size, dark), .54 if slots else .32)
    d = ImageDraw.Draw(art)
    d.line((80, 66, 1840, 66), fill=gold, width=2)
    d.text((80, 83), f'{pack["brand"]}  /  {phase}', font=font(29, "segoeuib.ttf"), fill=gold)
    d.text((1840, 85), f"{number:02d} / {len(pack['scenes']):02d}", font=font(27), fill=gold, anchor="ra")
    if slots:
        d.text((76, 110), name, font=font(72, "georgia.ttf"), fill=cream)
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
        d.text((115, 317), name, font=font(112, "georgia.ttf"), fill=cream)
        d.text((124, 478), hook, font=font(39), fill=cream)
        d.line((125, 581, 340, 581), fill=mint, width=5)
        d.text((125, 618), pack["tagline"], font=font(29), fill=gold)
    d.line((80, 1008, 1840, 1008), fill=gold, width=2)
    d.text((80, 1026), hook if slots else "OBS SCENE GALLERY", font=font(26), fill=cream)
    d.text((1840, 1026), "1920 x 1080   /   STREAM COLLECTION", font=font(20), fill=mint, anchor="ra")
    return art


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
        pdf.setFont("Times-Bold", 34)
        pdf.drawString(40, 675, title)
        pdf.setFillColor(HexColor(ink))
        pdf.setFont("Helvetica", 10)
        pdf.drawRightString(680, 27, str(pdf.getPageNumber()))
        if key != "field-manual":
            pdf.drawString(40, 27, "Return to contents")
            pdf.linkRect("", "field-manual", (38, 22, 135, 40), relative=0)

    page("OBS Field Manual", "EDITION 01", "field-manual")
    pdf.drawImage(str(entries[0]["preview"]), 40, 263, 640, 360)
    y = wrapped(pdf, pack["tagline"], 40, 237, 640, 17, "Times-Bold", 24)
    y = wrapped(pdf, "Windows OBS setup: extract the entire pack, run Prepare-Windows.ps1 (or open Prepare.html), then use Scene Collection > Import. Set a 1920 x 1080 base canvas in your own profile. The pack does not change your stream account or audio devices.", 40, y - 4, 640)
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(40, y - 10, "Click any scene to open its illustrated instructions:")
    for idx, entry in enumerate(entries):
        key, title, *_ = entry["scene"]
        x = 40 + (idx // 4) * 320
        row = y - 33 - (idx % 4) * 21
        pdf.setFont("Helvetica", 12)
        pdf.drawString(x, row, f"{idx + 1:02d}   {title}")
        pdf.linkRect("", key, (x, row - 4, x + 290, row + 13), relative=0)
    pdf.showPage()

    for idx, entry in enumerate(entries, 1):
        key, title, phase, hook, how, slots, mode = entry["scene"]
        page(title, f"{idx:02d} / {phase}", key)
        pdf.drawImage(str(entry["preview"]), 72, 299, 576, 324)
        y = wrapped(pdf, "Preview shows the imported default: no live capture is enabled.", 40, 278, 640, 10)
        y = wrapped(pdf, how, 40, y - 4, 640, 14, "Times-Bold", 18)
        decoration = {
            "route-map": " The four route markers are a pacing guide, not live progress.",
            "badge-vault": " The brass diamonds are decorative, not earned badges.",
        }.get(key, "")
        y = wrapped(pdf, "Stage plate (locked): background, title, labels, frame outlines and placeholder cues are one image. Unlock only to move or replace the artwork." + decoration, 40, y - 7, 640)
        y = wrapped(pdf, f"Host art (locked): {'a static transparent seated avatar' if mode == 'avatar' else 'a static character portrait' if mode == 'portrait' else 'a static lineup of character poses'}. Change Image properties to replace it; hide it when using a live host.", 40, y - 4, 640)
        if slots:
            y = wrapped(pdf, f"Hidden Window Capture slots: {'; '.join(slots)}. Open Properties, select a safe window and enable the eye. Each fits inside its frame without stretching; use a larger font if the window letterboxes.", 40, y - 4, 640)
        y = wrapped(pdf, "Optional live avatar (hidden): select your dedicated PNGTuber or clean VTuber output, then hide Host art. For the legacy green background, add a Chroma Key and sample your actual green. Never select a raw camera feed by mistake.", 40, y - 4, 640)
        if y < 46:
            raise ValueError(f"manual copy overflows: {title}")
        pdf.showPage()

    page("When something changes", "OPERATING NOTES", "operating-notes")
    y = 604
    sections = [
        ("Picture the stack", "OBS draws the stage plate first, then host art, then the optional window sources. An enabled window is fitted inside its slot. The gallery previews model the default stack; they are not screenshots of a running broadcast."),
        ("Worked example: share a lab safely", "Import the prepared JSON, select Lab Arena (or CodeSpace), open the desired capture and select one clean window. Enable its eye and inspect the preview. Switch to a holding scene and confirm the screen is no longer visible. Audio is independent: mute or configure the microphone and desktop audio explicitly."),
        ("Changed condition: you moved the folder", "Run preparation from the new extracted folder. For an existing customized collection, use Scene Collection > Check for Missing Files instead so you do not replace your edits. OBS uses an absolute file path after preparation."),
        ("Quick check: the source is black", "First check the source eye and Properties. Confirm the selected window still exists and is not minimized. Try a supported Windows capture method. On macOS or Linux, replace the Windows placeholders with your platform's capture source. No non-Windows capture path is certified here."),
        ("Quick check: is a break private?", "Not automatically. These break scenes omit desktop-capture slots, but global audio may still be audible. Switch scenes, mute, then confirm program output and audio meters. Use a short local recording before your first broadcast."),
        ("Extend without breaking the original", "Duplicate the collection or a scene, change one source at a time, and record a rehearsal. Neither collection includes a profile, stream key, browser widget, or credential. Do not copy those from a private export."),
    ]
    for title, body in sections:
        y = wrapped(pdf, title, 40, y, 640, 16, "Times-Bold", 21)
        y = wrapped(pdf, body, 40, y, 640) - 13
    pdf.save()


def build_pack(out, slug, pack, scratch):
    dest = out / slug
    dest.mkdir(exist_ok=True)
    assets = scratch / slug
    assets.mkdir(parents=True, exist_ok=True)
    sources, order, entries = [], [], []
    for n, scene in enumerate(pack["scenes"], 1):
        key, name, _, _, _, slots, mode = scene
        rects, avatar_rect = geometry(slug, key, slots)
        frame = draw_frame(pack, scene, n, rects, avatar_rect)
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
        for i, (label, rect) in enumerate(zip(slots, rects), 3):
            capture = source(slug, f"{name} / {label}", "window_capture", {"window": ""})
            items.append(item(capture, i, rect, visible=False, locked=False))
            sources.append(capture)
        live = source(slug, f"{name} / Live avatar (optional)", "window_capture", {"window": ""})
        items.append(item(live, len(items) + 1, avatar_rect, visible=False, locked=False))
        src = source(slug, name, "scene", {"custom_size": False, "id_counter": len(items), "items": items})
        sources.extend((live, src))
        order.append({"name": name})
        entries.append({"scene": scene, "preview": preview})

    initial = order[0]["name"]
    collection = {
        "name": pack["name"], "current_scene": initial, "current_program_scene": initial,
        "scene_order": order, "sources": sources, "groups": [], "transitions": [],
        "quick_transitions": [], "current_transition": "Fade", "transition_duration": 300,
        "version": 1,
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
        cards = "".join(
            f'<article id="{slug}-{key}"><a href="{slug}/{key}.webp">'
            f'<img src="{slug}/{key}.webp" width="1280" height="720" loading="lazy" alt="{e(name)} default OBS scene preview"></a>'
            f'<div><p class="eyebrow">{n:02d} / {e(phase)}</p><h3>{e(name)}</h3><p>{e(how)}</p></div></article>'
            for n, entry in enumerate(entries, 1)
            for key, name, phase, _, how, *_ in [entry["scene"]]
        )
        swatches = "".join(f'<span style="--swatch:{e(color)}">{e(color)}</span>' for color in pack["colors"])
        sections.append(
            f'<section class="collection" id="{slug}" aria-labelledby="{slug}-title"><header>'
            f'<p class="eyebrow">1080P / {len(entries)} SCENES / WINDOWS OBS</p>'
            f'<h2 id="{slug}-title">{e(pack["name"])}</h2><p>{e(pack["tagline"])}</p>'
            f'<div class="actions"><a class="download" href="{slug}.zip" download>Download OBS pack</a>'
            f'<a href="{slug}/manual.pdf">Illustrated PDF manual</a></div>'
            f'<div class="swatches" aria-label="Color palette">{swatches}</div>'
            f'<details><summary>ZIP checksum</summary><code>{checksum}</code></details></header>'
            f'<div class="grid">{cards}</div></section>'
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
