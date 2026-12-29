# Preset authoring (API 1)

A preset is a folder you can zip and share. It needs a `preset.json` and
either `visual.frag` or `visual.py`. Keep your packs outside the application.

## Start in ten seconds

```powershell
.\.venv\Scripts\python main.py --new-preset my-visual --preset-dir .\my-packs
.\.venv\Scripts\python main.py --demo --windowed --hold --preset-dir .\my-packs --preset my-visual
```

Open `my-packs\my-visual\visual.frag` in your editor and save: the running
visualizer reloads the preset within half a second. If the new code fails to
compile or raises, the HUD shows the error, the console prints the details,
and the last working version keeps playing. Add `--kind python` to scaffold a
Python/ModernGL preset instead (it needs `--allow-python-presets` to run from
an external folder). `--no-watch` turns automatic reload off for live shows;
**F5** still reloads manually.

```text
my-packs\
  my-visual\
    preset.json
    visual.frag
```

```json
{
  "api": 1,
  "id": "my-visual",
  "title": "My Visual",
  "kind": "shader",
  "knobs": ["Radius", "Focus", "Hue", "Echo"],
  "abilities": ["Flare", "Shatter", "Rush"],
  "trails": true,
  "scale": 1
}
```

IDs must be unique lowercase identifiers starting with a letter. `knobs` is
optional; if supplied it contains four display labels. `abilities` is also
optional: three labels of up to 20 characters for the actions on keys 5, 6 and 7.
Declare it only if your preset reads `powers` or `power_age`. Without it, the
host supplies Shockwave, Starburst and Time Surge. `trails` is optional
and defaults to `true`. Set it to `false` when your preset draws its own trails
through `history`. The optional `bloom` flag defaults to the value of `trails`.
Set `"bloom": true` for a glow around highlights even with trails off. The
host draws to a half-float RGBA target. Values above 1 give bright emitters
a wider halo. The host rolls off highlights and adds bloom outside the
feedback loop so previous halos never feed back into the next frame.
`scale` is optional (0.25-1, default 1). It renders the preset at that fraction
of the output resolution and upscales it, which helps heavy raymarchers hold
60 fps; `resolution` reports the reduced size. Users can lower every preset
further with `--render-scale`.
Add more folders to the pack or pass `--preset-dir` repeatedly.
`--list-presets` shows what was loaded. Restart to discover new presets or
manifest changes; edits to files inside the active preset folder reload live.

An optional 16:9 `thumb.jpg` in the preset folder is its picture in the scene browser.
For built-in scenes, `thumbnails.py` renders it.

## Quick path: GLSL

Write `vec3 render(vec2 uv)` and return RGB. The host supplies `#version 330 core`,
`main`, uniforms, and helpers. `uv` runs from `(0,0)` at bottom left to `(1,1)`
at top right. This example is an audio-reactive circle with a live trace:

```glsl
vec3 render(vec2 uv) {
    vec2 p = 2.0 * uv - 1.0;
    p.x *= resolution.x / resolution.y;
    float ring = abs(length(p) - (.25 + .3 * knobs.x + .08 * pulse));
    float trace = abs(p.y + .55 - .4 * waveform(uv.x));
    return palette(seed + knobs.z + .1 * time)
         * exp(-ring * (30. + 80. * knobs.y))
         + vec3(.1, .5, .9) * exp(-trace * 100.) * spectrum(uv.x);
}
```

No compile step beyond running the app. `palette(float hue)` gives a cyclical
RGB palette, `rot(float radians)` builds a `mat2`, and `TAU` is available.
Compiler errors report line numbers in your own file. Examples:

- [Vector Bloom](presets/vector-bloom/visual.frag): 2D kaleidoscope and oscilloscope.
- [Liquid Feedback](presets/liquid-feedback/visual.frag): the MilkDrop recipe
  of warping and fading `history`, then drawing new waves (`"trails": false`).
