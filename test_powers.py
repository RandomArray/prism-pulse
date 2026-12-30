import importlib.util
import io
import math
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np

import fleet
import fleetgl
import kit
import main
import scenery
from powers import FUSIONS, LENSES, LOOKS, REST, Moment, Moments, Powers, Quality, Rack
from presets import WORLDS_ID, CameraControl, RenderFrame, discover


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


def load_visual(name):
    path = Path(main.HERE) / "presets" / name / "visual.py"
    spec = importlib.util.spec_from_file_location(name.replace("-", "_") + "_visual", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SteadyCameraTests(unittest.TestCase):
    def test_music_never_moves_the_camera(self):
        for name in ("event-horizon", "labyrinth", "mandelbulb-titan", "hyperbolic-halls", "synapse-forest",
                     "polytope-120", "infinite-library", "clockwork-canyon", "murmuration",
                     "cylinder-world", "lighthouse-storm", "singing-sand", "bubble-universe",
                     "tesseract-library", "living-sun", "rose-window", "world-tree",
                     "ringed-giant", "volcano-night", "balloon-dawn", "ice-crystal",
                     "barrel-wave", "crystal-cave", "star-pillars", "record-groove", "kelp-forest",
                     "blue-planet", "thousand-gates", "brilliant-cut", "hopf-fibration", "supercell",
                     "battlecruiser", "battle-moon", "trench-run", "first-contact", "night-visit", "the-visitors",
                     "cloud-dragon", "sunken-city", "total-eclipse", "sphere-cathedral", "ascent",
                     "ghost-ship", "magnetar", "fractal-citadel", "night-train", "colossi",
                     "world-turtle", "phoenix", "orrery", "dyson-swarm", "electron-clouds",
                     "storm-cathedral", "aurora-fjord", "dune-monolith", "glass-reactor",
                     "tidal-orbit", "wormhole", "gyroid-cavern", "kaleido-cathedral",
                     "cube-void", "star-whale", "spectrum-stage",
                     "quaternion-julia", "mercury-choir", "aurelia-drift",
                     "hypercube", "vector-bloom", "salt-mirror", "great-falls",
                     "cosmic-hourglass", "endless-stairs", "living-network",
                     "slot-canyon", "sky-terraces", "the-iris", "tokamak", "stardust-forms",
                     "three-gravities", "endless-ascent", "both-sides", "every-floor",
                     "picture-within", "impossible-triangle", "vase-or-faces", "hidden-pictures", "nothing-moves", "op-art"):
            with self.subTest(preset=name):
                self.check(load_visual(name))

    def check(self, module):
        paths = []
        for loud in (0., 1.):
            with mock.patch.object(module.kit, "Resources"):
                scene = module.create(mock.MagicMock(), None)
            views = []
            for i in range(900):
                hit = loud * (i % 15 < 4)
                scene._travel(SimpleNamespace(
                    time=i / 30, seed=.4, knobs=(.5,) * 4, powers=(0.,) * 3, power_age=(1000.,) * 3, bands=(hit,) * 3, kick=hit, snare=hit,
                    hat=hit, sub=hit, melody=hit, sway=hit * (-1) ** (i // 15), pulse=hit))
                views.append(np.concatenate(scene.camera()))
            paths.append(np.array(views))
            self.assertEqual(min(getattr(scene, "ears", scene).echoes) < 1., bool(loud))
        np.testing.assert_allclose(*paths)


class GeometryTests(unittest.TestCase):
    def test_koi_swim_smoothly_and_never_empty_the_pond(self):
        module = load_visual("koi-pond")
        for dance in (0., 1.):
            with mock.patch.object(module.kit, "Resources"):
                scene = module.create(mock.MagicMock(), None)
            frame = SimpleNamespace(time=0., seed=.3, knobs=(1.,) * 4, powers=(0., dance, 0.), bands=(0.,) * 3, kick=0.,
                                    snare=0., hat=0., sub=0., melody=0.)
            before = None
            for i in range(3600):
                frame.time = i / 30
                scene._travel(frame)
                if before is not None:
                    self.assertLess(np.linalg.norm(scene.place - before, axis=1).max(), .05)
                before = scene.place.copy()
                # Fish may leave the picture for a while, but the pond never empties and they all come back.
                away = np.abs(scene.place - scene.pan())
                self.assertGreaterEqual((away < [1.9, 1.1]).all(axis=1).sum(), 5)
                self.assertLess(away.max(), 5.)

    def test_balloons_only_change_size_out_of_sight(self):
        module = load_visual("balloon-dawn")
        with mock.patch.object(module.kit, "Resources"):
            scene = module.create(mock.MagicMock(), None)
        frame = SimpleNamespace(time=0., seed=.3, knobs=(.5,) * 4, powers=(0.,) * 3, bands=(0.,) * 3, kick=0., snare=0.,
                                hat=0., sub=0., melody=0.)
        scene._travel(frame)
        full = .85 + .4 * scene.spread[:, 3]
        for s in np.linspace(0, 400, 900):
            scene.s = s
            eye, _, _, forward = scene.camera()
            fleet = scene.fleet()
            depth = (fleet[:, :3] - eye) @ forward
            near = (depth > .5) & (depth < 22) & (fleet[:, 3] > 0)
            np.testing.assert_allclose(fleet[near, 3], full[near])
            # None of them runs into the camera.
            flying = fleet[:, 3] > .5
            self.assertGreater((np.linalg.norm(fleet[flying, :3] - eye, axis=1) - fleet[flying, 3]).min(), 0.)

    def test_the_camera_threads_between_the_crystals(self):
        module = load_visual("crystal-cave")
        for seed in (.1, .42, .9):
            with mock.patch.object(module.kit, "Resources"):
                scene = module.create(mock.MagicMock(), None)
            scene.key, scene.groups = seed, {}
            before = None
            for s in np.arange(0, 250, .05):
                scene.s = s
                rows = scene.crystals()
                self.assertLessEqual(len(rows), module.NEAR)
                eye = scene.camera()[0]
                away = eye - rows[:, :3]
                along = np.clip((away * rows[:, 4:7]).sum(1), -rows[:, 7], rows[:, 7])
                gap = np.linalg.norm(away - along[:, None] * rows[:, 4:7], axis=1) - 1.2 * rows[:, 3]
                self.assertGreater(gap.min(), .05)
                # Crystals grow in from nothing and are gone from view before they are dropped.
                if before is not None:
                    new = ~np.isin(rows[:, 8], before)
                    self.assertLess(rows[new, 3].max(initial=0), .01)
                before = rows[:, 8].copy()

    def test_the_path_through_the_kelp_stays_open(self):
        module = load_visual("kelp-forest")
        with mock.patch.object(module.kit, "Resources"):
            scene = module.create(mock.MagicMock(), None)
        self.assertAlmostEqual(scene.lane(3.), scene.lane(3. - module.DEEP))
        for seed in (.1, .5, .9):
            roots = scene.plant(seed)
            self.assertEqual(roots.shape, (module.STALKS, 4))
            for z in np.linspace(0, module.DEEP, 300):
                gap = np.hypot(roots[:, 0] - scene.lane(z), (roots[:, 1] - z + 13) % module.DEEP - 13)
                self.assertGreater(gap.min(), .6)

    def test_loud_music_cuts_a_deeper_smooth_groove(self):
        module = load_visual("record-groove")
        deep = []
        for loud in (0., 1.):
            with mock.patch.object(module.kit, "Resources"):
                scene = module.create(mock.MagicMock(), None)
            for i in range(900):
                scene._travel(SimpleNamespace(time=i / 30, seed=.4, knobs=(.5,) * 4, powers=(0.,) * 3, bands=(loud,) * 3,
                                              kick=loud, snare=0., hat=loud, sub=loud, melody=loud))
            # The groove joins up with itself, and nowhere is it steeper than the wave it carries.
            steepest = np.abs(np.diff(scene.wave, append=scene.wave[0])).max()
            self.assertLess(np.abs(np.diff(scene.cut, append=scene.cut[0])).max(), 1.05 * steepest)
            deep.append(np.abs(scene.cut).max())
        self.assertGreater(deep[1], 2 * deep[0])

    def test_every_facet_shapes_a_closed_diamond(self):
        planes = load_visual("brilliant-cut").PLANES
        normals, far = planes[:, :3], planes[:, 3]
        self.assertEqual(len(planes), 73)
        np.testing.assert_allclose(np.linalg.norm(normals, axis=1), 1.)
        # Cut the stone at many points, from the middle outward. Every facet gets some of them.
        rng = np.random.default_rng(1)
        rays = rng.normal(size=(40000, 3))
        rays /= np.linalg.norm(rays, axis=1)[:, None]
        slope = rays @ normals.T
        reach = np.where(slope > 1e-9, far / np.maximum(slope, 1e-9), np.inf)
        self.assertLess(reach.min(axis=1).max(), 1.05)
        self.assertEqual(set(reach.argmin(axis=1)), set(range(len(planes))))

    def test_the_hopf_circles_fill_their_buffer_and_turn_rigidly(self):
        module = load_visual("hopf-fibration")
        self.assertEqual(module.seats().shape, (module.FIBERS, 3))
        turn = module.turn4(.7, -1.9, 3.1)
        np.testing.assert_allclose(turn @ turn.T, np.eye(4), atol=1e-12)
        self.assertAlmostEqual(np.linalg.det(turn), 1.)

    def test_cameras_keep_clear_of_gates_ground_and_sky(self):
        for name, clear in (("thousand-gates", lambda s, eye: abs(eye[0] - s.path(s.s)[0]) < .8 and .6 < eye[1] - s.path(s.s)[1] < 1.6),
                            ("blue-planet", lambda s, eye: 1.07 < np.linalg.norm(eye) < 1.25),
                            ("supercell", lambda s, eye: eye[1] > .2 and np.hypot(eye[0], eye[2]) > 5.5),
                            ("battlecruiser", lambda s, eye: (np.abs(eye) > (2.3, 2.3, 6.8)).any()),
                            ("battle-moon", lambda s, eye: np.linalg.norm(eye) > 1.7),
                            ("trench-run", lambda s, eye: abs(eye[0]) < .5 and -1.1 < eye[1] < -.4),
                            ("first-contact", lambda s, eye: eye[1] > .4 and np.hypot(eye[0] + 4.6, eye[2] + 3) > 3),
                            ("night-visit", lambda s, eye: eye[1] > 1.2 and np.hypot(eye[0], eye[2]) > 4),
                            ("the-visitors", lambda s, eye: eye[1] > .8 and np.hypot(abs(eye[0]) - 2.3, eye[2] - 2.2) > 1),
                            ("cloud-dragon", lambda s, eye: eye[2] > 3.5),
                            ("sunken-city", lambda s, eye: eye[1] > .8 and eye[2] > 5.8 and abs(eye[0]) < 3),
                            ("total-eclipse", lambda s, eye: eye[1] > .6 and np.hypot(eye[0], eye[2]) > 7),
                            ("ascent", lambda s, eye: np.hypot(eye[0], eye[2]) > 6),
                            ("ghost-ship", lambda s, eye: eye[1] > .7 and np.hypot(eye[0], eye[2]) > 4.5),
                            ("magnetar", lambda s, eye: np.linalg.norm(eye) > 5.5),
                            ("fractal-citadel", lambda s, eye: np.hypot(eye[0], eye[2]) > 4),
                            ("night-train", lambda s, eye: eye[1] > 0 and eye[2] > 1.5),
                            ("colossi", lambda s, eye: eye[1] > .7 and eye[2] > 6),
                            ("world-turtle", lambda s, eye: np.linalg.norm(eye) > 5.5),
                            ("phoenix", lambda s, eye: np.linalg.norm(eye) > 3.8),
                            ("orrery", lambda s, eye: eye[1] > 1.7 and 4.4 < np.hypot(eye[0], eye[2]) < 6.4),
                            ("dyson-swarm", lambda s, eye: np.linalg.norm(eye) > 5.4),
                            ("electron-clouds", lambda s, eye: np.linalg.norm(eye) > 6)):
            with self.subTest(preset=name):
                module = load_visual(name)
                with mock.patch.object(module.kit, "Resources"):
                    scene = module.create(mock.MagicMock(), None)
                for s in np.linspace(0, 2000, 1500):
                    scene.s = scene.age = s
                    self.assertTrue(clear(scene, scene.camera()[0]))

    def test_the_noise_volume_wraps_without_a_seam(self):
        gl = mock.MagicMock()
        load_visual("supercell").kit.noise_volume(gl, 32)
        noise = np.frombuffer(gl.ctx.texture3d.call_args[0][2], "u1").reshape((32,) * 3).astype(int)
        for axis in range(3):
            inside = np.abs(np.diff(noise, axis=axis)).max()
            seam = np.abs(noise.take(0, axis) - noise.take(-1, axis)).max()
            self.assertLessEqual(seam, inside)

    def test_every_snowflake_fits_the_lens(self):
        module = load_visual("ice-crystal")
        for seed in np.linspace(0, .99, 40):
            plan, core = module.design(seed)
            self.assertTrue(np.isfinite(plan).all() and (plan >= 0).all())
            self.assertLess((plan[:, 0] + plan[:, 1] * .5).max(), 1.2)
            self.assertEqual(len(core), 4)

    def test_world_trees_fit_their_buffers_and_carry_their_leaves(self):
        module = load_visual("world-tree")
        for seed in np.linspace(0., .99, 12):
            pieces, leaves = module.grow(seed)
            self.assertLess(len(pieces), module.PIECES)
            self.assertEqual(leaves.shape, (module.LEAVES, 9))
            self.assertTrue(np.isfinite(pieces).all() and np.isfinite(leaves).all())
            # Every branch starts where another one passes, apart from the trunk and the roots.
            ends = {tuple(point) for point in pieces[:, 3:6]}
            self.assertTrue(all(tuple(point) in ends for point in pieces[pieces[:, 8] > 0, :3]))

    def test_every_maze_is_solved_through_open_rooms(self):
        module = load_visual("labyrinth")
        for seed in range(12):
            open_, path = module.carve(np.random.default_rng(seed))
            self.assertEqual(path[-1], (module.SIZE // 2, module.SIZE // 2))
            self.assertEqual(path[0][0], 1)
            self.assertTrue(all(open_[x, y] for x, y in path))
            self.assertTrue(all(abs(a - c) + abs(b - d) == 1 for (a, b), (c, d) in zip(path, path[1:])))
            # Rounded corners must still keep the camera out of the walls.
            cells = np.floor(module.smooth(path, .42)).astype(int)
            self.assertTrue(open_[cells[:, 0], cells[:, 1]].all())

    def test_mandelbrot_targets_repeat_exactly(self):
        module = load_visual("mandelbrot-abyss")
        for seed in range(4):
            orbit, preperiod, multiplier = module.find_target(np.random.default_rng(seed))
            self.assertLessEqual(len(orbit), module.ORBIT)
            again = orbit[-1] ** 2 + orbit[1]
            self.assertLess(abs(again - orbit[preperiod]), 1e-12)
            self.assertGreater(abs(multiplier), 1.)

    def test_the_120_cell_is_complete_and_regular(self):
        corners, edges, faces = load_visual("polytope-120").polytope()
        self.assertEqual((len(corners), len(edges), len(faces)), (600, 1200, 720))
        np.testing.assert_allclose(np.linalg.norm(corners, axis=1), 1.)
        lengths = np.linalg.norm(corners[edges[:, 0]] - corners[edges[:, 1]], axis=1)
        np.testing.assert_allclose(lengths, lengths[0])
        self.assertTrue((np.bincount(edges.ravel()) == 4).all())
        rings = corners[faces]
        np.testing.assert_allclose(np.linalg.norm(rings - np.roll(rings, 1, axis=1), axis=2), lengths[0])

    def test_the_cylinder_ground_joins_up_all_around(self):
        ground = load_visual("cylinder-world").land(2, 256)
        self.assertTrue(np.isfinite(ground).all())
        for axis in (0, 1):
            steps = np.abs(np.diff(ground[..., 0], axis=axis, append=ground[..., 0].take([0], axis)))
            seam = steps.take(-1, axis)
            self.assertLess(seam.mean(), 2 * steps.mean())
        self.assertGreaterEqual(ground[..., 1:].min(), 0.)
        self.assertGreater(ground[..., 2].max(), .1)
        self.assertGreater(ground[..., 3].max(), .5)

    def test_the_camera_never_enters_a_bubble(self):
        module = load_visual("bubble-universe")
        for seed in (.05, .42, .9):
            scene = module.create(mock.MagicMock(), None)
            scene.key = seed
            scene._begin(seed)
            for i in range(600):
                scene.age, scene.s = i * .5, i * .2
                eye = scene.camera()[0]
                places = scene._places(eye)
                gap = np.linalg.norm(places[:, :3] - eye, axis=1) - places[:, 3]
                self.assertGreater(gap.min(), .03)

    def test_the_tesseract_path_stays_clear_of_the_bars(self):
        module = load_visual("tesseract-library")
        scene = module.create(mock.MagicMock(), None)
        scene._begin(.42)
        for i in range(3000):
            scene.s = i * .05
            a = np.abs((scene._at(scene.s) + 2.) % 4. - 2.)
            # Same bars and rails as the shader: center 1.31, half width .085 and .022.
            across = [a[[1, 2]], a[[0, 2]], a[[0, 1]]]
            bars = min(np.linalg.norm(np.maximum(np.abs(p - 1.31) - .085, 0.)) for p in across)
            rails = min(math.hypot(a[1] - .47, a[2] - 1.31), math.hypot(a[1] - .47, a[0] - 1.31)) - .032
            self.assertGreater(min(bars, rails, np.maximum(a - 1.23, 0.).max()), .2)

    def test_neurons_grow_without_gaps(self):
        rows = load_visual("synapse-forest").grow(np.random.default_rng(3))
        self.assertTrue(np.isfinite(rows).all())
        balls = rows[:, 15] > 1.5
        self.assertTrue(balls[0] and (rows[:, [3, 7]] > 0).all())
        reach = np.linalg.norm(rows[~balls, 4:7] - rows[~balls, :3], axis=1)
        self.assertTrue(((reach > .08) & (reach < .13)).all())

    def test_hyperbolic_rooms_join_at_right_angles(self):
        module = load_visual("hyperbolic-halls")
        products = module.FACES @ np.diag(module.METRIC) @ module.FACES.T
        np.testing.assert_allclose(np.diag(products), 1.)
        self.assertEqual(int((np.abs(products) < 1e-9).sum()), 12 * 5)


class ListenerTests(unittest.TestCase):
    def test_loud_music_only_moves_it_gradually(self):
        ears = kit.Listener(mock.MagicMock())
        quiet, loud = [SimpleNamespace(time=0., bands=(v,) * 3, sub=v, hat=v, melody=v, kick=v) for v in (0., 1.)]
        ears.hear(quiet)
        loud.time = 1 / 60
        self.assertAlmostEqual(ears.hear(loud), 1 / 60)
        self.assertLess(max(ears.mood), .06)
        self.assertEqual(min(ears.echoes), 0.)
        # A second kick right away must not launch another wave.
        for i, value in enumerate((0., 1.), 2):
            loud.time, loud.kick = i / 60, value
            ears.hear(loud)
        self.assertEqual(sum(age < 1. for age in ears.echoes), 1)
        loud.time = 60.
        self.assertEqual(ears.hear(loud), .1)


class FleetTests(unittest.TestCase):
    def test_every_craft_is_a_sound_mesh_of_comparable_size(self):
        for name in fleet.NAMES:
            with self.subTest(craft=name):
                craft = fleet.craft(name)
                v = craft.vertices
                self.assertEqual((v.shape[1], len(v) % 3), (fleet.STRIDE, 0))
                self.assertTrue(np.isfinite(v).all())
                np.testing.assert_allclose(np.linalg.norm(v[:, 3:6], axis=1), 1., atol=1e-3)
                self.assertTrue((2. < np.ptp(v[:, :3], axis=0)[[0, 2]]).all() and np.abs(v[:, :3]).max() < 2.6)
                self.assertTrue(craft.engines and craft.tips)

    def test_music_rocks_the_aircraft(self):
        world = scenery.build_world({"generator": "sky-islands"}, 1)
        rig, control = scenery.CameraRig(world), CameraControl(director=False)
        with mock.patch.object(fleetgl.kit, "Resources"):
            squadron = fleetgl.Squadron(mock.MagicMock(), "", lambda name: "")
        squadron.reset(world, 1)
        banks = []
        for sway in (-.8, .8):
            frame = RenderFrame((640, 360), 1., 0., 1., (.4,) * 3, 0., 0., 120., 0., False, False, False, .3, (.5,) * 4, False, sway=sway)
            squadron.update(rig, rig.update(frame, control), frame, control)
            banks.append(squadron.bank)
        self.assertGreater(banks[1] - banks[0], .1)

    def test_worlds_can_name_their_craft(self):
        self.assertEqual(scenery.build_world({"generator": "sky-islands", "craft": "manta"}, 1).craft, "manta")
        with self.assertRaises(ValueError):
            scenery.build_world({"generator": "sky-islands", "craft": "bicycle"}, 1)


class DragonTests(unittest.TestCase):
    def test_legs_paddle_and_the_head_looks_around_smoothly(self):
        scene = load_visual("cloud-dragon").CloudDragon
        dragon = scene.__new__(scene)
        dragon.flame, poses, step = 0., [], 1 / 60
        for i in range(60 * 40):
            dragon.age, dragon.stride = i * step, i * step * 1.8
            poses.append(dragon.pose())
        for name in ("face_at", "face_u", "hip", "knee", "foot"):
            path = np.array([pose[name] for pose in poses])
            self.assertTrue(np.isfinite(path).all())
            self.assertLess(np.linalg.norm(np.diff(path, axis=0), axis=-1).max() / step, 3.5, name)
        hip, knee, foot = (np.array([pose[name] for pose in poses]) for name in ("hip", "knee", "foot"))
        # Bones keep their length, and every foot swings well back and forth.
        np.testing.assert_allclose(np.linalg.norm(knee - hip, axis=-1), .46, atol=1e-3)
        np.testing.assert_allclose(np.linalg.norm(foot - knee, axis=-1), .52, atol=1e-3)
        self.assertGreater(np.ptp((foot - hip)[..., 0], axis=0).min(), .5)
        gaze = np.array([pose["face_u"] for pose in poses])
        self.assertGreater(np.ptp(gaze[:, 2]), .9)
        self.assertGreater(np.ptp(gaze[:, 1]), .6)


class SceneAbilityTests(unittest.TestCase):
    def test_declared_abilities_are_used_by_the_scene(self):
        catalog = discover([])
        self.assertEqual([p.id for p in catalog.values() if p.kind != "world" and p.abilities is None], [WORLDS_ID])
        declared = [p for p in catalog.values() if p.abilities and p.kind != "world"]
        self.assertGreaterEqual(len(declared), 68)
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
