"""Build original OBS collections plus public examples, without creator frames."""
import argparse
from functools import partial
import hashlib
import html
from io import BytesIO
import json
import math
from pathlib import Path
import random
import re
import sys
import zipfile

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from Streaming.layout_atlas import PACKS
from tools.build import FONTS, GAME_CAPTURE_SETTINGS, item, source, wrapped
from tools.example_art import chat_example, game_example, window_example
from tools.atlas_program_art import illustration

W, H = 1920, 1080
FACES = ("georgiab.ttf", "consolab.ttf", "bahnschrift.ttf", "segoeuisl.ttf")
PLATFORMS = ("youtube", "twitch")


def font(index, size, strong=False):
    family = FACES[index % len(FACES)] if strong else ("georgia.ttf" if index % 4 == 0 else
              "consola.ttf" if index % 4 == 1 else "segoeui.ttf")
    return ImageFont.truetype(str(FONTS / family), size)


def kind(label):
    l = label.lower()
    if l == "chat":
        return "browser_source"
    if l in {"game 4:3", "race game", "practice game"}:
        return "game_capture"
    # Cameras are deliberately unbound window captures so a local clean camera-runtime window can be rehearsed.
    return "window_capture"


def inner_box(label, x, y, w, h):
    aspect = (4, 3) if label in {"Game 4:3", "Practice game", "Reference game"} else (16, 9) if label == "Race game" else None
    if not aspect:
        return (x+6, y+6, w-12, h-12)
    if label == "Race game":
        return (x, y, w, h)
    a,b=aspect
    multiple=min((w-12)//a,(h-12)//b)
    return (x+(w-a*multiple)//2,y+(h-b*multiple)//2,a*multiple,b*multiple)


def rgb(s):
    return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))