- [Glass Reactor](presets/glass-reactor/visual.frag): 3D ray intersections.
- [Quaternion Julia](presets/quaternion-julia/visual.frag): a raymarched 3D
  slice through a 4D fractal.
- [Wormhole](presets/wormhole/visual.frag): a curved tunnel with beat-locked
  rings and a phrase build-up; a good template for raymarched flights.
- [Mandala Engine](presets/mandala-engine/visual.frag): an endless zoom whose
  three abilities reshape the drawing.
- [Kaleido Cathedral](presets/kaleido-cathedral/visual.frag),
  [Cube Void](presets/cube-void/visual.frag), and
  [Gyroid Cavern](presets/gyroid-cavern/visual.frag): fractal folding, domain
  repetition, and implicit surfaces, each with a carved-out flight path.

A phrase build-up is one line:

```glsl
float build = smoothstep(.6, 1., phrase_phase) * smoothstep(.25, .45, phrase_confidence);
```

It rises over the last part of each predicted phrase and drops back to zero on
the downbeat when auto mode switches presets.

An ability is two uniforms. `powers.x` rises to 1 while the first ability plays
and eases back to 0. `power_age.x` counts the seconds since it was triggered,
which suits a wave that keeps travelling (it is 1000 at rest):

```glsl
float wave = exp(-40. * abs(length(p) - .8 * power_age.x)) * exp(-power_age.x);
color += wave + .5 * powers.y;
```

## Full-control path: Python and ModernGL

Set `"kind": "python"` in the manifest. Implement `create(ctx, folder)` in
`visual.py`; `folder` is a `pathlib.Path` to the preset, so you can ship assets
alongside the code. Relative Python imports can load sibling helpers.

```python
class MyVisual:
    def draw(self, frame, target, history, audio):
        # The host has already bound and cleared target.
        target.clear(.02 + .15 * frame.bands[0], .02, .07)

    def release(self):
        pass  # Release your textures, VAOs, buffers, programs, and FBOs here.


def create(ctx, folder):
    return MyVisual()
```

The callback runs on the render thread. Use `ctx` for your own geometry,
textures, shaders, or intermediate framebuffers; the final image must end up
in `target`, which has a color attachment and depth buffer. Restore any custom
write masks or pipeline state you change. The target and history can change
on resize: keep your own asset resources, not references to host framebuffer
objects between calls. Do not release host objects or flip the window.
If setup fails partway through, the preset should release anything it created
before raising. If a preset raises during rendering, the host reports it and
returns to Prism Worlds. The [Hyperwire preset](presets/hypercube/visual.py)
is a complete example with instanced geometry and 4D projection, and
[Spectrum Stage](presets/spectrum-stage/visual.py) loads an OBJ model and draws
96 instanced bars that read the spectrum on the GPU.
Replace its `model.obj` to put your own logo on stage.

### The `kit` helper module

Python presets can `import kit` for common building blocks:

