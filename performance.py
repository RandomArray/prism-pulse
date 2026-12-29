"""Musical motion and transition choices, independent of the OpenGL context."""

import math
import random
from collections import deque
from dataclasses import replace


class Groove:
    """Beat events choose targets. Two low-pass stages ease into each gesture."""

    def __init__(self):
        self.side = 1.
        self.count = 0
        self.cooldown = 0.
        self.target = [0., 0., 0.]
        self.smooth = [0., 0., 0.]
        self.value = [0., 0., 0.]

    def apply(self, frame, analysis, gain=1.):
        dt = min(.1, max(0., frame.delta))
        self.cooldown -= dt
        hit = frame.beat if frame.bpm else frame.onset and self.cooldown <= 0.
        if hit and not frame.gentle:
            self.cooldown = .24
            self.count += 1
            self.side *= -1
            strength = .36 + .4*analysis.kick + .24*analysis.snare
            self.target[0] = self.side * strength
            # Some beats swing through the current form. Others start a new one.
            if self.count % 3 == 1 or analysis.snare > .6 or frame.bar_phase < .04:
                self.target[1] = math.sin(2.4*self.count + frame.seed*math.tau)
        if frame.gentle or gain < .05:
            self.target[:2] = [0., 0.]
        elif not frame.bpm and self.cooldown < -.25:
            self.target[0] = 0.
        pitch = math.log2(max(analysis.melody_hz, 110.) / 440.) * .5
        self.target[2] = min(1., max(-1., pitch)) * analysis.melody_confidence * gain
        rate = min(3., max(1.3, frame.bpm/60)) if frame.bpm else 2.
        for i, speed in enumerate((rate*7., rate*2.6, 8.)):
            a = 1.-math.exp(-dt*speed)
            self.smooth[i] += (self.target[i]-self.smooth[i])*a
            self.value[i] += (self.smooth[i]-self.value[i])*a
        hits = 0. if frame.gentle else gain
        return replace(frame, sway=self.value[0], motif=self.value[1], melody=self.value[2],
                       kick=analysis.kick*hits, snare=analysis.snare*hits, hat=analysis.hat*hits,
                       sub=analysis.sub*gain, melody_hz=analysis.melody_hz,
                       melody_confidence=analysis.melody_confidence*gain, beat_confidence=analysis.confidence)


STYLES = ("fade", "morph", "iris", "ribbon", "prism", "vortex", "curtain", "luma", "wave", "shards",
          "spiral", "weave")


class Transitions:
    """Choose once per take so audio fluctuations cannot switch a running blend."""

    def __init__(self, style="auto"):
        self.style = style
        self.recent = deque(maxlen=4)
        self.count = 0

    def cycle(self):
        options = ("auto", *STYLES)
        self.style = options[(options.index(self.style)+1) % len(options)]

    def choose(self, previous, incoming, frame):
        if frame.gentle:
            return "fade"
        if self.style != "auto":
            return self.style
        choices = ["morph", "morph", "luma", "ribbon", "weave"]
        if "world" in (previous.kind, incoming.kind):
            choices += ["curtain", "iris", "wave", "ribbon"]
        radial = {"wormhole", "event-horizon", "vector-bloom", "kaleido-cathedral", "gyroid-cavern", "mercury-choir",
                  "mandala-engine", "infinite-relic", "galaxy-forge", "storm-cathedral", "mandelbrot-abyss", "hyperbolic-halls",
                  "polytope-120", "infinite-library", "clockwork-canyon", "cylinder-world", "spiral-gallery",
                  "tesseract-library", "living-sun", "rose-window", "ice-crystal",
                  "barrel-wave", "crystal-cave", "thousand-gates", "brilliant-cut", "hopf-fibration",
                  "battle-moon", "trench-run", "first-contact", "total-eclipse", "magnetar",
                  "dyson-swarm", "electron-clouds"}
        if "aurelia-drift" in (previous.id, incoming.id):
            choices += ["weave", "ribbon", "morph"]
        if "tidal-orbit" in (previous.id, incoming.id):
            choices += ["wave", "curtain", "luma"]
        if previous.id in radial or incoming.id in radial:
            choices += ["spiral", "vortex", "iris", "morph"]
        if frame.hat + frame.snare > .6 or frame.bands[2] > .4:
            choices += ["shards", "prism", "weave", "curtain"]
        if frame.sub > .4 or frame.kick > .4:
            choices += ["wave", "iris", "vortex", "spiral"]
        if frame.melody_confidence > .5:
            choices += ["ribbon", "weave", "morph"]
        if frame.phrase_confidence >= .35 and frame.phrase_phase < .08:
            choices += ["prism", "shards", "spiral"]
        # Occasional surprises, with a four-take exclusion window.
        choices = [s for s in choices*3 + list(STYLES) if s not in self.recent]
        rng = random.Random(int(frame.seed * (1 << 32)) + self.count)
        style = rng.choice(choices)
        self.recent.append(style)
        self.count += 1
        return style


def duration(seconds, bpm, gentle):
    """Explicit seconds (including a hard cut) always take precedence."""
    if seconds is not None:
        return seconds
    if gentle:
        return 1.5
    return min(1.6, max(.68, 120./bpm)) if bpm else 1.15
