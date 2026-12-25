"""The best score, kept between launches and synced with iCloud."""

from modeling import model
from storage import Store


@model
class Best:
    score: int = 0


class Record:
    def __init__(self) -> None:
        self.store = Store('fuse.record')
        # Two devices can each make one before they sync, so the highest counts.
        self.best = max(self.store.fetch(Best), key=lambda best: best.score, default=None)
        if self.best is None:
            self.best = Best()
            self.store.insert(self.best)

    @property
    def score(self) -> int:
        return self.best.score

    def update(self, score: int) -> None:
        if score > self.best.score:
            self.best.score = score
