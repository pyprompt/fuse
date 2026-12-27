"""FUSE screen. Follow Console.swipe or press → move → Game.slide → refresh for one turn."""

import asyncio
import platform

import inputs
from inputs import Key
from views import *

from _2048 import metal
from _2048.game import BONUS_STREAK, GOAL, SIDE, Game
from _2048.lighting import animated_edges, burst, flash, illuminate, night_sky
from _2048.record import Record
from _2048.sound import SoundBank

TILE = metal.TILE_PX * 100 / metal.BOARD_PX  # Percent of the board.
SLIDE = 0.17  # Seconds a move takes.
MINT = '#78f6e5'
SILVER = '#dbdcff'
MAC = platform.system() == 'Darwin'
WATCH = platform.system() == 'watchOS'
# The remote's arrows move the tiles there, so it can't reach a button: its click presses a dialog's first.
TV = platform.system() == 'tvOS'
TV_BOARD = 900  # Of the 960 points between a TV's safe areas.
MOVE = 'Use the arrow keys' if MAC else 'Swipe'
# A new window is wide but low on the Mac and Vision Pro: at this width, all of the game shows.
WIDTH = 380 if MAC or platform.system() == 'visionOS' else 430
STEPS = {
    Key.UP: (0, -1), Key.DOWN: (0, 1), Key.LEFT: (-1, 0), Key.RIGHT: (1, 0),
    'w': (0, -1), 's': (0, 1), 'a': (-1, 0), 'd': (1, 0),
}


def picture(data: bytes) -> Image:
    image = Image(data)
    image.scale_to_fit = True
    return image


def label(text: str) -> View:
    return Text(text).font('caption').bold().monospaced().foreground(SILVER)


def gauge(symbol: str, name: str, value: Text) -> View:
    return Rectangle('#00000000').size(height=150 if TV else 68).overlay(VStack(
        HStack(Image.system(symbol).foreground(MINT), label(name), spacing=5).font('caption'),
        value.font('title2').bold().foreground('#ffffff'),
        spacing=4,
    ))


def control(icon: str, title: str, primary: bool = False) -> View:
    return Rectangle(MINT if primary else '#212246ed', 18).size(height=34 if WATCH else 50).overlay(
        HStack(Image.system(icon), Text(title), spacing=5 if WATCH else 9).bold().font('footnote' if WATCH else 'headline').foreground(
            '#0e1731' if primary else '#ecf2ff'
        )
    ).padding(1).background(Rectangle('#b0fff7' if primary else '#50507a', 19)).shadow(
        12, '#4df7e638' if primary else '#04052255', y=4)


def offset(index: int) -> Percent:
    """Convert a row or column to a center-relative offset on any screen."""
    center = (SIDE - 1) / 2
    return Percent((index - center) * metal.PITCH_PX * 100 / metal.BOARD_PX)


