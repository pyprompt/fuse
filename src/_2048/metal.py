"""Load the artwork, which art/draw.py draws. Live lighting lives in effects.metal."""

from functools import lru_cache
from pathlib import Path

IMAGES = Path(__file__).with_name('images')

# Pixels in the images; pitch is the distance between adjacent centers.
BOARD_PX = 1080
TILE_PX = 228
PITCH_PX = 252
# The highest tile 16 cells can reach: 131072, 65536 and so on down to 8 merge with a bonus 8.
HIGHEST = 262144


def tile(value: int) -> bytes:
    return image(str(value))


def chassis() -> bytes:
    return image('chassis')


def logo() -> bytes:
    return image('logo')


@lru_cache(None)
def image(name: str) -> bytes:
    """Read each file once, then reuse it on later moves."""
    return (IMAGES / f'{name}.png').read_bytes()
