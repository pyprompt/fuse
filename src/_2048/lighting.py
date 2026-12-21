import asyncio
from pathlib import Path

from views import Effect, Percent, Rectangle, ShaderLibrary, View, ZStack

# The board and tiles also work without Metal. Effects start off because some
# devices draw nothing through the shaders; None here means plain artwork.
library: ShaderLibrary | None = None


def toggle_effects() -> None:
    global library
    try:
        library = None if library is not None else ShaderLibrary(
            path=str(Path(__file__).with_name('effects.metal')))
    except (RuntimeError, ValueError):
        library = None  # The simulator and some devices can't compile them.


def night_sky() -> View:
    sky = Rectangle('#111435')
    if library is None:
        return sky
    # Drive the sky with bonus flashes instead of a full-screen frame clock.
    return sky.color_effect(library, 'aurora')


def animated_edges(sky: View) -> View:
    if library is None:
        return sky
    # Animate only the exposed sky above and below the game.
    for index, edge in enumerate(('top', 'bottom')):
        band = Rectangle('#ffffff').color_effect(library, 'ribbon', float(index), running=True)
        sky = sky.overlay(band.size(height=140), alignment=edge)
    return sky


def illuminate(surface: View, material: float) -> View:
    if library is None:
        return surface
    return surface.color_effect(library, 'forgeLight', material)


def burst(layer: ZStack, x: Percent, y: Percent, level: int, bonus: bool) -> None:
    # Each merged tile still flashes, even during a crowded chain reaction.
    if library is None or len(layer.content) >= 3:
        return
    fx = Rectangle('#ffffff').color_effect(
        library, 'impact', float(level), float(bonus), running=True)
    node = fx.size(width=Percent(56), height=Percent(56)).transform(x, y)
    layer.content.append(node)
    asyncio.get_running_loop().call_later(.65, layer.content.remove, node)


def flash(surface: View) -> None:
    # The shader maps both endpoints to darkness and the midpoint to peak
    # brightness. Alternating endpoints lets every animation produce one pulse.
    if isinstance(surface, Effect):
        surface.progress = 1.0 - surface.progress
