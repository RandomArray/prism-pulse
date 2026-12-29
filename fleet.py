"""The aircraft that lead the way through the worlds.

Each craft is a mesh built from lofted hulls and airfoils: x is right, y is up
and z is forward, about three units long. Vertices carry a material and a
moving-part code, and craft.vert / craft.frag bring both to life. Nothing here
touches OpenGL.
"""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

PAINT, METAL, GLASS, ENGINE, DARK, TRIM, BEACON, MEMBRANE = range(8)
FIXED, FLAP_FRONT, FLAP_BACK, SPIN, SPIN_BACK = range(5)
STRIDE = 8  # position, normal, material, motion


@dataclass(frozen=True)
class Craft:
    name: str
    vertices: np.ndarray  # (N, 8) float32 triangles
    engines: tuple  # (x, y, z, radius) of each exhaust
    tips: tuple  # where the wings leave vapor


def _surface(points, material, motion=FIXED, closed=True):
    """Triangles with smooth normals from a (U, V, 3) grid. `closed` joins the first and last V."""
    points = np.asarray(points, "f8")
    along = np.gradient(points, axis=0)
    if closed:  # the last column repeats the first
        ring = points[:, :-1]
        around = (np.roll(ring, -1, 1) - np.roll(ring, 1, 1)) / 2
        around = np.concatenate((around, around[:, :1]), axis=1)
    else:
        around = np.gradient(points, axis=1)
    normals = np.cross(around, along)
    lengths = np.linalg.norm(normals, axis=-1, keepdims=True)
    # Poles have no width: borrow the direction from the ring's own middle.
    middle = points.mean(axis=1, keepdims=True)
    fallback = points - middle + 1e-9 * np.array([0., 0., 1.])
    fallback = fallback / np.maximum(np.linalg.norm(fallback, axis=-1, keepdims=True), 1e-9)
    normals = np.where(lengths > 1e-9, normals / np.maximum(lengths, 1e-9), fallback)
    corner = [(slice(None, -1), slice(None, -1)), (slice(1, None), slice(None, -1)),
              (slice(1, None), slice(1, None)), (slice(None, -1), slice(1, None))]
    quads = [np.concatenate((points[c], normals[c]), axis=-1) for c in corner]
    triangles = np.stack([quads[i] for i in (0, 1, 2, 0, 2, 3)], axis=2).reshape(-1, 6)
    return _tag(triangles, material, motion)


def _tag(triangles, material, motion=FIXED):
    extra = np.broadcast_to([float(material), float(motion)], (len(triangles), 2))
    return np.concatenate((triangles, extra), axis=1)


def _spline(stations, count):
    """Resample rows of (z, values...) smoothly, with monotone easing between stations."""
    stations = np.asarray(stations, "f8")
    s = np.linspace(0, len(stations) - 1, count)
    i = np.minimum(s.astype(int), len(stations) - 2)
    f = (s - i)[:, None]
    padded = np.concatenate((2 * stations[:1] - stations[1:2], stations, 2 * stations[-1:] - stations[-2:-1]))
    a, b, c, d = (padded[i + k] for k in range(4))
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)


def hull(stations, material=PAINT, center=(0., 0.), power=2., count=40, sides=28, motion=FIXED):
    """A lofted body. Stations are (z, half width, half height, lift); `power` above 2 is boxier."""
    rows = _spline(stations, count)
    t = np.linspace(0, 2 * np.pi, sides + 1)
    c, s = np.cos(t), np.sin(t)
    x = np.sign(c) * np.abs(c) ** (2 / power)
    y = np.sign(s) * np.abs(s) ** (2 / power)
    width, height = np.maximum(rows[:, 1:2], 0), np.maximum(rows[:, 2:3], 0)
    return _surface(np.stack((center[0] + width * x, center[1] + rows[:, 3:4] + height * y,
                              np.broadcast_to(rows[:, :1], (count, sides + 1))), axis=-1), material, motion)


