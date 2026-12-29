"""Seeded scene layouts and generated 3D models."""

from collections import namedtuple

import numpy as np


Scene = namedtuple("Scene", "title palette kind instances")
TITLES = ("ORBITAL ARRAY", "CHROME CATHEDRAL", "VECTOR TUNNEL", "PRISM GARDEN", "HYPER LATTICE")


class Worlds:
    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        self.bag = []
        self.last = None

    def next(self):
        rng = self.rng
        if not self.bag:
            self.bag = list(rng.permutation(len(TITLES)))
            if self.bag[-1] == self.last:
                self.bag[0], self.bag[-1] = self.bag[-1], self.bag[0]
        kind = self.last = self.bag.pop()
        count = 240
        i = np.arange(count)
        a = i * np.pi * (3 - np.sqrt(5))
        if kind == 0:
            y = 1 - 2 * (i + .5) / count
            r = np.sqrt(1 - y * y) * rng.uniform(2.4, 4.3, count)
            xyz = np.column_stack((r * np.cos(a), 2.6 * y, r * np.sin(a)))
        elif kind == 1:
            side = 2 * (i % 2) - 1
            xyz = np.column_stack((side * (1.6 + .13 * (i % 9)),
                                   .6 * ((i // 2) % 10) - 2.8, -(i // 20) * 1.65))
        elif kind == 2:
            a = (i % 16) * np.pi / 8 + (i // 16) * .25
            xyz = np.column_stack((4.1 * np.cos(a), 4.1 * np.sin(a), 3 - (i // 16) * 1.7))
        elif kind == 3:
            r = np.sqrt((i + 1) / count) * 6
            xyz = np.column_stack((r * np.cos(a), rng.uniform(-1.8, .3, count), r * np.sin(a)))
        else:
            xyz = np.column_stack(((i % 8 - 3.5) * 1.0,
                                   ((i // 8) % 5 - 2) * .92, -(i // 40) * 1.8))
        xyz *= rng.uniform(.85, 1.18, 3)
        xyz += rng.normal(0, .085, xyz.shape)
        radius = rng.uniform(.065, .21, count)
        if kind in (0, 3, 4):
            xyz[0] = (.1, .35, .25)
            radius[0] = rng.uniform(1.08, 1.36)
            # Leave room for the trefoil to read against its surrounding field.
            inside = np.linalg.norm(xyz[1:, :2], axis=1) < 1.6
            xyz[1:][inside, :2] *= 1.72
            if kind == 0:
                xyz[1:][inside, 2] = -np.abs(xyz[1:][inside, 2])
        mesh_ids = rng.choice(4, count, p=(.60, .20, .16, .04))
        if kind in (0, 3, 4):
            mesh_ids[0] = 3
        rows = np.column_stack((xyz, radius, rng.random((count, 4)))).astype("f4")
        hue = rng.random()
        return Scene(TITLES[kind], (hue, (hue + rng.uniform(.16, .42)) % 1), kind,
                     [rows[mesh_ids == mesh] for mesh in range(4)])


def flat_mesh(triangles):
    tri = np.asarray(triangles)
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    return np.column_stack((tri.reshape(-1, 3), np.repeat(normal, 3, axis=0))).astype("f4")


def cube():
    """A rounded box with real bevels for moving specular highlights."""
    grid = np.array([-1., -.965, -.9, -.83, .83, .9, .965, 1.])
    u, v = np.meshgrid(grid, grid, indexing="ij")
    faces = []
    for axis in range(3):
        for sign in (-1, 1):
            face = np.stack((np.full_like(u, sign), u*sign, v), axis=2)
            face = np.roll(face, axis, axis=2)
            core = face.clip(-.83, .83)
            n = face - core
            n /= np.linalg.norm(n, axis=2, keepdims=True)
            vertices = np.concatenate((core + n*.17, n), axis=2)
            a, b = vertices[:-1, :-1], vertices[1:, :-1]
            c, d = vertices[1:, 1:], vertices[:-1, 1:]
            faces.append(np.stack((a,b,c,a,c,d), axis=2))
    return np.stack(faces).reshape(-1,6).astype("f4")


def diamond():
    belt = [(1., 0., 0.), (0., 0., 1.), (-1., 0., 0.), (0., 0., -1.)]
    triangles = []
    for a, b in zip(belt, belt[1:] + belt[:1]):
        triangles.extend((((0., 1.4, 0.), b, a), ((0., -1.4, 0.), a, b)))
    return flat_mesh(triangles)


def tube(knot=False):
    steps, sides = (112, 16) if knot else (32, 12)
    u = np.arange(steps) * (2 * np.pi / steps)
    v = np.arange(sides) * (2 * np.pi / sides)
    if knot:
        radius = .75 + .28 * np.cos(3 * u)
        center = np.column_stack((radius * np.cos(2 * u), .30 * np.sin(3 * u),
                                  radius * np.sin(2 * u)))
    else:
        center = np.column_stack((.78 * np.cos(u), np.zeros(steps), .78 * np.sin(u)))
    tangent = np.roll(center, -1, axis=0) - np.roll(center, 1, axis=0)
    normal = np.cross(tangent, [0, 1, 0])
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    binormal = np.cross(normal, tangent)
    binormal /= np.linalg.norm(binormal, axis=1, keepdims=True)
    outward = normal[:, None] * np.cos(v)[None, :, None] + binormal[:, None] * np.sin(v)[None, :, None]
    points = center[:, None] + outward * (.12 if knot else .23)
    vertices = np.concatenate((points, outward), axis=2)
    a, b = vertices, np.roll(vertices, -1, axis=0)
    c, d = np.roll(b, -1, axis=1), np.roll(a, -1, axis=1)
    return np.stack((a, b, c, a, c, d), axis=2).reshape(-1, 6).astype("f4")
