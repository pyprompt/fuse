"""The game rules have no UI dependencies. Try Game().slide(True, False)."""

from dataclasses import dataclass
from random import choice

SIDE = 4
GOAL = 2048
BONUS_STREAK = 3


def line_indices(line: int, vertical: bool, reverse: bool) -> list[int]:
    """Visit a row or column starting at the edge the player swiped toward."""
    order = range(SIDE - 1, -1, -1) if reverse else range(SIDE)
    if vertical:
        return [row * SIDE + line for row in order]
    return [line * SIDE + column for column in order]


@dataclass(frozen=True)
class Game:
    """One immutable turn. Undo can keep the whole snapshot without copying it."""

    # Row-major order: index = row * SIDE + column. Zero denotes an empty cell.
    cells: tuple[int, ...] = (
        0, 0, 0, 0,
        0, 2, 4, 0,
        0, 2, 8, 0,
        0, 0, 0, 0,
    )
    score: int = 0
    streak: int = 0

    def slide(self, vertical: bool, reverse: bool) -> tuple['Game', dict[int, int]]:
        """Return the next turn and a source-to-destination map for animation.

        Two sources sharing a destination represent a merge. The newly spawned
        tile has no source. An empty map means the swipe changed nothing.
        """
        result = [0] * (SIDE * SIDE)
        paths: dict[int, int] = {}
        points = 0
        for index in range(SIDE):
            line = line_indices(index, vertical, reverse)
            sources = [i for i in line if self.cells[i]]
            for target in line:
                if not sources:
                    break
                first = sources.pop(0)
                value = self.cells[first]
                paths[first] = target
                # Only read original tiles: [2, 2, 4] becomes [4, 4], never [8].
                if sources and self.cells[sources[0]] == value:
                    paths[sources.pop(0)] = target
                    value *= 2
                    points += value
                result[target] = value

        # A blocked swipe neither spawns a tile nor breaks a streak.
        if tuple(result) == self.cells:
            return self, {}
        streak = self.streak + 1 if points else 0
        empty = [i for i, value in enumerate(result) if not value]
        # A bonus replaces the normal spawn (five chances of 2 for every 4).
        result[choice(empty)] = 8 if streak == BONUS_STREAK else choice((2, 2, 2, 2, 2, 4))
        return Game(tuple(result), self.score + points, streak % BONUS_STREAK), paths

    def locked(self) -> bool:
        """A full board is stuck only if no neighboring tiles match."""
        # Looking left and up visits each neighboring pair exactly once.
        return all(self.cells) and not any(
            (i % SIDE and self.cells[i - 1] == value)
            or (i >= SIDE and self.cells[i - SIDE] == value)
            for i, value in enumerate(self.cells)
        )