class Console:
    """Keep the view tree alive while swapping immutable game snapshots."""

    def __init__(self) -> None:
        self.game = Game()
        self.history: list[Game] = []
        self.best = Record()
        self.paused = False
        self.score = Text('0')
        self.record = Text('0')
        self.status = Text('')
        self.sparks = [Rectangle('#424566', 3) for _ in range(BONUS_STREAK)]
        self.tiles = ZStack()
        self.dialog = ZStack()
        self.primary: Button | None = None
        self.pieces: dict[int, Transform] = {}
        self.sounds = SoundBank()
        self.speaker = Button(self.sound_icon(), self.toggle_sound)
        self.effects = ZStack()
        self.board = SizeContainer(ZStack(self.tiles, self.effects))
        self.frame = illuminate(picture(metal.chassis()), 0.0)
        self.logo = illuminate(picture(metal.logo()), 2.0)
        self.sky = night_sky()
        self.pan = Pan(self.frame.overlay(self.board), on_end=self.swipe)
        self.window = Window(self.build_watch_layout() if WATCH else self.build_tv_layout() if TV else self.build_layout())
        self.refresh()
        self.listen()

    def listen(self) -> None:
        """Move with the arrow keys or WASD; Return or Space presses a dialog's first button."""
        for key, step in STEPS.items():
            inputs.on_key_down(key, lambda step=step: self.step(*step))
        for key in (Key.RETURN, Key.SPACE):
            inputs.on_key_down(key, self.accept)

    def build_watch_layout(self) -> View:
        """The board in all of the space: the score is the window's title, New game its toolbar's button."""
        meter = HStack(*[spark.size(width=12, height=3) for spark in self.sparks], spacing=3)
        layout = VStack(self.pan.overlay(self.dialog), meter, spacing=3).padding(4, 'bottom')
        # Over a rectangle, which takes just the screen's size, it never scrolls.
        screen = Rectangle('#00000000').overlay(layout).ignores_safe_area('bottom').toolbar(
            Button(Image.system('arrow.clockwise'), self.confirm))
        return screen.button_style('plain').background(self.sky)

    def build_tv_layout(self) -> View:
        """The board as high as the screen, and beside it what the remote can't press: no buttons."""
        metrics = VStack(
            gauge('bolt.fill', 'SCORE', self.score),
            Rectangle('#39414c').size(height=1),
            gauge('trophy.fill', 'BEST', self.record),
            Rectangle('#39414c').size(height=1),
            gauge('scope', 'GOAL', Text('2048')),
            spacing=0,
        ).background(Rectangle('#171838ed', 30)).padding(1).background(Rectangle('#8885cb66', 31))
        meter = HStack(
            Image.system('flame.fill').foreground('#d5acff'),
            *[spark.size(width=44, height=12) for spark in self.sparks],
            spacing=10,
        )
        side = VStack(
            self.logo.size(width=368, height=96).shadow(4, '#000000cc', y=4),
            metrics,
            meter,
            # Two lines high, so nothing moves as the text changes.
            Rectangle('#00000000').size(height=100).overlay(self.status.font('subheadline').foreground(SILVER)),
            spacing=36,
        ).size(width=480)
        board = self.pan.background(Rectangle('#080622', 72).shadow(10, '#08062299', y=6)).overlay(self.dialog)
        layout = HStack(board.size(width=TV_BOARD, height=TV_BOARD), side, spacing=90)
        return layout.size(max_width=float('inf')).button_style('plain').background(animated_edges(self.sky))

    def build_layout(self) -> View:
        """Compose the screen once. Only the board and readouts change per turn."""
        header = HStack(
            self.logo.size(width=184, height=48).shadow(4, '#000000cc', y=4),
            Spacer(),
            self.speaker,
            Button(Image.system('questionmark.circle').font('title2').foreground(SILVER).padding(9), self.help),
        )
        metrics = HStack(
            gauge('bolt.fill', 'SCORE', self.score),
            Rectangle('#39414c').size(width=1, height=35),
            gauge('trophy.fill', 'BEST', self.record),
            Rectangle('#39414c').size(width=1, height=35),
            gauge('scope', 'GOAL', Text('2048')),
            spacing=0,
        ).background(Rectangle('#171838ed', 17)).padding(1).background(Rectangle('#8885cb66', 18))
        deck = HStack(
            Button(control('arrow.uturn.backward', 'Undo'), self.undo),
            Button(control('arrow.clockwise', 'New game', True), self.confirm),
            spacing=12,
        )
        layout = VStack(
            header,
            metrics,
            self.pan.background(Rectangle('#080622', 29).shadow(10, '#08062299', y=6)).overlay(self.dialog),
            HStack(
                self.status.font('subheadline').foreground(SILVER),
                Spacer(),
                Image.system('flame.fill').foreground('#d5acff'),
                *[spark.size(width=15,height=6) for spark in self.sparks],
                spacing=4,
            ).padding(4, 'horizontal'),
            deck,
            spacing=20,
        ).size(max_width=WIDTH).padding(16).size(max_width=float('inf'))  # Centered, also as it scrolls.
        # The last background() fills the window, under its bars, and stays put while the game scrolls.
        return layout.button_style('plain').background(animated_edges(self.sky))

    def sound_icon(self) -> View:
        symbol = 'speaker.wave.2.fill' if self.sounds.enabled else 'speaker.slash.fill'
        return Image.system(symbol).font('headline').foreground(SILVER).size(width=44, height=44)

    def toggle_sound(self) -> None:
        self.sounds.toggle()
        self.speaker.label = self.sound_icon()

    def merge_tile(self, dest: int, other: Transform, bonus: bool) -> None:
        """Once `other` has slid onto the tile at `dest`, keep that one, with a new face and a pop."""
        value = self.game.cells[dest]
        row, column = divmod(dest, SIDE)
        burst(self.effects, offset(column), offset(row), value.bit_length(), bonus or value >= GOAL)
        box = self.pieces[dest].content
        face = picture(metal.tile(value))

        def resize(scale: float) -> None:
            box.width = box.height = Percent(TILE * scale)

        def land() -> None:
            if other in self.tiles.content:  # Not after an undo or restart.
                self.tiles.content.remove(other)
            if isinstance(box.content, Effect):
                box.content.content = face
            else:
                # Without Metal the image sits directly inside the sizing wrapper.
                box.content = face

        def grow() -> None:
            resize(1.18)
            if isinstance(box.content, Effect):
                flash(box.content)

        loop = asyncio.get_running_loop()
        loop.call_later(SLIDE, land)
        loop.call_later(SLIDE, lambda: animate(grow, duration=.08))
        loop.call_later(SLIDE + .09, lambda: animate(lambda: resize(1), duration=.14))

    def slide_tiles(self, paths: dict[int, int], bonus: bool) -> None:
        """Translate the model's move map into changes to existing views."""
        previous = self.pieces
        self.pieces = {}
        for source, dest in paths.items():
            node = previous[source]
            if source % SIDE != dest % SIDE:
                node.x = offset(dest % SIDE)
            if source // SIDE != dest // SIDE:
                node.y = offset(dest // SIDE)
            if dest in self.pieces:
                # Both sources slide here; the first stays.
                self.merge_tile(dest, node, bonus)
            else:
                self.pieces[dest] = node

    def refresh(self, message: str = f'{MOVE} to fuse matching tiles',
                paths: dict[int, int] | None = None, bonus: bool = False) -> None:
        if paths is None:
            # Initial display, restart and undo have no movement map.
            self.tiles.content.clear()
            self.pieces.clear()
        else:
            self.slide_tiles(paths, bonus)

        # After a normal move only the newly spawned tile needs a view.
        for i, value in enumerate(self.game.cells):
            if value and i not in self.pieces:
                surface = illuminate(picture(metal.tile(value)), 1.0)
                piece = surface.size(width=Percent(TILE), height=Percent(TILE)).transform(offset(i % SIDE), offset(i // SIDE))
                self.tiles.content.append(piece)
                self.pieces[i] = piece
        self.best.update(self.game.score)
        self.score.text = str(self.game.score)
        if WATCH:
            self.window.title = self.score.text
        self.record.text = str(self.best.score)
        self.status.text = message
        for i, spark in enumerate(self.sparks):
            spark.color = MINT if i < self.game.streak else '#424566'

    def close(self) -> None:
        self.paused = False
        self.primary = None
        self.dialog.content.clear()

    def prompt(self, title: str, body: str, *buttons: Button) -> None:
        # Pause swipes and moving keys while the dialog owns the board.
        self.close()
        self.paused = True
        self.primary = buttons[0]
        if TV:
            buttons = buttons[:1]
        self.dialog.content.append(Rectangle('#080b10ee', 72 if TV else 21).overlay(
            VStack(
                Text(title).font('footnote').bold().foreground('#ffffff'),
                *buttons,
                spacing=6,
            ).padding(6)
            if WATCH else VStack(
                Text(title).font('title').bold().foreground('#ffffff'),
                Text(body).foreground(SILVER).font('subheadline'),
                *buttons,
                spacing=16,
            ).padding(24)
        ))

    def help(self) -> None:
        self.prompt('How to play', f'{MOVE} to slide every tile. Equal metals fuse into one twice the value. Forge 2048 to win.\n\nMerge on three consecutive moves to fill the flame meter and spawn a bonus 8.',
                    Button(control('checkmark', 'Got it', True), self.close))

    def confirm(self) -> None:
        buttons = [Button(control('arrow.clockwise', 'Restart', True), self.restart),
                   Button(control('xmark', 'Cancel'), self.close)]
        if WATCH and self.history:
            # Its toolbar has room for one button.
            buttons.insert(1, Button(control('arrow.uturn.backward', 'Undo'), self.undo))
        # The Watch has no other place for the best score, and Restart says what it's about.
        title = f'Best: {self.best.score}' if WATCH else 'New game?'
        self.prompt(title, 'Your current board will be cleared.', *buttons)

    def restore(self) -> None:
        self.close()
        self.refresh()
        flash(self.frame)

    def restart(self) -> None:
        self.history.clear()
        self.game = Game()
        self.sounds.play('start')
        animate(self.restore, duration=0.2)

    def undo(self) -> None:
        if not self.history:
            self.status.text = 'No moves to undo'
            self.sounds.play('tick')
            return
        self.game = self.history.pop()
        self.sounds.play('undo')
        animate(self.restore, duration=0.16)

    def move(self, dx: float, dy: float) -> None:
        vertical = abs(dy) > abs(dx)
        game, paths = self.game.slide(vertical, (dy if vertical else dx) > 0)
        if not paths:
            return
        old = self.game
        self.history.append(old)
        self.game = game
        gain = game.score - old.score
        bonus = bool(gain and old.streak == BONUS_STREAK - 1)
        won = max(old.cells) < GOAL <= max(game.cells)
        locked = game.locked()
        message = f'{MOVE} to fuse matching tiles'
        if bonus:
            message = f'+{gain}   •   Bonus 8 forged!'
        elif gain:
            message = f'+{gain}   •   {game.streak}/{BONUS_STREAK} fusion streak'

        # All visual changes in this callback share one animation timeline.
        def commit() -> None:
            self.refresh(message, paths, bonus)
            if gain:
                flash(self.frame)
            if bonus or won:
                flash(self.logo)
                flash(self.sky)
            if locked:
                self.prompt('Board locked', f'Final score: {game.score}',
                            Button(control('arrow.clockwise', 'Play again', True), self.restart),
                            Button(control('arrow.uturn.backward', 'Undo'), self.undo))
            elif won:
                self.prompt('2048 forged!', 'You reached the goal. Keep fusing for a higher score.',
                            Button(control('play.fill', 'Continue', True), self.close))

        cue = 'bonus' if bonus else 'merge' if gain else 'slide'
        if won or locked:
            cue = 'win' if won else 'locked'
        self.sounds.play(cue, 1.12 if cue == 'merge' and old.streak else 1.0)
        animate(commit, duration=SLIDE)

    def step(self, dx: int, dy: int) -> None:
        if not self.paused:
            self.move(dx, dy)

    def accept(self) -> None:
        if self.primary is not None and self.primary.action:
            self.primary.action()

    def swipe(self, translation: Vector2) -> None:
        """Move once a finger lifts, unless it barely moved or a dialog owns the board."""
        dx, dy = translation
        if not self.paused and max(abs(dx), abs(dy)) >= 18:
            self.move(dx, dy)


console = Console()
