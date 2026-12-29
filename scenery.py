"""Explorable 3D worlds for `"kind": "world"` presets.

A World is plain data: instanced parts, a heightfield, water, sky, fog, labels
and a camera track. Seeded generators build random worlds; world.json files
describe hand-made ones, optionally layered on top of a generator. CameraRig
turns a world, the beat clock and the VJ's camera controls into a view every
frame. Nothing here touches OpenGL, so worlds can be built and tested headless;
worldgl.py draws them.
"""

import inspect
import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from fleet import NAMES

TAU = 2 * math.pi
SHAPES = ("box", "cylinder", "sphere", "cone", "torus", "arch", "cliff", "crystal", "fir")
STYLES = ("solid", "neon", "windows", "rock", "glass", "equalizer")
REACTS = ("none", "bass", "mid", "high", "beat", "kick", "snare", "hat", "sub", "melody")
SHOTS = ("ride", "chase", "orbit", "flyby", "crane", "vista")
SHOT_FOV = dict(ride=78., chase=68., orbit=58., flyby=40., crane=52., vista=64., free=75.)
# Hollow shapes collide along their centerline: x radius, y radius, y center, tube thickness, arc.
HOLLOW = {"torus": (.9, .9, 0., .1, TAU), "arch": (.9, 1.9, -1., .1, math.pi)}
UP = np.array([0., 1., 0.])
ROW = 25


def palette(hue):
    return .55 + .45 * np.cos(TAU * (hue + np.array([0., .67, .33])))


def unit(vector):
    vector = np.asarray(vector, "f8")
    return vector / max(np.linalg.norm(vector), 1e-12)


def smoothstep(low, high, x):
    t = np.clip((np.asarray(x, "f8") - low) / (high - low), 0., 1.)
    return t * t * (3 - 2 * t)


def turn(yaw=0., pitch=0., roll=0.):
    """Rotation matrix from yaw (about Y), pitch (about X) and roll (about Z) in degrees."""
    y, p, r = (math.radians(a) for a in (yaw, pitch, roll))
    ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    rx = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])
    rz = np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]])
    return ry @ rx @ rz


def along(direction):
    """Rotation whose local X axis points along `direction`, keeping local Y as upright as possible."""
    x = unit(direction)
    z = np.cross(x, UP)
    if np.linalg.norm(z) < 1e-6:
        z = np.cross(x, [1., 0., 0.])
    z = unit(z)
    return np.column_stack((x, np.cross(z, x), z))


def facing(direction):
    """Rotation whose local Z axis points along `direction` (rings face the way you fly through them)."""
    z = unit(direction)
    x = np.cross(UP, z)
    if np.linalg.norm(x) < 1e-6:
        x = np.array([1., 0., 0.])
    x = unit(x)
    return np.column_stack((x, np.cross(z, x), z))


def _hash(ix, iz, seed):
    with np.errstate(over="ignore"):
        h = (ix.astype(np.uint32) * np.uint32(374761393) + iz.astype(np.uint32) * np.uint32(668265263)
             + np.uint32(seed * 2246822519 & 0xffffffff))
        h = (h ^ (h >> np.uint32(13))) * np.uint32(1274126177)
    return ((h ^ (h >> np.uint32(16))) & np.uint32(0xffff)).astype(np.float32) / np.float32(65535.)


def value_noise(x, z, seed=0):
    ix, iz = np.floor(x), np.floor(z)
    fx, fz = smoothstep(0, 1, x - ix), smoothstep(0, 1, z - iz)
    ix, iz = ix.astype(np.int64).astype(np.uint32), iz.astype(np.int64).astype(np.uint32)
    one = np.uint32(1)
    a, b = _hash(ix, iz, seed), _hash(ix + one, iz, seed)
    c, d = _hash(ix, iz + one, seed), _hash(ix + one, iz + one, seed)
    return (a + (b - a) * fx) * (1 - fz) + (c + (d - c) * fx) * fz


def fbm(x, z, seed=0, octaves=5):
    """Fractal value noise in 0-1."""
    total, amplitude, norm = 0., .5, 0.
    for octave in range(octaves):
        total = total + amplitude * value_noise(x * 2 ** octave, z * 2 ** octave, seed + 17 * octave)
        norm += amplitude
        amplitude *= .5
    return total / norm


class Terrain:
    """A square heightfield. `heights[row, column]` covers z (rows) and x (columns)."""

    def __init__(self, heights, origin, size, style="grid", low=(.03, .04, .08), high=(.25, .2, .35), hue=.6):
        self.heights = np.asarray(heights, "f8")
        self.origin = np.asarray(origin, "f8")
        self.size = float(size)
        self.style = style
        self.low, self.high, self.hue = np.asarray(low, "f8"), np.asarray(high, "f8"), float(hue)

    @property
    def step(self):
        return self.size / (len(self.heights) - 1)

    def height(self, x, z):
        n = len(self.heights) - 1
        u = np.clip((np.asarray(x, "f8") - self.origin[0]) / self.step, 0, n - 1e-9)
        v = np.clip((np.asarray(z, "f8") - self.origin[1]) / self.step, 0, n - 1e-9)
        i, j = np.floor(v).astype(int), np.floor(u).astype(int)
        fu, fv = u - j, v - i
        h = self.heights
        return ((h[i, j] * (1 - fu) + h[i, j + 1] * fu) * (1 - fv)
                + (h[i + 1, j] * (1 - fu) + h[i + 1, j + 1] * fu) * fv)

    def carve(self, track, clearance=3.5, radius=14.):
        """Lower the ground near the track so the camera always has room underneath."""
        n = len(self.heights) - 1
        reach = int(math.ceil(radius / self.step))
        for point in track.points[::max(1, int(self.step / 1.5))]:
            column = int(round((point[0] - self.origin[0]) / self.step))
            row = int(round((point[2] - self.origin[1]) / self.step))
            r0, r1 = max(0, row - reach), min(n, row + reach) + 1
            c0, c1 = max(0, column - reach), min(n, column + reach) + 1
            if r0 >= r1 or c0 >= c1:
                continue
            zs = self.origin[1] + np.arange(r0, r1) * self.step
            xs = self.origin[0] + np.arange(c0, c1) * self.step
            distance = np.hypot(*np.meshgrid(xs - point[0], zs - point[2]))
            ceiling = point[1] - clearance + 2.5 * smoothstep(radius * .5, radius, distance) * radius
            block = self.heights[r0:r1, c0:c1]
            self.heights[r0:r1, c0:c1] = np.minimum(block, ceiling)


