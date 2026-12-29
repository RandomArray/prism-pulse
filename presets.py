"""Versioned preset discovery and public render-frame data."""

import json
import random
import re
import sys
from dataclasses import dataclass
from pathlib import Path


API_VERSION = 1
BUILTIN = Path(__file__).resolve().with_name("presets")
WORLDS_ID = "prism-worlds"
AUDIO_WIDTH = 256
KINDS = {"shader": "visual.frag", "python": "visual.py", "world": "world.json"}


@dataclass(frozen=True)
class Preset:
    id: str
    title: str
    kind: str
    path: Path | None = None
    knobs: tuple[str, str, str, str] = ("K1", "K2", "K3", "K4")
    trails: bool = True
    scale: float = 1.
    bloom: bool = True
    abilities: tuple[str, str, str] | None = None  # None: the host supplies its own three


@dataclass(frozen=True)
class CameraControl:
    """Live camera requests from the VJ. World presets obey them; Python presets may too."""
    cut: int = 0                     # increments each time the VJ asks for the next shot
    director: bool = True            # let the preset cut shots on bars and phrases
    fov: float = 0.                  # degrees added to the shot's field of view
    speed: float = 1.                # track speed multiplier; negative flies backwards
    height: float = 0.               # camera lift in world units
    roll: float = 0.                 # dutch angle in degrees
    free: bool = False               # free-flight camera instead of the track
    move: tuple[float, float, float] = (0., 0., 0.)  # free flight: right, up, forward (-1 to 1, boost may exceed)
    look: tuple[float, float] = (0., 0.)             # free flight: yaw and pitch change this frame, radians
    craft: int = 0                   # how many times the VJ has asked for the next aircraft


@dataclass(frozen=True)
class RenderFrame:
    size: tuple[int, int]
    time: float
    delta: float
    age: float
    bands: tuple[float, float, float]
    pulse: float
    transient: float
    bpm: float
    phase: float
    beat: bool
    onset: bool
    gentle: bool
    seed: float
    knobs: tuple[float, float, float, float]
    show_titles: bool
    bar_phase: float = 0.
    phrase_phase: float = 0.
    phrase_confidence: float = 0.
    camera: CameraControl = CameraControl()
    kick: float = 0.
    snare: float = 0.
    hat: float = 0.
    sub: float = 0.
    melody_hz: float = 0.
    melody_confidence: float = 0.
    sway: float = 0.
    motif: float = 0.
    melody: float = 0.
    beat_confidence: float = 0.
    powers: tuple[float, float, float] = (0., 0., 0.)
    power_age: tuple[float, float, float] = (1000., 1000., 1000.)


def discover(directories, allow_python=False):
    catalog = {WORLDS_ID: Preset(WORLDS_ID, "Prism Worlds", "worlds", knobs=("Scale", "Swing", "Hue", "Glow"))}
    for root in (BUILTIN, *map(Path, directories)):
        root = root.resolve()
        if not root.is_dir():
            raise ValueError(f"Preset directory does not exist: {root}")
        for manifest in sorted(root.glob("*/preset.json")):
            try:
                spec = json.loads(manifest.read_text(encoding="utf-8"))
                if not isinstance(spec, dict) or type(spec.get("api")) is not int or spec["api"] != API_VERSION:
                    raise ValueError(f"expected API version {API_VERSION}")
                key, title, kind = (spec.get(k) for k in ("id", "title", "kind"))
                if not isinstance(key, str) or not re.fullmatch(ID_PATTERN, key):
                    raise ValueError("id must use lowercase letters, digits, or hyphens")
                if not isinstance(title, str) or not title.strip() or len(title) > 80:
                    raise ValueError("title must contain 1-80 characters")
                if kind not in KINDS:
                    raise ValueError("kind must be shader, python or world")
                labels = spec.get("knobs", ["K1", "K2", "K3", "K4"])
                if not isinstance(labels, list) or len(labels) != 4 or not all(
                        isinstance(label, str) and label.strip() and len(label) <= 20 for label in labels):
                    raise ValueError("knobs must list four nonempty labels of at most 20 characters each")
                trails = spec.get("trails", True)
                if not isinstance(trails, bool):
                    raise ValueError("trails must be true or false")
                bloom = spec.get("bloom", trails)
                if not isinstance(bloom, bool):
                    raise ValueError("bloom must be true or false")
                abilities = spec.get("abilities")
                if abilities is not None and (not isinstance(abilities, list) or len(abilities) != 3 or not all(
                        isinstance(label, str) and label.strip() and len(label) <= 20 for label in abilities)):
                    raise ValueError("abilities must list three nonempty labels of at most 20 characters each")
                scale = spec.get("scale", 1)
                if type(scale) not in (int, float) or not .25 <= scale <= 1:
                    raise ValueError("scale must be a number from 0.25 to 1")
                if kind == "python" and not allow_python and not manifest.resolve().is_relative_to(BUILTIN):
                    print(f"Skipping {manifest}: Python presets require --allow-python-presets", file=sys.stderr)
                    continue
                if key in catalog:
                    raise ValueError(f"duplicate preset ID {key!r}; keeping the first")
                path = manifest.parent / KINDS[kind]
                if not path.is_file():
                    raise ValueError(f"missing {path.name}")
                if kind == "python" and not allow_python and not path.resolve().is_relative_to(BUILTIN):
                    raise ValueError("bundled Python entry point resolves outside the bundled directory")
                catalog[key] = Preset(key, title, kind, path.resolve(), tuple(labels), trails, float(scale), bloom,
                                      tuple(abilities) if abilities is not None else None)
            except (OSError, ValueError) as exc:
                print(f"Skipping {manifest}: {exc}", file=sys.stderr)
    return catalog


