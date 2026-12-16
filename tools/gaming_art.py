"""Original game hardware and trophy illustrations for Game Night."""

from PIL import Image, ImageDraw, ImageFilter


ART_LABELS = {
    "controller": ("CONTROLLER", "01 / INPUT"),
    "handheld": ("HANDHELD", "02 / MATCHMAKING"),
    "arcade": ("ARCADE STICK", "03 / PAUSE"),
    "cartridge": ("GAME CARTRIDGE", "04 / RECOVERY"),
    "trophy": ("PIXEL TROPHY", "05 / RESULTS"),
}

INK = "#101725"
EDGE = "#7291AF"
FACE = "#26364E"
LIGHT = "#425B76"


def button(draw, x, y, radius, accent):
    draw.ellipse((x - radius, y - radius + 4, x + radius, y + radius + 4), fill=INK)
    draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=accent)
    draw.arc((x - radius + 3, y - radius + 3, x + radius - 3, y + radius - 3), 190, 300, fill="#E8FAFF", width=2)


def dpad(draw, x, y):
    for offset, fill in ((4, INK), (0, LIGHT)):
        cy = y + offset
        draw.rectangle((x - 11, cy - 31, x + 11, cy + 31), fill=fill)
        draw.rectangle((x - 31, cy - 11, x + 31, cy + 11), fill=fill)
    draw.rectangle((x - 3, y - 3, x + 3, y + 3), fill=EDGE)


def controller(draw, accent):
    top = [(75, 384), (99, 274), (115, 232), (140, 207), (173, 194), (218, 195), (258, 214),
           (382, 214), (422, 195), (467, 194), (500, 207), (525, 232), (541, 274), (565, 384),
           (564, 423), (548, 452), (525, 463), (500, 455), (478, 433), (439, 383), (201, 383),
           (162, 433), (140, 455), (115, 463), (92, 452), (76, 423)]
    draw.polygon([(x, y + 14) for x, y in top], fill=INK)
    draw.polygon(top, fill=FACE, outline=EDGE, width=3)
    for x in (161, 464):
        draw.rectangle((x, 178, x + 42, 198), fill=LIGHT, outline=EDGE, width=2)
    draw.line((140, 237, 177, 219, 217, 219, 260, 239, 380, 239, 423, 219, 463, 219, 500, 237),
              fill=LIGHT, width=3)
    dpad(draw, 182, 288)
    for dx, dy in ((0, -26), (-26, 0), (26, 0), (0, 26)):
        button(draw, 458 + dx, 288 + dy, 12, accent if dy else "#92A9D7")
    for x in (254, 386):
        draw.ellipse((x - 26, 315, x + 26, 367), fill=INK, outline=LIGHT, width=3)
        draw.ellipse((x - 18, 323, x + 18, 359), fill=LIGHT)
        draw.arc((x - 13, 328, x + 13, 354), 195, 335, fill=EDGE, width=2)
    draw.rectangle((306, 272, 334, 277), fill=accent)
    draw.line((96, 410, 112, 436, 132, 440), fill=LIGHT, width=3)
    draw.line((544, 410, 528, 436, 508, 440), fill=LIGHT, width=3)


def handheld(draw, accent):
    draw.rounded_rectangle((82, 166, 558, 487), 24, fill=INK)
    draw.rounded_rectangle((82, 153, 558, 473), 24, fill=FACE, outline=EDGE, width=3)
    draw.rectangle((153, 180, 487, 356), fill=INK, outline=LIGHT, width=3)
    draw.rectangle((170, 197, 470, 339), fill="#143341")
    for x, y, size in ((203, 258, 4), (404, 224, 6), (435, 294, 4), (230, 307, 7), (277, 233, 4)):
        draw.rectangle((x, y, x + size, y + size), fill=accent)
    draw.polygon([(320, 220), (348, 268), (348, 301), (330, 290), (320, 304), (310, 290), (292, 301), (292, 268)],
                 fill=accent)
    draw.rectangle((312, 262, 328, 278), fill="#143341")
    draw.rectangle((316, 308, 324, 323), fill="#A8F5DA")
    dpad(draw, 167, 411)
    button(draw, 443, 423, 17, accent)
    button(draw, 484, 398, 17, "#9FB5CF")
    for x in (279, 314, 349):
        draw.rectangle((x, 408, x + 18, 413), fill=LIGHT)


