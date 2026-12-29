import argparse
import math
import sys
from contextlib import closing, nullcontext
from pathlib import Path
from time import perf_counter, strftime

import moderngl
import numpy as np
import pygame as pg
import pygame.midi as midi_module

from beats import BeatTracker, Frame
from gallery import Favorites, Gallery
from performance import Groove, STYLES, duration
from powers import FUSIONS, LENSES, LOOKS, Moment, Moments, Powers, Quality, Rack
from phrases import at_boundary, auto_due as phrase_auto_due, phases, phrase_known
from presets import AUDIO_WIDTH, WORLDS_ID, CameraControl, Deck, RenderFrame, discover, fingerprint, scaffold
from sources import AppAudio, Demo, Loopback
from visuals import Visualizer
from world import Worlds


def parse_args():
    parser = argparse.ArgumentParser(description="Prism Pulse - fullscreen 3D music visualizer")
    parser.add_argument("--windowed", action="store_true", help="open a resizable preview instead")
    parser.add_argument("--display", type=int, default=0, help="zero-based display index")
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--demo", action="store_true", help="use a silent, synthetic 124 BPM signal")
    inputs.add_argument("--audio-pid", type=int, help="listen directly to a Windows application by process ID")
    parser.add_argument("--gentle", action="store_true", help="start with reduced motion and no trails")
    parser.add_argument("--seed", type=int, help="repeat the same sequence of generated scenes")
    parser.add_argument("--preset-dir", type=Path, action="append", default=[],
                        help="scan a folder of preset packs (repeatable)")
    parser.add_argument("--allow-python-presets", action="store_true",
                        help="allow external Python presets; only load code you trust")
    parser.add_argument("--list-presets", action="store_true", help="list discovered preset IDs")
    parser.add_argument("--preset", default=WORLDS_ID, help="starting preset ID")
    parser.add_argument("--hold", action="store_true", help="disable automatic preset changes at startup")
    parser.add_argument("--clean", action="store_true", help="start with both overlays hidden (default)")
    parser.add_argument("--hud", action="store_true", help="show the performance HUD (H)")
    parser.add_argument("--monitor", action="store_true", help="show the live audio meters (M)")
    parser.add_argument("--transition", type=float, help="seconds per transition (0-5, default about two beats)")
    parser.add_argument("--transition-style", choices=("auto", *STYLES), default="auto")
    parser.add_argument("--beats-per-bar", type=int, default=4, choices=range(2, 13))
    parser.add_argument("--tempo-range", nargs=2, type=int, default=(60, 195), metavar=("MIN", "MAX"),
                        help="limit automatic beat detection to a BPM range")
    parser.add_argument("--list-midi", action="store_true", help="list available MIDI inputs")
    parser.add_argument("--midi", type=int, help="listen to this MIDI input ID")
    parser.add_argument("--new-preset", metavar="ID",
                        help="create a starter preset in the first --preset-dir (default .\\my-presets)")
    parser.add_argument("--kind", choices=("shader", "python", "world"), default="shader",
                        help="template for --new-preset")
    parser.add_argument("--no-watch", action="store_true",
                        help="do not reload the active preset when its files are saved")
    parser.add_argument("--render-scale", type=float, default=1.,
                        help="render presets at this fraction of the output resolution (0.25-1) for slower GPUs")
    parser.add_argument("--full-quality", action="store_true",
                        help="never lower the internal resolution to keep the frame rate up")
    parser.add_argument("--wild", action="store_true",
                        help="start in wild mode: new lenses, looks and scene fusions as the music changes (N)")
    parser.add_argument("--no-auto-abilities", action="store_true",
                        help="only fire scene abilities by hand (Y)")
    args = parser.parse_args()
    if args.audio_pid is not None and not 0 < args.audio_pid <= 0xffffffff:
        parser.error("--audio-pid requires a positive Windows process ID")
    if not .25 <= args.render_scale <= 1:
        parser.error("--render-scale must be between 0.25 and 1")
    if args.seed is not None and args.seed < 0:
        parser.error("--seed must be nonnegative")
    if not 50 <= args.tempo_range[0] < args.tempo_range[1] <= 240:
        parser.error("--tempo-range requires 50 <= MIN < MAX <= 240")
    if args.transition is not None and not 0 <= args.transition <= 5:
        parser.error("--transition must be between 0 and 5 seconds")
    return args