ID_PATTERN = r"[a-z][a-z0-9-]{0,63}"
SHADER_TEMPLATE = """// Edit and save: Prism Pulse reloads this preset automatically.
vec3 render(vec2 uv) {
    vec2 p = (2. * uv - 1.) * vec2(resolution.x / resolution.y, 1.);
    float ring = abs(length(p) - .35 - .25 * bands.x - .08 * pulse);
    float scope = abs(p.y + .6 - .3 * waveform(uv.x));
    vec3 color = palette(seed + knobs.z + .05 * time) * exp(-ring * (25. + 60. * knobs.y));
    color += vec3(.2, .6, 1.) * exp(-scope * 120.) * (.3 + spectrum(uv.x));
    if (!gentle)
        color = max(color, texture(history, .5 + (uv - .5) * .985).rgb * .9 * knobs.w);
    return color;
}
"""
PYTHON_TEMPLATE = '''"""Edit and save: Prism Pulse reloads this preset automatically."""

import moderngl as gl
import numpy as np

import kit

VERTEX = """#version 330 core
in vec3 position, normal;
uniform mat4 view_projection, model;
uniform float pulse;
out vec3 shade;
void main() {
    shade = mat3(model) * normal;
    gl_Position = view_projection * model * vec4(position * (1. + .25 * pulse), 1.);
}
"""
FRAGMENT = """#version 330 core
in vec3 shade;
uniform vec3 tint;
out vec4 color;
void main() {
    float light = .12 + .88 * max(dot(normalize(shade), normalize(vec3(.4, .8, .6))), 0.);
    color = vec4(tint * light, 1.);
}
"""


class Visual:
    def __init__(self, ctx, folder):
        self.ctx = ctx
        self.program = ctx.program(vertex_shader=VERTEX, fragment_shader=FRAGMENT)
        self.buffer = ctx.buffer(kit.box().tobytes())
        self.vao = ctx.vertex_array(self.program, [(self.buffer, "3f 3f", "position", "normal")])

    def draw(self, frame, target, history, audio):
        target.clear(.02, .02, .05)
        self.ctx.enable(gl.DEPTH_TEST)
        width, height = frame.size
        spin = kit.rotation_nd(3, {(0, 2): frame.time, (1, 2): .6 * frame.time})
        model = np.eye(4)
        model[:3, :3] = spin
        view_projection = kit.perspective(50, width / height) @ kit.look_at((0, 0, 5), (0, 0, 0))
        self.program["view_projection"].write(kit.gl_matrix(view_projection))
        self.program["model"].write(kit.gl_matrix(model))
        self.program["pulse"] = frame.pulse
        hue = frame.seed + frame.knobs[2]
        self.program["tint"] = tuple(.55 + .45 * np.cos(6.2832 * (hue + np.array([0, .67, .33]))))
        self.vao.render()

    def release(self):
        for resource in (self.vao, self.buffer, self.program):
            resource.release()


def create(ctx, folder):
    return Visual(ctx, folder)
'''
# A hand-built world: edit and save to see it change. Delete "seed" and add "generator" for random worlds.
WORLD_TEMPLATE = """{
  "seed": 1,
  "sky": {"top": [0.01, 0.02, 0.07], "horizon": [0.45, 0.16, 0.42], "sun": [0.3, 0.2, -1], "stars": 0.7},
  "fog": {"density": 0.006},
  "terrain": {"kind": "noise", "size": 360, "height": 22, "scale": 70, "style": "grid", "hue": 0.62},
  "water": {"level": -2, "style": "water"},
  "track": {"points": [[44, 6, 0], [0, 5, 44], [-44, 7, 0], [0, 15, -44]], "loop": true, "speed": 2.5},
  "parts": [
    {"shape": "arch", "at": [44, 7, 0], "size": [16, 14, 3], "style": "neon", "color": 0.62, "glow": 1.4,
     "react": "beat", "repeat": {"count": 3, "turn": [0, -90, 0], "hue": 0.12}},
    {"shape": "box", "at": [0, 9, -44], "size": [5, 1, 30], "style": "neon", "color": 0.9, "glow": 1},
    {"shape": "cylinder", "at": [0, 3, -54], "size": [2, 14, 2], "style": "rock", "color": [0.3, 0.25, 0.3],
     "repeat": {"count": 2, "step": [0, 0, 20]}},
    {"shape": "cone", "at": [70, 6, 0], "size": [4, 14, 4], "style": "glass", "color": 0.5, "glow": 0.8,
     "react": "bass", "pump": 0.3, "spin": 0.4, "repeat": {"count": 12, "turn": [0, 30, 0], "hue": 0.04}}
  ],
  "shots": ["ride", "chase", "flyby", "orbit", "crane"]
}
"""