def arcade(draw, accent):
    draw.polygon([(99, 323), (458, 275), (543, 336), (541, 440), (181, 488), (99, 428)],
                 fill=INK, outline=EDGE, width=3)
    draw.polygon([(99, 323), (458, 275), (543, 336), (181, 389)], fill=FACE, outline=EDGE, width=3)
    draw.polygon([(181, 389), (543, 336), (541, 440), (181, 488)], fill="#1B283D", outline=LIGHT, width=3)
    draw.line((200, 465, 521, 424), fill=accent, width=3)
    draw.ellipse((157, 309, 248, 345), fill=INK, outline=EDGE, width=3)
    draw.line((202, 321, 196, 209), fill="#9EACC5", width=15)
    button(draw, 195, 199, 39, accent)
    for x, y in ((329, 323), (366, 317), (404, 312), (369, 342), (406, 336), (443, 331)):
        draw.ellipse((x - 16, y - 6, x + 16, y + 11), fill=INK)
        draw.ellipse((x - 16, y - 9, x + 16, y + 7), fill=accent if x < 379 else "#9FB5CF")


def cartridge(draw, accent):
    shell = [(145, 180), (185, 143), (452, 143), (494, 185), (494, 454), (457, 454), (457, 483),
             (182, 483), (182, 454), (145, 454)]
    draw.polygon([(x + 12, y + 14) for x, y in shell], fill=INK, outline=LIGHT, width=3)
    draw.polygon(shell, fill=FACE, outline=EDGE, width=3)
    draw.rectangle((195, 198, 445, 369), fill="#30274A", outline=accent, width=3)
    draw.line((211, 351, 256, 294, 285, 317, 331, 252, 414, 351), fill=accent, width=4)
    draw.ellipse((366, 224, 401, 259), fill="#D9C8FF")
    draw.rectangle((211, 410, 430, 458), fill=INK)
    for x in range(218, 424, 16):
        draw.rectangle((x, 427, x + 8, 449), fill="#E9B870")
    for x in (172, 467):
        draw.line((x, 215, x, 350), fill=LIGHT, width=3)


def trophy(draw, accent):
    cup = [(203, 175), (437, 175), (437, 265), (415, 265), (415, 306), (386, 306), (386, 335),
           (347, 335), (347, 400), (386, 400), (386, 428), (426, 428), (426, 472), (214, 472),
           (214, 428), (254, 428), (254, 400), (293, 400), (293, 335), (254, 335), (254, 306),
           (225, 306), (225, 265), (203, 265)]
    for x0, x1 in ((144, 210), (430, 496)):
        draw.rectangle((x0, 200, x1, 287), outline="#BA753B", width=12)
        draw.rectangle((x0 + 1, 200, x1 - 1, 213), fill=accent)
    draw.polygon([(x + 10, y + 12) for x, y in cup], fill=INK)
    draw.polygon(cup, fill="#C88843", outline=accent, width=3)
    draw.rectangle((205, 176, 434, 199), fill=accent)
    draw.rectangle((225, 199, 252, 262), fill="#F5BA68")
    draw.polygon([(320, 220), (328, 248), (357, 248), (334, 265), (343, 292), (320, 275), (297, 292),
                  (306, 265), (283, 248), (312, 248)], fill="#FFF2BC")
    draw.rectangle((225, 439, 415, 459), fill="#22314A")
    draw.rectangle((292, 446, 348, 451), fill=accent)


HARDWARE = {
    "controller": (controller, "#76EEFF"),
    "handheld": (handheld, "#81F6C8"),
    "arcade": (arcade, "#FFD079"),
    "cartridge": (cartridge, "#BFACFF"),
    "trophy": (trophy, "#FFD079"),
}


def illustration(kind):
    art = Image.new("RGBA", (640, 640))
    hardware, accent = HARDWARE[kind]
    light = Image.new("RGBA", art.size)
    ImageDraw.Draw(light).ellipse((124, 114, 516, 526), fill=accent + "34")
    art.alpha_composite(light.filter(ImageFilter.GaussianBlur(65)))
    guide = Image.new("RGBA", art.size)
    draw = ImageDraw.Draw(guide)
    for p in range(48, 601, 32):
        draw.line((48, p, 592, p), fill="#94BCDF17")
        draw.line((p, 48, p, 592), fill="#94BCDF17")
    draw.rectangle((48, 48, 592, 592), outline="#94BCDF56", width=2)
    for x, y, dx, dy in ((48, 48, 1, 1), (592, 48, -1, 1), (48, 592, 1, -1), (592, 592, -1, -1)):
        draw.line((x + dx * 24, y, x, y, x, y + dy * 24), fill=accent, width=4)
    for x, y in ((92, 113), (550, 108), (89, 522), (550, 544)):
        draw.line((x - 7, y, x + 7, y), fill=accent, width=2)
        draw.line((x, y - 7, x, y + 7), fill=accent, width=2)
    art.alpha_composite(guide)
    hardware(ImageDraw.Draw(art), accent)
    return art