def run(args, source, catalog, midi):
    pg.display.init()
    pg.font.init()
    displays = pg.display.get_desktop_sizes()
    if not 0 <= args.display < len(displays):
        raise ValueError(f"Display index must be between 0 and {len(displays)-1}.")
    pg.display.gl_set_attribute(pg.GL_CONTEXT_MAJOR_VERSION, 3)
    pg.display.gl_set_attribute(pg.GL_CONTEXT_MINOR_VERSION, 3)
    pg.display.gl_set_attribute(pg.GL_CONTEXT_PROFILE_MASK, pg.GL_CONTEXT_PROFILE_CORE)
    pg.display.set_caption("Prism Pulse")
    size = tuple(min(v, int(d*.9)) for v, d in zip((1056, 640), displays[args.display]))
    pg.display.set_mode(size, pg.OPENGL | pg.DOUBLEBUF | pg.RESIZABLE, display=args.display)
    if not args.windowed:
        pg.Window.from_display_module().set_fullscreen(desktop=True)
    pg.mouse.set_visible(args.windowed)
    renderer = Visualizer(args.render_scale, args.transition_style)
    try:
        perform(args, source, catalog, midi, renderer)
    finally:
        renderer.release_effect()


KEYS = {pg.K_SPACE: "take", pg.K_RETURN: "arm", pg.K_p: "arm-phrase", pg.K_LEFT: "left", pg.K_RIGHT: "right",
        pg.K_h: "hud", pg.K_g: "gentle", pg.K_a: "auto", pg.K_b: "blackout", pg.K_F5: "reload",
        pg.K_1: "knob-0", pg.K_2: "knob-1", pg.K_3: "knob-2", pg.K_4: "knob-3",
        pg.K_MINUS: "less", pg.K_EQUALS: "more", pg.K_m: "monitor",
        pg.K_t: "transition", pg.K_c: "cam-next", pg.K_v: "cam-director", pg.K_f: "cam-free", pg.K_r: "reroll",
        pg.K_LEFTBRACKET: "fov-less", pg.K_RIGHTBRACKET: "fov-more", pg.K_COMMA: "slower", pg.K_PERIOD: "faster",
        pg.K_SLASH: "reverse", pg.K_PAGEUP: "lift-up", pg.K_PAGEDOWN: "lift-down", pg.K_9: "roll-left",
        pg.K_0: "roll-right", pg.K_HOME: "cam-reset",
        pg.K_5: "power-0", pg.K_6: "power-1", pg.K_7: "power-2", pg.K_y: "auto-abilities",
        pg.K_x: "lens", pg.K_z: "look", pg.K_UP: "amount-more", pg.K_DOWN: "amount-less", pg.K_BACKSPACE: "rack-clear",
        pg.K_j: "fuse", pg.K_k: "fusion", pg.K_n: "wild", pg.K_u: "moment-save", pg.K_i: "moment-next",
        pg.K_F12: "capture", pg.K_l: "craft"}
HERE = Path(__file__).resolve().parent
NOTES = dict(enumerate(("left", "right", "arm", "take", "blackout", "auto", "arm-phrase",
                        "cam-next", "cam-director", "reroll", "cam-free", "transition",
                        "power-0", "power-1", "power-2", "lens", "look", "fuse", "fusion", "wild"), start=60))
# MIDI CC 5-8: camera FOV offset, track speed, camera height, roll.
CAMERA_CC = {5: ("fov", -40., 60.), 6: ("speed", 0., 3.), 7: ("height", -6., 14.), 8: ("roll", -45., 45.)}
# Free-flight keys (right, up, forward); while flying they no longer trigger their usual actions.
FLIGHT = {pg.K_w: (0, 0, 1), pg.K_s: (0, 0, -1), pg.K_a: (-1, 0, 0), pg.K_d: (1, 0, 0),
          pg.K_e: (0, 1, 0), pg.K_q: (0, -1, 0)}
