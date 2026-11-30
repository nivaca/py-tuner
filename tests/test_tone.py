"""El tono de referencia: suena a la frecuencia pedida, sin chasquidos, sin pasarse del volumen."""

from __future__ import annotations

import numpy as np
import pytest

from py_tuner import tone
from py_tuner.pitch import Detector


def test_the_tone_has_the_pitch_asked():
    x = tone.pluck(82.407, seconds=1.5)
    assert x.dtype == np.float32 and len(x) == int(1.5 * tone.RATE)
    e = Detector(rate=tone.RATE).analyze(x[: tone.RATE])
    assert abs(1200 * np.log2(e.frequency / 82.407)) < 0.05


def test_the_tone_starts_and_ends_softly():
    x = tone.pluck(440.0, seconds=1.0, volume=0.3)
    assert np.max(np.abs(x)) == pytest.approx(0.3, rel=1e-3)
    assert abs(x[0]) < 1e-6 and abs(x[-1]) < 1e-6


def test_the_fork_has_the_pitch_asked():
    fork = tone.Fork()
    fork._target = 1.0  # (suena sin abrir la salida)
    fork.frequency = 41.203
    x = np.concatenate([fork.render(1024) for _ in range(60)])
    e = Detector(rate=tone.RATE).analyze(x[-tone.RATE:])
    assert abs(1200 * np.log2(e.frequency / 41.203)) < 0.05
    assert np.max(np.abs(x)) <= tone.FORK_VOLUME + 1e-6


def test_the_fork_changes_note_without_a_click():
    fork = tone.Fork()
    fork._target = 1.0
    a = np.concatenate([fork.render(512) for _ in range(20)])
    fork.frequency = 466.16
    b = fork.render(512)
    # de una muestra a la siguiente, el salto no pasa del de la onda misma
    steps = np.abs(np.diff(np.concatenate([a, b])))
    assert np.max(steps[len(a) - 4:len(a) + 4]) <= np.max(steps[:len(a) - 4]) * 1.2


def test_the_fork_fades_in_and_out():
    fork = tone.Fork()
    fork._target = 1.0
    x = fork.render(int(tone.FORK_FADE * tone.RATE) * 2)
    assert abs(x[0]) < 0.01 and fork._gain == 1.0
    fork._target = 0.0
    y = fork.render(int(tone.FORK_FADE * tone.RATE) * 2)
    assert fork._gain == 0.0 and np.all(y[-10:] == 0) and not fork.playing


def test_the_fork_steps_within_its_range():
    assert tone.step(69, 1) == 70 and tone.step(69, -12) == 57
    assert tone.step(tone.FORK_LOW, -1) == tone.FORK_LOW and tone.step(tone.FORK_HIGH, 3) == tone.FORK_HIGH


def test_the_note_of_the_tone():
    from py_tuner.settings import Settings
    from py_tuner.tuner import Reading, Tuner

    s = Settings(instrument="double-bass", string=0)
    tuner = Tuner(s, 48000)
    assert tone.target_midi(s, tuner) == tuner.string_midis[0]
    free = Settings()
    shown = Reading(frequency=82.5, target_midi=52, target_frequency=82.41)
    assert tone.target_midi(free, Tuner(free, 48000), shown) == 52
    assert tone.target_midi(free, Tuner(free, 48000)) == 69


def test_the_fork_note_as_written():
    assert tone.written(69) == (9, 4) and tone.written(28) == (4, 1)
    # un instrumento en si bemol: lo que suena como La 4 se escribe Si 4
    assert tone.written(69, 2) == (11, 4) and tone.sounding(11, 4, 2) == 69
    assert tone.sounding(0, 0) == tone.FORK_LOW and tone.sounding(11, 8) == tone.FORK_HIGH
