"""Deterministic percussion fixtures for tempo, phase and subdivision tests."""
import unittest
from dataclasses import replace

import numpy as np

from beats import BeatTracker, Frame
from performance import Groove, STYLES, Transitions, duration
from phrases import phases, at_boundary
from presets import CameraControl, RenderFrame, discover
from scenery import CameraRig, build_world

RATE = 24000


def rhythm(bpm, seconds=12, kicks=(0, 2.5), snares=(1, 3), hats=.5, shuffle=0., jitter=.002,
           offset=.137, meter=4, seed=7):
    """Layer brief low, mid and high test transients with independent timing and level variation."""
    rng = np.random.default_rng(seed)
    signal = np.zeros(round(RATE*seconds))
    for bar in range(0, int(seconds*bpm/60)+1, meter):
        for band, positions in enumerate((kicks, snares, np.arange(0, meter, hats))):
            for pos in positions:
                at = (bar + pos + (shuffle if pos % 1 else 0)) * 60/bpm + offset + rng.normal(0, jitter)
                index = round(RATE*at)
                if not 0 <= index < len(signal):
                    continue
                burst = signal[index:index + RATE//9]
                t = np.arange(len(burst))/RATE
                noise = rng.standard_normal(len(t))
                if band == 0:
                    wave = np.sin(2*np.pi*72*t)*np.exp(-27*t)
                elif band == 1:
                    wave = (.5*np.sin(2*np.pi*255*t)+.28*noise)*np.exp(-41*t)
                else:
                    wave = .12*np.diff(noise, prepend=0.)*np.exp(-88*t)
                burst += wave*rng.uniform(.65, 1.)
    return signal.astype("f4")


def measure(signal, **kwargs):
    tracker = BeatTracker(RATE, **kwargs)
    beats, tempos = [], []
    previous = 0
    for i in range(0, len(signal), tracker.hop):
        frame = tracker.push(signal[i:i+tracker.hop])
        if frame.beat > previous:
            beats.append((i + tracker.hop)/RATE)
            previous = frame.beat
        if i % RATE == 0:
            tempos.append(round(frame.bpm or 0, 1))
    return frame, np.array(beats), tempos


PATTERNS = (
    ("drum and bass", 174, dict(hats=.25)),
    ("breakbeat", 133, dict(kicks=(0, 1.75, 2.5), hats=.5)),
    ("two-step break", 139, dict(kicks=(0, .75, 2, 2.75), hats=.25)),
    ("hip-hop", 88, dict(kicks=(0, .75, 2, 2.75), hats=.25, shuffle=.066)),
    ("sparse", 96, dict(kicks=(0, 2.5), hats=.5, shuffle=.09)),
)


class RhythmTests(unittest.TestCase):
    def test_syncopated_tempo_and_phase(self):
        for name, bpm, options in PATTERNS:
            with self.subTest(groove=name):
                frame, beats, tempos = measure(rhythm(bpm, **options))
                self.assertAlmostEqual(frame.bpm or 0, bpm, delta=1., msg=str(tempos))
                period = 60 / bpm
                steady = beats[beats >= 6.]
                self.assertGreaterEqual(len(steady), int(5.5/period))
                error = (steady - .137 + period/2) % period - period/2
                self.assertLess(np.max(abs(error)), .063)
                self.assertLess(np.max(abs(np.diff(steady) - period)), .055)


    def test_half_time_grid_is_stable_and_keeps_fast_onsets(self):
        # A 172 BPM break also has a valid 86 BPM pulse.
        signal = rhythm(172, hats=.25)
        result, beats, tempos = measure(signal, bpm_range=(70, 105))
        self.assertAlmostEqual(result.bpm or 0., 86., delta=1.)
        self.assertTrue(all(abs(x-86.) < 1. for x in tempos[6:]))
        self.assertLess(np.max(abs(np.diff(beats)-60/86)), .045)
        self.assertGreater(result.onset, len(beats)*3)

    def test_alternate_meter_drives_bar_cues(self):
        tracker = BeatTracker(RATE, meter=3)
        signal = rhythm(120, meter=3, kicks=(0,), snares=(1, 2))
        last = 0
        downbeats = []
        for i in range(0, len(signal), tracker.hop):
            f = tracker.push(signal[i:i+tracker.hop])
            if at_boundary(f, f.beat > last, "bar"):
                downbeats.append(f.beat)
                self.assertLess(phases(f)[0], .05)
            last = f.beat
        self.assertGreaterEqual(len(downbeats), 4)
        np.testing.assert_array_equal(np.diff(downbeats), 3)
        self.assertEqual(f.phrase_length, 24)

    def test_different_sample_rates_and_musical_layers(self):
        for rate in (44100, 48000):
            tracker = BeatTracker(rate, channels=2)
            t = np.arange(rate)/rate
            for hz in (330., 523.25, 660.):
                tone = .22*np.sin(2*np.pi*t*hz) + .28*np.sin(2*np.pi*t*40.)
                frame = tracker.push(np.column_stack((tone, -tone)))
                self.assertGreater(frame.sub, .65)
                self.assertLess(frame.hat, .1)
                self.assertAlmostEqual(frame.melody_hz, hz, delta=2.)
                self.assertGreater(frame.melody_confidence, .75)
            quiet = tracker.push(np.zeros((rate,2)))
            self.assertLess(quiet.sub, .05)
            self.assertEqual(quiet.melody_hz, 0.)
            self.assertLess(quiet.melody_confidence, .05)

    def test_percussive_envelopes_are_separate(self):
        rate = 48000
        for freq, field, other in ((78, "kick", "hat"), (7200, "hat", "kick")):
            tracker = BeatTracker(rate)
            tracker.push(np.zeros(rate//5))
            t = np.arange(rate//5)/rate
            wave = .22*np.sin(2*np.pi*t*freq)*np.exp(-t*39.)
            frames = [tracker.push(chunk) for chunk in np.array_split(wave, 20)]
            self.assertGreater(max(getattr(f, field) for f in frames), .6)
            self.assertLess(max(getattr(f, other) for f in frames), .1)

    def test_compatible_break_preserves_half_time_without_a_range_hint(self):
        change = np.concatenate((rhythm(88, **PATTERNS[3][2]), rhythm(174, **PATTERNS[0][2])))
        result, beats, tempos = measure(change)
        self.assertAlmostEqual(result.bpm or 0., 87., delta=1.)
        self.assertTrue(all(85. <= x <= 90. for x in tempos[6:]))
        self.assertLess(np.max(abs(np.diff(beats[-6:])-60/87)), .04)
        phase = (beats[-6:] - 12.137 + 30/174) % (60/174) - 30/174
        self.assertLess(np.max(abs(phase)), .06)

    def test_switching_accents_keeps_the_first_pulse_and_phase(self):
        # Same grid, but a completely different distribution of accents.
        length = 16 * 60/87
        slow = rhythm(87, seconds=length, **PATTERNS[3][2])
        fast = rhythm(174, seconds=length, **PATTERNS[0][2])
        for bpm, first, second in ((87, slow, fast), (174, fast, slow)):
            with self.subTest(bpm=bpm):
                signal = np.concatenate((first, second, first))
                tracker = BeatTracker(RATE)
                beats = []
                for i in range(0, len(signal), tracker.hop):
                    frame = tracker.push(signal[i:i+tracker.hop])
                    if i >= 5*RATE:
                        self.assertAlmostEqual(frame.bpm or 0., bpm, delta=1.)
                    if frame.beat > len(beats):
                        beats.append((i + tracker.hop)/RATE)
                self.assertEqual(tracker.lock_beats, len(beats))
                self.assertLess(np.max(abs(np.diff(beats)-60/bpm)), .035)
                phase = (np.array(beats)-.137 + 30/174) % (60/174) - 30/174
                self.assertLess(np.max(abs(phase)), .055)

    def test_short_break_remembers_tempo_but_silence_releases_it(self):
        t = BeatTracker(RATE)
        slow = rhythm(87, seconds=7, **PATTERNS[3][2])
        fast = rhythm(174, seconds=7, **PATTERNS[0][2])
        self.assertAlmostEqual(t.push(slow).bpm, 87., delta=1.)
        self.assertIsNone(t.push(np.zeros(2*RATE)).bpm)
        self.assertAlmostEqual(t.push(fast).bpm, 87., delta=1.)
        self.assertIsNone(t.push(np.zeros(9*RATE)).bpm)
        self.assertAlmostEqual(t.push(fast).bpm, 174., delta=1.)

    def test_reacquire_after_tempo_change(self):
        change = np.concatenate((rhythm(88, **PATTERNS[3][2]), rhythm(133, **PATTERNS[1][2])))
        result, beats, tempos = measure(change)
        self.assertAlmostEqual(tempos[10], 88., delta=1.)
        self.assertAlmostEqual(result.bpm or 0., 133., delta=1.)
        self.assertGreater(np.diff(beats).min(), .18)


class PerformanceTests(unittest.TestCase):
    frame = RenderFrame((640,360), 1., 1/60, 1., (.4,.5,.6), 1., 1., 122., 0., True, True,
                        False, .33, (.5,)*4, False)

    def test_swing_eases_reverses_and_settles(self):
        groove = Groove()
        analysis = Frame(kick=.9, hat=.6, sub=.5, melody_hz=660., melody_confidence=1.)
        values = [groove.apply(replace(self.frame, beat=i%30 == 0), analysis) for i in range(60)]
        self.assertLess(abs(values[0].sway), .1)
        self.assertLess(values[29].sway, -.5)
        self.assertGreater(values[-1].sway, .5)
        self.assertGreater(values[-1].melody, .2)
        for _ in range(90):
            gentle = groove.apply(replace(self.frame, gentle=True), analysis)
        self.assertLess(abs(gentle.sway), .01)
        self.assertEqual((gentle.kick, gentle.hat), (0., 0.))

    def test_camera_does_not_zoom_or_lunge_on_beat(self):
        world = build_world({})
        control = CameraControl(director=False)
        a = CameraRig(world).update(replace(self.frame, pulse=0.), control)
        b = CameraRig(world).update(replace(self.frame, sway=.8, phrase_phase=.99, phrase_confidence=.8), control)
        self.assertEqual(a.fov, b.fov)
        np.testing.assert_allclose(a.eye, b.eye)
        self.assertGreater(np.linalg.norm(a.up-b.up), .01)

    def test_mix_choices_and_duration(self):
        cat = discover([])
        a, b = cat["neon-city"], cat["wormhole"]
        director = Transitions()
        choices = []
        for i in range(60):
            style = director.choose(a, b, replace(self.frame, seed=i/60))
            self.assertIn(style, STYLES)
            self.assertNotIn(style, choices[-4:])
            choices.append(style)
        self.assertGreaterEqual(len(set(choices)), 9)
        self.assertEqual(Transitions("prism").choose(a, b, replace(self.frame, gentle=True)), "fade")
        self.assertEqual(duration(None, 120, False), 1.)
        self.assertEqual(duration(0., 120, True), 0.)
        self.assertEqual(duration(.8, None, False), .8)