LOOK_SPEED = .0035


class CameraDesk:
    """Holds the VJ's camera settings between frames and hands them to presets as CameraControl."""

    def __init__(self):
        self.reset()
        self.cut, self.director, self.free = 0, True, False
        self.craft = 0

    def reset(self):
        self.fov, self.speed, self.height, self.roll = 0., 1., 0., 0.

    def act(self, action, value=None):
        """Apply a camera action; returns False when the action is not a camera action."""
        if action == "cam-next":
            self.cut += 1
            self.free = False
        elif action == "craft":
            self.craft += 1
        elif action == "cam-director":
            self.director = not self.director
        elif action == "cam-free":
            self.free = not self.free
        elif action == "cam-reset":
            self.reset()
            self.free = False
        elif action in ("fov-less", "fov-more"):
            self.fov = min(80., max(-60., self.fov + (5 if action == "fov-more" else -5)))
        elif action in ("slower", "faster"):
            self.speed = math.copysign(min(4., max(.1, abs(self.speed) * (1.25 if action == "faster" else .8))),
                                       self.speed)
        elif action == "reverse":
            self.speed = -self.speed
        elif action in ("lift-up", "lift-down"):
            self.height = min(30., max(-8., self.height + (1 if action == "lift-up" else -1)))
        elif action in ("roll-left", "roll-right"):
            self.roll = min(90., max(-90., self.roll + (5 if action == "roll-right" else -5)))
        elif action.startswith("cc-"):
            name, low, high = CAMERA_CC[int(action[3:])]
            setattr(self, name, low + (high - low) * value)
        else:
            return False
        return True

    def control(self, move=(0., 0., 0.), look=(0., 0.)):
        return CameraControl(self.cut, self.director, self.fov, self.speed, self.height, self.roll, self.free,
                             tuple(move), tuple(look), self.craft)


def midi_actions(midi):
    if midi is None or not midi.poll():
        return
    for (status, control, value, _), _ in midi.read(64):
        if status & 0xf0 == 0x90 and value and control in NOTES:
            yield NOTES[control], None
        elif status & 0xf0 in (0x80, 0x90) and NOTES.get(control, "").startswith("power-"):
            yield "release-" + NOTES[control][-1], None
        elif status & 0xf0 == 0xb0 and 1 <= control <= 4:
            yield f"knob-{control - 1}", value / 127
        elif status & 0xf0 == 0xb0 and control in CAMERA_CC:
            yield f"cc-{control}", value / 127
        elif status & 0xf0 == 0xb0 and control == 9:
            yield "amount", value / 127