| Helper | Returns |
| --- | --- |
| `kit.load_obj(path, normalize=True)` | `(N, 6)` float32 triangles (xyz + normal) from a Wavefront OBJ; polygons are triangulated, missing normals are computed, and the model is scaled into a unit box |
| `kit.box()` | A unit cube as `(36, 6)` float32 triangles |
| `kit.text_texture(ctx, text, size, color)` | An RGBA texture of rendered text; release it when done |
| `kit.Resources(ctx)` | An owner for GL objects: `program(vertex, fragment)`, `screen(fragment)` for a full-screen pass, `surface(size)` for a floating-point off-screen image, `keep(resource)` and one `release()` for all of them |
| `kit.Listener(resources)` | Turns music into slow light. Call `hear(frame)` once per frame for the time step, then `listen(frame, target, audio)` for uniforms to pass to your program |
| `kit.LISTEN_GLSL` | Paste after `FRAME_GLSL` to use what the listener hears: `tone(x)` for the smoothed spectrum, `mood` for eased bass, highs and melody, and `echo(distance, speed, sharpness)` for soft waves launched by kicks |
| `kit.approach(value, target, step, seconds)` | Eases a value toward a target at any frame rate |
| `kit.noise_volume(resources)` | A 3D texture of smooth noise that repeats without seams, for clouds and terrain. One lookup replaces dozens of hashes |
| `kit.view_basis(eye, target, up)` | Eye, right, up and forward for a ray-marched camera |
| `kit.FRAME_GLSL` | A fragment shader header that declares the frame uniforms below |
| `kit.set_frame(program, frame, **extra)` | Sets the frame uniforms the program uses, plus your own |
| `kit.set_uniforms(program, **values)` | Sets uniforms by name and skips any the compiler removed |
| `kit.perspective(fov, aspect, near, far)`, `kit.look_at(eye, target)` | 4x4 NumPy camera matrices |
| `kit.gl_matrix(m)` | Bytes for `program["name"].write(...)` |
| `kit.rotation_nd(n, {(a, b): radians})` | An N-D rotation composed from rotations in coordinate planes, e.g. `(0, 3)` for XW |
| `kit.hypercube(n)` | Vertices and edge pairs of an N-dimensional cube |
| `kit.project_down(points, distance)` | Perspective projection from N-D down to 3D, one axis at a time |

[Event Horizon](presets/event-horizon/visual.py) uses these helpers to bend light
rays step by step, and [Ink Nebula](presets/ink-nebula/visual.py) uses them for a
multi-pass fluid simulation. [Labyrinth](presets/labyrinth/visual.py) stores a maze
in a texture and steps rays through it, and
[Mandelbrot Abyss](presets/mandelbrot-abyss/visual.py) computes a high-precision
orbit in Python so the shader can zoom past single precision.

With `rotation_nd`, `hypercube` and `project_down` you can tumble 5D or 6D
objects on the CPU and upload the projected lines every frame.

External Python packs require `--allow-python-presets`. They run in-process
with your account's privileges and **are not sandboxed**. Do not enable this
flag for packs you haven't reviewed. Shader packs don't run Python, but
complex shaders can still be slow or stress a graphics driver. Test new
packs windowed before using them live. Compilation runs on the render thread,
so a large preset can cause a hitch during a take; keep setup lightweight.

## Frame data

| GLSL | Python `frame` | Meaning |
| --- | --- | --- |
| `resolution` | `size` | Render target width and height in pixels |
| `time` | `time` | Animation time in seconds; advanced more slowly in Gentle mode |
| `delta`, `age` | `delta`, `age` | Real seconds since last frame and since the last take |
| `bands` | `bands` | Bass, mids, highs; each 0-1 |
| `drums.xyzw` | `kick`, `snare`, `hat`, `sub` | Three independent attack envelopes and sustained sub-bass strength, each 0-1 |
| `gesture.xyz` | `sway`, `motif`, `melody` | Eased signed swing, evolving design target and confidence-weighted pitch, each -1 to 1 |
| `melody_hz`, `melody_confidence` | Same | Dominant pitch estimate in Hz and reliability from 0-1. Gate raw pitch changes on confidence. |
| `beat_confidence` | Same | Relative strength of the detected grid from 0-1 |
| `beat`, `onset` | `beat`, `onset` | Whether the frame contains a tracked beat or detected transient |
| `bpm`, `phase` | `bpm`, `phase` | Tempo and fractional position in the beat; both zero without a lock |
| `bar_phase` | `bar_phase` | 0-1 position through the current bar; zero without a lock |
| `phrase_phase` | `phrase_phase` | 0-1 position through the predicted phrase; reaches 1 just before the next phrase starts; zero until a phrase is predicted |
| `phrase_confidence` | `phrase_confidence` | 0-1 confidence of the phrase prediction; above about .35 it is used for switching |
| `pulse`, `transient` | `pulse`, `transient` | Decaying envelopes, 0-1; zero in Gentle mode |
| `seed` | `seed` | Stable 0-1 variation per take; preserved on hot reload |
| `knobs` | `knobs` | Four live macros, each 0-1, initially .5; persist across takes |
| `powers.xyz` | `powers[0..2]` | Level of each ability, 0-1 |
| `power_age.xyz` | `power_age[0..2]` | Seconds since each ability was triggered; 1000 at rest |
| `gentle` | `gentle` | Suppress your own strobes and feedback when true |
| - | `show_titles` | Always false for compatibility. The optional HUD handles titles and BPM. |

