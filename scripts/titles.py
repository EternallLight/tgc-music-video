import argparse
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFilter, ImageFont

import mv


def checked_font(path, text):
    if not path or not Path(path).expanduser().is_file():
        mv.die(f"clip.json: set 'font' to a .ttf or .otf file that has your letters (now {path!r})")
    path = str(Path(path).expanduser())
    letters = TTFont(path, fontNumber=0).getBestCmap()
    missing = sorted({ch for ch in text if not ch.isspace() and ord(ch) not in letters})
    if missing:
        mv.die(f"the font {path} has no letters for: {' '.join(missing)}. Choose another font")
    return path


def key(path):
    image = Image.open(path)
    if image.mode == "RGBA" and image.getchannel("A").getextrema()[0] < 255:
        return image.crop(image.getchannel("A").getbbox())
    r, g, b = image.convert("RGB").split()
    other = ImageChops.lighter(r, b)
    alpha = ImageChops.subtract(g, other).point(lambda v: max(0, min(255, int(255 - (v - 20) * 255 / 130))))
    box = alpha.point(lambda v: 255 * (v > 60)).getbbox()
    if alpha.getextrema()[0] > 60:
        mv.die(f"{path} has no flat green background to remove")
    return Image.merge("RGBA", (r, ImageChops.darker(g, other), b, alpha)).crop(box)


def shadowed(layer, blur, strength):
    shade = Image.new("RGBA", layer.size)
    shade.putalpha(layer.getchannel("A").filter(ImageFilter.GaussianBlur(blur)).point(lambda v: min(225, int(v * strength))))
    shade.alpha_composite(layer)
    return shade


def wrap(text, font, width):
    glue = " " if " " in text else ""
    rows = [""]
    for part in text.split(" ") if glue else text:
        longer = rows[-1] + glue * bool(rows[-1]) + part
        if rows[-1] and font.getlength(longer) > width:
            rows.append(part)
        else:
            rows[-1] = longer
    return rows


def write(size, rows, path, color, middle_x, top, height, width):
    layer = Image.new("RGBA", size)
    draw = ImageDraw.Draw(layer)
    y = top
    for text in rows:
        px = height
        while ImageFont.truetype(path, px).getlength(text) > width and px > 8:
            px -= 1
        draw.text((middle_x, y), text, font=ImageFont.truetype(path, px), fill=ImageColor.getrgb(color), anchor="ma")
        y += int(height * 1.3)
    return shadowed(layer, size[1] * 0.006, 3)


def subtitle(size, lines, path, height, colors):
    w, h = size
    out = Image.new("RGBA", size)
    font = ImageFont.truetype(path, height)
    blocks = [(wrap(l["text"], font, w * 0.86)[:3], color) for l, color in zip(lines, colors)]
    y = int(h * 0.94) - int(height * 1.3) * sum(len(rows) for rows, _ in blocks)
    for rows, color in blocks:
        out.alpha_composite(write(size, rows, path, color, w // 2, y, height, w * 0.92))
        y += int(height * 1.3) * len(rows)
    return out


def title_layer(size, picture, x=0.5, y=0.4, width=0.8, height=0.5, credit=None, font=None):
    w, h = size
    art = key(picture)
    k = min(w * width / art.width, h * height / art.height)
    art = art.resize((max(1, int(art.width * k)), max(1, int(art.height * k))), Image.LANCZOS)
    left, top = int(w * x) - art.width // 2, int(h * y) - art.height // 2
    layer = Image.new("RGBA", size)
    layer.paste(art, (left, top))
    out = shadowed(layer, h * 0.02, 1.6)
    if credit:
        out.alpha_composite(write(size, [credit], checked_font(font, credit), "#F0E8D6", left + art.width // 2,
                                  top + art.height + int(h * 0.035), int(h * 0.036), w * width))
    return out


def cover(a):
    size = (2560, 1440)
    art = Image.open(a.art).convert("RGBA")
    k = max(size[0] / art.width, size[1] / art.height)
    art = art.resize((round(art.width * k), round(art.height * k)), Image.LANCZOS)
    left, top = (art.width - size[0]) // 2, (art.height - size[1]) // 2
    art = art.crop((left, top, left + size[0], top + size[1]))
    font = a.font or (mv.config().get("font") if a.credit else None)
    art.alpha_composite(title_layer(size, a.title, a.x, a.y, a.width, 0.7, a.credit, font))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    full = art.convert("RGB")
    quality = 92
    full.save(out, quality=quality, subsampling=0)
    while out.stat().st_size > 2_000_000 and quality > 60:
        quality -= 4
        full.save(out, quality=quality)
    small = Image.new("RGB", (320 + 168 + 48, 212), "#0F0F0F")
    for px, x in ((320, 16), (168, 352)):
        small.paste(full.resize((px, round(px * 9 / 16)), Image.LANCZOS), (x, 16))
    preview = out.with_name(out.stem + "-small.png")
    small.save(preview)
    print(f"{out} ({out.stat().st_size // 1024} KB), small sizes in {preview}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(prog="run titles")
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("key", help="remove the flat green background")
    s.add_argument("picture")
    s.add_argument("out")
    s = sub.add_parser("cover", help="put the title on the cover art and test it small")
    s.add_argument("--art", required=True)
    s.add_argument("--title", required=True)
    s.add_argument("--credit")
    s.add_argument("--font")
    s.add_argument("--x", type=float, default=0.28, help="middle of the title, 0 to 1")
    s.add_argument("--y", type=float, default=0.45)
    s.add_argument("--width", type=float, default=0.5)
    s.add_argument("--out", default="out/cover.jpg")
    a = p.parse_args()
    if a.command == "key":
        key(a.picture).save(a.out)
        print(a.out)
    else:
        cover(a)
