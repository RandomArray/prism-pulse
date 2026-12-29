"""Bar and phrase structure learned on top of the beat clock.

Every completed beat contributes a timbre vector. A section change shows up as
a jump between the average timbre of the 8 beats before and after a beat. Peaks
of that novelty are folded onto a 32-beat cycle, so recurring 8-bar (or 4-bar)
phrase boundaries accumulate evidence and the next one can be predicted.
"""

from collections import deque

import numpy as np

LENGTH = 32
WINDOW = 8
PEAK = 3
CONFIDENT = .35


class PhraseTracker:
    def __init__(self, meter=4):
        self.meter = meter
        self.length = 8 * meter
        self.reset()

    def reset(self):
        self.features = deque(maxlen=2 * WINDOW)
        self.spread = deque(maxlen=64)
        self.novelty = deque(maxlen=2 * PEAK + 1)
        self.typical = deque(maxlen=48)
        self.accents = np.zeros(self.meter)
        self.bar = 0
        self.boundaries = np.zeros(self.length)

    def add(self, beat, feature, accent):
        """Record the finished beat `beat` (counted from the tempo lock)."""
        self.accents[beat % self.meter] += accent
        if beat % self.meter == self.meter - 1:
            self.accents *= .9
            fold = self.boundaries.reshape(-1, self.meter).sum(axis=0)
            evidence = .5 * min(1., fold.sum() / 4)
            score = evidence * fold / (fold.sum() + 1e-9) + self.accents / (self.accents.sum() + 1e-9)
            best = int(np.argmax(score))
            if score[best] > score[self.bar] + .06:
                self.bar = best
        self.boundaries *= .997
        self.features.append(feature)
        self.spread.append(feature)
        if len(self.features) < 2 * WINDOW:
            return
        rows = np.asarray(self.features)
        scale = np.asarray(self.spread).std(axis=0) + .05
        jump = (rows[WINDOW:].mean(axis=0) - rows[:WINDOW].mean(axis=0)) / scale
        self.novelty.append((beat - WINDOW + 1, float(np.sqrt(np.mean(jump * jump)))))
        self.typical.append(self.novelty[-1][1])
        if len(self.novelty) < self.novelty.maxlen:
            return
        middle, value = self.novelty[PEAK]
        floor = 1.3 * float(np.median(self.typical)) + .05
        if value >= max(d for _, d in self.novelty) and value > floor:
            self.boundaries[middle % self.length] += min(3., value / floor - 1)

    def predict(self):
        """(offset, length, confidence): phrases start on beats where (beat - offset) % length == 0."""
        b = self.boundaries
        total = b.sum()
        if total <= 1e-6:
            return None, self.length, 0.
        k = int(np.argmax(b))
        half = (k + self.length // 2) % self.length
        length, strength = self.length, b[k]
        if b[half] >= .35 * b[k]:
            length, strength = self.length // 2, b[k] + b[half]
        confidence = strength / total * min(1., strength / 1.5)
        return k % length, length, float(confidence)

    def bar_offset(self, phrase_offset=None):
        """Beat number (mod meter) that starts each bar."""
        if phrase_offset is not None:
            return phrase_offset % self.meter
        return self.bar


def phrase_known(frame):
    return frame.phrase_beat is not None and frame.phrase_confidence >= CONFIDENT


def at_boundary(frame, beat, unit):
    """True on the beat that starts a new bar or (when predictable) phrase."""
    if not beat or frame.bpm is None:
        return False
    if unit == "phrase" and phrase_known(frame):
        return frame.phrase_beat == 0
    return frame.bar_beat == 0


def auto_due(frame, beat, age, scene_beats):
    """Auto mode: cut on the next phrase, falling back to bars or a timer."""
    if frame.bpm is None:
        return age >= 22
    if not beat:
        return False
    if phrase_known(frame):
        if frame.phrase_beat == 0 and age >= 8 and scene_beats >= 8:
            return True
        return age >= 60 and frame.bar_beat == 0
    return frame.bar_beat == 0 and scene_beats >= frame.meter * 8 and age >= 12


def phases(frame):
    """(bar_phase, phrase_phase) in 0-1, sweeping smoothly through each bar and phrase."""
    if frame.bpm is None:
        return 0., 0.
    bar = (frame.bar_beat + frame.phase) / frame.meter
    phrase = (frame.phrase_beat + frame.phase) / frame.phrase_length if phrase_known(frame) else 0.
    return bar % 1, phrase % 1
