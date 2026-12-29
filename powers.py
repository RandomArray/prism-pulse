"""Performance abilities, the effects rack and saved moments. Nothing here touches OpenGL."""

import json
import math
import random
from dataclasses import dataclass

ABILITIES = 3
# Scenes that do not declare their own abilities get these three from the host.
HOST_ABILITIES = ("Shockwave", "Starburst", "Time Surge")
LENSES = ("off", "mirror", "kaleido", "droste", "planet", "liquid", "crystal", "slices", "prism")
LOOKS = ("off", "ember", "abyss", "noir", "acid", "hologram", "etching", "dream")
FUSIONS = ("screen", "veil", "refract", "orbit", "invert")
REST = 1000.


class Powers:
    """Three envelopes per scene. Tap for a burst, hold to sustain, let go to decay."""

    MIN_HOLD = .5

    def __init__(self, seed=None):
        self.random = random.Random(seed)
        self.auto = True
        self.level = [0.] * ABILITIES
        self.age = [REST] * ABILITIES
        self.held = [False] * ABILITIES
        self.beats = 0
        self.idle = 0.
        self.previous_phrase = 0.
        self.last = None

    def press(self, index, hold=True):
        self.age[index] = 0.
        self.held[index] = hold
        self.last = index
        self.beats = 0
        self.idle = 0.

    def release(self, index):
        self.held[index] = False

    def reset(self):
        """A new scene starts at rest, but a key that is still down keeps working."""
        self.level = [0.] * ABILITIES
        self.age = [0. if held else REST for held in self.held]
        self.beats = 0
        self.idle = 0.

    def _autopilot(self, dt, beat, bpm, phrase, confidence, sounding):
        """Fire on phrase starts, or every 16 beats while the song structure is unknown."""
        wrapped = confidence >= .35 and phrase + .5 < self.previous_phrase
        self.previous_phrase = phrase
        self.beats += bool(beat)
        self.idle += dt
        due = wrapped or (self.beats >= 16 if bpm else sounding and self.idle > 14.)
        if due and not any(self.held):
            self.press(self.random.choice([i for i in range(ABILITIES) if i != self.last]), hold=False)

    def update(self, dt, beat=False, bpm=0., phrase=0., confidence=0., sounding=False, gentle=False):
        dt = min(.1, max(0., dt))
        if self.auto and not gentle:
            self._autopilot(dt, beat, bpm, phrase, confidence, sounding)
        for i in range(ABILITIES):
            on = self.held[i] or self.age[i] < self.MIN_HOLD
            rate = (1.2 if gentle else 6.5) if on else 1.05
            target = (.4 if gentle else 1.) if on else 0.
            self.level[i] += (target - self.level[i]) * (1. - math.exp(-dt * rate))
            if self.level[i] < .002 and not on:
                self.level[i] = 0.
            self.age[i] = min(REST, self.age[i] + dt)
        return tuple(self.level), tuple(self.age)


@dataclass(frozen=True)
class RackState:
    lens: int = 0
    previous_lens: int = 0
    lens_mix: float = 1.
    amount: float = .6
    look: int = 0
    previous_look: int = 0
    look_mix: float = 1.
    fusion: int = 0
    layer_mix: float = 0.


class Rack:
    """Lens, look and scene-fusion choices. Every change cross-fades instead of popping."""

    def __init__(self, seed=None):
        self.random = random.Random(seed)
        self.lens = self.look = self.fusion = 0
        self.previous_lens = self.previous_look = 0
        self.lens_mix = self.look_mix = 1.
        self.layer_mix = 0.
        self.amount = .6
        self.wild = False

    def set_lens(self, index):
        if index != self.lens:
            self.previous_lens, self.lens, self.lens_mix = self.lens, index, 0.

    def set_look(self, index):
        if index != self.look:
            self.previous_look, self.look, self.look_mix = self.look, index, 0.

    def cycle_lens(self, step=1):
        self.set_lens((self.lens + step) % len(LENSES))

    def cycle_look(self, step=1):
        self.set_look((self.look + step) % len(LOOKS))

    def cycle_fusion(self, step=1):
        self.fusion = (self.fusion + step) % len(FUSIONS)

    def adjust(self, change):
        self.amount = min(1., max(0., self.amount + change))

    def clear(self):
        self.set_lens(0)
        self.set_look(0)

    def mutate(self, gentle=False):
        """Wild mode: roll a new combination. Returns whether to fuse in a second scene."""
        roll = self.random.random
        # Plain views come up often enough for the scenes themselves to breathe.
        self.set_lens(0 if gentle or roll() < .45 else self.random.randrange(1, len(LENSES)))
        self.set_look(0 if roll() < .5 else self.random.randrange(1, len(LOOKS)))
        self.fusion = self.random.randrange(len(FUSIONS))
        self.amount = .35 + .5 * roll()
        return not gentle and roll() < .35

    def update(self, dt, fused=False):
        dt = min(.1, max(0., dt))
        self.lens_mix = min(1., self.lens_mix + dt / .6)
        self.look_mix = min(1., self.look_mix + dt / .6)
        self.layer_mix += ((1. if fused else 0.) - self.layer_mix) * (1. - math.exp(-dt * 3.))
        if self.layer_mix < .004 and not fused:
            self.layer_mix = 0.
        return RackState(self.lens, self.previous_lens, self.lens_mix, self.amount,
                         self.look, self.previous_look, self.look_mix, self.fusion, self.layer_mix)

    def describe(self, layer=None):
        words = []
        if self.lens:
            words.append(f"Lens {LENSES[self.lens].title()} {self.amount:.2f}")
        if self.look:
            words.append(f"Look {LOOKS[self.look].title()}")
        if layer:
            words.append(f"Fused with {layer} ({FUSIONS[self.fusion]})")
        if self.wild:
            words.append("Wild")
        return "  |  ".join(words)


