import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

import kit
import scenery
from presets import CameraControl, RenderFrame, discover, scaffold

HERE = Path(__file__).parent


def frame(**changes):
    base = RenderFrame((1920, 1080), 0., 1 / 30, 0., (.4, .3, .2), 0., 0., 120., 0., False, False, False, .5,
                       (.5, .5, .5, .5), False)
    return replace(base, **changes)


def nearby_heights(world, center, radius=6.):
    near = np.linalg.norm(world.track.points[:, [0, 2]] - center[[0, 2]], axis=1) < radius
    return world.track.points[near, 1]


class GeneratorTests(unittest.TestCase):
    def test_tracks_avoid_scenery_and_really_pass_under_and_over(self):
        for name, generate in scenery.GENERATORS.items():
            for seed in range(3):
                with self.subTest(generator=name, seed=seed):
                    world = generate(np.random.default_rng(seed))
                    points = world.track.points
                    self.assertGreater(world.clearance(points).min(), 1.)
                    self.assertGreater((points[:, 1] - world.floor(points[:, 0], points[:, 2])).min(), 1.)
                    kinds = [kind for kind, _, _ in world.passes]
                    self.assertIn("under", kinds)
                    self.assertIn("over", kinds)
                    for kind, center, level in world.passes:
                        heights = nearby_heights(world, center)
                        self.assertTrue(len(heights), f"track never reaches the {kind} pass")
                        if kind == "under":
                            self.assertLess(heights.max(), level - 1.)
                        else:
                            self.assertGreater(heights.min(), level + 1.)

    def test_camera_clearance_filter_matches_full_geometry(self):
        world = scenery.World()
        world.add("box", (4., 3., 1.), (1., 4., 12.), scenery.turn(60., 80., 20.))
        world.add("torus", (2., 4., 1.), (8., 8., 1.))
        for center in ((4., 3., 1.), (2., 0., 1.), (1., 1., 1.), (15., 2., 1.)):
            points = center + np.linspace(-.7, .7, 24)[:, None]
            expected = np.minimum(.8, world.clearance(points))
            np.testing.assert_allclose(world.clearance(points, limit=.8), expected)

    def test_same_seed_builds_the_same_world(self):
        for generate in scenery.GENERATORS.values():
            first, second = generate(np.random.default_rng(9)), generate(np.random.default_rng(9))
            np.testing.assert_array_equal(first.track.points, second.track.points)
            for shape in first.rows:
                np.testing.assert_array_equal(first.instances(shape), second.instances(shape))


class WorldFileTests(unittest.TestCase):
    def test_bundled_and_template_worlds_keep_the_track_clear(self):
        catalog = discover([])
        bundled = [preset for preset in catalog.values() if preset.kind == "world"]
        self.assertGreaterEqual(len(bundled), 4)
        with tempfile.TemporaryDirectory() as directory:
            scaffold(directory, "my-world", "world")
            template = discover([directory])["my-world"]
            self.assertEqual((template.kind, template.path.name, template.trails), ("world", "world.json", False))
            for preset in bundled + [template]:
                with self.subTest(preset=preset.id):
                    world = scenery.load_world(preset.path, 4)
                    if preset.id == "neon-city":
                        self.assertTrue(world.labels)
                        for sign in world.labels:
                            self.assertIsNotNone(sign.face)
                            # Letters stay just in front of a solid signboard.
                            normal = scenery.turn(sign.face)[:, 2]
                            self.assertLess(world.clearance(sign.at - normal * .1)[0], .001)
                            self.assertGreater(world.clearance(sign.at)[0], .01)
                    else:
                        self.assertEqual(world.labels, [])
                    points = world.track.points
                    self.assertGreater(world.clearance(points).min(), 1.)
                    self.assertGreater((points[:, 1] - world.floor(points[:, 0], points[:, 2])).min(), 1.)

    def test_repeat_places_rotated_copies_and_carve_clears_the_track(self):
        world = scenery.build_world({
            "terrain": {"kind": "noise", "size": 200, "height": 60, "scale": 30},
            "track": {"points": [[30, 2, 0], [0, 2, 30], [-30, 2, 0], [0, 2, -30]]},
            "parts": [{"shape": "cone", "at": [60, 5, 0], "size": [2, 4, 2],
                       "repeat": {"count": 4, "turn": [0, 90, 0], "step": [0, 1, 0]}}]})
        rows = world.instances("cone")
        np.testing.assert_allclose(rows[:, :3], [[60, 5, 0], [0, 6, -60], [-60, 7, 0], [0, 8, 60]], atol=1e-9)
        points = world.track.points
        self.assertGreater((points[:, 1] - world.floor(points[:, 0], points[:, 2])).min(), 3.)
        self.assertFalse(world.fixed)

    def test_invalid_worlds_explain_the_problem(self):
        cases = (({"partz": []}, "unknown field"),
                 ({"parts": [{"shape": "teapot", "at": [0, 0, 0]}]}, "parts[0].shape"),
                 ({"parts": [{"at": [0, 0, 0], "color": "red"}]}, "parts[0].color"),
                 ({"parts": [{"from": [0, 0, 0], "to": [0, 0, 0]}]}, "must differ"),
                 ({"generator": "river-run", "params": {"bridges": 40}}, "bridges"),
                 ({"track": {"points": [[0, 0, 0]]}}, "track.points"),
                 ({"shots": ["dolly"]}, "shots"))
        for spec, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message.replace("[", r"\[")):
                scenery.build_world(spec)
        with tempfile.TemporaryDirectory() as directory:
            outside = Path(directory) / "outside.obj"
            outside.write_text("v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n")
            folder = Path(directory) / "pack"
            folder.mkdir()
            (folder / "world.json").write_text(json.dumps(
                {"parts": [{"shape": "model", "model": "../outside.obj", "at": [0, 0, 0]}]}))
            with self.assertRaisesRegex(ValueError, "world.json: parts\\[0\\].model"):
                scenery.load_world(folder / "world.json")
            (folder / "world.json").write_text("{\n  \"parts\": [,]\n}")
            with self.assertRaisesRegex(ValueError, "world.json: line 2"):
                scenery.load_world(folder / "world.json")


