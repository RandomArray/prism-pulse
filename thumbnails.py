"""Render the pictures shown in the scene browser. Needs a desktop with OpenGL, but opens no window.

    .\\.venv\\Scripts\\python thumbnails.py             the scenes that have no picture yet
    .\\.venv\\Scripts\\python thumbnails.py --all       every scene
    .\\.venv\\Scripts\\python thumbnails.py rose-window  the scenes you name
"""

import argparse
from dataclasses import replace

import numpy as np
import pygame as pg

from beats import BeatTracker
from gallery import thumbnail
from performance import Groove
from phrases import phases
from presets import AUDIO_WIDTH, RenderFrame, discover
from sources import song_signal
from visuals import Visualizer
from world import Worlds

SIZE, SMALL, RATE, FRAMES = (960, 540), (352, 198), 48000, 45


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("scenes", nargs="*")
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    catalog = discover([])
    if unknown := set(args.scenes) - set(catalog):
        parser.error(f"unknown scene: {', '.join(sorted(unknown))}")
    keys = args.scenes or [key for key, preset in catalog.items() if args.all or not thumbnail(preset).exists()]
    pg.display.init()
    pg.font.init()
    for name, value in ((pg.GL_CONTEXT_MAJOR_VERSION, 3), (pg.GL_CONTEXT_MINOR_VERSION, 3),
                        (pg.GL_CONTEXT_PROFILE_MASK, pg.GL_CONTEXT_PROFILE_CORE)):
        pg.display.gl_set_attribute(name, value)
    pg.display.set_mode(SIZE, pg.OPENGL | pg.DOUBLEBUF | pg.HIDDEN)
    renderer = Visualizer()
    try:
        renderer.set_scene(Worlds(42).next())
        renderer.resize(*SIZE)
        # A few seconds of the demo song, shared by every scene.
        tracker = BeatTracker(RATE, 1)
        song = song_signal(np.arange(8 * RATE) / RATE, pickup=4).astype("f4")
        tracker.push(song[:6 * RATE])
        heard = [(tracker.push(song[6 * RATE + i * RATE // 30:6 * RATE + (i + 1) * RATE // 30]),
                  tracker.audio_texture(AUDIO_WIDTH, 1.).copy()) for i in range(FRAMES)]
        for key in keys:
            if not renderer.activate(catalog[key], .42):
                raise RuntimeError(renderer.error)
            groove = Groove()
            for i, (signal, audio) in enumerate(heard):
                bar, phrase = phases(signal)
                frame = groove.apply(RenderFrame(
                    renderer.size, 9 + i / 30, 1 / 30, 2 + i / 30, signal.bands, 0., 0., signal.bpm or 0., signal.phase,
                    False, False, False, .42, (.5,) * 4, False, bar, phrase, .5), signal)
                renderer.draw(frame, audio, None, 1., False)
                pg.event.pump()
                if renderer.error:
                    raise RuntimeError(renderer.error)
            size, pixels = renderer.picture(replace(frame, size=renderer.size))
            picture = pg.image.frombytes(pixels, size, "RGB", True)
            pg.image.save(pg.transform.smoothscale(picture, SMALL), str(thumbnail(catalog[key])))
            print(key, flush=True)
    finally:
        renderer.release_effect()
        pg.quit()


if __name__ == "__main__":
    main()