def perform(args, source, catalog, midi, renderer):
    worlds = Worlds(args.seed)
    renderer.set_scene(worlds.next())
    rng = np.random.default_rng(args.seed)
    seed = float(rng.random())
    if not renderer.activate(catalog[args.preset], seed):
        raise RuntimeError(renderer.error)
    deck = Deck(catalog, args.seed)
    tracker = BeatTracker(source.rate, source.channels, args.beats_per_bar, args.tempo_range)
    groove = Groove()
    blend_duration = 0.
    clock = pg.time.Clock()
    start = last = last_audio = perf_counter()
    cycle_start = scene_start = animation_time = pulse = transient = 0.
    gentle, auto = args.gentle, not args.hold
    show_hud = args.hud and not args.clean
    monitor = args.monitor and not args.clean
    show_help = False
    favorites = Favorites(HERE / "favorites.json")
    gallery = Gallery(catalog, favorites)
    blackout = False
    knob = 0
    knobs = [.5] * 4
    scene_beats = 0
    arm_unit = "bar"
    frame = Frame()
    watched_id = renderer.active
    watched = fingerprint(catalog[watched_id])
    next_watch = 0.
    camera = CameraDesk()
    looking = False
    powers = Powers(args.seed)
    powers.auto = not args.no_auto_abilities
    rack = Rack(args.seed)
    rack.wild = args.wild
    quality = Quality(not args.full_quality)
    moments = Moments(HERE / "moments.json")
    levels = (0.,) * 3
    fuse_seed = 0.
    notice, notice_until = "", 0.

    def fuse(key, value):
        """Bring in a second scene. Without a key, pick one that is not already on screen."""
        nonlocal fuse_seed
        if key is None:
            key = str(rng.choice([k for k in catalog if k != renderer.active and catalog[k].kind != "worlds"]))
        fuse_seed = value
        renderer.fuse(catalog[key], value)

    fullscreen = not args.windowed
    window = pg.Window.from_display_module()

    while True:
        stamp = perf_counter()
        now = stamp - start
        dt = max(.001, stamp - last)
        last = stamp
        surge = 1. + 2.6*levels[2] if renderer.host_powered and not gentle else 1.
        animation_time += min(dt, .1) * (.33 if gentle else 1.) * surge
        requested = reload_preset = reroll = mutate = False
        recalled = None
        heard = notice
        notice = ""
        actions = []
        look = [0., 0.]
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
            if gallery.open and event.type in (pg.KEYDOWN, pg.MOUSEBUTTONDOWN, pg.MOUSEMOTION, pg.MOUSEWHEEL) and (
                    getattr(event, "key", None) != pg.K_F11):
                chosen = gallery.handle(event)
                if chosen is not None:
                    deck.queued, deck.armed = chosen, False
                    requested = True
                if not gallery.open:
                    pg.mouse.set_visible(not fullscreen)
                continue
            if event.type == pg.KEYDOWN:
                if event.key == pg.K_TAB and not getattr(event, "mod", 0) & pg.KMOD_ALT:
                    if not blackout:
                        show_help = looking = False
                        pg.event.set_grab(False)
                        gallery.show(renderer.active)
                        pg.mouse.set_visible(True)
                    continue
                if (event.key == pg.K_QUESTION or getattr(event, "unicode", "") == "?" or
                        (event.key == pg.K_SLASH and getattr(event, "mod", 0) & pg.KMOD_SHIFT)):
                    show_help = not show_help
                    continue
                if event.key == pg.K_ESCAPE and show_help:
                    show_help = False
                    continue
                if event.key == pg.K_F11:
                    if fullscreen:
                        window.set_windowed()
                    else:
                        window.set_fullscreen(desktop=True)
                    fullscreen = not fullscreen
                    pg.mouse.set_visible(gallery.open or not fullscreen)
                    continue
                if event.key == pg.K_ESCAPE and camera.free:
                    camera.free = False
                    continue
                if camera.free and event.key in FLIGHT:
                    continue
                if event.key in (pg.K_ESCAPE, pg.K_q):
                    return
                if event.key in KEYS:
                    actions.append((KEYS[event.key], None))
            elif event.type == pg.KEYUP and KEYS.get(event.key, "").startswith("power-"):
                actions.append(("release-" + KEYS[event.key][-1], None))
            elif event.type == pg.MOUSEBUTTONDOWN and event.button == 3:
                looking = camera.free = True
                pg.event.set_grab(True)
                pg.mouse.get_rel()
            elif event.type == pg.MOUSEBUTTONUP and event.button == 3:
                looking = False
                pg.event.set_grab(False)
            elif event.type == pg.MOUSEMOTION and looking:
                look[0] += event.rel[0] * LOOK_SPEED
                look[1] -= event.rel[1] * LOOK_SPEED
            elif event.type == pg.MOUSEWHEEL:
                camera.fov = min(80., max(-60., camera.fov - 4 * event.y))
        actions.extend(midi_actions(midi))
        for action, value in actions:
            if camera.act(action, value):
                continue
            if action == "take":
                requested = True
            elif action == "reroll":
                reroll = True
            elif action in ("arm", "arm-phrase"):
                if deck.queued is None:
                    deck.cue(renderer.active, 1)
                deck.armed = True
                arm_unit = "phrase" if action == "arm-phrase" else "bar"
            elif action in ("left", "right"):
                deck.cue(renderer.active, 1 if action == "right" else -1)
            elif action == "auto-abilities":
                powers.auto = not powers.auto
                notice = f"Automatic abilities {'on' if powers.auto else 'off'}"
            elif action.startswith("power-"):
                index = int(action[-1])
                powers.press(index)
                notice = renderer.abilities[index]
            elif action.startswith("release-"):
                powers.release(int(action[-1]))
            elif action in ("lens", "look"):
                step = -1 if pg.key.get_mods() & pg.KMOD_SHIFT else 1
                if action == "lens":
                    rack.cycle_lens(step)
                    notice = f"Lens: {LENSES[rack.lens].title()}"
                else:
                    rack.cycle_look(step)
                    notice = f"Look: {LOOKS[rack.look].title()}"
            elif action in ("amount-more", "amount-less"):
                rack.adjust(.05 if action == "amount-more" else -.05)
                notice = f"Lens amount: {rack.amount:.2f}"
            elif action == "amount":
                rack.amount = value
            elif action == "rack-clear":
                rack.clear()
                rack.wild = False
                renderer.fuse(None)
                notice = "Effects cleared"
            elif action == "fuse":
                if renderer.layer is not None:
                    renderer.fuse(None)
                    notice = "Fusion off"
                else:
                    cued = deck.queued if deck.queued != renderer.active else None
                    if cued:
                        deck.queued, deck.armed = None, False
                    fuse(cued, float(rng.random()))
                    notice = f"Fused with {renderer.layer.preset.title}" if renderer.layer else ""
            elif action == "fusion":
                rack.cycle_fusion()
                notice = f"Fusion: {FUSIONS[rack.fusion].title()}"
            elif action == "wild":
                rack.wild = not rack.wild
                notice = f"Wild mode {'on' if rack.wild else 'off'}"
                mutate = rack.wild
            elif action == "moment-save":
                layer = renderer.layer
                saved = moments.save(Moment(
                    renderer.active, seed, tuple(knobs), LENSES[rack.lens], LOOKS[rack.look], rack.amount,
                    layer.preset.id if layer else None, fuse_seed, FUSIONS[rack.fusion]))
                notice = f"Moment {len(moments.items)} saved" if saved else "Moment kept for this session only"
            elif action == "moment-next":
                recalled = moments.recall(catalog)
                notice = f"Moment {moments.index + 1} of {len(moments.items)}" if recalled else "No saved moments"
            elif action == "capture":
                renderer.capture = HERE / "captures" / f"prism-{strftime('%Y%m%d-%H%M%S')}-{int(now*1000) % 1000:03d}.png"
                notice = "Picture saved to captures"
            elif action == "hud":
                show_hud = not show_hud
            elif action == "monitor":
                monitor = not monitor
            elif action == "gentle":
                gentle = not gentle
            elif action == "transition":
                renderer.transitions.cycle()
            elif action == "auto":
                auto = not auto
                cycle_start, scene_beats = now, 0
            elif action == "blackout":
                blackout = not blackout
                show_help = False
                if gallery.open:
                    gallery.close()
                    pg.mouse.set_visible(not fullscreen)
            elif action == "reload":
                reload_preset = True
            elif action.startswith("knob-"):
                knob = int(action[-1])
                if value is not None:
                    knobs[knob] = value
            elif action in ("less", "more"):
                knobs[knob] = min(1., max(0., knobs[knob] + (.05 if action == "more" else -.05)))

        if notice:
            notice_until = now + 1.8
        else:
            notice = heard if now < notice_until else ""

        if not args.no_watch and now >= next_watch:
            next_watch = now + .5
            current_files = fingerprint(catalog[renderer.active])
            if renderer.active != watched_id:
                watched_id, watched = renderer.active, current_files
            elif current_files != watched:
                watched = current_files
                reload_preset = current_files is not None

        pcm, dropped = source.read()
        onset = beat = False
        if len(pcm):
            if dropped or stamp - last_audio > .3:
                tracker.reset()
                frame = Frame()
            current = tracker.push(pcm)
            onset, beat = current.onset > frame.onset, current.beat > frame.beat
            scene_beats += current.beat - frame.beat
            frame, last_audio = current, stamp
        active = stamp - last_audio < .3
        bpm = frame.bpm if active else None
        decay = math.exp(-max(0, stamp - last_audio - .2) * 8)
        bands = tuple(v * decay for v in frame.bands)
        pulse = 1. if beat else (.64 if onset and bpm is None else pulse * math.exp(-dt * 8))
        transient = 1. if onset else transient * math.exp(-dt * 10)
        age = now - cycle_start
        timing = frame if active else Frame()
        auto_due = auto and phrase_auto_due(timing, beat, age, scene_beats)
        if recalled is not None:
            key = recalled.preset
        elif reload_preset or reroll:
            key = renderer.active
        else:
            deck.favorites = favorites.keys
            key = deck.take(renderer.active, requested=requested,
                            on_beat=at_boundary(timing, beat, arm_unit),
                            locked=bpm is not None, auto_due=auto_due)
        if key is not None:
            next_seed = recalled.seed if recalled else seed if reload_preset else float(rng.random())
            if renderer.activate(catalog[key], next_seed):
                if key == WORLDS_ID:
                    renderer.set_scene(worlds.next())
                seed = next_seed
                scene_start = now
                blend_duration = duration(args.transition, bpm, gentle)
                quality.reset(key)
                powers.reset()
                if recalled is not None:
                    knobs[:] = recalled.knobs
                    rack.wild = False
                    rack.set_lens(LENSES.index(recalled.lens))
                    rack.set_look(LOOKS.index(recalled.look))
                    rack.amount, rack.fusion = recalled.amount, FUSIONS.index(recalled.fusion)
                    if recalled.layer in catalog:
                        fuse(recalled.layer, recalled.layer_seed)
                    else:
                        renderer.fuse(None)
                elif rack.wild and not reload_preset:
                    mutate = True
                elif renderer.layer is not None and renderer.layer.preset.id == key:
                    renderer.fuse(None)
            cycle_start = now
            scene_beats = 0

        if rack.wild and not auto and key is None and phrase_auto_due(timing, beat, age, scene_beats):
            # Holding a scene: keep evolving its treatment on the phrases instead.
            mutate = True
            cycle_start, scene_beats = now, 0
        if mutate:
            if rack.mutate(gentle):
                fuse(None, float(rng.random()))
            else:
                renderer.fuse(None)
        levels, ages = powers.update(dt, beat, bpm or 0., phases(timing)[1], timing.phrase_confidence if bpm else 0.,
                                     max(bands) > .022, gentle)
        renderer.rack = rack.update(dt, renderer.layer is not None)
        renderer.quality = quality.update(dt)

        scene_age = now - scene_start
        mix = min(1., scene_age / blend_duration) if blend_duration else 1.
        mix = mix * mix * (3 - 2 * mix)

        hud = None
        if show_hud:
            status = f"{bpm:.0f} BPM" if bpm is not None else (
                "Finding pulse" if max(bands) > .022 else "Waiting for audio")
            cycle = "Auto" if auto else "Hold"
            if bpm is not None:
                status += f"  |  Bar {timing.bar_beat + 1}/{timing.meter}"
                if phrase_known(timing):
                    status += f"  |  Phrase in {timing.phrase_length - timing.phrase_beat}"
                else:
                    status += "  |  Learning phrases"
            unit = " (phrase)" if arm_unit == "phrase" and deck.armed else ""
            cue = (f"  |  {'Armed' if deck.armed else 'Cue'}{unit}: {catalog[deck.queued].title}"
                   if deck.queued else "")
            mode = " / Gentle" if gentle else ""
            label = catalog[renderer.active].knobs[knob]
            hud = f"{renderer.name}  |  {status}  |  {cycle}{mode}  |  {label} {knobs[knob]:.2f}{cue}"
            hud += f"  |  Mix {renderer.transitions.style.title()}"
            if renderer.status:
                hud += f"  |  {renderer.status}"
            hud += "\n" + "   ".join(f"[{i + 5}] {label}" for i, label in enumerate(renderer.abilities))
            hud += "   Auto" if powers.auto else "   Manual"
            effects = rack.describe(renderer.layer.preset.title if renderer.layer else None)
            hud += f"  |  {effects}" if effects else ""
            if quality.scale < 1.:
                hud += f"  |  Resolution {quality.scale:.0%}"
        elif notice and not args.clean:
            hud = notice

        move = [0., 0., 0.]
        if camera.free and not gallery.open:
            pressed = pg.key.get_pressed()
            for flight_key, direction in FLIGHT.items():
                if pressed[flight_key]:
                    move = [m + d for m, d in zip(move, direction)]
            if pressed[pg.K_LSHIFT] or pressed[pg.K_RSHIFT]:
                move = [m * 3 for m in move]

        width, height = pg.display.get_window_size()
        if width > 0 and height > 0:
            renderer.resize(width, height)
            bar_phase, phrase_phase = phases(timing)
            render_frame = RenderFrame(
                renderer.size, animation_time, dt, scene_age, bands,
                0. if gentle else pulse, 0. if gentle else transient, bpm or 0.,
                frame.phase if bpm is not None else 0., beat, onset, gentle, seed,
                tuple(knobs), False, bar_phase, phrase_phase,
                timing.phrase_confidence if bpm is not None else 0., camera.control(move, look),
                powers=levels, power_age=ages)
            render_frame = groove.apply(render_frame, timing, decay)
            audio = tracker.audio_texture(AUDIO_WIDTH, decay)
            previous = renderer.active
            renderer.draw(render_frame, audio, None if show_help or gallery.open else hud, mix, blackout)
            if gallery.open and not blackout:
                renderer.draw_gallery(gallery)
            elif show_help and not blackout:
                renderer.draw_help()
            elif monitor and not blackout:
                renderer.draw_monitor(timing)
            if previous != renderer.active:
                cycle_start = scene_start = now
                scene_beats = 0
            pg.display.flip()
        clock.tick(60)


