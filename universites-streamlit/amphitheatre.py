"""Construit les images du pictogramme d’ouverture à partir des effectifs du panel."""
from functools import lru_cache
from io import BytesIO
from math import cos, pi, sin
from random import Random

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 1560, 800
ROWS = (17, 16, 15, 14, 13, 12, 11, 10, 9)
SHIRTS = ("#8c66be", "#c48ca6", "#d9c9e8", "#668e86", "#d6ac62", "#6752a2", "#e7d8c6")
SKINS = ("#f0c399", "#c9865e", "#8d563a", "#e3a778", "#6e422f", "#ac714f")
HAIR = ("#2b1d29", "#573122", "#9d5a39", "#d1a462", "#3b2538", "#6d4331")


@lru_cache(maxsize=12)
def font(size, bold=False):
    candidates = ("DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf",
                  "/System/Library/Fonts/Supplemental/Arial Bold.ttf") if bold else (
        "DejaVuSans.ttf", "Arial.ttf", "arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
    )
    for name in candidates:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def number(n):
    return f"{n:,}".replace(",", " ")


def signed(n):
    return ("+" if n > 0 else "−" if n < 0 else "") + number(abs(n))


@lru_cache(maxsize=1)
def backdrop():
    image = Image.new("RGB", (78, 40))
    pixels = []
    for y in range(image.height):
        level = y / (image.height-1)
        for x in range(image.width):
            center = 1 - abs((x / (image.width-1)) * 2 - 1) ** 1.4
            glow = (level ** 1.8) * (.44 + .56*center)
            pixels.append((int(21+65*glow), int(14+32*glow), int(28+75*glow)))
    image.putdata(pixels)
    return image.resize((WIDTH, HEIGHT), Image.Resampling.BICUBIC)


def star(draw, x, y, radius):
    vertices = []
    for k in range(16):
        angle = k*pi/8 - pi/2
        distance = radius if k % 2 == 0 else radius * .35
        vertices.append((x + cos(angle)*distance, y + sin(angle)*distance))
    draw.polygon(vertices, fill="#fae2a7")


def portrait(draw, x, y, size, rank, added):
    rng = Random(rank)
    skin, shirt, hair = rng.choice(SKINS), rng.choice(SHIRTS), rng.choice(HAIR)
    variant = rng.randrange(5)
    def rect(a, b, c, d):
        return (x + a*size, y + b*size, x + c*size, y + d*size)
    if added:
        draw.ellipse(rect(-.59, -.80, .59, .39), fill="#75536c", outline="#e5bd75", width=2)
    if variant in (0, 1):
        draw.rounded_rectangle(rect(-.33, -.62, .33, .18), radius=int(size*.27), fill=hair)
    draw.ellipse(rect(-.48, -.10, .48, .48), fill=shirt)
    draw.rectangle(rect(-.11, -.23, .11, -.01), fill=skin)
    draw.ellipse(rect(-.27, -.59, .27, -.10), fill=skin)
    draw.pieslice(rect(-.30, -.66, .30, -.09), start=180, end=360, fill=hair)
    if variant == 2:
        draw.ellipse(rect(.04, -.77, .25, -.59), fill=hair)
    if variant == 3:
        draw.arc(rect(-.28, -.51, .28, -.25), start=185, end=350, fill="#382536", width=2)
    if variant == 4:
        draw.rounded_rectangle(rect(-.29, -.62, .31, -.49), radius=max(2,int(size*.08)), fill=shirt)
        draw.rectangle(rect(.20, -.53, .42, -.49), fill=shirt)
    if rank % 9 == 0:
        draw.rounded_rectangle(rect(-.18, .05, .18, .29), radius=2, fill="#e9dded")
    if added:
        star(draw, x, y-.87*size, size*.16)


@lru_cache(maxsize=12)
def render(year, count, baseline):
    frame = backdrop().copy()
    draw = ImageDraw.Draw(frame)
    occupied, initial = round(count / 10_000), round(baseline / 10_000)
    if occupied > sum(ROWS):
        raise ValueError("Le nombre de silhouettes dépasse la capacité de l’amphithéâtre.")
    draw.text((64, 51), "UNIVERSITÉS PUBLIQUES FRANÇAISES", fill="#dec4ee", font=font(19, True))
    draw.text((62, 93), f"Rentrée {year}.", fill="#fffdfd", font=font(58, True))

    for row, seats in enumerate(ROWS):
        width = 1514 - 69*row
        left = (WIDTH - width)/2
        level = 211 + 45*row
        bend = 23 + 3.6*row
        size = 39 + 2.8*row
        curve = [(left+width*t/90, level + bend*(2*t/90-1)**2) for t in range(91)]
        for col in range(seats):
            offset = (col+.5)/seats
            x = left + width*offset
            y = level + bend*(2*offset-1)**2 - 16
            rank = sum(ROWS[row+1:]) + col
            draw.rounded_rectangle((x-size*.32,y-size*.64,x+size*.32,y+size*.11),
                                   radius=5, fill="#582c7c")
            if rank < occupied:
                portrait(draw, x, y, size, rank, rank >= initial)
        thickness = 11 + row
        desk = curve + [(x, y+thickness) for x, y in reversed(curve)]
        draw.polygon(desk, fill="#603d2c")
        draw.line(curve, fill="#bc905d", width=2)

    total = number(count)
    draw.text((WIDTH/2+3, 695), total, fill="#2a1738", font=font(113, True), anchor="mm")
    draw.text((WIDTH/2, 691), total, fill="#fffdfd", font=font(113, True), anchor="mm")
    delta = "Point de départ du panel" if year == 2015 else f"{signed(count-baseline)} inscrits depuis 2015"
    draw.text((WIDTH/2, 757), delta, fill="#f3d18e", font=font(24, True), anchor="mm")
    output = BytesIO()
    frame.save(output, format="PNG")
    return output.getvalue()