def wing(stations, material=PAINT, side=1, motion=FIXED, thickness=.09, count=18, vertical=False):
    """An airfoil swept through stations of (span, leading z, trailing z, lift)."""
    rows = _spline(stations, count)
    t = np.linspace(0, 2 * np.pi, 25)
    chord = .5 + .5 * np.cos(t)  # 1 at the leading edge
    depth = np.sin(t) * np.sqrt(np.maximum(1 - (2 * chord - 1) ** 2, 0)) ** .4 * (.35 + .65 * chord)
    lead, trail = rows[:, 1:2], rows[:, 2:3]
    z = trail + (lead - trail) * chord
    lift = depth * (lead - trail) * thickness * .5
    span, height = np.broadcast_to(rows[:, :1], z.shape), rows[:, 3:4] + lift
    points = np.stack((side * height, span, z) if vertical else (side * span, height, z), axis=-1)
    tip = points[-1:].mean(axis=1, keepdims=True) * np.ones((1, 25, 1))
    return _surface(np.concatenate((points, tip)), material, motion)


def tube(center, radius, length, material=METAL, inner=.82, flare=1., motion=FIXED, sides=28):
    """An open engine cowl whose lip rolls inside. `flare` scales the rear."""
    x, y, z = center
    profile = np.array([[length / 2, inner * .94], [length / 2 + .03, inner * 1.05], [length / 2, 1.], [.2 * length, 1.07],
                        [-.2 * length, 1.03 * (1 + flare) / 2], [-length / 2, flare], [-length / 2, flare * inner],
                        [-length / 2 + .12, flare * inner * .9]])
    t = np.linspace(0, 2 * np.pi, sides + 1)
    r = profile[:, 1:2] * radius
    return _surface(np.stack((x + r * np.cos(t), y + r * np.sin(t), z + profile[:, :1] * np.ones_like(t)[None]), axis=-1),
                    material, motion)


def disc(center, radius, material=ENGINE, facing=-1, motion=FIXED, sides=24, dome=0.):
    x, y, z = center
    t, r = np.linspace(0, 2 * np.pi, sides + 1), np.linspace(1, 0, 5)[:, None]
    grid = np.stack((x + radius * r * np.cos(t), y + radius * r * np.sin(t),
                     z + facing * dome * radius * (1 - r ** 2) * np.ones_like(t)), axis=-1)
    triangles = _surface(grid, material, motion)
    if not dome:
        triangles[:, 3:6] = 0., 0., facing
    return triangles


def ring(center, radius, chord, thickness, material=PAINT, motion=FIXED, sides=72, arc=(0., 2 * np.pi)):
    """A circular wing around the z axis."""
    t, a = np.linspace(*arc, sides + 1), np.linspace(0, 2 * np.pi, 19)
    r = radius + thickness * np.sin(a) * (.6 + .4 * np.cos(a))
    grid = np.stack((center[0] + np.cos(t)[:, None] * r, center[1] + np.sin(t)[:, None] * r,
                     center[2] + np.ones_like(t)[:, None] * chord * .5 * np.cos(a)), axis=-1)
    return _surface(grid, material, motion)


def fan(center, radius, blades=11, motion=SPIN):
    """Twisted turbine blades around a spinner."""
    parts = [hull([(.13, 0, 0, 0), (.08, .11, .11, 0), (-.03, .2, .2, 0), (-.05, .2, .2, 0)], METAL, count=10, sides=14)]
    parts[0][:, :2] *= radius
    parts[0][:, :3] += center
    parts[0][:, 7] = motion
    r = np.linspace(.18, .95, 5)[:, None] * radius
    for k in range(blades):
        swing = 2 * np.pi * k / blades + np.array([-.17, .17]) + .25 * r / radius
        depth = np.array([.05, -.05]) * (1.3 - .6 * r / radius)
        grid = np.stack((center[0] + r * np.cos(swing), center[1] + r * np.sin(swing), center[2] + depth), axis=-1)
        parts.append(_surface(grid, METAL, motion, closed=False))
    return np.concatenate(parts)


def both(build):
    return np.concatenate([build(-1), build(1)])


def _beacons(*places):
    return np.concatenate([disc((x, y, z + .02), .03, BEACON, 1, dome=1., sides=8) for x, y, z in places])


