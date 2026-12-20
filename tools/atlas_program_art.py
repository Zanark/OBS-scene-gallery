"""Original subject-specific demo imagery for the public Atlas. No media inputs."""
import math
import random

from PIL import Image, ImageDraw


def illustration(key, label, size, colors, face):
    w, h = size
    _, panel, ink, accent = colors
    image = Image.new("RGB", size, panel)
    d = ImageDraw.Draw(image)
    rng = random.Random(f"{key}:{label}")
    words = label.lower()
    def pos(x, y):
        return (round(w*x), round(h*y))
    def box(x, y, x2, y2):
        return (*pos(x,y), *pos(x2,y2))
    def poly(points, fill=accent):
        d.polygon([pos(x,y) for x,y in points], fill=fill)
    def line(points, fill=accent, width=3):
        d.line([pos(x,y) for x,y in points], fill=fill, width=width)
    def oval(x,y,x2,y2,fill=accent, outline=None, width=2):
        d.ellipse(box(x,y,x2,y2),fill=fill,outline=outline,width=width)
    def rect(x,y,x2,y2,fill=accent, outline=None):
        d.rectangle(box(x,y,x2,y2),fill=fill,outline=outline,width=2)
    if key=="swatches":
        paper="#FFF7E5"
        rect(.08,.14,.92,.84,paper)
        if "palette" in words:
            for i,c in enumerate(("#96453D","#B7734D","#5B7960","#516D82","#865576","#C79F50")):
                x=.15+i%3*.24;y=.25+i//3*.31
                oval(x,y,x+.16,y+.23,c)
        else:
            for i in range(24):
                x=.12+i*.031;y=.51+math.sin(i*.41)*.12+rng.random()*.07
                oval(x,y,x+rng.uniform(.06,.12),y+.19,("#B66F62","#C8846F","#DDA58A")[i%3])
            line(((.22,.73),(.73,.38),(.82,.31)),"#533D37",max(4,w//90))
    elif key=="calipers":
        for i in range(19):
            x=.10+i*.045
            line(((x,.66),(x,.73)),ink,2)
        if "log" in words or "notes" in words:
            for i,c in enumerate(("IDLE        0.18 A","LOADED     0.42 A","RETEST     PASS")):
                d.text(pos(.1,.26+i*.16),c,fill=accent,font=face(max(12,min(42,w//22)),True))
        else:
            rect(.17,.61,.82,.67,ink);rect(.25,.33,.32,.61,accent);rect(.66,.38,.72,.68,accent)
            rect(.35,.38,.63,.54,"#10272D",accent)
            d.text(pos(.42,.41),"0.42",fill=accent,font=face(max(14,min(66,w//11)),True))
    elif key=="notation":
        if "piano" in words:
            for i in range(23):
                x=.08+i*.036
                rect(x,.22,x+.033,.76,ink)
                if i%7 not in (2,6):rect(x+.023,.22,x+.043,.55,"#222C27")
        else:
            for i in range(5):line(((.11,.34+i*.072),(.89,.34+i*.072)),ink,2)
            for i in range(9):
                x=.17+i*.077;y=.58-math.sin(i*.8)*.16
                oval(x,y,x+.025,y+.045,accent);line(((x+.025,y+.015),(x+.025,y-.16)),accent,3)
    elif key in {"contours","radar"}:
        for i in range(19):
            points=[(x/120,.12+i*.044+math.sin(x*.044+i*.57)*.075+math.cos(x*.17)*.021) for x in range(121)]
            line(points,("#546554","#768C6C","#9EAD69")[i%3] if key=="contours" else ("#305577","#4F937E","#D7B068")[i%3],2)
        route=[(.1,.71),(.26,.67),(.39,.45),(.55,.53),(.71,.32),(.89,.37)]
        line(route,accent,max(2,w//90))
        for x,y in route:oval(x-.014,y-.016,x+.014,y+.016,ink)
    elif key=="orbit":
        if "timer" in words:
            oval(.31,.17,.69,.78,None,accent,4)
            d.text(pos(.5,.46),"24:08",font=face(max(22,min(w//8,h//4)),True),fill=ink,anchor="mm")
        else:
            rect(.10,.59,.9,.70,"#80624A")
            rect(.34,.21,.65,.59,"#172337",accent)
            for i in range(7):line(((.39,.26+i*.036),(.58,.26+i*.036)),"#69828B",2)
            line(((.19,.59),(.19,.28),(.27,.21)),accent,5);oval(.22,.19,.32,.26,accent)
    elif key=="recipe":
        oval(.10,.26,.88,.80,"#313735", "#CFB38A",3)
        for i in range(26):
            t=i*2.39;r=(i/26)**.5
            x=.49+math.cos(t)*r*.25;y=.51+math.sin(t)*r*.17
            oval(x-.028,y-.043,x+.028,y+.043,("#E28951","#8B9757","#E7BD71")[i%3])
        line(((.70,.47),(.92,.12)),"#BFA685",max(3,w//48))
    elif key=="wireframe":
        for scale in (.23,.18,.13):
            pts=[(.5+math.cos(i*math.tau/6)*scale, .49+math.sin(i*math.tau/6)*scale*1.35) for i in range(7)]
            line(pts,accent,4)
            for v in pts[:-1]:line(((.5,.49),v),accent,1)
        if "shaded" in words or "turntable" in words:
            poly(((.27,.49),(.39,.24),(.64,.24),(.73,.49),(.60,.74),(.38,.74)),"#466F86")
            poly(((.39,.24),(.64,.24),(.50,.49),(.27,.49)),accent)
    elif key=="seals":
        if "map" in words or "handout" in words:
            for i in range(12):
                x=rng.uniform(.1,.8);y=rng.uniform(.2,.7)
                rect(x,y,x+.10,y+.09,("#776452","#A38A6D","#8C7050")[i%3],accent)
            line(((.09,.74),(.29,.50),(.50,.55),(.78,.28),(.9,.35)),ink,3)
        else:
            i=sum(map(ord,label))%4
            oval(.34,.21,.66,.72,("#AD6C65","#CCAA6D","#839B93","#A18EA4")[i])
            d.text(pos(.5,.46),str(i+1),font=face(max(18,min(w//6,h//2)),True),fill=ink,anchor="mm")
    elif key=="stars":
        for i in range(97):
            x=rng.uniform(.08,.93);y=rng.uniform(.16,.83);r=.003 if i%5 else .007
            oval(x-r,y-r,x+r,y+r,"#D7E9FA")
        if "chart" in words:
            line(((.20,.69),(.38,.37),(.56,.52),(.75,.24)),accent,2)
        else:
            oval(.42,.34,.62,.65,"#5E78A0");oval(.47,.35,.60,.59,"#CADFF4")
    elif key=="weave":
        for n in range(17):
            x=.12+n*.045
            line(((x,.22),(x+.13,.69)),("#D9B6B3","#E5A8BD","#8F6275")[n%3],max(3,w//115))
        line(((.17,.71),(.54,.42),(.76,.39)),"#EEDAC4",4)
        for n in range(7):
            x=.25+n*.084
            line(((x,.53),(x+.035,.60)),ink,2)
    elif key=="specimen":
        if "lens" in words or "microscope" in words:
            oval(.17,.15,.83,.85,None,accent,4)
        for i in range(39):
            x=rng.uniform(.20,.75);y=rng.uniform(.29,.72)
            oval(x,y,x+.035,y+.066,("#809F74","#B5CA94","#507955")[i%3])
        line(((.18,.74),(.38,.53),(.64,.31),(.76,.29)),accent,4)
    elif key in {"cables","wave"}:
        for i in range(3 if key=="cables" else 1):
            line([(x/130,.34+i*.15+math.sin(x*.17+i)*math.sin(x*.026)*.12) for x in range(12,120)],accent,3+i)
        if key=="cables":
            for i in range(7):
                x=.18+i*.105
                oval(x,.73,x+.043,.81,ink)
        else:
            oval(.45,.17,.59,.48,ink);line(((.52,.47),(.52,.61),(.62,.67)),accent,5)
    elif key=="rings":
        oval(.18,.20,.82,.81,"#8A6157")
        oval(.26,.28,.74,.72,"#C48268")
        oval(.35,.34,.65,.68,"#784C45")
        oval(.41,.37,.59,.62,"#523831")
        if "profile" in words:
            poly(((.32,.30),(.68,.30),(.60,.68),(.42,.68)),"#C78169")
            line(((.32,.30),(.68,.30),(.60,.68),(.42,.68),(.32,.30)),ink,3)
    elif key=="splits":
        if "game" in words:
            for i in range(9):
                yy=.20+i*.073
                start=.09+(i*7%5)*.11
                rect(start,yy,min(.91,start+.37),yy+.044,"#765388")
                for n in range(12):
                    xx=start+n*.025
                    rect(xx,yy,xx+.014,yy+.018,"#A97BB5")
            rect(.43,.43,.48,.54,accent)
            for x,y in ((.33,.40),(.67,.24),(.64,.62),(.81,.77)):
                rect(x,y,x+.028,y+.044,"#F5C551")
        else:
            for i in range(5):
                rect(.08,.22+i*.124,.92,.3+i*.124,("#533361","#3C2548")[i%2])
                d.text(pos(.13,.25+i*.124),f"SPLIT {i+1}     +0:{i+2:02}",font=face(max(12,min(27,w//20,h//12))),fill=ink,anchor="lm")
    elif key=="sector":
        if "game" in words or "replay" in words:
            rect(0,0,1,.48,"#465173")
            poly(((0,.53),(.43,.37),(.59,.37),(1,.57),(1,.73),(0,.73)),"#614D5A")
            poly(((.0,.90),(.46,.43),(.56,.43),(1,.90)),"#282532")
            line(((.02,.92),(.46,.43),(.56,.43),(.96,.92)),ink,4)
            for i in range(4):
                yy=.51+i*.086;line(((.49,yy),(.51,yy+.047)),accent,3)
            rect(.27,.75,.73,.96,"#211E2B")
            for x,y in ((.41,.84),(.59,.84)):
                oval(x-.06,y-.08,x+.06,y+.08,None,accent,4)
        else:
            for i in range(12):
                x=.13+i*.063; bar=.16+(i*3%7)*.055
                rect(x,.76-bar,x+.03,.76,accent if i%2 else ink)
    elif key=="speech":
        d.rounded_rectangle(box(.12,.24,.88,.67),radius=max(5,h//12),fill=ink)
        poly(((.25,.64),(.33,.64),(.22,.79)),ink)
        d.text(pos(.5,.46),"Say it back." if "cue" in words else "Listen  /  Repeat",
               font=face(max(14,min(w//13,h//5)),True),fill=panel,anchor="mm")
    elif key=="halftone":
        for i in range(7):
            n=.12+i*.038
            oval(.5-n,.49-n,.5+n,.49+n,None,("#8F3659","#C17F94","#D1A5AD")[i%3],max(2,w//145))
        rect(.36,.34,.64,.59,"#EBCFD8",accent)
    else:
        return None
    d.text(pos(.06,.12),label.upper(),font=face(max(12,min(28,w//18,h//7)),True),fill=ink,anchor="lm")
    return image
