"""Opt-in desktop test. Exercise the real OpenGL pipeline without recording audio or showing a window.

`--shard 0/3` checks a third of the scenes, so several shards can run side by side.
"""

import argparse

from dataclasses import replace

import numpy as np
import pygame as pg

from beats import Frame
from presets import AUDIO_WIDTH, CameraControl, RenderFrame, WORLDS_ID, discover
from performance import STYLES
from powers import FUSIONS, LENSES, LOOKS, RackState
from visuals import Visualizer
from world import Worlds


def check_rack(renderer, frame, audio, catalog):
    """Every lens, look and fusion must render, and each must change the picture."""
    # Without abilities of its own, a scene leaves them to the host.
    bare = replace(catalog["hypercube"], abilities=None)
    if not renderer.activate(bare, frame.seed) or not renderer.fuse(catalog["vector-bloom"], .7):
        raise RuntimeError(renderer.error)
    renderer.rack = RackState()
    renderer.draw(frame, audio, None, 1., False)
    frame = replace(frame, size=renderer.size)
    plain = renderer.picture(frame)[1]
    states = [(f"lens {name}", RackState(lens=i)) for i, name in enumerate(LENSES) if i]
    states += [(f"look {name}", RackState(look=i)) for i, name in enumerate(LOOKS) if i]
    states += [(f"fusion {name}", RackState(fusion=i, layer_mix=1.)) for i, name in enumerate(FUSIONS)]
    seen = {plain}
    for label, state in states:
        renderer.rack = state
        image = renderer.picture(frame)[1]
        if image in seen:
            raise RuntimeError(f"{label} did not change the picture")
        seen.add(image)
    renderer.rack = RackState()
    for power in range(2):
        levels = tuple(float(i == power) for i in range(3))
        if renderer.picture(replace(frame, powers=levels, power_age=(.4,) * 3))[1] in seen:
            raise RuntimeError(f"Host ability {power + 1} did not change the picture")
    renderer.fuse(None)
    if (error := renderer.ctx.error) != "GL_NO_ERROR":
        raise RuntimeError(f"Effects rack raised {error}")
    print("OK  effects rack")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shard", default="0/1", help="which part of the scenes to check, as INDEX/COUNT")
    shard, shards = map(int, parser.parse_args().shard.split("/"))
    pg.display.init()
    pg.font.init()
    renderer = None
    try:
        pg.display.gl_set_attribute(pg.GL_CONTEXT_MAJOR_VERSION, 3)
        pg.display.gl_set_attribute(pg.GL_CONTEXT_MINOR_VERSION, 3)
        pg.display.gl_set_attribute(pg.GL_CONTEXT_PROFILE_MASK, pg.GL_CONTEXT_PROFILE_CORE)
        size = (640, 360)
        pg.display.set_mode(size, pg.OPENGL | pg.DOUBLEBUF | pg.HIDDEN)
        renderer = Visualizer()
        print(renderer.ctx.info["GL_RENDERER"])
        renderer.set_scene(Worlds(42).next())
        renderer.resize(*size)
        x = np.arange(AUDIO_WIDTH) / AUDIO_WIDTH
        audio = np.array([.55 + .28*np.sin(38*x), .35*np.sin(22*x)], "f4")
        frame = RenderFrame(size, 3., 1/60, 3., (.64, .42, .31), .65, .25, 124., .1, True, True, False,
                            .42, (.5,)*4, False, .42, .9, .75, kick=.5, snare=.26, hat=.7, sub=.36,
                            melody_hz=330., melody_confidence=.9, sway=-.54, motif=.41, melody=-.2)
        catalog = discover([])
        worlds = Worlds(13)
        modes, expected = set(), set()
        scenes = list(enumerate([catalog[WORLDS_ID], *catalog.values()]))
        for index, preset in scenes[shard::shards]:
            renderer.transitions.style = STYLES[index % len(STYLES)]
            if not renderer.activate(preset, frame.seed):
                raise RuntimeError(renderer.error)
            if preset.id == WORLDS_ID:
                renderer.set_scene(worlds.next())
            frozen = renderer.frozen.read() if renderer.transition else None
            for i, dims in enumerate((size, size, size, (401, 241), size)):
                pg.event.pump()
                renderer.resize(*dims)
                renderer.render_scale = .75 if i == 3 else 1.
                gentle = i == 3
                current = replace(frame, time=3.+i/60, gentle=gentle, pulse=0. if gentle else frame.pulse,
                                  transient=0. if gentle else frame.transient, camera=CameraControl(cut=i),
                                  powers=(.8, .9, .7) if i == 2 else (0.,) * 3, power_age=(.5, .8, 1.1))
                hud = "Audio check" if i == 4 else None
                renderer.draw(current, audio, hud, min(1., i*.5), blackout=gentle)
                if hud:
                    if preset.id in (WORLDS_ID, "spectrum-stage"):
                        # The legacy title flag must never add text to the scene.
                        original = renderer.target.read()
                        renderer.draw(replace(current, show_titles=True), audio, hud, 1., False)
                        if renderer.target.read() != original:
                            raise RuntimeError(f"{preset.id} rendered a scene title")
                    renderer.draw_monitor(Frame(bpm=87., confidence=.85, sub=.74, kick=.8, snare=.4,
                                                hat=.2, melody_hz=440., melody_confidence=.65))
                elif i == 1:
                    renderer.draw_help()
                elif i == 2:
                    renderer.draw_monitor(Frame())
                if i == 1 and renderer.transition:
                    modes.add(renderer.mix_style)
                    expected.add(STYLES[index % len(STYLES)])
                    if renderer.tail and renderer.tail_history.read() == bytes(dims[0]*dims[1]*3):
                        raise RuntimeError("Outgoing feedback was empty")
                if i == 2 and renderer.tail is not None:
                    raise RuntimeError("Previous preset was retained")
                if i == 0 and frozen is not None and frozen != renderer.composed.read():
                    raise RuntimeError(f"{preset.id} did not start with the previous scene")
                if renderer.error or renderer.active != preset.id:
                    raise RuntimeError(renderer.error or f"{preset.id} fell back")
                scene = np.frombuffer(renderer.target.read(dtype="f4"), np.float32)
                if not np.isfinite(scene).all() or np.ptp(scene) < .01:
                    raise RuntimeError(f"{preset.id} produced an invalid or flat frame")
                if gentle:
                    renderer.ctx.copy_framebuffer(renderer.composed, renderer.ctx.screen)
                if gentle and any(renderer.composed.read()):
                    raise RuntimeError(f"{preset.id} blackout failed")
                if (error := renderer.ctx.error) != "GL_NO_ERROR":
                    raise RuntimeError(f"{preset.id} raised {error}")
            print(f"OK  {preset.id}")
        # Fast re-cues must retain the last visible image without leaking the older effect.
        for key in ("river-run", "liquid-feedback", "sky-islands"):
            previous = renderer.composed.read()
            if not renderer.activate(catalog[key], frame.seed):
                raise RuntimeError(renderer.error)
            renderer.draw(frame, audio, None, 0., False)
            if renderer.composed.read() != previous:
                raise RuntimeError("Interrupted transition jumped")
            renderer.draw(frame, audio, None, .37, False)
        renderer.draw(frame, audio, None, 1., False)
        if renderer.error or renderer.tail is not None or renderer.ctx.error != "GL_NO_ERROR":
            raise RuntimeError("Transition did not complete cleanly")
        if expected != modes or shards == 1 and set(STYLES) != modes:
            raise RuntimeError(f"Untested mixes: {(expected | set(STYLES)) - modes}")
        if shard == 0:
            check_rack(renderer, frame, audio, catalog)
    finally:
        if renderer is not None:
            renderer.release_effect()
        pg.quit()


if __name__ == "__main__":
    main()