def falcon():
    """A twin-engine interceptor with chines, canted tails and a bubble canopy."""
    engines = [(s * .235, -.02, -1.42, .15) for s in (-1, 1)]
    tips = [(s * 1.42, -.03, -1.03) for s in (-1, 1)]
    return (
        hull([(1.95, 0, 0, -.05), (1.7, .06, .045, -.04), (1.25, .15, .11, -.01), (.7, .22, .17, .02),
              (.1, .3, .19, .02), (-.6, .4, .17, 0), (-1.2, .39, .13, -.01), (-1.38, .33, .1, -.02)], power=2.5),
        hull([(1.2, 0, 0, .1), (1.0, .085, .1, .13), (.62, .125, .16, .17), (.2, .1, .12, .17), (-.2, .02, .02, .17)], GLASS,
             count=26),
        hull([(.25, .02, .02, .17), (-.1, .06, .07, .18), (-.7, .07, .06, .17), (-1.25, .02, .02, .11)], count=20, sides=16),
        both(lambda s: hull([(.68, .1, .12, 0), (.62, .12, .13, 0), (.1, .13, .13, 0), (-.8, .15, .14, 0), (-1.2, .15, .14, 0)],
                            center=(s * .27, -.05), power=3.4, count=22)),
        both(lambda s: disc((s * .27, -.05, .67), .1, DARK, 1)),
        both(lambda s: wing([(.12, 1.35, .3, 0), (.3, .75, -.75, 0), (.55, .2, -1.02, -.005), (1.42, -.82, -1.13, -.03)], side=s,
                            thickness=.05)),
        both(lambda s: wing([(.3, -.98, -1.4, -.02), (.6, -1.22, -1.6, -.02), (.82, -1.45, -1.66, -.03)], side=s, thickness=.06)),
        both(lambda s: _lean(wing([(.05, -.55, -1.3, 0), (.35, -.92, -1.42, 0), (.72, -1.3, -1.55, 0)], vertical=True,
                                  thickness=.06), s * .3, s * .36)),
        both(lambda s: tube((s * .235, -.02, -1.32), .165, .34, flare=.84)),
        both(lambda s: disc((s * .235, -.02, -1.38), .125, dome=.3)),
        both(lambda s: wing([(.42, .32, .26, .045), (.95, -.36, -.42, .03), (1.36, -.79, -.84, .005)], TRIM, s, thickness=.3)),
        _beacons(*tips),
    ), engines, tips


def _lean(triangles, x, angle):
    """Tilt a fin outward and move it off the centerline."""
    c, s = np.cos(angle), np.sin(angle)
    turned = triangles.copy()
    for k in (0, 3):
        turned[:, k], turned[:, k + 1] = c * triangles[:, k] + s * triangles[:, k + 1], -s * triangles[:, k] + c * triangles[:, k + 1]
    turned[:, 0] += x
    turned[:, 1] += .06
    return turned


def manta():
    """A living flying wing. Its tips ripple as it swims through the air."""
    engines = [(s * .3, .02, -.78, .1) for s in (-1, 1)]
    tips = [(s * 1.78, .2, -.72) for s in (-1, 1)]
    return (
        hull([(1.15, 0, 0, 0), (1.02, .2, .06, 0), (.6, .4, .16, .02), (0, .46, .2, .03), (-.5, .36, .14, .02),
              (-.95, .13, .05, .01), (-1.3, 0, 0, 0)], power=2.2),
        both(lambda s: wing([(.2, 1.0, -.85, .01), (.62, .72, -.72, .03), (1.15, .2, -.62, .08), (1.55, -.32, -.7, .14),
                             (1.8, -.68, -.86, .21)], side=s, motion=FLAP_FRONT, thickness=.13, count=30)),
        both(lambda s: hull([(1.42, 0, 0, -.02), (1.3, .05, .035, -.01), (1.0, .075, .05, 0), (.75, .03, .03, 0)],
                            center=(s * .22, 0), count=16, sides=14)),
        hull([(.92, 0, 0, .06), (.75, .13, .09, .1), (.45, .17, .12, .15), (.05, .1, .07, .19), (-.2, 0, 0, .18)], GLASS, count=24),
        hull([(-1.05, .035, .03, .01), (-1.7, .02, .02, .03), (-2.4, .008, .008, .1)], DARK, count=14, sides=10),
        both(lambda s: tube((s * .3, .02, -.68), .125, .3, flare=.8)),
        both(lambda s: disc((s * .3, .02, -.74), .09, dome=.3)),
        both(lambda s: wing([(.5, .62, .55, .105), (1.1, .1, .02, .14), (1.62, -.52, -.58, .18)], TRIM, s, FLAP_FRONT, .3)),
        _beacons((0, .2, -.1)),
    ), engines, tips


