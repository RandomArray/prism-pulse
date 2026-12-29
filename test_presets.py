import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

import numpy as np

import kit
from beats import BeatTracker
from presets import AUDIO_WIDTH, WORLDS_ID, Deck, discover, fingerprint, scaffold


class PresetTests(unittest.TestCase):
    def test_discovery_validates_manifests_and_does_not_execute_plugins(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for key, kind, api in (("custom-shader", "shader", 1), ("custom-python", "python", 1),
                                   ("wrong-api", "shader", 2), (WORLDS_ID, "shader", 1)):
                folder = root / key
                folder.mkdir()
                (folder / "preset.json").write_text(
                    json.dumps(dict(api=api, id=key, kind=kind, title="Test")), encoding="utf-8")
                entry = folder / ("visual.frag" if kind == "shader" else "visual.py")
                entry.write_text("raise RuntimeError('Do not execute during discovery')", encoding="utf-8")
            warnings = io.StringIO()
            with redirect_stderr(warnings):
                safe = discover([root])
                opted_in = discover([root], allow_python=True)
            self.assertIn("custom-shader", safe)
            self.assertNotIn("custom-python", safe)
            self.assertIn("custom-python", opted_in)
            self.assertNotIn("wrong-api", safe)
            self.assertEqual(safe[WORLDS_ID].kind, "worlds")
            self.assertIn("duplicate preset ID", warnings.getvalue())
            self.assertIn("require --allow-python-presets", warnings.getvalue())

    def test_cues_wait_for_arm_and_beat_or_take_now(self):
        catalog = discover([])
        deck = Deck(catalog, 42)
        deck.cue(WORLDS_ID, 1)
        selected = deck.queued
        self.assertIsNone(deck.take(WORLDS_ID, requested=False, on_beat=True, locked=True, auto_due=True))
        deck.armed = True
        self.assertIsNone(deck.take(WORLDS_ID, requested=False, on_beat=False, locked=True, auto_due=False))
        self.assertEqual(deck.take(WORLDS_ID, requested=False, on_beat=True, locked=True, auto_due=False),
                         selected)
        deck.cue(selected, 1)
        self.assertEqual(deck.take(selected, requested=True, on_beat=False, locked=True, auto_due=False),
                         tuple(catalog)[2])
        deck.cue(WORLDS_ID, -1)
        deck.armed = True
        self.assertEqual(deck.take(WORLDS_ID, requested=False, on_beat=False, locked=False, auto_due=False),
                         tuple(catalog)[-1])

    def test_audio_texture_provides_a_log_spectrum_and_signed_waveform(self):
        rate, tone = 48000, 1800
        tracker = BeatTracker(rate)
        t = np.arange(rate // 8) / rate
        tracker.push(.5 * np.sin(2 * np.pi * tone * t))
        data = tracker.audio_texture(AUDIO_WIDTH, 1.)
        self.assertEqual(data.shape, (2, AUDIO_WIDTH))
        hz = np.geomspace(35, 18000, AUDIO_WIDTH)
        self.assertAlmostEqual(hz[data[0].argmax()], tone, delta=90)
        self.assertLess(data[1].min(), -.4)
        self.assertGreater(data[1].max(), .4)
        np.testing.assert_array_equal(tracker.audio_texture(AUDIO_WIDTH, 0.), np.zeros_like(data))

    def test_scaffolded_presets_are_discovered_and_saves_change_the_fingerprint(self):
        with tempfile.TemporaryDirectory() as directory:
            for kind in ("shader", "python"):
                scaffold(directory, f"new-{kind}", kind)
            with self.assertRaises(ValueError):
                scaffold(directory, "new-shader", "shader")
            with self.assertRaises(ValueError):
                scaffold(directory, "Bad ID", "shader")
            catalog = discover([directory], allow_python=True)
            self.assertEqual(catalog["new-shader"].path.name, "visual.frag")
            self.assertEqual(catalog["new-python"].path.name, "visual.py")
            preset = catalog["new-shader"]
            before = fingerprint(preset)
            preset.path.write_text(preset.path.read_text(encoding="utf-8") + "\n// edited\n", encoding="utf-8")
            self.assertNotEqual(fingerprint(preset), before)
            self.assertIsNone(fingerprint(catalog[WORLDS_ID]))

    def test_trails_and_scale_are_validated(self):
        with tempfile.TemporaryDirectory() as directory:
            for key, extra in (("dry", dict(trails=False, scale=.5)), ("broken", dict(trails="no")),
                               ("tiny", dict(scale=.1)), ("flagged", dict(scale=True))):
                folder = Path(directory) / key
                folder.mkdir()
                (folder / "visual.frag").write_text("vec3 render(vec2 uv) { return vec3(uv, 0.); }")
                (folder / "preset.json").write_text(json.dumps(
                    dict(api=1, id=key, kind="shader", title=key, **extra)), encoding="utf-8")
            with redirect_stderr(io.StringIO()) as warnings:
                catalog = discover([directory])
            self.assertFalse(catalog["dry"].trails)
            self.assertEqual(catalog["dry"].scale, .5)
            self.assertTrue(catalog["glass-reactor"].trails)
            self.assertEqual(catalog["glass-reactor"].scale, 1.)
            for key in ("broken", "tiny", "flagged"):
                self.assertNotIn(key, catalog)
            self.assertIn("trails must be true or false", warnings.getvalue())
            self.assertEqual(warnings.getvalue().count("scale must be a number"), 2)


class KitTests(unittest.TestCase):
    def test_obj_loader_triangulates_quads_handles_negative_indices_and_normalizes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "quad.obj"
            path.write_text("v 0 0 0\nv 4 0 0\nv 4 2 0\nv 0 2 0\nvn 0 0 1\nf -4//1 -3//1 -2//1 -1//1\n")
            mesh = kit.load_obj(path)
            self.assertEqual(mesh.shape, (6, 6))
            np.testing.assert_allclose(mesh[:, :3].min(axis=0), [-1, -.5, 0])
            np.testing.assert_allclose(mesh[:, :3].max(axis=0), [1, .5, 0])
            np.testing.assert_allclose(mesh[:, 3:], np.tile([0, 0, 1], (6, 1)))
            path.write_text("v 0 0 0\nf 1 2 3\n")
            with self.assertRaises(ValueError):
                kit.load_obj(path)

    def test_bundled_model_and_box_are_closed_meshes(self):
        model = kit.load_obj(Path(__file__).with_name("presets") / "spectrum-stage" / "model.obj")
        self.assertEqual(len(model), 60 * 3)
        box = kit.box()
        self.assertEqual(box.shape, (36, 6))
        centers = box[:, :3].reshape(-1, 3, 3).mean(axis=1)
        self.assertTrue(np.all(np.sum(centers * box[::3, 3:], axis=1) > 0), "normals face outward")

    def test_nd_helpers_build_and_rotate_hypercubes(self):
        vertices, edges = kit.hypercube(5)
        self.assertEqual((len(vertices), len(edges)), (32, 80))
        spin = kit.rotation_nd(5, {(0, 4): .7, (1, 3): -1.1})
        np.testing.assert_allclose(spin @ spin.T, np.eye(5), atol=1e-12)
        self.assertEqual(kit.project_down(vertices @ spin.T).shape, (32, 3))
        with self.assertRaises(ValueError):
            kit.rotation_nd(4, {(0, 4): 1.})
