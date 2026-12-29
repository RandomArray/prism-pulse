import unittest

import numpy as np

from beats import BeatTracker
from phrases import CONFIDENT, auto_due, phrase_known
from sources import demo_signal, song_signal
from world import Worlds


class BeatTests(unittest.TestCase):
    def test_beat_clock_locks_to_kicks_not_the_offbeats(self):
        rate = 48000
        for bpm in (78, 124, 174):
            with self.subTest(bpm=bpm):
                tracker = BeatTracker(rate)
                signal = demo_signal(np.arange(9 * rate) / rate, bpm)
                times, last = [], 0
                for i in range(0, len(signal), tracker.hop):
                    frame = tracker.push(signal[i:i + tracker.hop])
                    if frame.beat > last:
                        times.append((i + tracker.hop) / rate)
                        last = frame.beat
                period = 60 / bpm
                self.assertAlmostEqual(frame.bpm, bpm, delta=1)
                self.assertGreaterEqual(len(times), 5)
                errors = (np.array(times) + period / 2) % period - period / 2
                self.assertLess(np.max(np.abs(errors)), .055)
                self.assertLess(np.max(np.abs(np.diff(times) - period)), .05)

    def test_antiphase_stereo_tracks_and_then_releases_in_silence(self):
        rate = 48000
        tracker = BeatTracker(rate, channels=2)
        signal = demo_signal(np.arange(6 * rate) / rate)
        frame = tracker.push(np.column_stack((signal, -signal)))
        self.assertAlmostEqual(frame.bpm, 124, delta=1)
        self.assertGreater(frame.beat, 2)
        quiet = tracker.push(np.zeros((2 * rate, 2)))
        self.assertIsNone(quiet.bpm)
        self.assertLess(max(quiet.bands), .001)
        silent = tracker.push(np.zeros((4 * rate, 2)))
        self.assertEqual(silent.beat, quiet.beat)
        self.assertIsNone(silent.bpm)

    def test_aperiodic_transients_do_not_lock(self):
        rate = 48000
        t = np.arange(8 * rate) / rate
        signal = np.zeros_like(t)
        for start in (0.21, .51, 1.21, 1.39, 1.89, 2.24, 3.27, 4.87, 5.5, 6.14, 6.35, 7.22):
            p = t - start
            local = (p >= 0) & (p < .16)
            signal[local] = .6 * np.exp(-26 * p[local]) * np.sin(2 * np.pi * 67 * p[local])
        frame = BeatTracker(rate).push(signal)
        self.assertGreaterEqual(frame.onset, 8)
        self.assertIsNone(frame.bpm)
        self.assertEqual(frame.beat, 0)


class PhraseTests(unittest.TestCase):
    def simulate(self, signal, rate=48000):
        tracker = BeatTracker(rate)
        last, scene_start, scene_beats, cuts, frame = 0, 0., 0, [], None
        for i in range(0, len(signal), 800):
            frame = tracker.push(signal[i:i + 800])
            now, beat = (i + 800) / rate, frame.beat > last
            scene_beats += frame.beat - last
            last = frame.beat
            if auto_due(frame, beat, now - scene_start, scene_beats):
                cuts.append((now, phrase_known(frame)))
                scene_start, scene_beats = now, 0
        return frame, cuts

    def test_auto_mode_cuts_on_predicted_phrase_boundaries(self):
        rate = 48000
        for bpm, pickup, phrase in ((124, 6, 32), (96, 11, 16)):
            with self.subTest(bpm=bpm, phrase=phrase):
                beat = 60 / bpm
                t = np.arange(int(beat * (pickup + 6 * phrase + 2) * rate)) / rate
                frame, cuts = self.simulate(song_signal(t, bpm, pickup, phrase).astype(np.float32))
                self.assertEqual(frame.phrase_length, phrase)
                self.assertGreaterEqual(frame.phrase_confidence, CONFIDENT)
                predicted = [when for when, known in cuts if known]
                self.assertGreaterEqual(len(predicted), 2)
                for when in predicted:
                    error = (when / beat - pickup) / phrase
                    self.assertAlmostEqual(error, round(error), delta=.1 / (beat * phrase))

    def test_without_phrase_structure_auto_mode_falls_back_to_bar_downbeats(self):
        rate = 48000
        frame, cuts = self.simulate(demo_signal(np.arange(50 * rate) / rate))
        self.assertLess(frame.phrase_confidence, CONFIDENT)
        self.assertGreaterEqual(len(cuts), 2)
        gaps = np.diff([when for when, _ in cuts]) / (60 / 124)
        self.assertTrue(np.all(np.abs(gaps - np.round(gaps / 4) * 4) < .2))
        self.assertTrue(np.all(gaps >= 31.8))


class SceneTests(unittest.TestCase):
    def test_shuffle_is_seeded_and_rerolls_scene_content(self):
        generator = Worlds(42)
        scenes = [generator.next() for _ in range(10)]
        self.assertEqual(len({s.kind for s in scenes[:5]}), 5)
        self.assertEqual(len({s.kind for s in scenes[5:]}), 5)
        self.assertNotEqual(scenes[4].kind, scenes[5].kind)
        reroll = next(s for s in scenes[5:] if s.kind == scenes[0].kind)
        self.assertNotEqual(scenes[0].palette, reroll.palette)
        reproduced = Worlds(42).next()
        self.assertEqual(reproduced.palette, scenes[0].palette)
        for a, b in zip(reproduced.instances, scenes[0].instances):
            np.testing.assert_array_equal(a, b)