def dragonfly():
    """An ornithopter: four glassy wings beating out of phase behind a wide faceted cockpit."""
    engines = [(0., -.02, -2.02, .07)]
    tips = [(s * 1.75, .3, .22) for s in (-1, 1)] + [(s * 1.55, .28, -.42) for s in (-1, 1)]
    def pane(s, z, span, motion):
        return np.concatenate((
            wing([(.12, z + .1, z - .1, .22), (.5, z + .2, z - .2, .23), (span * .8, z + .16, z - .24, .26), (span, z, z - .1, .28)],
                 MEMBRANE, s, motion, .025, 22),
            wing([(.1, z + .13, z + .06, .22), (.5, z + .23, z + .17, .235), (span * .8, z + .19, z + .14, .265),
                  (span, z + .03, z - .02, .285)], METAL, s, motion, .5, 18)))
    return (
        both(lambda s: hull([(1.12, 0, 0, 0), (1.02, .13, .13, 0), (.8, .2, .2, .01), (.55, .14, .15, .02), (.42, 0, 0, .02)], GLASS,
                            center=(s * .15, .04), count=22)),
        hull([(1.0, .03, .05, .02), (.7, .16, .15, .02), (.3, .25, .24, .05), (-.15, .24, .23, .07), (-.5, .13, .13, .05),
              (-.7, .085, .085, .03)], power=2.3),
        np.concatenate([hull([(z + .17, .06, .06, 0), (z + .12, r, r, 0), (z - .1, r * .95, r * .95, 0), (z - .16, .055, .055, 0)],
                             PAINT if k % 2 else METAL, count=12, sides=18)
                        for k, (z, r) in enumerate(zip(np.linspace(-.8, -1.78, 5), np.linspace(.105, .075, 5)))]),
        both(lambda s: pane(s, .22, 1.8, FLAP_FRONT)),
        both(lambda s: pane(s, -.3, 1.6, FLAP_BACK)),
        both(lambda s: wing([(.03, -1.72, -1.95, 0), (.3, -1.9, -2.15, .02), (.42, -2.08, -2.2, .03)], side=s)),
        tube((0, -.0, -1.95), .085, .2, flare=.85),
        disc((0, -.0, -1.99), .062, dome=.4),
        both(lambda s: hull([(.75, .012, .012, -.2), (.4, .02, .02, -.27), (-.35, .02, .02, -.27), (-.5, .01, .01, -.24)], METAL,
                            center=(s * .2, 0), count=14, sides=8)),
        _beacons((0, .3, .1), (0, .02, -2.05)),
    ), engines, tips