def main():
    args = parse_args()
    source = None
    midi_initialized = False
    try:
        if args.list_midi or args.midi is not None:
            midi_module.init()
            midi_initialized = True
        if args.list_midi:
            for index in range(midi_module.get_count()):
                _, name, is_input, _, _ = midi_module.get_device_info(index)
                if is_input:
                    print(f"{index}: {name.decode(errors='replace')}")
            return 0
        if args.new_preset:
            root = args.preset_dir[0] if args.preset_dir else Path("my-presets")
            folder = scaffold(root, args.new_preset, args.kind)
            trust = " --allow-python-presets" if args.kind == "python" else ""
            print(f"Created {folder.resolve()}\nRun it (edits reload on save):\n"
                  f'  .\\.venv\\Scripts\\python main.py --demo --windowed --hold --preset-dir "{root}"'
                  f" --preset {args.new_preset}{trust}")
            return 0
        catalog = discover(args.preset_dir, args.allow_python_presets)
        if args.list_presets:
            for preset in catalog.values():
                print(f"{preset.id:24s} {preset.kind:8s} {preset.title}")
            return 0
        if args.preset not in catalog:
            raise ValueError(f"Unknown preset {args.preset!r}. Use --list-presets.")
        if not args.demo and sys.platform != "win32":
            raise RuntimeError("System audio requires Windows WASAPI. Try --demo on this platform.")
        if args.audio_pid:
            source = AppAudio(args.audio_pid)
        else:
            source = Demo() if args.demo else Loopback()
        print(f"Audio source: {source.name}", flush=True)
        midi_context = closing(midi_module.Input(args.midi)) if args.midi is not None else nullcontext()
        with midi_context as midi:
            run(args, source, catalog, midi)
    except (ImportError, OSError, RuntimeError, ValueError, pg.error, moderngl.Error,
            midi_module.MidiException) as exc:
        print(f"Prism Pulse could not continue: {exc}", file=sys.stderr)
        return 1
    finally:
        try:
            if source is not None:
                source.close()
        finally:
            if midi_initialized:
                midi_module.quit()
            pg.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
