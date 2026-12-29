"""WASAPI loopback and a synthetic source for testing without desktop audio."""

from collections import deque
from time import perf_counter

import numpy as np


class Loopback:
    def __init__(self):
        import pyaudiowpatch as pa

        self.pending = deque(maxlen=32)
        self.sequence = self.consumed = 0
        self.last_time = None
        self.audio = pa.PyAudio()
        try:
            device = self.audio.get_default_wasapi_loopback()
            self.name = device["name"]
            self.rate = int(device["defaultSampleRate"])
            self.channels = device["maxInputChannels"]

            def receive(data, frames, timing, status):
                self.sequence += 1
                self.pending.append((self.sequence, perf_counter(), data, status))
                return None, pa.paContinue

            self.stream = self.audio.open(format=pa.paFloat32, channels=self.channels,
                                          rate=self.rate, input=True,
                                          input_device_index=device["index"],
                                          frames_per_buffer=1024, stream_callback=receive)
        except BaseException:
            self.audio.terminate()
            raise

    def read(self):
        if not self.stream.is_active():
            raise RuntimeError("WASAPI capture stopped. Restart after selecting an output device.")
        chunks, dropped = [], False
        for _ in range(len(self.pending)):
            sequence, stamp, data, status = self.pending.popleft()
            if status or sequence != self.consumed + 1 or (
                    self.last_time is not None and stamp - self.last_time > .3):
                dropped = True
                chunks.clear()
            self.consumed, self.last_time = sequence, stamp
            if data:
                chunks.append(np.frombuffer(data, dtype=np.float32).reshape(-1, self.channels))
        pcm = np.concatenate(chunks) if chunks else np.empty((0, self.channels), dtype=np.float32)
        return pcm, dropped

    def close(self):
        try:
            self.stream.close()
        finally:
            self.audio.terminate()


class AppAudio:
    """Listen to an application's playback independently of the speaker mix."""
    rate = 48000
    channels = 2

    def __init__(self, pid):
        try:
            from proctap import ProcessAudioCapture
        except ImportError as exc:
            raise RuntimeError("For --audio-pid install proc-tap==1.1.1 in the project environment.") from exc
        self.name = f"Application audio (PID {pid})"
        self.stream = ProcessAudioCapture(pid)
        self.stream.start()

    def read(self):
        chunks = []
        while data := self.stream.read(timeout=0):
            chunks.append(data)
        pcm = np.frombuffer(b"".join(chunks), dtype=np.float32).reshape(-1, self.channels)
        limit = self.rate // 4
        return pcm[-limit:], len(pcm) > limit

    def close(self):
        self.stream.close()


class Demo:
    name = "Silent demo / 124 BPM, 8-bar phrases"
    rate = 48000
    channels = 1

    def __init__(self):
        self.start = perf_counter()
        self.sample = 0

    def read(self):
        end = int((perf_counter() - self.start) * self.rate)
        start = max(self.sample, end - self.rate // 4)
        t = np.arange(start, end) / self.rate
        dropped = start != self.sample
        self.sample = end
        return song_signal(t, pickup=4).astype(np.float32), dropped

    def close(self):
        pass


def demo_signal(t, bpm=124):
    beat = 60 / bpm
    p = t % beat
    eighth = t % (beat / 2)
    kick = .7 * np.exp(-21 * p) * np.sin(2 * np.pi * (52 * p + 2 * (1 - np.exp(-20 * p))))
    hat = .065 * np.exp(-100 * eighth) * np.sin(2 * np.pi * 6253 * eighth)
    note = np.take([110, 130.81, 164.81, 98], (t / beat / 2).astype(int) % 4)
    bass = .085 * np.exp(-4 * eighth) * np.sin(2 * np.pi * note * eighth)
    return kick + hat + bass


def song_signal(t, bpm=124, pickup=0, phrase=32):
    """A four-on-the-floor track whose arrangement changes every `phrase` beats.

    The first change happens `pickup` beats in. Downbeats get a heavier kick.
    """
    beat = 60 / bpm
    number = np.floor(t / beat).astype(int)
    p = t % beat
    eighth = t % (beat / 2)
    section = np.floor((number - pickup) / phrase).astype(int) % 4
    downbeat = (number - pickup) % 4 == 0
    kick = (.62 + .25 * downbeat) * np.exp(-21 * p) * np.sin(2 * np.pi * (52 * p + 2 * (1 - np.exp(-20 * p))))
    noise = np.sin(np.round(t * 48000) * 12.9898) * 43758.5453 % 1 - .5
    offbeat = (t % beat) >= beat / 2
    hats = np.where(offbeat, .16 * np.exp(-60 * eighth) * noise, 0.)
    root = np.take([55, 65.41, 49, 73.42], (number // 8) % 4)
    bass = .11 * np.exp(-3 * eighth) * np.sin(2 * np.pi * root * t)
    chord = sum(np.sign(np.sin(2 * np.pi * root * k * t)) for k in (8, 10, 12)) * .02 * np.exp(-6 * eighth)
    ride = .07 * noise * np.exp(-25 * (t % (beat / 4)))
    return (kick
            + np.where(section >= 1, hats, 0.)
            + np.where(section != 2, bass, 0.)
            + np.where(section == 2, chord, 0.)
            + np.where(section == 3, ride, 0.))