def motif(draw, key, w, h, color, density=1):
    rng = random.Random(key)
    if key in {"stars", "specimen", "halftone", "swatches"}:
        for i in range(72 if density else 36):
            x, y = rng.randrange(w), rng.randrange(h)
            n = (i % 7 + 1) * (3 if key == "swatches" else 1)
            if key == "swatches":
                draw.rectangle((x, y, x + n * 4, y + n * 2), fill=color)
            else:
                draw.ellipse((x - n, y - n, x + n, y + n), outline=color, width=1)
    elif key in {"orbit", "rings", "radar", "contours"}:
        cx, cy = (w * (0.27 if key == "contours" else .70), h * .55)
        ratio = {"contours": .47, "orbit": .69, "rings": .9, "radar": 1.0}[key]
        for i in range(1, 18):
            r = i * w / 32
            draw.ellipse((cx-r, cy-r*ratio, cx+r, cy+r*ratio), outline=color, width=2)
        if key == "radar":
            draw.line((cx-w/3, cy, cx+w/3, cy), fill=color, width=2)
            draw.line((cx, cy-w/3, cx, cy+w/3), fill=color, width=2)
    elif key in {"recipe", "board", "weave", "wireframe", "notation", "calipers"}:
        step = {"recipe": 103, "board": 140, "weave": 48, "wireframe": 65, "notation": 80, "calipers": 36}[key]
        for y in range(8, h, step):
            draw.line((0, y, w, y), fill=color, width=1)
        for x in range(0, w, step):
            if key not in {"notation", "recipe"}:
                draw.line((x, 0, x + (h//3 if key in {"weave","wireframe"} else 0), h), fill=color, width=1)
            else:
                draw.line((x, 0, x, min(h, h//8)), fill=color, width=2)
    else:
        step = {"splits": 63, "seals": 148, "speech": 92, "sector": 126, "cables": 79, "wave": 105}[key]
        for n in range(9):
            line = [(x, h*(.15+n*.09) + math.sin(x/step+n*.42)*(h/(13+n))) for x in range(0,w+8,8)]
            draw.line(line, fill=color, width=2)


def subject(label, rect, colors, style, face):
    _, _, w, h = rect
    _, panel, ink, accent = colors
    l = label.lower()
    if kind(label) == "game_capture" or any(k in l for k in ("road panorama", "replay capture", "reference game")):
        if style not in {"contours","splits","sector"}:
            return game_example((w,h), face)
    custom = illustration(style,label,(w,h),colors,face)
    if custom is not None:
        return custom
    if "camera" not in l and not any(k in l for k in ("board", "scope", "exposure", "viewport", "map", "synth", "image", "sample", "panel", "version", "swatch")):
        return window_example(label, rect, face)
    art = Image.new("RGB", (w,h), panel)
    layer = Image.new("RGBA", art.size)
    motif(ImageDraw.Draw(layer), style, w, h, rgb(accent) + (32,))
    art.paste(layer, (0,0), layer)
    draw = ImageDraw.Draw(art)
    size = min(w,h)
    x,y = int(w*.52),int(h*.50)
    if "board" in l and style == "board":
        tile=max(10,int(size*.092))
        for j in range(8):
            for i in range(8):
                xx,yy=x+(i-4)*tile,y+(j-4)*tile
                draw.rectangle((xx,yy,xx+tile,yy+tile),fill=accent if (i+j)%2==0 else "#42594a")
                if (i*3+j*5)%9<2:
                    c=ink if j<4 else "#1f2c23"
                    draw.ellipse((xx+tile*.24,yy+tile*.17,xx+tile*.76,yy+tile*.69),fill=c)
                    draw.rectangle((xx+tile*.26,yy+tile*.53,xx+tile*.74,yy+tile*.79),fill=c)
    elif style in {"rings","orbit","radar","contours","stars"}:
        for i in range(4,0,-1):
            n=size*(.10+i*.068)
            draw.ellipse((x-n,y-n*.77,x+n,y+n*.77),outline=accent,width=max(2,size//145))
        n=size*.12
        draw.ellipse((x-n,y-n,x+n,y+n),fill=accent)
    elif "host" in l or "guest" in l or "player" in l or "presenter" in l or "reference" in l:
        n=size*.16
        draw.ellipse((x-n,y-n*1.6,x+n,y+n*.4),fill=accent)
        draw.polygon(((x-n*1.9,y+n*1.9),(x-n,y+n*.58),(x+n,y+n*.58),(x+n*1.9,y+n*1.9)),fill=accent)
    else:
        n=size*.31
        draw.polygon(((x-n,y+n*.5),(x-n*.48,y-n*.2),(x-n*.08,y+n*.04),(x+n*.37,y-n*.72),(x+n,y+n*.5)),
                     fill=accent)
        draw.line((x-n,y+n*.57,x+n,y+n*.57),fill=ink,width=3)
    draw.text((max(10,w*.05),h*.84), "FICTIONAL PROGRAM SAMPLE", fill=ink, font=face(max(12,min(27,w//20)),True))
    return art


def render(index, pack, title, action, slots):
    slug, _, design, colors, _, _ = pack
    bg, panel, ink, accent = colors
    board = Image.new("RGBA", (W,H), bg)
    m = Image.new("RGBA", board.size)
    motif(ImageDraw.Draw(m), design, W,H,rgb(accent)+(56,))
    board.alpha_composite(m)
    d=ImageDraw.Draw(board)
    for label,x,y,w,h in slots:
        bx=x+w-1;by=y+h-1
        d.rectangle((x,y,bx,by),fill=panel,outline=accent,width=2)
        d.line((x,y,x+min(w-1,74),y),fill=accent,width=5)
        max_size=max(18,min(59,w//12,h//5))
        draw_font=font(index,max_size,True)
        while max_size>15 and d.textlength(label,font=draw_font)>w-18:
            max_size-=2; draw_font=font(index,max_size,True)
        d.text((x+w/2,y+h/2),label,font=draw_font,fill=ink,anchor="mm")
    return board


def scene_manifest(pack, index, out):
    slug, title, _, colors, intent, route = pack
    dest=out/"atlas"/slug
    dest.mkdir(parents=True,exist_ok=True)
    bundle={}
    clips={}
    layout=[]
    scenes=[]
    previews=[]
    face=partial(font,index)
    for j,(scene_name,action,slots) in enumerate(route,1):
        slate=render(index,pack,scene_name,action,slots)
        plate=f"plate-{j}.jpg"
        stream=BytesIO();slate.convert("RGB").save(stream,"JPEG",quality=92,optimize=True)
        bundle[f"assets/{plate}"]=stream.getvalue()
        bg=source(slug,f"{scene_name} / Stage","image_source",{"file":f"__GALLERY_ASSETS__/{plate}"})
        layout.append(bg)
        items=[item(bg,1)]
        for label,x,y,w,h in slots:
            if label not in clips:
                k=kind(label)
                settings = dict(GAME_CAPTURE_SETTINGS) if k=="game_capture" else {"window":"","capture_cursor":False}
                if k=="browser_source":
                    settings={"url":"","width":640,"height":420,"shutdown":False,"restart_when_active":False,
                              "reroute_audio":True,"webpage_control_level":0,"is_local_file":False,
                              "css":"body { background: transparent; margin: 0; overflow: hidden; }"}
                clips[label]=source(slug,label,k,settings)
                if k=="browser_source":
                    clips[label]["muted"]=True
            items.append(item(clips[label],len(items)+1,inner_box(label,x,y,w,h),visible=False,locked=True))
        scene=source(slug,scene_name,"scene",{"items":items,"id_counter":len(items)})
        scenes.append(scene)
        active=slate.copy()
        for label,x,y,w,h in slots:
            if label!="Chat":
                box=inner_box(label,x,y,w,h)
                active.paste(subject(label,box,colors,pack[2],face),box[:2])
        for platform in PLATFORMS:
            frame=active
            for label,x,y,w,h in slots:
                if label=="Chat":
                    frame=chat_example(frame,(x+6,y+6,w-12,h-12),face,"#FFF4E4","#253033",platform)
            frame.resize((1280,720),Image.Resampling.LANCZOS).convert("RGB").save(dest/f"{j:02}-{platform}.webp",quality=86)
        slate.resize((1280,720),Image.Resampling.LANCZOS).convert("RGB").save(dest/f"{j:02}-import.webp",quality=84)
        previews.append((scene_name,action,slots))
    start=scenes[0]["name"]
    collection={"name":title,"current_scene":start,"current_program_scene":start,"current_transition":"Cut",
                "transition_duration":300,"groups":[],"transitions":[],"quick_transitions":[],"version":1,
                "scene_order":[{"name":s["name"]} for s in scenes],"sources":layout+list(clips.values())+scenes}
    encoded=json.dumps(collection,ensure_ascii=True,indent=2)+"\n"
    bundle["collection.template"]=encoded.encode()
    bundle["Prepare.html"]=(ROOT/"web"/"prepare.html").read_bytes().replace(b"__PACK_PAYLOAD__",encoded.encode()).replace(b"__PACK_SLUG__",slug.encode())
    bundle["Prepare-Windows.ps1"]=(ROOT/"web"/"Prepare-Windows.ps1").read_bytes().replace(b"__PACK_SLUG__",slug.encode())
    bundle["START-HERE.txt"]=(f"{title}\n\n1. Extract the whole ZIP. Run Prepare-Windows.ps1 or open Prepare.html, and use the pack folder when prompted.\n"
        "2. Import the generated JSON in OBS under Scene Collection > Import. Set your base canvas to 1920 x 1080.\n"
        "3. Bind each source to a safe window and enable its eye. Use a clean camera utility window for cameras. Replace with Video Capture Device if needed.\n"
        "4. Configure your own audio and check a local recording before you go live. No desktop capture, credentials, or account is included.\n"
        "5. Optional Chat: paste your private widget URL once in its Browser Source, then enable it. Delete the URL before sharing an export.\n").encode()
    manual = dest/"manual.pdf"
    pdf=canvas.Canvas(str(manual),pagesize=(720,720),invariant=True)
    pdf.setTitle(title+" — OBS Field Guide")
    for j,(scene_name,action,slots) in enumerate(previews,1):
        pdf.bookmarkPage(f"scene-{j}");pdf.addOutlineEntry(scene_name,f"scene-{j}")
        pdf.setFillColor(HexColor(colors[0]));pdf.rect(0,540,720,180,fill=1,stroke=0)
        pdf.setFillColor(HexColor(colors[2]));pdf.setFont("Helvetica-Bold",30);pdf.drawString(34,650,title.replace("’","'"))
        pdf.setFont("Helvetica-Bold",17);pdf.drawString(34,610,scene_name.replace("’","'"))
        pdf.drawImage(ImageReader(str(dest/f"{j:02}-youtube.webp")),48,246,624,351.0)
        pdf.setFillColor(HexColor("#171B22")); y=wrapped(pdf,action,40,232,640,12,"Helvetica-Bold",16)
        y=wrapped(pdf,"Open Properties on the hidden source, select the intended window, and turn on its eye. "+
                  ("Connect Chat only with your own moderated widget." if any(v[0]=="Chat" for v in slots) else "This layout has no on-screen chat."),
                  40,y-8,640,10.5,step=14)
        for label,x,y0,w,h in slots:
            y=wrapped(pdf,f"{label}: x={x}, y={y}, {w} x {h}. Keep the capture inside this area.",40,y-4,640,10,step=13)
        wrapped(pdf,"1080p Windows OBS. Picture above is a fictional example, not built-in media. Use the included Prepare tool before import.",40,y-10,640,9,step=12)
        pdf.showPage()
    pdf.save()
    bundle["manual.pdf"]=manual.read_bytes()
    archive=dest/f"{slug}.zip"
    with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,value in sorted(bundle.items()):
            info=zipfile.ZipInfo(f"{slug}/{name}",(2026,12,20,0,0,0))
            z.writestr(info,value,compress_type=zipfile.ZIP_DEFLATED)
    return dest,previews


def url(path,ref=None):
    return f"{ref or path.name}?v={hashlib.sha256(path.read_bytes()).hexdigest()[:16]}"


def write_page(path,title,body,level):
    prefix="../"*level
    css=url(path.parents[level]/"gallery.css",prefix+"gallery.css")
    text=f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} | OBS Scene Gallery</title><link rel="stylesheet" href="{css}">
<header class="mast"><nav aria-label="Gallery"><a href="{prefix}index.html">OBS Scene Gallery</a>
<a href="{prefix}atlas/index.html">Layout Atlas</a><a href="{prefix}atlas/research.html">Research</a></nav></header>
<main>{body}</main></html>
"""
    path.write_text(text,encoding="utf-8",newline="\n")


def build(out):
    cards=[]
    for index,pack in enumerate(PACKS):
        slug,title,design,_,intent,route=pack
        dest,scenes=scene_manifest(pack,index,out)
        rows=[]
        for j,(name,action,_) in enumerate(scenes,1):
            yt=url(dest/f"{j:02}-youtube.webp");tw=url(dest/f"{j:02}-twitch.webp");imp=url(dest/f"{j:02}-import.webp")
            rows.append(f'<article><a href="{yt}"><img width="1280" height="720" loading="lazy" src="{yt}" alt="{html.escape(name)}"></a>'
                        f'<div><h3>{html.escape(name)}</h3><p>{html.escape(action)}</p><p class="actions"><a href="{yt}">YouTube example</a>'
                        f'<a href="{tw}">Twitch example</a><a href="{imp}">Import state</a></p></div></article>')
        heading=f'<section class="setup"><p class="eyebrow">ORIGINAL OBS PACK / 1080P / 3 SCENES</p><h1>{html.escape(title)}</h1><p>{html.escape(intent)}</p>'
        downloads=f'<p class="actions"><a class="download" href="{url(dest/f"{slug}.zip")}" download>Download pack</a><a href="{url(dest/"manual.pdf")}">Illustrated manual</a></p></section>'
        detail=heading+downloads+'<h2>Scene examples</h2><p>Fictional Program views. Live inputs start off in OBS.</p><section class="grid">'+"".join(rows)+"</section>"
        write_page(dest/"index.html",title,detail,2)
        cards.append(f'<a class="collection-card" style="--collection-font:system-ui;--collection-accent:#94ebbd;--collection-title-weight:600" '
                     f'href="{url(dest/"index.html",f"{slug}/index.html")}"><img width="1280" height="720" loading="lazy" '
                     f'src="{url(dest/"01-youtube.webp",f"{slug}/01-youtube.webp")}" alt=""><div><p class="eyebrow">3 SCENES · WINDOWS OBS</p>'
                     f'<h3>{html.escape(title)}</h3><p>{html.escape(intent)}</p><span class="collection-cta">View scenes →</span></div></a>')
    write_page(out/"atlas"/"index.html","Layout Atlas",
               '<section class="setup"><p class="eyebrow">20 COLLECTIONS / 60 SCENES</p><h1>Layout Atlas</h1>'
               '<p>Purpose-built production packs. Choose a collection to see its scenes, download the OBS ZIP, and read its illustrated manual.</p>'
               '<p><a href="research.html">Broadcast research and design notes</a></p></section><div class="collection-grid">'+"".join(cards)+"</div>",1)


def research(out, index):
    dest=out/"atlas"
    evidence=ROOT/"Streaming"/"layout_atlas_observations.json"
    notes=json.loads(evidence.read_bytes())
    reviewed=json.loads(index.read_bytes())
    included=[r for r in reviewed if (r["platform"]=="Twitch" and r["id"]!=15) or r.get("broadcast") is True]
    distinct_count=len(included)
    if distinct_count<50:
        raise ValueError(f"Only {distinct_count} qualifying samples")
    rows=[]
    for r in reviewed:
        mode=("Live program still" if r["platform"]=="Twitch" else
              "Replay frame" if r.get("broadcast") else "Context only (live status not verified)")
        if r["id"]==15:
            mode="Duplicate composition (not counted)"
        heading=f'{r["id"]:02} · {r["platform"]} · {r["channel"]}'
        rows.append(f'<li><a href="{html.escape(r["url"],quote=True)}">{html.escape(heading)}</a> — '
                    f'{mode}. {html.escape(notes[f"{r["id"]:02}"])}</li>')
    routes=(
        ("Pigment Ledger", "01, 09, 45, 56", "Keep hands and paper visible; separate mixing from the painting and compare dried swatches."),
        ("Tolerance Lab", "17–19, 50, 72", "Separate tools, readout and evidence. Close a repair with a measured retest."),
        ("Split Clock", "21–24, 28", "Protect the whole old game frame; compare reference and practice separately."),
        ("Mosaic Score", "49, 67 (supplemental)", "Long shallow keybed, large score and a separate tempo clinic."),
        ("Terrain Room", "42–44", "Move the map and clues out of the panorama; give the reveal a separate scene."),
        ("Focus Station", "35, 69", "Quiet, unobstructed working shot, independent timer, private break."),
        ("Mise Counter", "09–11, 63 (supplemental), 72", "Move across prep, heat and plated reveal instead of repeating the same camera framing."),
        ("Model Foundry", "08, 45, 52, 59", "Separate sculpt and reference, compare shaded/wireframe, then clear the frame for the asset."),
        ("Story Table", "29–32", "Switch between the cast and the map instead of demanding that both stay large at once."),
        ("Move Notation", "13–16, 48", "Protect board geometry; split clocks, notation and side-by-side candidate positions."),
        ("Night Aperture", "08, 28, 53 (supplemental)", "A central instrument view and separate chart preserve dark observing detail."),
        ("Thread &amp; Grain", "09–12, 58, 65", "Change framing with material orientation, stitch detail and finished drape."),
        ("Signal Weather", "17, 44, 68", "Keep attribution and legend distinct; give time sweep and compare mode their own layouts."),
        ("Microhabitat", "18, 28, 56, 73 (supplemental)", "Alternate an uninterrupted watch, scope and three-position specimen index."),
        ("Patch Bay", "08, 49, 50", "Use a DAW-first view and a patch-detail view before doing level-matched A/B."),
        ("Clay Wheel", "10, 47 and 66 (supplemental), 59", "Center the circular action, measure a pull from the side, and end with the actual glaze."),
        ("Dialogue Cards", "35, 55 (supplemental), 58, 65", "Switch from cue to speaker to recall instead of letting text cover speech."),
        ("Paddock Sheet", "21–28, 42", "Keep the cockpit HUD intact, then create distinct replay and timing views."),
        ("Contrast Table", "03, 45, 56, 71 (supplemental)", "Compare at equal scale, inspect a detail beside context, and move critique notes off the image."),
        ("Quiet Frequency", "34–36, 52, 64", "Use a dominant speaker for monologue, matched framing for a guest and a different story view.")
    )
    mappings="".join(f"<li><strong>{name}</strong> ({refs}): {takeaway}</li>" for name,refs,takeaway in routes)
    intro=(f'<section class="setup"><h1>How the Layout Atlas was researched</h1><p>{distinct_count} qualifying live-program or verified '
           'YouTube replay frames, plus supplemental examples. Twitch samples were public category discoveries verified against the platform’s Program thumbnails. '
           'YouTube frames came from public replay pages, with in-video midpoint stills and live-broadcast metadata. Sampled December 20, 2026.</p>'
           '<p>This was a visual-layout review, not a claim to have watched full broadcasts. A frame cannot prove transitions, audio delivery, actual source bounds or how a scene behaves midstream. '
           'Channels range from small makers and hosts to established broadcasts; repeated layouts are recorded rather than treated as independent designs. Live pages will change. '
           'No creator frames, logos or audio are redistributed. The OBS examples are original illustrations.</p></section>')
    write_page(dest/"research.html","Layout Atlas research",intro+
               "<h2>Design decisions</h2><ol>"+mappings+"</ol><h2>Frame-by-frame ledger</h2><ol>"+"".join(rows)+"</ol>",1)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=ROOT/"docs")
    cli.add_argument("--research",type=Path,help="Local source link index (no frames).")
    args=cli.parse_args()
    build(args.out.resolve())
    research(args.out.resolve(),args.research or ROOT/"Streaming"/"layout_atlas_sources.json")