class CameraTests(unittest.TestCase):
    def test_director_cuts_only_on_bars_and_goes_for_a_hero_shot_on_phrases(self):
        world = scenery.GENERATORS["neon-city"](np.random.default_rng(2))
        rig = scenery.CameraRig(world, 2)
        control = CameraControl()
        cuts = []
        previous = None
        for step in range(30 * 70):
            t = step / 30
            beats = t * 2
            current = frame(time=t, bar_phase=(beats / 4) % 1, phrase_phase=(beats / 32) % 1, phrase_confidence=.8)
            shot = rig.update(current, control).shot
            if previous is not None and shot != previous:
                cuts.append((beats, shot))
            previous = shot
        self.assertGreater(len(cuts), 4)
        for beats, shot in cuts:
            self.assertAlmostEqual(beats / 4, round(beats / 4), delta=.02)
            if abs(beats / 32 - round(beats / 32)) < .01:
                self.assertIn(shot, ("ride", "chase"))

    def test_vj_controls_step_shots_and_free_flight_moves_the_eye(self):
        world = scenery.GENERATORS["sky-islands"](np.random.default_rng(1))
        rig = scenery.CameraRig(world, 1)
        rig.update(frame(), CameraControl(director=False))
        first = rig.shot
        rig.update(frame(), CameraControl(cut=1, director=False))
        shots = world.shots
        self.assertEqual(rig.shot, shots[(shots.index(first) + 1) % len(shots)])
        start = rig.update(frame(), CameraControl(free=True)).eye.copy()
        for _ in range(30):
            view = rig.update(frame(), CameraControl(free=True, move=(0, 0, 1)))
        self.assertEqual(view.shot, "free")
        forward = view.target - view.eye
        np.testing.assert_allclose(view.eye - start, forward * rig.FLY_SPEED, atol=1e-6)
        wide = rig.update(frame(), CameraControl(free=True, fov=30)).fov
        self.assertAlmostEqual(wide - view.fov, 30)

    def test_track_cameras_never_end_up_inside_scenery(self):
        for name, generate in scenery.GENERATORS.items():
            world = generate(np.random.default_rng(5))
            for shot in ("ride", "chase", "orbit", "flyby", "crane"):
                with self.subTest(generator=name, shot=shot):
                    rig = scenery.CameraRig(world, 5)
                    rig.shot = shot
                    eyes = np.array([rig.update(frame(time=i / 30, pulse=(i % 15 == 0) * 1.),
                                                CameraControl(director=False, speed=3)).eye
                                     for i in range(240)])
                    self.assertGreater(world.clearance(eyes).min(), 0.)
                    self.assertGreater((eyes[:, 1] - world.floor(eyes[:, 0], eyes[:, 2])).min(), .5)


class MeshTests(unittest.TestCase):
    def test_scenery_facets_are_finite_with_consistent_normals(self):
        for name in ("cliff", "fir", "crystal"):
            with self.subTest(shape=name):
                verts = getattr(kit, name)().reshape(-1, 3, 6)
                self.assertTrue(np.isfinite(verts).all())
                self.assertLessEqual(np.abs(verts[:, :, :3]).max(), 1.00001)
                a, b, c = verts[:, 0, :3], verts[:, 1, :3], verts[:, 2, :3]
                n = np.cross(b-a, c-a)
                n /= np.linalg.norm(n, axis=1, keepdims=True)
                np.testing.assert_allclose(n, verts[:, 0, 3:], atol=1e-5)

    def test_world_meshes_fit_the_unit_cube_with_outward_normals(self):
        for name in ("sphere", "cylinder", "cone"):
            with self.subTest(mesh=name):
                mesh = getattr(kit, name)()
                self.assertEqual(mesh.shape[1], 6)
                self.assertLessEqual(np.abs(mesh[:, :3]).max(), 1 + 1e-6)
                centers = mesh[:, :3].reshape(-1, 3, 3).mean(axis=1)
                facets = np.cross(*(mesh[:, :3].reshape(-1, 3, 3)[:, 1:] - mesh[:, :3].reshape(-1, 3, 3)[:, :1])
                                  .transpose(1, 0, 2))
                self.assertTrue(np.all(np.sum(centers * facets, axis=1) > -1e-9), "counterclockwise outside")
        for name in ("torus", "arch"):
            mesh = getattr(kit, name)()
            self.assertLessEqual(np.abs(mesh[:, :3]).max(), 1 + 1e-6)
            np.testing.assert_allclose(np.linalg.norm(mesh[:, 3:], axis=1), 1, atol=1e-5)


if __name__ == "__main__":
    unittest.main()