def comet():
    """A racer: a tiny cockpit towed by two huge open turbines."""
    engines = [(s * .72, 0., -.18, .25) for s in (-1, 1)] + [(0., 0., -1.62, .07)]
    tips = [(s * .98, .28, -.05) for s in (-1, 1)]
    return (
        both(lambda s: tube((s * .72, 0, .75), .31, .55, PAINT, inner=.86, flare=.95)),
        both(lambda s: hull([(.5, .28, .28, 0), (.2, .27, .27, 0), (0, .24, .24, 0), (-.16, .22, .22, 0)], METAL, center=(s * .72, 0),
                            count=14)),
        np.concatenate((fan((-.72, 0, .82), .27, motion=SPIN_BACK), fan((.72, 0, .82), .27, motion=SPIN_BACK))),
        both(lambda s: disc((s * .72, 0, .68), .26, DARK, 1)),
        both(lambda s: tube((s * .72, 0, -.16), .25, .24, flare=.88)),
        both(lambda s: disc((s * .72, 0, -.19), .2, dome=.3)),
        np.concatenate([_spun(wing([(.28, .55, .1, 0), (.5, .3, -.05, 0), (.62, .1, -.1, 0)], thickness=.07), angle, s * .72)
                        for s in (-1, 1) for angle in (.75, np.pi / 2 + .82, np.pi + .75, 1.5 * np.pi + .82)]),
        hull([(.62, .5, .022, 0), (.5, .5, .035, 0), (.38, .5, .022, 0)], TRIM, count=8, sides=20),
        both(lambda s: hull([(.1, .015, .015, 0), (-.7, .018, .018, -.02), (-1.05, .015, .015, 0)], DARK, center=(s * .3, 0), count=10,
                            sides=8)),
        hull([(-.72, 0, 0, 0), (-.85, .13, .08, 0), (-1.1, .22, .14, .01), (-1.4, .18, .13, .01), (-1.6, .09, .08, 0)], power=2.4,
             count=26),
        hull([(-.85, 0, 0, .07), (-1.0, .09, .08, .1), (-1.15, .1, .1, .13), (-1.35, .03, .03, .12)], GLASS, count=18),
        both(lambda s: wing([(.12, -1.15, -1.5, 0), (.42, -1.38, -1.62, .04), (.55, -1.5, -1.64, .1)], side=s)),
        tube((0, 0, -1.6), .085, .16, flare=.85), disc((0, 0, -1.62), .062, dome=.4),
        _beacons((-.55, .1, -1.55), (.55, .1, -1.55), (0, .24, -1.2)),
    ), engines, tips


def _spun(triangles, angle, x):
    c, s = np.cos(angle), np.sin(angle)
    turned = triangles.copy()
    for k in (0, 3):
        turned[:, k], turned[:, k + 1] = c * triangles[:, k] - s * triangles[:, k + 1], s * triangles[:, k] + c * triangles[:, k + 1]
    turned[:, 0] += x
    return turned


def halo():
    """A needle of a starship inside a turning ring wing."""
    spokes = np.pi / 6 + np.arange(3) * 2 * np.pi / 3
    engines = [(.42 * np.cos(a), .42 * np.sin(a), -1.32, .1) for a in spokes]
    tips = [(1.12 * np.cos(a), 1.12 * np.sin(a), -.62) for a in spokes]
    segments = [ring((0, 0, -.35), 1.24, .12, .03, TRIM if k % 2 else METAL, SPIN, 10, (k * np.pi / 4 + .05, (k + 1) * np.pi / 4 - .05))
                for k in range(8)]
    return (
        hull([(2.05, 0, 0, 0), (1.6, .05, .05, 0), (.9, .15, .16, 0), (.2, .23, .24, 0), (-.5, .2, .21, 0), (-1.1, .12, .12, 0),
              (-1.45, 0, 0, 0)], power=2.1, count=46),
        hull([(1.25, 0, 0, .06), (1.0, .07, .07, .11), (.65, .1, .1, .17), (.25, .06, .05, .22), (.05, 0, 0, .22)], GLASS, count=24),
        ring((0, 0, -.35), 1.07, .46, .05),
        np.concatenate(segments),
        ring((0, 0, -.1), 1.075, .035, .058, TRIM),
        np.concatenate([_spun(wing([(.1, .15, -.75, 0), (.55, -.05, -.62, 0), (1.05, -.18, -.52, 0)], thickness=.1), a, 0.)
                        for a in spokes]),
        np.concatenate([part for x, y, z, r in engines for part in (
            hull([(z + .8, 0, 0, 0), (z + .62, .08, .08, 0), (z + .2, .115, .115, 0), (z + .05, .11, .11, 0)], center=(x, y), count=16, sides=18),
            tube((x, y, z + .05), .115, .2, flare=.86), disc((x, y, z + .02), .085, dome=.4))]),
        _beacons((0, 1.13, -.3), (-.95, -.6, -.3), (.95, -.6, -.3)),
    ), engines, tips


BUILDERS = {"falcon": falcon, "manta": manta, "dragonfly": dragonfly, "comet": comet, "halo": halo}
NAMES = tuple(BUILDERS)


@lru_cache(maxsize=None)
def craft(name):
    parts, engines, tips = BUILDERS[name]()
    vertices = np.concatenate(parts).astype("f4")
    vertices.setflags(write=False)
    return Craft(name, vertices, tuple(engines), tuple(tips))