Both paths get the previous post-feedback image in `history` (reset on a
take or resize) and a 256x2 one-channel float `audio` texture. The bottom row
is a 0-1 log-frequency spectrum from 35 Hz up to 18 kHz or Nyquist,
whichever is lower. The top row is the latest signed waveform from the
highest-energy channel, oldest sample at the left. GLSL helpers
`spectrum(x)` and `waveform(x)` sample those rows, with `x` in 0-1. For
Python/ModernGL, bind the textures to your preferred units.

For example, rotate a shape by `gesture.x * 0.35`, change its fold angle with
`gesture.y`, and steer its hue with `gesture.z`. Use `drums.z` for hi-hat
sparkles and `drums.w` for a slower response to low notes. A world part
with `"react": "melody"` uses a positive pitch response scaled by confidence.

During transitions both active presets can receive draws, with independent
histories. The host may reduce the outgoing resolution. Recheck the frame
size on each draw and keep resources until `release()`.

## World presets

Create a starter track with the following command.

```powershell
.\.venv\Scripts\python main.py --new-preset my-flight --kind world --preset-dir .\my-packs
```

The manifest uses `"kind": "world"` with a `world.json` entry point.
Use [Gateway Run](presets/gateway-run/world.json) for a hand-built example.
Start with a generated course by putting one of `laser-foundry`, `neon-city`,
`river-run`, `sky-islands` or `genesis` in `generator`. Add parts and labels, or override
the camera track, sky, fog, water, terrain and shots. Omit `seed` to reroll a
generated course on each take.

```json
{
  "generator": "sky-islands",
  "params": {"islands": 26, "radius": 140},
  "sky": {"planet": [-0.36, 0.59, 1]},
  "shots": ["ride", "chase", "orbit", "flyby", "crane"]
}
```

- Shots are ride, chase, orbit, flyby, crane and vista. Vista looks past the
  track toward the world's landmark, or its center if it has none.
- `water.style` is water, clouds or lava.
- `craft` is falcon, manta, dragonfly, comet or halo. Leave it out to pick one by seed.
- For the built-in world abilities, add
  `"abilities": ["Quake", "Skyfire", "Hyperdrive"]` to the manifest.
- A track takes `points` as [x, y, z] triples with Y up and `speed` in world
  units per beat. The director follows the spline and cuts on bars and phrases.
- A part uses `at` and full `size` in world units. A beam takes `from`, `to`
  and `thickness`. Shapes include box, cylinder, sphere, cone, arch, torus,
  cliff, crystal, fir and model (with a local OBJ file).
- A part's `turn` specifies yaw, pitch and roll in degrees. A repetition's
  `repeat.turn` specifies X, Y and Z rotations about the world origin in
  degrees per copy. Use `[0, 30, 0]` for a horizontal circle in 12 steps.
  `repeat.step` moves each copy after rotation.
- Styles include solid, neon, glass, windows, rock and equalizer. The latter
  draws a spectrum LED panel on the XY faces of a box. `react` can be bass,
  mid, high, beat, kick, snare, hat, sub, melody or none. Use `glow` for
  emission and `pump` for scale response.
- `sky.planet` is a direction vector. Set it to [0, 0, 0] to hide the planet.
  The reflection plane follows the water level or the built-in street or
  arena floor. Static parts and terrain cast cached sun shadows. Moving parts
  receive shadows and appear in reflections.