class Track:
    """A centripetal Catmull-Rom spline through control points, sampled by distance."""

    def __init__(self, points, loop=True, speed=2.5):
        control = np.asarray(points, "f8")
        if control.ndim != 2 or control.shape[1] != 3 or len(control) < (3 if loop else 2):
            raise ValueError("track needs at least 3 points (2 for an open track) of [x, y, z]")
        self.control, self.loop, self.speed = control, bool(loop), float(speed)
        if loop:
            padded = np.vstack((control[-1:], control, control[:2]))
        else:
            padded = np.vstack((2 * control[0] - control[1], control, 2 * control[-1] - control[-2]))
        dense = []
        for i in range(len(padded) - 3):
            p0, p1, p2, p3 = padded[i:i + 4]
            count = max(8, int(math.ceil(np.linalg.norm(p2 - p1) / .75)))
            dense.append(self._segment(p0, p1, p2, p3, np.arange(count) / count))
        dense.append(padded[-2:-1])
        self.points = np.vstack(dense)
        steps = np.linalg.norm(np.diff(self.points, axis=0), axis=1)
        self.cumulative = np.concatenate(([0.], np.cumsum(steps)))
        self.length = float(self.cumulative[-1])
        if self.length < 1:
            raise ValueError("track is too short")

    @staticmethod
    def _segment(p0, p1, p2, p3, u):
        def knot(t, a, b):
            return t + max(np.linalg.norm(b - a), 1e-6) ** .5
        t0 = 0.
        t1 = knot(t0, p0, p1)
        t2 = knot(t1, p1, p2)
        t3 = knot(t2, p2, p3)
        t = (t1 + (t2 - t1) * u)[:, None]
        a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
        a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
        a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
        b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
        return (t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2

    def at(self, s):
        s = np.mod(s, self.length)
        return np.stack([np.interp(s, self.cumulative, self.points[:, k]) for k in range(3)], axis=-1)

    def tangent(self, s):
        return unit(self.at(s + .75) - self.at(s - .75))

    def turn_rate(self, s):
        """Signed heading change per unit of distance (positive turns left)."""
        a, b = self.tangent(s - 3), self.tangent(s + 3)
        return math.atan2(a[2] * b[0] - a[0] * b[2], a[0] * b[0] + a[2] * b[2]) / 6


@dataclass
class Label:
    text: str
    at: np.ndarray
    height: float
    color: np.ndarray
    glow: float = 1.
    react: int = -1
    face: float | None = None  # yaw in degrees; None turns toward the camera


class World:
    """Everything a world preset draws. Build one with the add_* helpers."""

    def __init__(self, title="World"):
        self.title = title
        self.named = False  # show the title in the HUD
        self.rows = {}
        self.solid = {}
        self.models = {}
        self.labels = []
        self.terrain = None
        self.water = None
        self.planet = np.zeros(3)
        self.laser_banks = 0
        self.track = None
        self.shots = SHOTS[:5]
        self.focus = None  # what the vista shot looks at; None uses the middle of the world
        self.fov = 0.
        self.sky = dict(top=np.array([.02, .03, .08]), horizon=np.array([.35, .18, .4]),
                        sun=unit([.4, .25, -1.]), sun_color=np.array([1., .8, .6]), stars=.5, aurora=.4)
        self.fog = dict(color=None, density=.006)
        self.motes = dict(count=1400, size=1., hue=.6)
        self.hues = (.6, .9)
        self.craft = None  # one of fleet.NAMES; None picks one by seed
        self.passes = []
        self.fixed = False
        self._proxies = None

    def add(self, shape, at, size, rot=None, color=.5, glow=0., react="none", style="solid",
            spin=0., bob=0., pump=0., phase=None, solid=True):
        """Place one part. `size` is the full width, height and depth; `rot` is a 3x3 matrix."""
        if shape not in SHAPES and shape not in self.models:
            raise ValueError(f"unknown shape {shape!r}")
        rot = np.eye(3) if rot is None else np.asarray(rot, "f8")
        rgb = palette(color) if np.isscalar(color) else np.asarray(color, "f8")
        if phase is None:
            phase = float(np.dot(at, [12.9898, 78.233, 37.719])) % 1.
        row = np.concatenate((at, np.asarray(size, "f8") / 2, rot[:, 0], rot[:, 1], rot[:, 2], rgb,
                              [glow, REACTS.index(react) - 1, STYLES.index(style), spin, bob, phase, pump]))
        self.rows.setdefault(shape, []).append(row)
        self.solid.setdefault(shape, []).append(bool(solid))
        self._proxies = None

    def beam(self, start, end, thickness, **style):
        """A box from `start` to `end` (cables, struts, rails)."""
        start, end = np.asarray(start, "f8"), np.asarray(end, "f8")
        length = np.linalg.norm(end - start)
        self.add("box", (start + end) / 2, (length, thickness, thickness), along(end - start), **style)

    def label(self, text, at, height, color=.5, glow=1., react="none", face=None):
        rgb = palette(color) if np.isscalar(color) else np.asarray(color, "f8")
        self.labels.append(Label(str(text), np.asarray(at, "f8"), float(height), rgb, float(glow),
                                 REACTS.index(react) - 1, face))

    def instances(self, shape):
        rows = self.rows.get(shape, [])
        return np.asarray(rows, "f4").reshape(-1, ROW)

    def floor(self, x, z):
        ground = self.terrain.height(x, z) if self.terrain is not None else np.full(np.shape(x), -1e9)
        if self.water is not None:
            ground = np.maximum(ground, self.water["level"])
        return ground

    def proxies(self):
        """Collision volumes: oriented boxes (center, axes, half sizes) and spheres (center, radius)."""
        if self._proxies is not None:
            return self._proxies
        boxes, spheres = ([], [], []), ([], [])
        for shape, rows in self.rows.items():
            for row, solid in zip(rows, self.solid[shape]):
                if not solid:
                    continue
                center, half = row[:3], row[3:6]
                axes = np.column_stack((row[6:9], row[9:12], row[12:15]))
                spin, bob = row[21], row[22]
                if shape in HOLLOW:
                    rx, ry, cy, thick, arc = HOLLOW[shape]
                    t = np.linspace(0, arc, 24 if arc > 4 else 13)
                    local = np.column_stack((rx * np.cos(t), cy + ry * np.sin(t), np.zeros_like(t))) * half
                    radius = max(thick * max(half[0], half[1]), half[2]) + abs(bob)
                    for point in local @ axes.T + center:
                        spheres[0].append(point)
                        spheres[1].append(radius)
                elif spin or bob:
                    spheres[0].append(center)
                    spheres[1].append(float(np.linalg.norm(half)) + abs(bob))
                else:
                    boxes[0].append(center)
                    boxes[1].append(axes)
                    boxes[2].append(half)
        self._proxies = (np.asarray(boxes[0]).reshape(-1, 3), np.asarray(boxes[1]).reshape(-1, 3, 3),
                         np.asarray(boxes[2]).reshape(-1, 3), np.asarray(spheres[0]).reshape(-1, 3),
                         np.asarray(spheres[1]).reshape(-1))
        self._aabb = np.einsum("nij,nj->ni", np.abs(self._proxies[1]), self._proxies[2])
        return self._proxies

    def clearance(self, points, limit=None):
        """Distance to the nearest solid, negative inside and optionally capped at limit."""
        points = np.asarray(points, "f8").reshape(-1, 3)
        centers, axes, halves, spheres, radii = self.proxies()
        # Camera sweeps only need to know about obstacles within their safety margin.
        if limit is not None and len(points):
            low, high = points.min(axis=0)-limit, points.max(axis=0)+limit
            boxes = ((centers+self._aabb >= low) & (centers-self._aabb <= high)).all(axis=1)
            centers, axes, halves = centers[boxes], axes[boxes], halves[boxes]
            balls = ((spheres+radii[:, None] >= low) & (spheres-radii[:, None] <= high)).all(axis=1)
            spheres, radii = spheres[balls], radii[balls]
        best = np.full(len(points), np.inf if limit is None else float(limit))
        for start in range(0, len(points), 128):
            chunk = points[start:start + 128]
            if len(centers):
                local = np.abs(np.einsum("knj,njm->knm", chunk[:, None] - centers[None], axes)) - halves[None]
                outside = np.linalg.norm(np.maximum(local, 0), axis=2) + np.minimum(local.max(axis=2), 0)
                best[start:start + 128] = np.minimum(best[start:start + 128], outside.min(axis=1))
            if len(spheres):
                gap = np.linalg.norm(chunk[:, None] - spheres[None], axis=2) - radii[None]
                best[start:start + 128] = np.minimum(best[start:start + 128], gap.min(axis=1))
        return best

    def reach(self, start, end, margin=.8):
        """Fraction of the way from `start` to `end` that is free of parts and ground."""
        t = np.linspace(0, 1, 25)[1:]
        points = start + (end - start) * t[:, None]
        blocked = self.clearance(points, limit=margin) < margin
        blocked |= points[:, 1] < self.floor(points[:, 0], points[:, 2]) + margin
        if not blocked.any():
            return 1.
        return max(.08, float(t[int(np.argmax(blocked))]) - 1 / 24)


@dataclass
class View:
    eye: np.ndarray
    target: np.ndarray
    up: np.ndarray
    fov: float
    shot: str
    lead: np.ndarray
    heading: np.ndarray
    bank: float


class CameraRig:
    """Flies a camera along the world's track in time with the music.

    Shots: ride (first person), chase (behind the lead light), orbit, flyby
    (parked beside the track as the lead passes), crane (high and behind) and
    vista (past the lead toward the world's landmark).
    The director cuts on bar downbeats and goes for a hero shot on phrase
    boundaries; VJ controls arrive as presets.CameraControl.
    """

    FLY_SPEED = 18.

    def __init__(self, world, seed=0):
        self.world, self.track = world, world.track
        self.random = np.random.default_rng(seed)
        self.s = 0.
        self.shot = world.shots[0]
        self.bars, self.hold, self.clock = 0, 4, 0.
        self.cut = None
        self.previous_bar = self.previous_phrase = 0.
        self.anchor = None
        self.orbit = float(self.random.random() * TAU)
        self.bank = 0.
        self.arm = None
        self.rush = 0.
        self.free = None
        self.view = None

    def next_shot(self, hero=False, step=None):
        shots = self.world.shots
        if step is not None:
            self.shot = shots[(shots.index(self.shot) + step) % len(shots)] if self.shot in shots else shots[0]
        else:
            choices = [s for s in shots if s != self.shot] or [self.shot]
            preferred = [s for s in choices if s in ("ride", "chase")]
            self.shot = str(self.random.choice(preferred if hero and preferred else choices))
        self.bars, self.clock = 0, 0.
        self.hold = int(self.random.choice((2, 4, 4, 8)))
        self.anchor = self.arm = None

    def _anchor(self):
        track, world = self.track, self.world
        for ahead in (42., 30., 55.):
            base = track.at(self.s + ahead)
            right = unit(np.cross(track.tangent(self.s + ahead), UP))
            for side in self.random.permutation((-1., 1.)):
                for lift in (2.5, 6., 10.):
                    spot = base + right * side * 9 + UP * lift
                    if (spot[1] > world.floor(spot[0], spot[2]) + 1.5 and world.clearance(spot)[0] > 1.5
                            and world.reach(base, spot) >= 1.):
                        return spot
        return track.at(self.s + 42.) + UP * 9

    def _boom(self, lead, eye, dt):
        """Lift the camera over the ground, then pull it toward the lead if something solid is in between."""
        eye = eye.copy()
        eye[1] = max(eye[1], float(self.world.floor(eye[0], eye[2])) + 2.)
        free = self.world.reach(lead, eye)
        if self.arm is None or free < self.arm:
            self.arm = free
        else:
            self.arm += (free - self.arm) * min(1., dt * 1.5)
        eye = lead + (eye - lead) * self.arm
        eye[1] = max(eye[1], float(self.world.floor(eye[0], eye[2])) + .8)
        return eye

    def update(self, frame, control):
        dt = min(max(frame.delta, 0.), .1)
        track, world = self.track, self.world
        gentle = frame.gentle
        locked = frame.bpm > 0
        bar_wrap = locked and frame.bar_phase + .5 < self.previous_bar
        phrase_wrap = frame.phrase_confidence >= .35 and frame.phrase_phase + .5 < self.previous_phrase
        self.previous_bar, self.previous_phrase = frame.bar_phase, frame.phrase_phase

        if self.cut is None:
            self.cut = control.cut
        elif control.cut != self.cut:
            self.cut = control.cut
            self.next_shot(step=1)
        elif control.director and not control.free:
            if phrase_wrap:
                self.next_shot(hero=True)
            elif bar_wrap:
                self.bars += 1
                if self.bars >= self.hold * (2 if gentle else 1):
                    self.next_shot()
            elif not locked:
                self.clock += dt
                if self.clock > 9:
                    self.next_shot()

        groove = 0. if gentle else 2 * frame.knobs[1]
        beats_per_second = frame.bpm / 60 if locked else 2.
        speed = (track.speed * beats_per_second * control.speed * (.25 + 1.5 * frame.knobs[0])
                 * (.45 if gentle else 1.) * (1 + 2.6 * frame.powers[2]))
        self.rush = frame.powers[2]
        self.s = (self.s + speed * dt) % track.length
        lead, heading = track.at(self.s), track.tangent(self.s)
        right = unit(np.cross(heading, UP))
        target_bank = float(np.clip(track.turn_rate(self.s) * abs(speed) * 1.2, -.6, .6))
        self.bank += (target_bank - self.bank) * min(1., dt * 3)
        roll = math.radians(control.roll)

        if control.free:
            if self.free is None:
                eye = self.view.eye if self.view is not None else lead - heading * 6 + UP * 2
                forward = unit(self.view.target - self.view.eye) if self.view is not None else heading
                self.free = [eye.copy(), math.atan2(forward[0], -forward[2]), math.asin(np.clip(forward[1], -1, 1))]
            eye, yaw, pitch = self.free
            yaw += control.look[0]
            pitch = float(np.clip(pitch + control.look[1], -1.45, 1.45))
            forward = np.array([math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch)])
            side = unit(np.cross(forward, UP))
            move = np.asarray(control.move, "f8")
            eye = eye + (side * move[0] + UP * move[1] + forward * move[2]) * self.FLY_SPEED * dt
            eye[1] = max(eye[1], float(world.floor(eye[0], eye[2])) + .8)
            self.free = [eye, yaw, pitch]
            up = math.cos(roll) * UP - math.sin(roll) * side
            self.view = View(eye, eye + forward, up, self._fov("free", control),
                             "free", lead, heading, self.bank)
            return self.view
        self.free = None

        height = control.height
        bank = self.bank
        if self.shot == "ride":
            eye = lead + UP * height
            target = track.at(self.s + 10 * (1 if speed >= 0 else -1)) + UP * height * .6
            if height:
                eye = self._boom(lead, eye, dt)
        else:
            if self.shot == "chase":
                behind = -9 if speed >= 0 else 9
                eye = track.at(self.s + behind) + UP * (2.4 + height)
                target = track.at(self.s - behind * .5)
                bank *= .5
            elif self.shot == "orbit":
                self.orbit += dt * (.39 + .11 * frame.motif * groove)
                eye = lead + np.array([math.cos(self.orbit) * 13, 4.5 + height, math.sin(self.orbit) * 13])
                target = lead
                bank = 0.
            elif self.shot == "flyby":
                if self.anchor is None or np.dot(lead - self.anchor, heading) > 28:
                    self.anchor = self._anchor()
                    self.arm = None
                eye = self.anchor + UP * height
                target = lead
                bank = 0.
            elif self.shot == "vista":
                focus = world.focus if world.focus is not None else np.zeros(3)
                away = unit((lead - focus) * [1, 0, 1])
                eye = lead + away * 11 + UP * (5 + height)
                target = focus * .75 + lead * .25
                bank = 0.
            else:
                eye = lead - heading * 12 + UP * (24 + height)
                target = lead + heading * 8
                bank = 0.
            eye = self._boom(lead, eye, dt)
        # Keep the lens, horizon and track speed steady. The aircraft rock with the music instead.
        tilt = bank + roll
        up = math.cos(tilt) * UP - math.sin(tilt) * right
        self.view = View(eye, target, up, self._fov(self.shot, control), self.shot, lead, heading, self.bank)
        return self.view

    def _fov(self, shot, control):
        fov = SHOT_FOV[shot] + self.world.fov + control.fov + 24 * self.rush
        return float(np.clip(fov, 12., 150.))


