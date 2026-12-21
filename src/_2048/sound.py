from array import array
from math import exp, sin, tau
from random import Random
from struct import pack

from audio import AudioError, AudioPlayer

RATE = 22050


def render(notes: tuple[int, ...], glide: bool = False) -> bytes:
    """Mix pitches in hertz into a mono WAV, ready for AudioPlayer."""
    # The optional glide adds a short scrape before the overlapping notes.
    delay = int(0.085 * RATE)
    start = delay if glide else 0
    length = start + delay * len(notes) + int(RATE * 0.28)
    samples = [0.0] * length
    if glide:
        rng = Random(17)
        last = 0.0
        for i in range(start):
            noise = rng.uniform(-1, 1)
            samples[i] = (noise - last) * 0.065 * sin(3.14159*i/start)**2
            last = noise
    for index, pitch in enumerate(notes):
        at = start + index * delay
        for i in range(min(length-at, int(0.35*RATE))):
            t = i / RATE
            phase = tau * pitch * t
            ring = sin(phase) + 0.35*sin(2.71*phase) + 0.14*sin(4.18*phase)
            strike = 0.22 * sin(phase*6.3) * exp(-135*t)
            samples[at+i] += min(i/14, 1) * (0.32*ring*exp(-t*(48 if pitch<300 else 17)) + strike)
    pcm = array('h', (int(30000*max(-1, min(1, x))) for x in samples)).tobytes()
    return pack('<4sI4s4sIHHIIHH4sI', b'RIFF', 36+len(pcm), b'WAVE', b'fmt ',
                16, 1, 1, RATE, RATE*2, 2, 16, b'data', len(pcm)) + pcm


class SoundBank:
    def __init__(self) -> None:
        self.enabled = True
        self.players: dict[str, AudioPlayer] = {}
        for name, notes in {
            'slide': (185,), 'merge': (587,), 'bonus': (659, 988),
            'win': (523, 659, 784, 1047), 'locked': (330, 247, 165),
            'undo': (494, 370), 'start': (392, 587), 'tick': (220,),
        }.items():
            try:
                sound = render(notes, name in ('slide', 'merge', 'bonus', 'win', 'locked'))
                self.players[name] = AudioPlayer(sound, volume=0.55, mix=True)
            except AudioError:
                continue

    def play(self, name: str, rate: float = 1) -> None:
        player = self.players.get(name)
        if player and self.enabled:
            try:
                player.stop()
                player.rate = rate
                player.play()
            except AudioError:
                pass

    def toggle(self) -> None:
        self.enabled = not self.enabled
        if self.enabled:
            self.play('tick')
        else:
            for player in self.players.values():
                player.stop()
