"""El tono de referencia y el diapasón: una nota que suena por la salida de sonido, para afinar de oído.

Como la orden que da un tono de pianito (Axel Stevens). El tono no es un seno puro sino una cuerda pulsada
sintética, unos pocos armónicos que se apagan, que se compara mejor de oído con un instrumento de cuerda. Suena
a la frecuencia exacta del objetivo: el La de referencia, la desviación propia de la nota y, con cejilla, la
cuerda pisada.

El diapasón es un tono que no se apaga: suena hasta que se detiene, y su nota puede cambiarse mientras suena
(un semitono arriba o abajo, otra cuerda, otro La) sin cortarse. Casi un seno, con dos armónicos débiles que
dejan oír las notas graves en un altavoz pequeño.
"""

from __future__ import annotations

import numpy as np

RATE = 48000
# La subida y la bajada del principio y el final (segundos), para que no chasquee
FADE = 0.005
# El diapasón: la fuerza de sus armónicos 1, 2 y 3, su volumen, y su subida y bajada (segundos)
FORK_PARTIALS = (1.0, 0.3, 0.12)
FORK_VOLUME = 0.25
FORK_FADE = 0.03
# Las notas que puede dar el diapasón (MIDI): de C1 a C8
FORK_LOW = 24
FORK_HIGH = 108


def pluck(frequency: float, seconds: float = 3.0, rate: int = RATE, volume: float = 0.3) -> np.ndarray:
    """A plucked-string tone of FREQUENCY Hz, SECONDS long, at most VOLUME (0..1), as float32 samples."""
    t = np.arange(int(seconds * rate)) / rate
    x = np.zeros_like(t)
    for n in range(1, 9):
        fn = n * frequency
        if fn > 0.45 * rate:
            break
        # los armónicos altos, más débiles y más breves
        x += (1 / n) * np.exp(-(0.6 + 0.4 * n) * t) * np.sin(2 * np.pi * fn * t)
    edge = int(FADE * rate)
    if edge and len(x) > 2 * edge:
        ramp = np.linspace(0.0, 1.0, edge)
        x[:edge] *= ramp
        x[-edge:] *= ramp[::-1]
    peak = np.max(np.abs(x))
    return (volume * x / peak if peak > 0 else x).astype(np.float32)


def play(frequency: float, seconds: float = 3.0, wait: bool = False) -> None:
    """Plays the tone through the default output (sounddevice, with the package's PortAudio if it has one); WAIT
    for it to end, or return at once. Raises the error of sounddevice if there is no output."""
    from .audio import sounddevice

    sd = sounddevice()
    sd.play(pluck(frequency, seconds), RATE)
    if wait:
        sd.wait()


def stop() -> None:
    """Stops a tone that is playing."""
    from .audio import sounddevice

    try:
        sounddevice().stop()
    except Exception:  # noqa: BLE001 (sin salida, no hay nada que parar)
        pass


def target_midi(s, tuner, reading=None) -> int:
    """The note of the tone or the fork: the locked string, or else the note READING shows, or else A4."""
    if s.string is not None and tuner.string_midis and s.string < len(tuner.string_midis):
        return tuner.string_midis[s.string]
    if reading is not None and reading.active:
        return reading.target_midi
    return 69


class Fork:
    """A tuning fork: a tone that sounds until it is stopped, whose frequency can change while it sounds.

    render() makes the next samples (the phase goes on from one call to the next, so a change of note does not
    click); start() and stop() play it through the default output with sounddevice.
    """

    def __init__(self, rate: int = RATE, volume: float = FORK_VOLUME) -> None:
        self.rate = rate
        self.volume = volume
        self.frequency = 440.0
        self._phase = 0.0  # en ciclos
        self._gain = 0.0  # la envolvente, de 0 a 1
        self._target = 0.0  # adonde va la envolvente: 1 sonando, 0 apagándose
        self._stream = None
        norm = sum(FORK_PARTIALS)
        self._weights = [w / norm for w in FORK_PARTIALS]

    @property
    def playing(self) -> bool:
        return self._target > 0

    def render(self, frames: int) -> np.ndarray:
        """The next FRAMES samples, as float32."""
        n = np.arange(1, frames + 1)
        phase = self._phase + n * (self.frequency / self.rate)
        x = np.zeros(frames)
        for k, w in enumerate(self._weights, start=1):
            # (los armónicos que pasarían de la mitad de la frecuencia de muestreo no suenan)
            if k * self.frequency < 0.45 * self.rate:
                x += w * np.sin(2 * np.pi * k * phase)
        self._phase = float(phase[-1] % 1.0)
        # la envolvente sube o baja en línea recta, FORK_FADE de punta a punta
        step = 1.0 / max(1, int(FORK_FADE * self.rate))
        if self._target > self._gain:
            gain = np.minimum(self._target, self._gain + step * n)
        else:
            gain = np.maximum(self._target, self._gain - step * n)
        self._gain = float(gain[-1])
        return (self.volume * gain * x).astype(np.float32)

    def _callback(self, outdata, frames, time, status) -> None:
        outdata[:, 0] = self.render(frames)

    def start(self, frequency: float) -> None:
        """Starts sounding FREQUENCY (or moves to it, if it already sounds). Raises the error of sounddevice if
        there is no output."""
        self.frequency = frequency
        self._target = 1.0
        if self._stream is None:
            from .audio import sounddevice

            stream = sounddevice().OutputStream(samplerate=self.rate, channels=1, dtype="float32",
                                                callback=self._callback)
            stream.start()
            self._stream = stream

    def stop(self) -> None:
        """Fades the fork out and closes the output."""
        self._target = 0.0
        stream, self._stream = self._stream, None
        if stream is not None:
            import time as clock

            # se deja sonar la bajada, para que no chasquee
            clock.sleep(FORK_FADE + 0.02)
            try:
                stream.stop()
                stream.close()
            except Exception:  # noqa: BLE001 (la salida ya pudo desaparecer)
                pass


def step(midi: int, semitones: int) -> int:
    """MIDI moved SEMITONES, within the notes of the fork."""
    return min(FORK_HIGH, max(FORK_LOW, midi + semitones))


def written(midi: int, transpose: int = 0) -> tuple[int, int]:
    """(pitch class, octave) of MIDI as its name is written, moved TRANSPOSE semitones as the names shown are."""
    w = midi + transpose
    return w % 12, w // 12 - 1


def sounding(pitch_class: int, octave: int, transpose: int = 0) -> int:
    """The note (MIDI) that sounds for the name PITCH_CLASS in OCTAVE, within the notes of the fork."""
    return step(12 * (octave + 1) + pitch_class - transpose, 0)
