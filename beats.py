"""Streaming spectrum, transient detection and a confidence-gated beat clock."""

from collections import deque
from dataclasses import dataclass

import numpy as np

from phrases import CONFIDENT, LENGTH, PhraseTracker

@dataclass(frozen=True)
class Frame:
    bands: tuple[float, float, float] = (0.0, 0.0, 0.0)
    onset: int = 0
    beat: int = 0
    bpm: float | None = None
    phase: float = 0.0
    bar_beat: int = 0
    phrase_beat: int | None = None
    phrase_length: int = LENGTH
    phrase_confidence: float = 0.0
    meter: int = 4
    kick: float = 0.
    snare: float = 0.
    hat: float = 0.
    sub: float = 0.
    melody_hz: float = 0.
    melody_confidence: float = 0.
    confidence: float = 0.


class BeatTracker:
    def __init__(self, rate, channels=1, meter=4, bpm_range=(60, 195)):
        if not 2 <= meter <= 12 or not 50 <= bpm_range[0] < bpm_range[1] <= 240:
            raise ValueError("Expected 2-12 beats per bar and a tempo range within 50-240 BPM")
        self.meter = meter
        self.bpm_range = bpm_range
        self.channels = channels
        self.hop = round(rate * .01)
        self.step = self.hop / rate
        self.size = 4096 if rate >= 64000 else 2048
        self.window = np.hanning(self.size)[:, None]
        self.gain = 2 / self.window.sum()
        hz = np.fft.rfftfreq(self.size, 1 / rate)
        self.groups = [(hz >= lo) & (hz < hi)
                       for lo, hi in [(35, 180), (180, 2200), (2200, 12000)]]
        self.weights = [w / max(1, g.sum()) ** .25
                        for w, g in zip((1, .75, .5), self.groups)]
        self.hz = hz
        self.kick_bins = (hz >= 48) & (hz < 155)
        self.hat_bins = (hz >= 5500) & (hz < 16000)
        # A longer window resolves the sub octave and separates pitched partials.
        self.tone_window = np.hanning(self.hop*10)[:, None]
        self.tone_hz = np.fft.rfftfreq(len(self.tone_window), 1/rate)
        self.sub_bins = (self.tone_hz >= 24) & (self.tone_hz < 65)
        self.notes = np.flatnonzero((self.tone_hz >= 150) & (self.tone_hz <= min(1450, rate/8)))
        edges = np.geomspace(35, min(16000, hz[-1]), 9)
        self.timbre = [(hz >= lo) & (hz < hi) for lo, hi in zip(edges, edges[1:])]
        self.phrases = PhraseTracker(meter)
        self.reset()

    def reset(self):
        self.buffer = np.empty((0, self.channels), dtype=np.float32)
        self.previous = None
        self.tone_audio = np.zeros((len(self.tone_window), self.channels), "f4")
        self.sub = self.melody_hz = self.melody_confidence = 0.
        self.pitch_candidate = 0.
        self.levels = np.zeros(3)
        self.flux = deque(maxlen=52)
        self.history = deque(maxlen=800)
        self.band_flux = deque(maxlen=800)
        self.attacks = np.zeros(3)
        self.recent_peak = np.full(3, .08)
        self.confidence = 0.
        self.misses = 0
        self.tick = self.onsets = self.beats = 0
        self.last_onset = self.last_beat = -1000
        self.period = self.next_beat = None
        self.recent_period = self.challenger = None
        self.last_supported = -1000
        self._new_lock()
        self.waveform = np.zeros(self.size)
        self.spectrum = np.zeros(len(self.hz))

    def push(self, pcm):
        self.buffer = np.concatenate((self.buffer, pcm.reshape(-1, self.channels)))
        cursor = 0
        while cursor + self.size <= len(self.buffer):
            self._step(self.buffer[cursor:cursor + self.size])
            cursor += self.hop
        self.buffer = self.buffer[cursor:].copy()
        number = self.lock_beats - 1
        offset, length, confidence = self.phrases.predict() if self.period else (None, self.phrases.length, 0.)
        bar = self.phrases.bar_offset(offset if confidence >= CONFIDENT else None)
        return Frame(tuple(self.levels), self.onsets, self.beats,
                     60 / (self.period * self.step) if self.period else None,
                     float(np.clip(1 - (self.next_beat - self.tick) / self.period, 0, 1))
                     if self.period else 0.,
                     (number - bar) % self.meter if number >= 0 else 0,
                     (number - offset) % length if offset is not None and number >= 0 else None,
                     length, confidence, self.meter, *self.attacks, self.sub, self.melody_hz,
                     self.melody_confidence, self.confidence)

    def _new_lock(self):
        self.lock_beats = 0
        self.pending = None
        self.phrases.reset()

    def audio_texture(self, width, gain):
        hz = np.geomspace(35, min(self.hz[-1], 18000), width)
        bins = np.arange(0, self.size, self.size / width)[:width]
        spectrum = np.log1p(70 * np.interp(hz, self.hz, self.spectrum)) / 2.9
        waveform = np.interp(bins, np.arange(self.size), self.waveform)
        return (np.stack((spectrum.clip(0, 1), waveform.clip(-1, 1))) * gain).astype("f4")

    def _tones(self, samples):
        self.tone_audio[:-self.hop] = self.tone_audio[self.hop:]
        self.tone_audio[-self.hop:] = samples[-self.hop:]
        if self.tick % 3:
            return
        spectrum = np.fft.rfft(self.tone_audio * self.tone_window, axis=0)
        mag = np.sqrt(np.mean(np.abs(spectrum)**2, axis=1)) * (4/len(self.tone_window))
        sub = min(1., np.log1p(16*np.linalg.norm(mag[self.sub_bins])) / 2.)
        self.sub += (.28 if sub > self.sub else .11)*(sub-self.sub)

        # Score stable fundamentals with supporting harmonics, ignoring broadband
        # attacks. Log-parabolic interpolation gives pitch between FFT bins.
        bins = self.notes
        score = mag[bins] + .48*mag[2*bins] + .28*mag[3*bins] + .16*mag[4*bins]
        score *= (mag[bins] > mag[bins-1]) & (mag[bins] >= mag[bins+1])
        k = bins[np.argmax(score)]
        peak = mag[k]
        confidence = np.clip((peak/(np.linalg.norm(mag[bins])+.003)-.22)*2., 0., 1.)
        confidence *= min(1., peak/.012)
        if confidence > .1:
            x, y, z = np.log(mag[k-1:k+2] + 1e-9)
            fraction = np.clip(.5*(x-z)/min(-1e-8, x-2*y+z), -.5, .5)
            pitch = (k + fraction)*self.tone_hz[1]
            if abs(pitch-self.pitch_candidate) < pitch*.045:
                self.melody_hz = pitch
            else:
                confidence = 0.
            self.pitch_candidate = pitch
        else:
            self.pitch_candidate = 0.
        self.melody_confidence += .34*(confidence-self.melody_confidence)
        if self.melody_confidence < .015:
            self.melody_hz = 0.

    def _step(self, samples):
        self.tick += 1
        self._tones(samples)
        fft = np.fft.rfft(samples * self.window, axis=0)
        mag = np.sqrt(np.mean(np.abs(fft) ** 2, axis=1)) * self.gain
        self.spectrum = mag
        self.waveform = samples[:, np.argmax(np.einsum("ij,ij->j", samples, samples))]
        energy = np.array([np.linalg.norm(mag[g]) for g in self.groups])
        timbre = np.log1p(100 * np.array([np.linalg.norm(mag[g]) for g in self.timbre]))
        levels = np.clip(np.log1p(14 * energy) / 1.8, 0, 1)
        self.levels += np.where(levels > self.levels, .36, .065) * (levels - self.levels)
        spectrum = np.log1p(120 * mag)
        if self.previous is None:
            self.previous = spectrum
            return
        rise = np.maximum(0, spectrum - self.previous)
        self.previous = spectrum
        flux = np.array([w * np.linalg.norm(rise[g]) for w, g in zip(self.weights, self.groups)])
        self.band_flux.append(flux)
        hits = np.array([np.linalg.norm(rise[self.kick_bins]), flux[1],
                         .2*np.linalg.norm(rise[self.hat_bins])])
        self.recent_peak = np.maximum(.995*self.recent_peak, hits)
        attacks = np.maximum(0., hits - .04) / (.12 + self.recent_peak)
        # Reject steady low tones and give the hat channel a shorter release.
        attacks[0] *= min(1., np.linalg.norm(mag[self.kick_bins])/.052)
        attacks[2] *= min(1., np.linalg.norm(mag[self.hat_bins])/.012)
        self.attacks = np.maximum(self.attacks * [.87, .82, .74], attacks)
        novelty = float(flux.sum())
        self.history.append((self.tick, timbre, float(energy[0])))
        if len(self.flux) >= 4:
            left, peak = self.flux[-2], self.flux[-1]
            recent = np.asarray(self.flux)[:-1]
            center = np.median(recent)
            threshold = max(.045, center + 3 * np.median(np.abs(recent - center)))
            if peak > threshold and peak > left and peak >= novelty and self.tick - 1 - self.last_onset >= 6:
                self._onset(self.tick - 1)
        self.flux.append(novelty)

        if self.tick - self.last_onset > max(100, 2.5 * (self.period or 0)):
            if self.period is not None:
                self.band_flux.clear()
            self._unlock()
        elif self.tick % 50 == 0 and len(self.band_flux) >= 360:
            self._estimate_period()

        if self.next_beat is not None and self.tick >= self.next_beat:
            self._beat(self.tick)

    def _onset(self, tick):
        self.onsets += 1
        self.last_onset = tick
        if self.next_beat is None:
            return
        # Correct the running grid gently. Ghost notes must not restart the clock.
        error = (tick - self.next_beat + .5*self.period) % self.period - .5*self.period
        if abs(error) < .1*self.period:
            self.next_beat += .14*error

    def _beat(self, tick):
        self.beats += 1
        self.last_beat = tick
        self.next_beat += self.period
        if self.pending is not None:
            start, number = self.pending
            rows = [timbre for when, timbre, _ in self.history if start <= when < tick]
            if rows:
                low, high = start - .15 * self.period, start + .25 * self.period
                accent = max((bass for when, _, bass in self.history if low <= when <= high), default=0.)
                self.phrases.add(number, np.mean(rows, axis=0), accent)
        self.pending = (tick, self.lock_beats)
        self.lock_beats += 1

    def _unlock(self):
        self.period = self.next_beat = None
        self.challenger = None
        self.confidence = 0.
        self.misses = 0

    def _candidates(self):
        """Normalized, multiband periodicity across the beat, backbeat and bar."""
        bands = np.asarray(self.band_flux)
        # Limit the influence of individual fills and normalize for changing mixes.
        cap = np.maximum(.055, np.quantile(bands, .99, axis=0))
        values = np.minimum(bands, cap*1.5) / cap
        combined = values @ [1., .86, .36]
        signals = np.column_stack((combined, values))
        kernel = [.12, .23, .30, .23, .12]
        signals = np.stack([np.convolve(x, kernel, mode="same") for x in signals.T])
        accent = signals[0].copy()
        signals -= signals.mean(axis=1, keepdims=True)
        n = len(bands)
        # Normalize each lag by the energy in its overlapping windows only.
        corr = np.zeros(n)
        band_corr = []
        for weight, x in zip((.48, .21, .20, .11), signals):
            energy = np.r_[0., np.cumsum(x*x)]
            denom = np.sqrt(energy[:0:-1] * (energy[-1] - energy[:-1]))
            band_corr.append(np.correlate(x, x, mode="full")[n-1:] / (denom + .03))
            corr += weight * band_corr[-1]
        lo, hi = self.bpm_range
        lags = np.arange(60/(hi*self.step), 60/(lo*self.step)+.001, .125)

        def support(multiplier, curve=corr):
            return np.interp(multiplier*lags, np.arange(n), curve, right=0.)

        # Do not punish slow tempos when we don't yet have two bars of audio.
        bar_weight = .36 * np.clip((n-self.meter*lags)/130., 0., 1.)
        one, two, bar = support(1), support(2), support(self.meter)
        scores = (.29*one + .35*two + bar_weight*bar) / (.64+bar_weight)
        if self.meter == 4:
            # Snare repeating on 2 and 4 with a kick pattern repeating only
            # every four beats is stronger evidence than a loud half-time peak.
            low, mid = band_corr[1:3]
            backbeat = np.clip(support(2, mid) - support(1, mid), 0., 1.)
            kick_cycle = np.clip(support(4, low) - support(2, low), 0., 1.)
            # Two-beat breaks can repeat the same syncopated kick figure
            # under every snare. Keep their faster grid in contention too.
            two_step = np.clip(support(2, low) - support(1, low), 0., 1.)
            scores += bar_weight * backbeat * np.maximum(.92*kick_cycle, 1.08*two_step)
        # A doubled period also correlates on straight kicks. Prefer the
        # shortest repeat that actually carries the low-frequency accent.
        scores -= .46 * np.maximum(0., support(.5, band_corr[1])-.73)
        return lags, scores, accent

    def _estimate_period(self):
        lags, scores, accent = self._candidates()
        best = int(np.argmax(scores))
        # Measure the strongest repeat, but count it in the established
        # pulse. A half-time snare can support the same clock as fast hats.
        # Remember the register briefly through a breakdown, not its phase.
        reference = self.period
        if reference is None and self.tick - self.last_supported <= 800:
            reference = self.recent_period
        lag = lags[best]
        if reference is not None:
            lo, hi = self.bpm_range
            for scale in (1., .5, 2.):
                folded = lag * scale
                if abs(folded-reference) < .055*reference and lo <= 60/(folded*self.step) <= hi:
                    lag = folded
                    break
            else:
                if self.period is not None:
                    near = np.abs(lags - self.period) < .055*self.period
                    held = int(np.argmax(np.where(near, scores, -np.inf)))
                    if scores[held] >= max(.30, scores[best]-.067):
                        best, lag = held, lags[held]
        score = float(scores[best])
        if score < (.30 if self.period is not None else .39):
            self.challenger = None
            self.misses += 1
            if self.misses >= 2:
                self._unlock()
            return
        self.misses = 0
        continuing = self.period is not None and abs(self.period-lag) < self.period*.055
        if self.period is not None and not continuing:
            # A fill shouldn't reset the beat counter or erase learned phrases.
            if self.tick - self.last_supported >= 200:
                self._unlock()
                return
            if self.challenger is None or abs(self.challenger-lag) >= .055*lag:
                self.challenger = lag
                self.confidence *= .75
                return
        self.challenger = None
        self.confidence = min(1., score/.7)
        self.last_supported = self.tick
        self.recent_period = lag
        # Phase from the recurring composite accent, independent of missing kicks.
        grid = np.arange(round(lag))[:, None] + lag*np.arange(int(len(accent)/lag))
        offset = np.argmax(np.interp(grid, np.arange(len(accent)), accent[::-1]).mean(axis=1))
        if continuing:
            self.period += .24*(lag-self.period)
            # At half time both fast beats are valid anchors. Use the
            # nearest subdivision so alternating accents can't flip parity.
            spacing = min(lag, lags[best])
            error = (self.tick - offset - self.next_beat + .5*spacing) % spacing - .5*spacing
            self.next_beat += np.clip(.26*error, -1.1, 1.1)
        else:
            self.period = lag
            self._new_lock()
            self.next_beat = self.tick - offset
            while self.next_beat < self.tick or self.next_beat - self.last_beat < .6*lag:
                self.next_beat += lag
            # Use the audio that established the lock to initialize the bar
            # position instead of treating the next beat as beat one.
            self._initial_bar(lag)

    def _initial_bar(self, lag):
        count = int(len(self.history)/lag)
        if count < self.meter:
            return
        accents = np.zeros(count)
        for tick, _, bass in self.history:
            relative = (self.next_beat-tick)/lag
            beat = round(relative)
            if 1 <= beat <= count and -.25 <= relative-beat <= .15:
                accents[-beat] = max(accents[-beat], bass)
        indices = np.arange(-count, 0) % self.meter
        strength = np.bincount(indices, weights=accents)/np.bincount(indices)
        self.phrases.bar = int(strength.argmax())
