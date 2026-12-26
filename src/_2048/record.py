"""The best score, kept between launches and synced with iCloud."""

from modeling import model
from storage import Store


@model
class Best:
    score: int = 0


class Record:
    def __init__(self) -> None:
        self.store = Store('fuse.record')
        best = self.stored()
        self.score = best.score if best else 0

    def stored(self) -> Best | None:
        # Two devices can each store one before they sync, so the highest counts.
        return max(self.store.fetch(Best), key=lambda best: best.score, default=None)

    def update(self, score: int) -> None:
        if score <= self.score:
            return
        # Read again: another device may have beaten it since.
        best = self.stored()
        if best is None:
            self.store.insert(Best(score))
        elif score > best.score:
            best.score = score
        else:
            score = best.score
        self.score = score