class Quality:
    """Trade resolution for frame rate on slow GPUs, and creep back up when there is headroom."""

    LOW = .45

    def __init__(self, enabled=True, target=60.):
        self.enabled = enabled
        self.slow = 1.28 / target
        self.scale = 1.
        self.average = 1. / target
        self.settle = 1.
        self.good = 0.
        self.patience = 12.
        self.key = None
        self.learned = {}

    def reset(self, key=None):
        """Start a scene at the scale it settled on last time, and ignore the busy frames of the blend."""
        self.learned[self.key] = self.scale
        self.key = key
        self.scale, self.settle, self.good, self.patience = self.learned.get(key, 1.), 2., 0., 12.
        self.average = self.slow / 1.28

    def update(self, dt):
        if not self.enabled:
            return 1.
        dt = min(.12, dt)
        if self.settle > 0:
            self.settle -= dt
            return self.scale
        self.average += (dt - self.average) * .06
        if self.average > self.slow and self.scale > self.LOW:
            # Pixel cost goes with the square of the scale. Step most of the way there.
            step = max(.72, min(.94, math.sqrt(self.slow / self.average)))
            self.scale = max(self.LOW, self.scale * step)
            self.average = self.slow / 1.28
            self.settle, self.good = .5, 0.
            self.patience = min(120., self.patience * 1.6)
        elif self.average <= self.slow:
            self.good += dt
            if self.good > self.patience and self.scale < 1.:
                self.scale = min(1., self.scale * 1.1)
                self.settle, self.good = .5, 0.
        return self.scale


@dataclass
class Moment:
    """Everything needed to come back to a picture you liked."""
    preset: str
    seed: float
    knobs: tuple
    lens: str = "off"
    look: str = "off"
    amount: float = .6
    layer: str | None = None
    layer_seed: float = 0.
    fusion: str = "screen"


class Moments:
    def __init__(self, path):
        self.path = path
        self.index = -1
        self.items = []
        try:
            for item in json.loads(path.read_text(encoding="utf-8")):
                moment = Moment(**item)
                if (isinstance(moment.preset, str) and len(moment.knobs) == 4
                        and moment.lens in LENSES and moment.look in LOOKS and moment.fusion in FUSIONS):
                    moment.knobs = tuple(min(1., max(0., float(k))) for k in moment.knobs)
                    moment.seed, moment.layer_seed = float(moment.seed), float(moment.layer_seed)
                    moment.amount = min(1., max(0., float(moment.amount)))
                    self.items.append(moment)
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError) as exc:
            # Never overwrite a file we could not read.
            print(f"Could not read {path}: {exc}. New moments will not be saved.")
            self.path = None

    def save(self, moment):
        """Append and write. Returns False when the file could not be written."""
        self.items.append(moment)
        self.index = len(self.items) - 1
        if self.path is None:
            return False
        try:
            self.path.write_text(json.dumps([vars(item) for item in self.items], indent=2) + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"Could not save {self.path}: {exc}")
            return False
        return True

    def recall(self, available):
        """Step to the next saved moment whose scenes are installed."""
        for _ in self.items:
            self.index = (self.index + 1) % len(self.items)
            moment = self.items[self.index]
            if moment.preset in available:
                return moment
        return None