def scaffold(root, key, kind, title=None):
    """Create a ready-to-run preset folder and return it."""
    if not re.fullmatch(ID_PATTERN, key):
        raise ValueError("preset ID must start with a lowercase letter and use lowercase letters, digits, or hyphens")
    if kind not in KINDS:
        raise ValueError("kind must be shader, python or world")
    folder = Path(root) / key
    if folder.exists():
        raise ValueError(f"{folder} already exists")
    title = title or key.replace("-", " ").title()
    folder.mkdir(parents=True)
    knobs = ["Speed", "Swing", "Hue", "Glow"] if kind == "world" else ["Size", "Sharpness", "Hue", "Echo"]
    manifest = dict(api=API_VERSION, id=key, title=title, kind=kind, knobs=knobs)
    if kind == "world":
        manifest.update(trails=False, bloom=True)
    (folder / "preset.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    template = {"shader": SHADER_TEMPLATE, "python": PYTHON_TEMPLATE, "world": WORLD_TEMPLATE}[kind]
    (folder / KINDS[kind]).write_text(template, encoding="utf-8")
    return folder


def fingerprint(preset):
    """Changes whenever a file directly inside the preset folder is saved, added or removed."""
    if preset.path is None:
        return None
    try:
        return tuple(sorted((entry.name, entry.stat().st_mtime_ns, entry.stat().st_size)
                            for entry in preset.path.parent.iterdir() if entry.is_file()))
    except OSError:
        return None


class Deck:
    def __init__(self, catalog, seed):
        self.catalog = catalog
        self.random = random.Random(seed)
        self.bag = []
        self.queued = None
        self.armed = False
        self.favorites = set()      # when any are set, shuffling stays among them

    def cue(self, active, offset):
        keys = tuple(self.catalog)
        index = keys.index(self.queued or active)
        self.queued = keys[(index + offset) % len(keys)]
        self.armed = False

    def take(self, active, *, requested, on_beat, locked, auto_due):
        if self.queued is not None:
            if requested or (self.armed and (on_beat or not locked)):
                key, self.queued = self.queued, None
                self.armed = False
                return key
            return None
        if requested or auto_due:
            pool = [key for key in self.catalog if key in self.favorites] or list(self.catalog)
            self.bag = [key for key in self.bag if key in pool]
            if not self.bag:
                self.bag = pool
                self.random.shuffle(self.bag)
            if len(self.bag) > 1 and self.bag[-1] == active:
                self.bag[0], self.bag[-1] = self.bag[-1], self.bag[0]
            return self.bag.pop()
        return None
