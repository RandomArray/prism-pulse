import importlib.util
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np

import main
import scenery
from powers import FUSIONS, LENSES, LOOKS, REST, Moment, Moments, Powers, Quality, Rack
from presets import discover


class PowerTests(unittest.TestCase):
    def test_a_tap_bursts_and_a_hold_sustains_until_released(self):
        powers = Powers(1)
        powers.auto = False
        self.assertEqual(powers.update(.02), ((0., 0., 0.), (REST,) * 3))
        powers.press(1)
        powers.release(1)
        peak = max(powers.update(.02)[0][1] for _ in range(30))
        self.assertGreater(peak, .9)
        for _ in range(400):
            levels, ages = powers.update(.02)
        self.assertEqual(levels, (0., 0., 0.))
        self.assertAlmostEqual(ages[1], 430 * .02, places=6)
        powers.press(2)
        for _ in range(300):
            levels, _ = powers.update(.02)
        self.assertGreater(levels[2], .99)

    def test_autopilot_fires_on_phrases_and_stays_out_of_gentle_mode(self):
        for gentle in (False, True):
            powers, fired = Powers(3), []
            for step in range(4 * 32 * 10):
                beats = step / 10
                before = powers.age[:]
                powers.update(.05, step % 10 == 0, 120., beats / 32 % 1, .8, True, gentle)
                fired += [beats for a, b in zip(before, powers.age) if b < a]
            if gentle:
                self.assertEqual(fired, [])
            else:
                for start in (32, 64, 96):
                    self.assertTrue(any(abs(beat - start) < .11 for beat in fired))

    def test_silence_never_triggers_the_autopilot(self):
        powers = Powers(3)
        for _ in range(2000):
            powers.update(.05)
        self.assertEqual(powers.age, [REST] * 3)
        self.assertIsNone(powers.last)

    def test_gentle_mode_limits_strength(self):
        powers = Powers(1)
        powers.press(0)
        self.assertLessEqual(max(powers.update(.05, gentle=True)[0][0] for _ in range(200)), .4)


class RackTests(unittest.TestCase):
    def test_changes_cross_fade_and_fusion_fades_out(self):
        rack = Rack(1)
        rack.cycle_lens(-1)
        state = rack.update(.1, fused=True)
        self.assertEqual((state.previous_lens, state.lens), (0, len(LENSES) - 1))
        self.assertTrue(0 < state.lens_mix < 1)
        for _ in range(60):
            state = rack.update(.1, fused=True)
        self.assertEqual(state.lens_mix, 1.)
        self.assertGreater(state.layer_mix, .99)
        for _ in range(60):
            state = rack.update(.1)
        self.assertEqual(state.layer_mix, 0.)

    def test_gentle_wild_mode_never_distorts_or_fuses(self):
        rack = Rack(5)
        for _ in range(50):
            self.assertFalse(rack.mutate(gentle=True))
            self.assertEqual(rack.lens, 0)


class QualityTests(unittest.TestCase):
    def test_slow_frames_lower_the_scale_and_each_scene_remembers_its_own(self):
        quality = Quality()
        quality.reset("heavy")
        for _ in range(400):
            quality.update(.045)
        heavy = quality.scale
        self.assertTrue(Quality.LOW <= heavy < .8)
        quality.reset("light")
        for _ in range(400):
            quality.update(1 / 60)
        self.assertEqual(quality.scale, 1.)
        quality.reset("heavy")
        self.assertEqual(quality.scale, heavy)
        self.assertEqual(Quality(False).update(.5), 1.)


class MomentTests(unittest.TestCase):
    def test_moments_survive_a_restart_and_skip_missing_scenes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "moments.json"
            moments = Moments(path)
            self.assertIsNone(moments.recall({"genesis"}))
            self.assertTrue(moments.save(Moment("gone", .1, (.5,) * 4)))
            self.assertTrue(moments.save(Moment("genesis", .25, (.1, .2, .3, .4), LENSES[2], LOOKS[1], .7,
                                                "star-whale", .9, FUSIONS[1])))
            loaded = Moments(path)
            self.assertEqual(vars(loaded.recall({"genesis"})), vars(moments.items[1]))

    def test_an_unreadable_file_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "moments.json"
            path.write_text("{ not json", encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                moments = Moments(path)
            self.assertFalse(moments.save(Moment("genesis", .1, (.5,) * 4)))
            self.assertEqual(path.read_text(encoding="utf-8"), "{ not json")


class ControlTests(unittest.TestCase):
    def test_every_held_ability_control_names_a_slot(self):
        held = [a for a in (*main.KEYS.values(), *main.NOTES.values()) if a.startswith("power-")]
        self.assertEqual(sorted(held), ["power-0", "power-0", "power-1", "power-1", "power-2", "power-2"])


class EventHorizonTests(unittest.TestCase):
    def test_music_never_moves_the_camera(self):
        path = Path(main.HERE) / "presets" / "event-horizon" / "visual.py"
        spec = importlib.util.spec_from_file_location("event_horizon_visual", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        paths = []
        for loud in (0., 1.):
            with mock.patch.object(module.kit, "Resources"):
                scene = module.create(None, path.parent)
            views = []
            for i in range(900):
                hit = loud * (i % 15 < 4)
                scene._travel(SimpleNamespace(
                    time=i / 30, seed=.4, knobs=(.5,) * 4, powers=(0.,) * 3, bands=(hit,) * 3, kick=hit, snare=hit,
                    hat=hit, sub=hit, melody=hit, sway=hit * (-1) ** (i // 15), pulse=hit))
                views.append(np.concatenate(scene.camera()))
            paths.append(np.array(views))
            self.assertEqual(min(scene.echoes) < 1., bool(loud))
        np.testing.assert_allclose(*paths)


class SceneAbilityTests(unittest.TestCase):
    def test_declared_abilities_are_used_by_the_scene(self):
        catalog = discover([])
        self.assertIsNone(catalog["wormhole"].abilities)
        declared = [p for p in catalog.values() if p.abilities and p.kind != "world"]
        self.assertGreaterEqual(len(declared), 11)
        for preset in declared:
            code = preset.path.read_text(encoding="utf-8")
            for index, axis in enumerate("xyz"):
                with self.subTest(preset=preset.id, ability=preset.abilities[index]):
                    self.assertTrue(f"powers.{axis}" in code or f"power_age.{axis}" in code or f"powers[{index}]" in code)

    def test_genesis_builds_varied_named_planets(self):
        worlds = [scenery.genesis(np.random.default_rng(seed)) for seed in range(8)]
        self.assertGreaterEqual(len({world.title for world in worlds}), 7)
        self.assertGreater(len({world.water["style"] if world.water else None for world in worlds}), 1)
        for world in worlds:
            points = world.track.points
            self.assertGreater(world.clearance(points).min(), 1.)
            self.assertGreater((points[:, 1] - world.floor(points[:, 0], points[:, 2])).min(), 1.)


if __name__ == "__main__":
    unittest.main()