# --- Generators -----------------------------------------------------------------------------------

def _sky(world, top, horizon, sun, sun_color, stars=0., aurora=0.):
    world.sky = dict(top=np.asarray(top, "f8"), horizon=np.asarray(horizon, "f8"), sun=unit(sun),
                     sun_color=np.asarray(sun_color, "f8"), stars=stars, aurora=aurora)


def river_run(rng, bridges=7, radius=150.):
    """A winding canyon river crossed by arch, suspension, truss and beam bridges.

    The track skims the water under some bridges and climbs over others.
    """
    if not 3 <= bridges <= 10:
        raise ValueError("bridges must be between 3 and 10")
    if not 90 <= radius <= 260:
        raise ValueError("radius must be between 90 and 260")
    world = World("River Run")
    hue = float(rng.random())
    world.hues = (hue, hue + .15 + .3 * rng.random())
    seed = int(rng.integers(1 << 20))
    phase, lobes, amplitude = rng.random() * TAU, int(rng.integers(2, 5)), radius * .16
    river = 15.

    def center_radius(theta):
        return radius + amplitude * np.sin(lobes * theta + phase)

    def centerline(theta):
        r = center_radius(theta)
        return np.stack((r * np.cos(theta), np.zeros_like(theta), r * np.sin(theta)), axis=-1)

    extent = radius + amplitude + 110
    xs = np.linspace(-extent, extent, 289)
    x, z = np.meshgrid(xs, xs)
    distance = np.abs(np.hypot(x, z) - center_radius(np.arctan2(z, x)))
    rough = fbm(x / 55, z / 55, seed)
    walls = smoothstep(river - 2, river + 26, distance)
    heights = -3 + walls * (16 + 26 * rough) + walls * fbm(x / 14, z / 14, seed + 5, 3) * 5
    heights += smoothstep(70, 130, distance) * np.maximum(rough - .5, 0) * 60
    world.terrain = Terrain(heights, (-extent, -extent), 2 * extent, "rock",
                            low=palette(hue + .5) * .12 + .02, high=palette(hue + .1) * .3 + .08, hue=world.hues[1])
    world.water = dict(level=0., style="water", color=palette(hue + .5) * .08 + .01)

    spacing = TAU / bridges
    window = min(.3, .45 * spacing)
    thetas = (np.arange(bridges) + .5 + rng.uniform(-.2, .2, bridges)) * spacing
    over = rng.permutation([True] * max(1, bridges // 2 - 1) + [False] * (bridges - max(1, bridges // 2 - 1)))
    kinds = rng.choice(["arch", "suspension", "truss", "beam"], bridges)
    weave_phase, base_phase = rng.random() * TAU, rng.random() * TAU
    decks = [float(rng.uniform(7, 11)) if up else float(rng.uniform(10.5, 15)) for up in over]

    def lift(theta):
        y = 3.4 + 1.1 * np.sin(5 * theta + base_phase)
        for t0, up, deck in zip(thetas, over, decks):
            if up:
                gap = np.angle(np.exp(1j * (theta - t0)))
                y = np.maximum(y, (deck + 9.5) * np.cos(np.clip(gap / window, -1, 1) * math.pi / 2) ** 2)
        return y

    samples = np.linspace(0, TAU, 120, endpoint=False)
    points = centerline(samples)
    normals = np.stack((np.cos(samples), np.zeros_like(samples), np.sin(samples)), axis=-1)
    points += normals * (3 * np.sin(3 * samples + weave_phase))[:, None]
    points[:, 1] = lift(samples)
    world.track = Track(points, loop=True, speed=2.6)

    stone, metal, lamp = palette(hue + .08) * .45 + .1, palette(hue + .55) * .5 + .15, world.hues[1]
    for t0, up, deck, kind in zip(thetas, over, decks, kinds):
        center = centerline(np.array([t0]))[0]
        tangent = unit(centerline(np.array([t0 + 1e-3]))[0] - center)
        side = unit(np.cross(tangent, UP))
        frame = np.column_stack((side, UP, np.cross(side, UP)))
        span, width = 2 * (river + 20), 8.
        world.add("box", center + UP * deck, (span, 1.2, width), frame, color=stone, style="solid")
        for edge in (-1, 1):
            world.add("box", center + UP * (deck + .9) + tangent * edge * (width / 2 - .2), (span, .6, .25),
                      frame, color=lamp, glow=1.2, react="bass", style="neon")
        top = deck + .9
        if kind == "arch":
            rise = (deck - .6 + 3) / 2
            for edge in (-1, 1):
                world.add("arch", center + UP * (deck - .6 - rise) + tangent * edge * 2.6,
                          (2 * (river + 6), 2 * rise, 1.6), frame, color=stone * 1.1, glow=.15, react="mid")
        elif kind == "suspension":
            reach, peak = river + 3, deck + 16
            for edge in (-1, 1):
                for lateral in (-reach, reach):
                    world.add("box", center + side * lateral + tangent * edge * 4.6 + UP * (peak - 9.5) / 2,
                              (2.2, peak + 9.5, 2.2), frame, color=metal, style="neon", glow=.25, react="beat")
                offsets = np.linspace(-reach, reach, 13)
                cable = deck + 1.6 + (peak - deck - 1.6) * (offsets / reach) ** 2
                for a, b, ya, yb in zip(offsets[:-1], offsets[1:], cable[:-1], cable[1:]):
                    world.beam(center + side * a + tangent * edge * 4.6 + UP * ya,
                               center + side * b + tangent * edge * 4.6 + UP * yb, .35,
                               color=lamp, glow=1.1, react="high", style="solid")
                for lateral, height in zip(offsets[1:-1], cable[1:-1]):
                    if abs(lateral) > 2:
                        world.beam(center + side * lateral + tangent * edge * 4.6 + UP * (deck + .6),
                                   center + side * lateral + tangent * edge * 4.6 + UP * height, .12,
                                   color=metal, glow=.4, react="high")
                for lateral in (-reach, reach):
                    world.beam(center + side * lateral + tangent * edge * 4.6 + UP * peak,
                               center + side * lateral * 1.9 + tangent * edge * 4.6 + UP * 6, .35,
                               color=lamp, glow=1.1, react="high")
            top = deck + 2.3
        elif kind == "truss":
            reach = river + 6
            for edge in (-1, 1):
                rail = center + tangent * edge * 3.8
                stations = np.linspace(-reach, reach, 11)
                world.beam(rail + side * -reach + UP * (deck + 4.6), rail + side * reach + UP * (deck + 4.6), .45,
                           color=metal, glow=.6, react="mid", style="neon")
                for i, lateral in enumerate(stations):
                    world.beam(rail + side * lateral + UP * deck, rail + side * lateral + UP * (deck + 4.6), .35,
                               color=metal, glow=.3)
                    if i + 1 < len(stations):
                        ends = (lateral, stations[i + 1]) if i % 2 else (stations[i + 1], lateral)
                        world.beam(rail + side * ends[0] + UP * deck, rail + side * ends[1] + UP * (deck + 4.6), .3,
                                   color=metal, glow=.3, react="beat")
            top = deck + 5.
        else:
            for lateral in (-(river - 3), river - 3):
                world.add("cylinder", center + side * lateral + UP * (deck - 3) / 2, (2.8, deck + 3, 2.8), frame,
                          color=stone)
            for lateral in np.arange(-river - 16, river + 17, 8.):
                for edge in (-1, 1):
                    post = center + side * lateral + tangent * edge * 3.6
                    world.add("cylinder", post + UP * (deck + 2.1), (.2, 2.4, .2), color=metal)
                    world.add("sphere", post + UP * (deck + 3.5), (.7, .7, .7), color=lamp, glow=1.6,
                              react="beat", solid=False)
            top = deck + 4.
        if up:
            world.passes.append(("over", center, top))
        else:
            world.passes.append(("under", center, deck - .6))

    rng.integers(5)  # Skip the old bridge sign choice to preserve seeded scenery.
    for theta in np.linspace(0, TAU, 70, endpoint=False):
        if min(abs(np.angle(np.exp(1j * (theta - thetas))))) * radius < 14:
            continue
        for lateral in (-1, 1):
            spot = centerline(np.array([theta]))[0] + np.array([math.cos(theta), 0, math.sin(theta)]) * lateral * (
                9.5 + rng.random())
            world.add("sphere", spot + UP * .3, (1.1, 1.1, 1.1), color=world.hues[int(lateral > 0)], glow=1.5,
                      react="kick", bob=.25, solid=False)
    for _ in range(90):
        theta = rng.random() * TAU
        lateral = (1 if rng.random() < .5 else -1) * rng.uniform(24, 60)
        spot = centerline(np.array([theta]))[0] + np.array([math.cos(theta), 0, math.sin(theta)]) * lateral
        ground = float(world.terrain.height(spot[0], spot[2]))
        tall = rng.uniform(4, 16)
        world.add("crystal", spot + UP * (ground + tall / 2 - .5), (tall * .35, tall, tall * .35),
                  turn(rng.uniform(0, 360), rng.uniform(-14, 14), rng.uniform(-14, 14)),
                  color=world.hues[1] + rng.uniform(-.06, .06), glow=.9, react="high", style="neon")
    # Clusters of mineral outcrops along the waterline.
    for theta in np.linspace(0., TAU, 140, endpoint=False):
        side = rng.choice([-1,1])
        bank = np.array([math.cos(theta),0.,math.sin(theta)])*side
        base = centerline(np.array([theta]))[0] + bank*rng.uniform(16.,21.)
        base[1] = world.terrain.height(base[0],base[2])
        for i in range(3):
            height = rng.uniform(1.5,6.) if not i else rng.uniform(.65,2.8)
            spot = base + rng.uniform(-1.4,1.4,3)*[1,0,1]
            world.add("crystal", spot + UP*height*.29, (.24*height,height,.24*height),
                      turn(rng.uniform(0,360), rng.uniform(-28,28)), style="glass",
                      color=world.hues[1]+rng.uniform(-.12,.12), glow=1.4, react="mid", solid=False)
    world.fog = dict(color=None, density=.0055)
    _sky(world, palette(hue + .6) * .1 + .01, palette(hue + .05) * .27 + [.53, .19, .15], [-.5, .24, -.8],
         [1., .7, .45], stars=.4, aurora=.25)
    world.motes = dict(count=900, size=.8, hue=world.hues[1])
    return world


def neon_city(rng, blocks=8):
    """Night-time streets of window-lit towers, skybridges and neon gates. Fly the avenues."""
    if not 4 <= blocks <= 12:
        raise ValueError("blocks must be between 4 and 12")
    world = World("Neon City")
    hue = float(rng.random())
    world.hues = (hue, hue + .35 + .2 * rng.random())
    pitch, street = 36., 12.
    half_city = blocks * pitch / 2
    lines = -half_city + np.arange(blocks + 1) * pitch
    extent = half_city + 80
    world.terrain = Terrain(np.zeros((97, 97)), (-extent, -extent), 2 * extent, "street",
                            low=(.015, .015, .03), high=(.03, .03, .05), hue=hue)

    i0, i1 = sorted(rng.choice(np.arange(blocks + 1), 2, replace=False))
    while i1 - i0 < 3:
        i0, i1 = sorted(rng.choice(np.arange(blocks + 1), 2, replace=False))
    j0, j1 = sorted(rng.choice(np.arange(blocks + 1), 2, replace=False))
    while j1 - j0 < 3:
        j0, j1 = sorted(rng.choice(np.arange(blocks + 1), 2, replace=False))
    im, jm = int(rng.integers(i0 + 1, i1)), int(rng.integers(j0 + 1, j1))
    corners = [(i0, j0), (i1, j0), (i1, jm), (im, jm), (im, j1), (i0, j1)]
    route = [np.array([lines[i], 0., lines[j]]) for i, j in corners]

    points, segments = [], []
    for k, corner in enumerate(route):
        previous, following = route[k - 1], route[(k + 1) % len(route)]
        arrive, leave = unit(corner - previous), unit(following - corner)
        points.append(corner - arrive * 5)
        points.append(corner + leave * 5)
        length = np.linalg.norm(following - corner)
        steps = int(length // (pitch / 2))
        for n in range(1, steps):
            points.append(corner + leave * length * n / steps)
            if n % 2:
                segments.append((len(points) - 1, corner + leave * length * n / steps, leave))
    points = np.asarray(points)
    points[:, 1] = 6.5 + 2 * np.sin(np.arange(len(points)) * .9 + rng.random() * TAU)

    bridge_heights = {}
    picks = rng.permutation(len(segments))[:min(len(segments), 7)]
    for rank, pick in enumerate(picks):
        index, spot, direction = segments[pick]
        y = float(rng.uniform(13, 20))
        bridge_heights[index] = (y, rank % 3 == 0, spot, direction)
        if rank % 3 == 0:
            points[index, 1] = y + 8
            for offset, scale in ((-1, .55), (1, .55)):
                neighbor = (index + offset) % len(points)
                points[neighbor, 1] = max(points[neighbor, 1], 6.5 + (y + 1.5 - 6.5) * scale)
    world.track = Track(points, loop=True, speed=2.8)

    venues = ["ECHO", "NOVA", "HALO", "WAVE", "DUSK", "BASS", "VOID"]
    for rank, (y, up, spot, direction) in enumerate(bridge_heights.values()):
        across = unit(np.cross(direction, UP))
        frame = along(across)
        for side in (-1, 1):
            anchor = spot + across * side * (street / 2 + 5)
            tall = y + rng.uniform(10, 40)
            world.add("box", anchor + UP * tall / 2, (8, tall, 8), color=world.hues[0] + rng.uniform(-.1, .1),
                      glow=.9, style="windows", react="mid")
            # Keep the original two sign draws per tower for seeded skylines.
            choice = int(rng.integers(7))
            tint = world.hues[1] + rng.uniform(-.1, .1)
            if side == (-1 if rank % 2 else 1):
                # One street-facing marquee per crossing, at the flight level.
                normal = -across * side
                mount = facing(normal)
                wall = anchor + normal*4 + UP*(y + 5 if up else y - 5)
                world.add("box", wall + normal*.16, (7.5, 3., .32), mount, color=(.025, .03, .065))
                for edge in (-1, 1):
                    world.add("box", wall + normal*.33 + UP*edge*1.36, (7.15, .07, .08), mount,
                              color=tint, glow=.85, style="neon", react="hat", solid=False)
                world.label(venues.pop(choice % len(venues)), wall + normal*.36, 2.1,
                            color=tint, glow=2., react="mid",
                            face=math.degrees(math.atan2(normal[0], normal[2])))
        world.add("box", spot + UP * y, (street + 6, 2.4, 4.5), frame, color=world.hues[1], glow=.5,
                  style="glass", react="bass")
        for edge in (-1, 1):
            world.add("box", spot + UP * (y - 1.3) + direction * edge * 2.2, (street + 6, .25, .25), frame,
                      color=world.hues[1], glow=2., react="beat", style="neon", solid=False)
        world.passes.append(("over", spot, y + 1.2) if up else ("under", spot, y - 1.2))

    margin = street / 2 + 1.
    for a in range(blocks):
        for b in range(blocks):
            x0, x1 = lines[a] + margin, lines[a + 1] - margin
            z0, z1 = lines[b] + margin, lines[b + 1] - margin
            center_bias = 1 - np.hypot((x0 + x1) / 2, (z0 + z1) / 2) / (half_city * 1.5)
            cuts = int(rng.integers(1, 3))
            xs_ = np.linspace(x0, x1, cuts + 1)
            zs_ = np.linspace(z0, z1, int(rng.integers(1, 3)) + 1)
            for xa, xb in zip(xs_[:-1], xs_[1:]):
                for za, zb in zip(zs_[:-1], zs_[1:]):
                    inset = rng.uniform(.5, 2.5)
                    w, d = xb - xa - inset, zb - za - inset
                    tall = float(np.clip(rng.lognormal(3.0 + center_bias, .5), 6, 120))
                    at = np.array([(xa + xb) / 2, tall / 2, (za + zb) / 2])
                    tint = world.hues[0] + rng.uniform(-.12, .12)
                    world.add("box", at, (w, tall, d), color=tint, glow=.8, style="windows", react="mid")
                    world.add("box", at + UP * (tall / 2 + .3), (w + .4, .6, d + .4), color=world.hues[1],
                              glow=1.6, react="bass", style="neon")
                    if tall > 70:
                        world.add("cylinder", at + UP * (tall / 2 + 6), (.5, 12, .5), color=(.6, .6, .7))
                        world.add("sphere", at + UP * (tall / 2 + 12.5), (1.4, 1.4, 1.4), color=(1, .2, .25),
                                  glow=2.5, react="beat", solid=False)

    gate_side = int(rng.integers(len(route)))
    start, end = route[gate_side], route[(gate_side + 1) % len(route)]
    direction = unit(end - start)
    length = np.linalg.norm(end - start)
    for n, distance in enumerate(np.arange(14, length - 10, 9.)):
        spot = start + direction * distance
        nearest = np.argmin(np.linalg.norm(world.track.points[:, [0, 2]] - spot[[0, 2]], axis=1))
        if world.track.points[nearest, 1] > 9:
            continue
        world.add("arch", spot + UP * 7, (street - .5, 14, .8), along(np.cross(direction, UP)),
                  color=world.hues[n % 2], glow=1.8, react="beat", style="neon")
    # Close off the outer streets, even when the director follows the perimeter.
    for axis in (0, 2):
        for side in (-1, 1):
            for i in range(blocks * 2 + 2):
                at = np.zeros(3)
                at[axis] = side * (half_city + rng.uniform(18, 31))
                at[2-axis] = -half_city + (i-.5)*pitch/2
                tall = rng.uniform(24, 108)
                world.add("box", at + UP*tall/2, (15, tall, 15), style="windows",
                          color=hue + rng.uniform(-.16, .16), glow=.58, react="high")
                world.add("box", at + UP*(tall + 4), (9, 8, 9), style="windows",
                          color=world.hues[1], glow=.95, react="bass")
    # Curb lights are outside the flight lane. The outriggers point inward.
    for _, spot, direction in segments:
        across = unit(np.cross(direction, UP))
        frame = along(across)
        for side in (-1, 1):
            p = spot + across*side*6.1 - direction*7.5
            world.add("box", p + UP*2.4, (.17,4.8,.17), color=(.21,.26,.33), style="glass")
            world.beam(p + UP*4.7, p + UP*5.4 - across*side*1.25, .16,
                       color=(.28,.36,.54), style="glass", solid=False)
            world.add("box", p + UP*5.35 - across*side*1.8, (1.35,.16,.26), frame, style="neon",
                      color=world.hues[int(side > 0)], glow=2.2, react="hat", solid=False)
    world.fog = dict(color=None, density=.0085)
    _sky(world, (.005, .005, .02), palette(hue + .45) * .25 + .03, [.3, .5, .8], [.4, .45, .7], stars=.6, aurora=.6)
    world.motes = dict(count=1800, size=.7, hue=world.hues[1])
    world.shots = ("ride", "chase", "flyby", "crane", "orbit")
    return world


def sky_islands(rng, islands=34, radius=140.):
    """Floating rock islands above a cloud sea, threaded by a ring course."""
    if not 6 <= islands <= 80:
        raise ValueError("islands must be between 6 and 80")
    if not 80 <= radius <= 240:
        raise ValueError("radius must be between 80 and 240")
    world = World("Sky Islands")
    world.planet = unit([-.36,.59,1.])
    hue = float(rng.random())
    world.hues = (hue, hue + .4 + .2 * rng.random())
    phases = rng.random(4) * TAU
    theta = np.linspace(0, TAU, 18, endpoint=False)
    r = radius * (1 + .22 * np.sin(2 * theta + phases[0]) + .08 * np.sin(5 * theta + phases[1]))
    y = 24 * np.sin(2 * theta + phases[2]) + 10 * np.sin(3 * theta + phases[3])
    world.track = Track(np.column_stack((r * np.cos(theta), y, r * np.sin(theta))), loop=True, speed=3.)
    track = world.track
    world.water = dict(level=-48., style="clouds", color=palette(hue + .1) * .3 + .65)

    for n, s in enumerate(np.arange(0, track.length - 20, 38.)):
        world.add("torus", track.at(s), (15, 15, 1.4), facing(track.tangent(s)), color=world.hues[n % 2],
                  glow=1.4, react="melody", style="neon")

    rock = np.array([.28, .24, .31]) + .13*palette(hue)
    grass = np.array([.12, .38, .31]) + .13*palette(hue + .3)

    def island(top, size, depth):
        world.add("cliff", top - UP * depth/2, (size*2, depth, size*2), turn(rng.uniform(0, 360)),
                  color=rock, style="rock")
        # A fringe of smaller hanging spires breaks up the outline of each island.
        for a in np.arange(9)*TAU/9:
            edge = top + np.array([math.cos(a), 0., math.sin(a)])*size*.63
            length = depth*rng.uniform(.27,.84)
            width = size*rng.uniform(.22,.47)
            world.add("cliff", edge - UP*(length/2 + .65), (width, length, width),
                      turn(rng.uniform(0,360)), color=rock*rng.uniform(.72,1.12), style="rock", solid=False)
            if rng.random() < .46:
                world.add("crystal", edge - UP*(length+.3), (.59,3.,.59), turn(0,180),
                          style="glass", color=world.hues[1], react="mid", glow=1.9, solid=False)
        for _ in range(int(size*1.65)):
            angle, reach = rng.random()*TAU, math.sqrt(rng.random())*size*.61
            spot = top + np.array([math.cos(angle)*reach, 0, math.sin(angle)*reach])
            tall = rng.uniform(1.6, 5.1)
            if rng.random() < .16:
                world.add("crystal", spot + UP*(tall/2-.12), (tall*.27,tall,tall*.27),
                          turn(rng.uniform(0,360),rng.uniform(-12,12)), color=world.hues[0],
                          glow=1.7, react="high", style="glass", solid=False)
            else:
                world.add("fir", spot + UP*(tall/2-.08), (tall*.5,tall,tall*.5), turn(rng.uniform(0,360)),
                          color=grass*rng.uniform(.6,1.28), solid=False)
        if size > 13:
            world.add("arch", top + UP * (size * .45 + .6), (size, size * .9, 1.5), turn(rng.uniform(0, 180)),
                      color=rock * 1.2, glow=.3, react="mid", style="rock")
        return size * 1.15

    dense = track.points[::3]
    for n, s in enumerate(rng.choice(np.arange(0, track.length, 30.), 4, replace=False)):
        size = float(rng.uniform(8, 13))
        depth = size * 1.4
        base = track.at(s)
        top = base + UP * (depth + 11) if n % 2 == 0 else base - UP * 14
        footprint = np.linalg.norm(dense[:, [0, 2]] - top[[0, 2]], axis=1) < size * 1.4 + 8
        lowest, highest = top[1] - depth - 1, top[1] + 5.5
        if n % 2 == 0 and np.all(dense[footprint, 1] < lowest - 4):
            island(top, size, depth)
            world.passes.append(("under", top, lowest))
        elif n % 2 == 1 and np.all(dense[footprint, 1] > highest + 2):
            island(top, size, depth)
            world.passes.append(("over", top, highest - 1))

    placed = 0
    for _ in range(600):
        if placed >= islands:
            break
        angle = rng.random() * TAU
        reach = radius * rng.uniform(.3, 1.7)
        size = float(rng.uniform(5, 24))
        top = np.array([reach * math.cos(angle), rng.uniform(-30, 40), reach * math.sin(angle)])
        depth = size * rng.uniform(1.1, 2.)
        distance = np.linalg.norm(dense[:, [0, 2]] - top[[0, 2]], axis=1)
        near = distance < size * 1.3 + 12
        if np.any(near & (dense[:, 1] > top[1] - depth - 12) & (dense[:, 1] < top[1] + size * .9 + 12)):
            continue
        island(top, size, depth)
        placed += 1
    world.fog = dict(color=None, density=.0032)
    _sky(world, palette(hue + .55) * .35 + [.05, .12, .3], palette(hue + .02) * .15 + [.69, .57, .59], [.6, .35, -.7],
         [1., .92, .8], stars=0., aurora=0.)
    world.motes = dict(count=1000, size=1.2, hue=world.hues[0])
    world.shots = ("chase", "ride", "orbit", "flyby", "crane")
    return world


def laser_foundry(rng):
    """A figure eight above and beneath a suspended kinetic sculpture."""
    world = World("Laser Foundry")
    hue = float(rng.uniform(.51, .69))
    world.hues = (hue, hue + rng.uniform(.21,.34))
    world.laser_banks = 16
    _sky(world, (.003,.002,.014), (.094,.032,.13), (.5,.65,-.35), (.58,.7,1.), stars=.4)
    world.fog = dict(color=(.047,.028,.105), density=.009)
    world.motes = dict(count=3900, size=1.15, hue=hue)
    world.terrain = Terrain(np.zeros((3,3)), (-160,-160), 320, "arena", low=(.011,.009,.024), hue=hue)
    t = np.arange(96)*TAU/96
    points = np.column_stack((54*np.sin(t), 13-9*np.cos(t), 25*np.sin(t*2)))
    world.track = Track(np.roll(points, 9, axis=0), speed=4.1)
    hub = np.array([0.,13.,0.])
    # Twin suspended lighting gantries, one on each approach to the sculpture.
    for side in (-1, 1):
        center = np.array([side*20., 13., -17.])
        across = unit([1., 0., side])
        front = np.cross(across,UP)
        world.add("box", center, (19.,1.,3.2), along(across), color=hue, style="glass")
        for edge in (-1, 1):
            base = center+front*edge*1.55
            world.beam(base-across*9.5, base+across*9.5, .26, color=world.hues[1],
                       style="neon", glow=1.65, react="beat")
            hook = center+across*edge*9.3
            world.beam(hook, hook+UP*32, .12, color=(.42,.44,.55))
        world.passes.append(("under",center,12.5) if side == -1 else ("over",center,13.5))
    world.add("sphere", hub, (5.8,5.8,5.8), style="glass", color=hue, react="sub", glow=1.65, pump=.12)
    for i in range(3):
        world.add("torus", hub, (7.7+i,7.7+i,.82), turn(0,38*i,26*i), style="neon",
                  color=hue+i*.13, react=("kick","snare","melody")[i], glow=1.62, spin=.33+i*.12)
    for i in range(world.laser_banks):
        a = i*TAU/world.laser_banks
        origin = np.array([35*math.cos(a),0.,35*math.sin(a)])
        world.add("cylinder", origin+UP*.78, (1.84,1.56,1.84), style="glass", color=hue)
        world.add("sphere", origin+UP*1.68, (.94,.72,.94), color=world.hues[i%2], glow=2., react="high")
    steel = (.26,.31,.41)
    for i in range(64):
        a = TAU*i/64
        radial = np.array([math.cos(a),0.,math.sin(a)])
        frame = facing(radial)
        base = radial*72
        height = 26+8*math.cos(a*8)+rng.uniform(0.,3.)
        tint = world.hues[(i//4)%2]
        world.add("box", base+UP*height/2, (6.4,height,3.), frame, style="equalizer",
                  color=tint, react="mid", phase=abs(i-32)/32, glow=1.3)
        for j in (-1,1):
            mount = base + frame[:,0]*j*2.6 - radial*1.7
            world.add("box", mount+UP*height/2, (.12,height,.21), frame, style="neon",
                      color=tint, glow=.84, react="mid", solid=False)
        if i%4 == 0:
            world.add("box", radial*64+UP*19,(2.,38,2.),frame,color=steel)
            world.beam(radial*64+UP*38,radial*42+UP*47,1.15,style="glass",color=steel)
            world.beam(radial*64+UP*36,radial*42+UP*45,.42,style="neon",color=tint,glow=1.45,react="beat")
            world.add("torus", radial*61+UP*16,(11,11,1.6),frame,style="neon",
                      color=tint,glow=1.9,react="bass",solid=False)
    for i in range(5):
        span = 86-i*14
        world.add("torus", UP*(46-i*3), (span,span,.8), turn(0,90),
                  style="neon", color=hue+.05*i, glow=1.9, react="hat", solid=False)
    return world


SYLLABLES = ("ae", "vel", "thar", "io", "mir", "ka", "sol", "une", "or", "xi", "lun", "es", "dra", "phe", "nym",
             "ul", "ta", "rhe", "cor", "ysh", "za", "el", "vor", "ish")


def genesis(rng, radius=125.):
    """A different planet every time: landform, sea, sky, flora, ruins and one colossal landmark."""
    if not 100 <= radius <= 200:
        raise ValueError("radius must be between 100 and 200")
    name = "".join(rng.choice(SYLLABLES, int(rng.integers(2, 4)), replace=False)).title()
    world = World(f"{name} {rng.choice(('Prime', 'Minor', 'II', 'IV', 'VII', 'Reach', 'Deep', 'Ascendant'))}")
    world.named = True
    hue = float(rng.random())
    offset = float(rng.choice((.5, .38, .62, .33, .18)))
    world.hues = (hue, hue + offset)
    main, accent = world.hues
    landform = str(rng.choice(("dunes", "alps", "mesas", "craters", "shards")))
    sea = str(rng.choice(("water", "water", "lava", "clouds", "none")))
    flora = str(rng.choice(("crystals", "fungi", "forest", "spires")))
    ruins = str(rng.choice(("obelisks", "lanterns", "ribs", "rings")))
    landmark = str(rng.choice(("orrery", "tower", "crown", "ziggurat", "portal", "tree")))
    mood = str(rng.choice(("night", "dusk", "day", "ember", "ice")))

    # Land
    seed = int(rng.integers(1 << 20))
    extent = radius * 1.35 + 120
    xs = np.linspace(-extent, extent, 257)
    x, z = np.meshgrid(xs, xs)
    out = np.hypot(x, z)
    rough = fbm(x / 60, z / 60, seed)
    if landform == "dunes":
        ridge = 1 - np.abs(2 * fbm((x + 26 * rough) / 52, (z + 40 * rough) / 90, seed + 3, 3) - 1)
        heights = 20 * ridge ** 2.4 - 6
    elif landform == "alps":
        ridge = 1 - np.abs(2 * fbm(x / 95, z / 95, seed + 3, 6) - 1)
        heights = 64 * ridge ** 4 + 7 * rough - 14
    elif landform == "mesas":
        level = rough * 7
        step = np.floor(level) + smoothstep(.62, .95, level - np.floor(level))
        heights = step * 9.5 - 27 + 2 * fbm(x / 11, z / 11, seed + 7, 3)
    elif landform == "craters":
        heights = 12 * rough - 6
        for _ in range(16):
            cx, cz = rng.uniform(-extent, extent, 2)
            size = rng.uniform(14, 44)
            d = np.hypot(x - cx, z - cz) / size
            heights += size * .32 * np.exp(-((d - 1) / .22) ** 2) - size * .22 * np.exp(-(d / .7) ** 4)
    else:
        cells = np.abs(fbm(x / 34, z / 34, seed + 3, 2) - .5) * 2
        heights = 34 * smoothstep(.2, .34, cells) * (.5 + rough) - 8
    # A ring of peaks closes the horizon; a plaza at the center carries the landmark.
    heights += smoothstep(radius * 1.35, extent, out) * (16 + 60 * rough)
    plaza = smoothstep(66, 40, out)
    heights = heights * (1 - plaza) + 3. * plaza
    level = {"water": -2., "lava": -3., "clouds": -5., "none": None}[sea]

    ink = palette(main)
    dark = {"night": .55, "dusk": .8, "day": 1.1, "ember": .6, "ice": 1.}[mood]
    low = (palette(main + .06) * .16 + .03) * dark
    high = (palette(accent + .05) * .26 + (.34 if mood == "ice" else .14)) * dark
    world.terrain = Terrain(heights, (-extent, -extent), 2 * extent, "grid" if rng.random() < .1 else "rock",
                            low=low, high=high, hue=accent)
    if level is not None:
        color = {"water": palette(main + .1) * .09 + .01, "lava": palette(accent) * .5 + [.5, .1, 0.],
                 "clouds": palette(main + .05) * .3 + .5 * dark}[sea]
        world.water = dict(level=level, style=sea, color=color)

    # The course rides a smoothed envelope of the ground, then the ground is carved to fit.
    theta = np.linspace(0, TAU, 20, endpoint=False)
    phase = rng.random(3) * TAU
    reach = radius * (1 + .15 * np.sin(2 * theta + phase[0]) + .07 * np.sin(5 * theta + phase[1]))
    px, pz = reach * np.cos(theta), reach * np.sin(theta)
    ground = np.max([world.floor(px + dx, pz + dz) for dx in (-9, 0, 9) for dz in (-9, 0, 9)], axis=0)
    ground = np.minimum(ground, 26)
    for _ in range(3):
        ground = np.maximum(ground * .5, .25 * np.roll(ground, 1) + .5 * ground + .25 * np.roll(ground, -1))
    y = ground + 8 + 3 * np.sin(3 * theta + phase[2])
    if level is not None:
        y = np.maximum(y, level + 6)
    world.track = track = Track(np.column_stack((px, y, pz)), loop=True, speed=2.8)
    world.terrain.carve(track, clearance=5., radius=17.)
    dense = track.points[::3]

    def distance(spot):
        return float(np.min(np.hypot(dense[:, 0] - spot[0], dense[:, 2] - spot[2])))

    def land(spot):
        return float(world.terrain.height(spot[0], spot[2]))

    stone = (ink * .16 + .24) * dark

    # Landmark
    base = UP * land(np.zeros(3))
    if landmark == "orrery":
        hub = base + UP * 46
        world.add("sphere", hub, (17, 17, 17), color=accent, glow=2.2, react="sub", pump=.14, style="neon")
        for i in range(5):
            span = 34 + 13 * i
            world.add("torus", hub, (span, span, 1.5 + .3 * i), turn(rng.uniform(0, 180), rng.uniform(-70, 70)),
                      color=main + .07 * i, glow=1.3, react=("kick", "mid", "snare", "high", "melody")[i],
                      style="neon", spin=.32 - .05 * i)
            angle = rng.random() * TAU
            world.add("sphere", hub + np.array([math.cos(angle), .25 * math.sin(3 * angle), math.sin(angle)]) * span / 2,
                      (3 + i,) * 3, color=main + .13 * i, style="glass", glow=.6, react="mid", bob=1.2)
        world.add("cone", base + UP * 15, (15, 30, 15), color=stone, style="rock")
    elif landmark == "tower":
        for i in range(27):
            size = 25 * (1 - i / 27) ** .7 + 3
            world.add("box", base + UP * (2 + i * 4.3), (size, 4., size), turn(i * 9.), color=stone,
                      style="windows" if i % 4 else "neon", glow=.9, react="mid", phase=(i / 27) % 1)
        world.add("sphere", base + UP * 125, (7, 7, 7), color=accent, glow=3., react="beat", pump=.3)
    elif landmark == "crown":
        world.add("crystal", base + UP * 45, (20, 92, 20), color=accent, glow=1.1, react="sub", style="glass")
        for ring, (count, tall, away, lean) in enumerate(((7, 58, 16, 15), (11, 34, 29, 27))):
            for i in range(count):
                yaw = 360 * i / count + 20 * ring
                rot = turn(yaw, lean)
                spot = base + turn(yaw)[:, 2] * away + rot[:, 1] * tall * .4
                world.add("crystal", spot, (tall * .19, tall, tall * .19), rot, color=main + .05 * ring + .02 * i,
                          glow=1.2, react=("mid", "high")[ring], style="glass")
    elif landmark == "ziggurat":
        for i in range(10):
            size = 76 - 7 * i
            world.add("box", base + UP * (2.4 + i * 4.8), (size, 4.8, size), color=stone * (.8 + .04 * i), style="rock")
            for yaw in (0, 90, 180, 270):
                side = turn(yaw)
                world.add("box", base + UP * (4.6 + i * 4.8) + side[:, 2] * size / 2, (size, .45, .45), side,
                          color=main + i * .03, glow=1.5, react="beat", style="neon", solid=False)
        world.add("crystal", base + UP * 67, (11, 22, 11), color=accent, glow=2., react="kick", style="glass", spin=.7, bob=2.)
        world.add("cylinder", base + UP * 190, (1.4, 240, 1.4), color=accent, glow=2.4, react="sub", style="neon")
    elif landmark == "portal":
        aim = turn(rng.uniform(0, 180))
        for i in range(4):
            span = 82 - 15 * i
            world.add("torus", base + UP * 40, (span, span, 5 - i), aim, color=(main, accent)[i % 2], glow=1.7,
                      react=("beat", "mid", "high", "melody")[i], style="neon")
        world.add("sphere", base + UP * 40, (15, 15, 15), color=accent, style="glass", glow=1.6, react="sub", pump=.2)
        for side in (-1, 1):
            world.add("box", base + aim[:, 0] * side * 45 + UP * 22, (7, 48, 9), aim, color=stone, style="rock")
    else:
        for i in range(9):
            size = 11 * (1 - i / 13)
            lean = np.array([math.sin(i * .7), 0, math.cos(i * .9)]) * 1.3
            world.add("cylinder", base + lean + UP * (3 + i * 6), (size, 6.6, size), color=stone * [1.1, .9, .8], style="rock")
        for i in range(15):
            yaw = i * 137.5
            start = base + UP * (26 + 2. * i)
            end = start + turn(yaw)[:, 2] * (32 - i) + UP * (9 + .5 * i)
            world.beam(start, end, 1.5 - .05 * i, color=stone * [1.1, .9, .8])
            for _ in range(9):
                puff = end + rng.normal(0, 4.4, 3)
                size = rng.uniform(2.2, 6.5)
                world.add("sphere", puff, (size, size * .8, size), color=main + rng.uniform(-.07, .07), glow=.75,
                          react=("mid", "high", "melody")[i % 3], pump=.2, bob=.35, solid=False)

    # Gateways over the course, and floating discs that it crosses.
    stations = (np.arange(6) + rng.uniform(.2, .8, 6)) * track.length / 6
    for n, s in enumerate(stations):
        spot, heading = track.at(s), track.tangent(s)
        frame = facing([heading[0], 0., heading[2]])
        if n % 3 == 2:
            top = spot[1] - 3.6
            world.add("cylinder", spot * [1, 0, 1] + UP * (top - .5), (13, 1., 13), color=stone, style="solid")
            world.add("torus", spot * [1, 0, 1] + UP * (top - .4), (14.5, 14.5, 1.), turn(0, 90), color=accent, glow=1.8,
                      react="kick", style="neon", solid=False)
            world.passes.append(("over", spot * [1, 0, 1] + UP * top, top))
        else:
            width, foot, crown = 27., spot[1] - 9, spot[1] + 13
            for k in range(5 if ruins == "ribs" else 2):
                at = track.at(s + k * 7.)
                turned = facing(track.tangent(s + k * 7.) * [1, 0, 1])
                rise = at[1] - spot[1]
                world.add("arch", at * [1, 0, 1] + UP * ((foot + crown) / 2 + rise), (width, crown - foot, 2.), turned,
                          color=(main, accent)[k % 2], glow=1.2, react=("beat", "mid")[k % 2], style="neon")
            world.passes.append(("under", spot, spot[1] + 8.))
    for s in np.arange(6, track.length - 6, 15 if ruins in ("lanterns", "obelisks") else 26):
        spot, heading = track.at(s), track.tangent(s)
        right = unit(np.cross(heading, UP))
        for side in (-1, 1):
            at = spot + right * side * 11
            if distance(at) < 9 or world.clearance(at)[0] < 3:
                continue
            floor = float(world.floor(at[0], at[2]))
            if ruins == "obelisks":
                tall = rng.uniform(7, 15)
                world.add("box", at * [1, 0, 1] + UP * (floor + tall / 2 - 1), (1.7, tall, 1.7), turn(rng.uniform(0, 90)),
                          color=(main, accent)[side > 0], glow=.85, react="kick", style="neon")
            elif ruins == "rings":
                world.add("torus", at + UP * 3, (5, 5, .7), facing(heading), color=(main, accent)[side > 0], glow=1.5,
                          react="melody", style="neon", spin=.6, solid=False)
            else:
                world.add("sphere", at * [1, 0, 1] + UP * (floor + 1.8), (1.3,) * 3, color=(main, accent)[side > 0],
                          glow=2., react="beat", bob=.5, solid=False)

    # Life, in clusters that follow the course so the camera is always among it.
    placed = 0
    for _ in range(900):
        if placed >= 300:
            break
        s = rng.random() * track.length
        spot = track.at(s) + unit(np.cross(track.tangent(s), UP)) * rng.choice((-1, 1)) * (9 + rng.exponential(17))
        if math.hypot(spot[0], spot[2]) < 58 or distance(spot) < 8:
            continue
        ground = land(spot)
        if level is not None and ground < level - .5:
            continue
        spot = spot * [1, 0, 1] + UP * ground
        tall = rng.uniform(2.5, 7) * (1.9 if rng.random() < .16 else 1.)
        if distance(spot) < tall * .6 + 6:
            continue
        lean = turn(rng.uniform(0, 360), rng.uniform(-11, 11))
        tint = main + rng.uniform(-.06, .06)
        placed += 1
        if flora == "crystals":
            world.add("crystal", spot + UP * tall * .4, (tall * .27, tall, tall * .27), lean, color=tint, glow=1.3,
                      react="high", style="glass")
        elif flora == "fungi":
            cap = tall * rng.uniform(.6, .95)
            world.add("cylinder", spot + lean[:, 1] * tall * .4, (tall * .11, tall, tall * .11), lean, color=stone * 1.7)
            world.add("sphere", spot + lean[:, 1] * tall * .92, (cap, cap * .42, cap), lean, color=tint, glow=.95,
                      react="mid", pump=.1)
            world.add("torus", spot + lean[:, 1] * tall * .87, (cap * .92, cap * .92, .16), lean @ turn(0, 90),
                      color=accent, glow=2.2, react="hat", style="neon", solid=False)
        elif flora == "forest":
            world.add("fir", spot + UP * (tall * .95 - .1), (tall * .9, tall * 1.9, tall * .9), lean,
                      color=(palette(main + .3) * .3 + .08) * dark * rng.uniform(.6, 1.2))
        else:
            world.add("cone", spot + UP * tall * .7, (tall * .32, tall * 1.9, tall * .32), lean, color=stone * 1.2, style="rock")
            world.add("sphere", spot + UP * tall * .7 + lean[:, 1] * tall * .98, (.7,) * 3, color=accent, glow=2.4,
                      react="high", solid=False)
    # Shards of land adrift in the sky.
    if rng.random() < .6:
        for _ in range(int(rng.integers(7, 14))):
            angle, away = rng.random() * TAU, rng.uniform(70, extent * .8)
            size = rng.uniform(7, 19)
            spot = np.array([away * math.cos(angle), 0., away * math.sin(angle)])
            high_ = float(track.points[:, 1].max()) + size * 1.4 + rng.uniform(18, 55)
            world.add("cliff", spot + UP * high_, (size * 2, size * 1.8, size * 2), turn(rng.uniform(0, 360)),
                      color=stone * 1.2, style="rock")
            world.add("crystal", spot + UP * (high_ - size * 1.05), (size * .2, size * .8, size * .2), turn(0, 180),
                      color=accent, glow=1.8, react="mid", style="glass", solid=False)

    # Air
    sun = np.array([math.cos(phase[0]), {"night": .5, "dusk": .13, "day": .55, "ember": .1, "ice": .32}[mood],
                    math.sin(phase[0])])
    top, horizon, light, stars, aurora = {
        "night": (palette(main) * .035 + .004, palette(accent) * .13 + .02, palette(main + .1) * .3 + .45, 1., .7),
        "dusk": (palette(main + .05) * .16 + .02, palette(accent) * .5 + [.3, .1, .06], np.array([1., .68, .42]), .4, .2),
        "day": (palette(main) * .34 + .1, palette(accent) * .2 + .56, np.array([1., .95, .85]), 0., 0.),
        "ember": (np.array([.05, .012, .02]), palette(accent) * .22 + [.5, .13, .04], np.array([1., .45, .2]), .3, .1),
        "ice": (palette(main) * .14 + [.03, .09, .18], palette(accent) * .2 + [.3, .42, .52], np.array([.8, .93, 1.]), .3, .6),
    }[mood]
    _sky(world, top, horizon, sun, light, stars=stars, aurora=aurora)
    if rng.random() < .7:
        angle = phase[0] + rng.uniform(1., 5.2)
        world.planet = unit([math.cos(angle), rng.uniform(.32, .62), math.sin(angle)])
    world.fog = dict(color=None, density=float(rng.uniform(.0034, .0058)))
    world.motes = dict(count=1500, size=float(rng.uniform(.8, 1.4)), hue=accent)
    world.focus = base + UP * 38
    world.shots = ("vista", "chase", "ride", "vista", "orbit", "crane", "flyby")
    return world


GENERATORS = {"river-run": river_run, "neon-city": neon_city, "sky-islands": sky_islands,
              "laser-foundry": laser_foundry, "genesis": genesis}


# --- world.json --------------------------------------------------------------------------------------

TOP_LEVEL = {"generator", "params", "seed", "sky", "fog", "terrain", "water", "parts", "labels", "track",
             "shots", "fov", "motes", "craft"}


def _number(value, where, low, high):
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError(f"{where} must be a number from {low} to {high}")
    return float(value)


def _vector(value, where, low=-5000., high=5000., positive=False):
    if (not isinstance(value, list) or len(value) != 3 or
            not all(type(v) in (int, float) and low <= v <= high for v in value)):
        raise ValueError(f"{where} must be [x, y, z] numbers from {low} to {high}")
    if positive and min(value) <= 0:
        raise ValueError(f"{where} must be positive")
    return np.asarray(value, "f8")


def _color(value, where):
    if type(value) in (int, float):
        return palette(value)
    if isinstance(value, str) and len(value) == 7 and value.startswith("#"):
        try:
            return np.array([int(value[i:i + 2], 16) for i in (1, 3, 5)]) / 255.
        except ValueError:
            pass
    if isinstance(value, list) and len(value) == 3 and all(type(v) in (int, float) and 0 <= v <= 4 for v in value):
        return np.asarray(value, "f8")
    raise ValueError(f"{where} must be a hue number, \"#rrggbb\" or [r, g, b]")


def _choice(value, where, options):
    if value not in options:
        raise ValueError(f"{where} must be one of {', '.join(options)}")
    return value


def _keys(spec, where, allowed):
    if not isinstance(spec, dict):
        raise ValueError(f"{where} must be an object")
    unknown = set(spec) - set(allowed)
    if unknown:
        raise ValueError(f"{where} has unknown field(s): {', '.join(sorted(unknown))}")
    return spec


PART_FIELDS = {"shape", "model", "at", "size", "from", "to", "thickness", "turn", "color", "glow", "react", "style",
               "spin", "bob", "pump", "solid", "repeat"}


def _add_part(world, spec, where, folder):
    _keys(spec, where, PART_FIELDS)
    shape = spec.get("shape", "box")
    if shape == "model":
        name = spec.get("model")
        if not isinstance(name, str) or folder is None:
            raise ValueError(f"{where}.model must name an .obj file in the preset folder")
        path = (folder / name).resolve()
        if not path.is_relative_to(folder.resolve()) or path.suffix.lower() != ".obj" or not path.is_file():
            raise ValueError(f"{where}.model must name an .obj file in the preset folder")
        shape = "model:" + path.name
        world.models[shape] = path
    else:
        _choice(shape, f"{where}.shape", SHAPES + ("model",))
    style = dict(
        color=_color(spec.get("color", .5), f"{where}.color"),
        glow=_number(spec.get("glow", 0), f"{where}.glow", 0, 10),
        react=_choice(spec.get("react", "none"), f"{where}.react", REACTS),
        style=_choice(spec.get("style", "solid"), f"{where}.style", STYLES),
        spin=_number(spec.get("spin", 0), f"{where}.spin", -20, 20),
        bob=_number(spec.get("bob", 0), f"{where}.bob", 0, 50),
        pump=_number(spec.get("pump", 0), f"{where}.pump", 0, 2),
    )
    solid = spec.get("solid", True)
    if not isinstance(solid, bool):
        raise ValueError(f"{where}.solid must be true or false")
    repeat = _keys(spec.get("repeat", {}), f"{where}.repeat", {"count", "step", "turn", "hue"})
    count = repeat.get("count", 1)
    if type(count) is not int or not 1 <= count <= 500:
        raise ValueError(f"{where}.repeat.count must be an integer from 1 to 500")
    step = _vector(repeat.get("step", [0, 0, 0]), f"{where}.repeat.step")
    step_turn = _vector(repeat.get("turn", [0, 0, 0]), f"{where}.repeat.turn", -360, 360)
    # Repetition rotates about world X, Y, Z. A part itself uses yaw, pitch, roll.
    step_turn = step_turn[[1, 0, 2]]
    hue_step = _number(repeat.get("hue", 0), f"{where}.repeat.hue", -1, 1)
    if "from" in spec or "to" in spec:
        start = _vector(spec.get("from"), f"{where}.from")
        end = _vector(spec.get("to"), f"{where}.to")
        thickness = _number(spec.get("thickness", .5), f"{where}.thickness", .01, 100)
        if np.linalg.norm(end - start) < 1e-3:
            raise ValueError(f"{where}.from and .to must differ")
    else:
        at = _vector(spec.get("at"), f"{where}.at")
        size = _vector(spec.get("size", [2, 2, 2]), f"{where}.size", 0, 5000, positive=True)
        angles = _vector(spec.get("turn", [0, 0, 0]), f"{where}.turn", -360, 360)
    for n in range(count):
        options = dict(style, color=hue_shift(style["color"], n * hue_step), solid=solid)
        spin = turn(*(step_turn * n))
        if "from" in spec or "to" in spec:
            length = np.linalg.norm(end - start)
            middle = spin @ ((start + end) / 2) + step * n
            world.add(shape, middle, (length, thickness, thickness), spin @ along(end - start), **options)
        else:
            world.add(shape, spin @ at + step * n, size, spin @ turn(*angles), **options)


def hue_shift(rgb, turns):
    """Rotate a color around the gray axis by `turns` of the color wheel."""
    if not turns:
        return rgb
    axis = np.full(3, 1 / math.sqrt(3))
    c, s = math.cos(TAU * turns), math.sin(TAU * turns)
    return np.clip(rgb * c + np.cross(axis, rgb) * s + axis * np.dot(axis, rgb) * (1 - c), 0, 4)


def _terrain(spec, rng):
    _keys(spec, "terrain", {"kind", "size", "height", "scale", "style", "resolution", "low", "high", "hue", "carve"})
    kind = _choice(spec.get("kind", "noise"), "terrain.kind", ("noise", "flat"))
    size = _number(spec.get("size", 400), "terrain.size", 20, 4000)
    height = _number(spec.get("height", 18), "terrain.height", 0, 500)
    scale = _number(spec.get("scale", 80), "terrain.scale", 1, 2000)
    resolution = spec.get("resolution", 192)
    if type(resolution) is not int or not 16 <= resolution <= 512:
        raise ValueError("terrain.resolution must be an integer from 16 to 512")
    xs = np.linspace(-size / 2, size / 2, resolution + 1)
    x, z = np.meshgrid(xs, xs)
    heights = (fbm(x / scale, z / scale, int(rng.integers(1 << 20))) - .35) * height if kind == "noise" else 0 * x
    return Terrain(heights, (-size / 2, -size / 2), size,
                   _choice(spec.get("style", "grid"), "terrain.style", ("grid", "rock")),
                   _color(spec.get("low", [.02, .02, .05]), "terrain.low"),
                   _color(spec.get("high", [.2, .15, .3]), "terrain.high"),
                   _number(spec.get("hue", .6), "terrain.hue", -10, 10)), spec.get("carve", True)


def load_world(path, seed=0):
    """Build the World described by a world.json file. Raises ValueError with a readable message."""
    path = Path(path)
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path.name}: line {exc.lineno}: {exc.msg}") from exc
    try:
        return build_world(spec, seed, path.parent)
    except ValueError as exc:
        raise ValueError(f"{path.name}: {exc}") from exc


def build_world(spec, seed=0, folder=None):
    _keys(spec, "world.json", TOP_LEVEL)
    fixed = "seed" in spec
    if fixed:
        if type(spec["seed"]) is not int or spec["seed"] < 0:
            raise ValueError("seed must be a nonnegative integer")
        seed = spec["seed"]
    rng = np.random.default_rng(seed)
    name = spec.get("generator")
    if name is not None:
        _choice(name, "generator", tuple(GENERATORS))
        params = _keys(spec.get("params", {}), "params", inspect.signature(GENERATORS[name]).parameters.keys() - {"rng"})
        for key, value in params.items():
            if type(value) not in (int, float):
                raise ValueError(f"params.{key} must be a number")
        world = GENERATORS[name](rng, **params)
    else:
        if "params" in spec:
            raise ValueError("params needs a generator")
        world = World()
        fixed = fixed or "terrain" not in spec
    if "sky" in spec:
        sky = _keys(spec["sky"], "sky", {"top", "horizon", "sun", "sun_color", "stars", "aurora", "planet"})
        if "planet" in sky:
            world.planet = unit(_vector(sky["planet"], "sky.planet"))
        defaults = world.sky
        world.sky = dict(
            top=_color(sky["top"], "sky.top") if "top" in sky else defaults["top"],
            horizon=_color(sky["horizon"], "sky.horizon") if "horizon" in sky else defaults["horizon"],
            sun=unit(_vector(sky["sun"], "sky.sun")) if "sun" in sky else defaults["sun"],
            sun_color=_color(sky["sun_color"], "sky.sun_color") if "sun_color" in sky else defaults["sun_color"],
            stars=_number(sky.get("stars", float(defaults["stars"])), "sky.stars", 0, 1),
            aurora=_number(sky.get("aurora", float(defaults["aurora"])), "sky.aurora", 0, 1))
    if "fog" in spec:
        fog = _keys(spec["fog"], "fog", {"color", "density"})
        world.fog = dict(color=_color(fog["color"], "fog.color") if "color" in fog else None,
                         density=_number(fog.get("density", .006), "fog.density", 0, .2))
    carve = False
    if "terrain" in spec:
        world.terrain, carve = _terrain(spec["terrain"], rng)
        if not isinstance(carve, bool):
            raise ValueError("terrain.carve must be true or false")
    if "water" in spec:
        water = spec["water"]
        if water is None:
            world.water = None
        else:
            _keys(water, "water", {"level", "style", "color"})
            world.water = dict(level=_number(water.get("level", 0), "water.level", -1000, 1000),
                               style=_choice(water.get("style", "water"), "water.style", ("water", "clouds", "lava")),
                               color=_color(water.get("color", [.02, .05, .09]), "water.color"))
    parts = spec.get("parts", [])
    if not isinstance(parts, list) or len(parts) > 5000:
        raise ValueError("parts must be a list of at most 5000 objects")
    for index, part in enumerate(parts):
        _add_part(world, part, f"parts[{index}]", folder)
    labels = spec.get("labels", [])
    if not isinstance(labels, list) or len(labels) > 64:
        raise ValueError("labels must be a list of at most 64 objects")
    for index, label in enumerate(labels):
        where = f"labels[{index}]"
        _keys(label, where, {"text", "at", "height", "color", "glow", "react", "face"})
        text = label.get("text")
        if not isinstance(text, str) or not 1 <= len(text) <= 40:
            raise ValueError(f"{where}.text must have 1-40 characters")
        face = label.get("face", "camera")
        if face != "camera":
            face = _number(face, f"{where}.face", -360, 360)
        world.label(text, _vector(label.get("at"), f"{where}.at"),
                    _number(label.get("height", 3), f"{where}.height", .1, 500),
                    _color(label.get("color", .5), f"{where}.color"),
                    _number(label.get("glow", 1), f"{where}.glow", 0, 10),
                    _choice(label.get("react", "none"), f"{where}.react", REACTS),
                    None if face == "camera" else face)
    if "track" in spec:
        track = _keys(spec["track"], "track", {"points", "loop", "speed"})
        points = track.get("points")
        if not isinstance(points, list) or not 2 <= len(points) <= 1000:
            raise ValueError("track.points must list 2-1000 [x, y, z] points")
        points = [_vector(p, f"track.points[{i}]") for i, p in enumerate(points)]
        loop = track.get("loop", True)
        if not isinstance(loop, bool):
            raise ValueError("track.loop must be true or false")
        world.track = Track(points, loop, _number(track.get("speed", 2.5), "track.speed", .1, 40))
    if world.track is None:
        angle = np.linspace(0, TAU, 12, endpoint=False)
        world.track = Track(np.column_stack((40 * np.cos(angle), 12 + 3 * np.sin(2 * angle), 40 * np.sin(angle))))
    if carve and world.terrain is not None:
        world.terrain.carve(world.track)
    if "shots" in spec:
        shots = spec["shots"]
        if not isinstance(shots, list) or not shots or any(s not in SHOTS for s in shots):
            raise ValueError(f"shots must list one or more of {', '.join(SHOTS)}")
        world.shots = tuple(shots)
    if "fov" in spec:
        world.fov = _number(spec["fov"], "fov", -50, 50)
    if "craft" in spec:
        world.craft = _choice(spec["craft"], "craft", NAMES)
    if "motes" in spec:
        motes = _keys(spec["motes"], "motes", {"count", "size", "hue"})
        count = motes.get("count", 1200)
        if type(count) is not int or not 0 <= count <= 20000:
            raise ValueError("motes.count must be an integer from 0 to 20000")
        world.motes = dict(count=count, size=_number(motes.get("size", 1), "motes.size", 0, 10),
                           hue=_number(motes.get("hue", float(world.hues[1])), "motes.hue", -10, 10))
    world.fixed = fixed
    return world
