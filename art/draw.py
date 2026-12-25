"""Draw the images in src/_2048/images with Pillow: run it in PyPrompt after changing the art."""

import sys
from io import BytesIO
from math import cos, pi, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from _2048.game import SIDE
from _2048.metal import BOARD_PX, HIGHEST, IMAGES, PITCH_PX, TILE_PX


def png(im: Image.Image) -> bytes:
    out = BytesIO()
    im.save(out, 'PNG', optimize=True)
    return out.getvalue()


def gradient(w: int, h: int, colors: str) -> Image.Image:
    stops = colors.split()
    ramp = Image.new('RGB', (1, len(stops)))
    for i, c in enumerate(stops):
        ImageDraw.Draw(ramp).point((0, i), '#' + c)
    return ramp.resize((1, 2*h), Image.Resampling.BILINEAR).transform(
        (w, h), Image.Transform.AFFINE, (0, 0, .5, .42*h/w, 1.08, .25*h))


def panel(im: Image.Image, inset: int, radius: int, colors: str) -> None:
    side = im.width - 2*inset
    mask = Image.new('L', (side, side))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, side-1, side-1), radius, 255)
    im.paste(gradient(side, side, colors), (inset, inset), mask)


palette = (
    'deffff 87fff0 38d6df', 'f4e3ff d0aeff 957aff', 'ffdfef ff9cd3 ff6fad',
    'ffefd3 ffb686 ff806f', 'ffffbd ffe578 ffa84f', 'd4ffcc 83ffb4 44e39f',
    'ddfaff 85cbff 5e92ff', 'ffe3ff f2a1ff d469ff', 'ffdcd8 ff9393 ff616b',
    'f2ffb5 c6ff74 78eb76', 'ffffff fffbb3 ffd04d',
)


def font(size: int, weight: int = 8) -> ImageFont.FreeTypeFont:
    # The same font on iPhone, then on the Mac.
    for name in ('Core/AvenirNext.ttc', 'Avenir Next.ttc'):
        try:
            return ImageFont.truetype(f'/System/Library/Fonts/{name}', size, index=weight)
        except OSError:
            continue
    raise OSError('Avenir Next is missing')


def tile(value: int) -> bytes:
    im = Image.new('RGBA', (TILE_PX, TILE_PX))
    # Powers of two give consecutive palette indices: 2 → 0, 4 → 1, ...
    colors = palette[(value.bit_length() - 2) % len(palette)]
    panel(im, 0, 42, 'ffffff ' + colors)
    panel(im, 4, 39, colors)
    draw = ImageDraw.Draw(im)
    text = str(value)
    face = font(min(141, 282//len(text)))
    l, t, r, b = draw.textbbox((0, 0), text, font=face)
    center = ((TILE_PX - r - l) // 2, (TILE_PX - b - t) // 2)
    draw.text(center, text, font=face, fill='#141330')
    return png(im)


def chassis() -> bytes:
    im = Image.new('RGBA', (BOARD_PX, BOARD_PX))
    panel(im, 0, 88, '9cfff7 545888 3c3869 9777ce')
    panel(im, 4, 84, '182344 0d102c 1a1338')
    d = ImageDraw.Draw(im)
    margin = (BOARD_PX - TILE_PX - (SIDE - 1) * PITCH_PX) // 2
    positions = [margin + i * PITCH_PX for i in range(SIDE)]
    for x in positions:
        for y in positions:
            box = (x, y, x + TILE_PX - 1, y + TILE_PX - 1)
            d.rounded_rectangle(box, 42, '#242846', '#313556', 3)
    return png(im)


def logo() -> bytes:
    mask = Image.new('L', (640, 166))
    d = ImageDraw.Draw(mask)
    face = font(193, 9)
    d.text((2,-47), 'FUSE', font=face, fill=255)
    im = gradient(640, 166, 'ffffff ffffff c7c1ff')
    im.putalpha(mask)
    d = ImageDraw.Draw(im)
    for x, y, radius, color in [(551,94,64,'#72fff1'), (606,35,30,'#d7adff')]:
        points: list[tuple[float, float]] = []
        for i in range(80):
            a = i*pi/40
            points.append((x+radius*cos(a)**3, y+radius*sin(a)**3))
        d.polygon(points, color)
    return png(im)


def main() -> None:
    IMAGES.mkdir(exist_ok=True)
    (IMAGES / 'chassis.png').write_bytes(chassis())
    (IMAGES / 'logo.png').write_bytes(logo())
    value = 2
    while value <= HIGHEST:
        (IMAGES / f'{value}.png').write_bytes(tile(value))
        value *= 2


if __name__ == '__main__':
    main()
