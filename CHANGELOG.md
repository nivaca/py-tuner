# Changelog

All notable changes to py-tuner. The releases, with the RPM, the AppImage,
the wheel and the source, are on
[GitHub](https://github.com/nivaca/py-tuner/releases).

## 0.7.1 — 2026-12-17

The AppImage opens on a new Ubuntu.

- **The AppImage opens its window on systems without the X11 libraries
  that Qt 6.5 and later needs**: on a new Ubuntu 22.04, which has no
  `libxcb-cursor`, `libxkbcommon-x11` and six others, it ended with "no Qt
  platform plugin could be initialized". It now carries them, from Debian
  10, in `opt/x11-libs/`, pinned by their SHA256 sums and with their
  copyright notices, and `packaging/appimage/x11_libs.py`, at the end of
  its Python's `sitecustomize.py`, loads each one only when the system
  lacks it (libxkbcommon and its x11 library together).
  `docs/THIRD-PARTY.md` credits them.
- The Zenodo deposit holds the source of the tag as a `.zip`
  (`py-tuner-VERSION-source.zip`, made by `git archive`, manuals included),
  with its signature, a signed `SHA256SUMS` and the public key; before, it
  was a `.tar.gz`. `tools/zenodo.py` still takes a deposit with a `.tar.gz`,
  as older drafts have.
- The release script (`tools/release.py`) makes the tag with
  nicolasvaughan@proton.me, the address of the signing key, as the
  tagger's, so that GitHub shows the tag as verified; the commits keep
  their own address.

## 0.7.0 — 2026-12-08

A steadier reading, and a fading note read for longer.

- A steadier and more precise reading on real strings. The fundamental of
  a real string often wavers by a few cents (its two planes of vibration
  beat), while its upper partials hold still; and fitted in a single
  frame, the pitch and the inharmonicity trade off one against the other.
  py-tuner now learns, over the frames of the note sounding, the string's
  inharmonicity and how steady each of its partials is, and trusts the
  steady ones more. On real guitar recordings the reading moves 40 % less
  from one frame to the next, with no more false notes.
- A fading note is read for longer. The fixed level under which sounds are
  ignored is now -80 dBFS (it was -60), and a sound must stand 6 dB over
  the room's learned noise (it was 10). That margin is a new setting,
  "Over the noise" in the window and `--noise-margin` on the command
  line. A settings file that still has the old -60, which came with the
  program, takes the new level. A pluck must now pass the same gate, so a
  bump in the room's noise is not taken for one.

## 0.6.2 — 2026-12-01

- Spanish: «línea de comandos», not «línea de órdenes», for the command
  line, in the interface and the documentation.
- Releases are published on GitHub only; the Codeberg repository is no
  longer kept up to date.

## 0.6.1 — 2026-11-29

- The button of the reference tone shows a quarter note instead of a
  loudspeaker.

## 0.6.0 — 2026-11-29

A tuning fork.

- A tuning fork, a note that sounds until it is stopped: the tuning-fork
  button in the window, with a row to choose its note (A, A♯, B...) and
  its octave, or move it a semitone with ♭ and ♯; `k` in the terminal
  (`[` and `]` move it a semitone, `{` and `}` an octave); and `py-tuner fork` on the command line,
  which sounds until Ctrl+C. It starts on the note of the reference tone
  (the locked string, or the note shown, or A4), follows another string
  locked, the reference A, the offsets and the capo without a break in the
  sound, and has two weak harmonics, so that the low strings of a double
  bass are heard through a small loudspeaker.
- The buttons of the tone, the fork and the settings are icons: a
  loudspeaker, a tuning fork and a gear.
- The README lists the `r` key of the terminal (the response).

## 0.5.0 — 2026-11-28

Low notes through a weak microphone.

- Low notes heard through a microphone that cuts the low end, as a
  phone's or a laptop's does, such as the low E of a bass, are read at
  once after the pluck and are no longer lost while they fade. The
  fundamental of such a string comes weak, and its sharp upper partials
  made the sound look less periodic than it is: the clarity is now also
  judged on the lower partials of the pitch found. The level that the
  noise gate compares is measured only in the band of the notes, where
  the room's noise is lower. On a synthetic bass E1 through a high-pass
  at 200 Hz, with noise 20 dB down, the first reading came after 0.1 s
  instead of 0.6, and the note was shown 98 % of the time instead of
  64 %. On the real guitar recordings nothing got worse.
- The level bar shows that level in the band of the notes, which in a
  noisy room is some decibels under the former one.

## 0.4.0 — 2026-11-27

A steady response for the double bass.

- A steady response for the double bass (`--response steady`, `r` in the
  terminal, Response in the settings): the first half second of each
  pluck is left out while the note stays shown, the reading averages at
  least 1.5 s, the needle moves more slowly, and with an instrument's
  strings the faint tail is still read. On synthetic double bass strings
  the reading moved 2 cents within a pluck instead of 11, and 1.2 instead
  of 3.5 on a bowed note. The normal response is unchanged.

## 0.3.0 — 2026-11-27

The room's noise, a spectrum, and a finer needle.

- The window no longer crashes as it closes (SIGBUS or SIGABRT at exit):
  it is deleted while Qt is still whole.
- The noise of the room, learned while nothing plays: what doesn't stand
  10 dB over it is ignored (it can be turned off). On the guitar
  recordings, no false note left in guitar mode.
- The spectrum, with its clearest peaks named and the harmonics of the note
  sought marked, in the window and in the terminal (`f`).
- A fine scale for the needle, where the last 5 cents take half of each
  side (`--needle fine`, `g` in the terminal).

## 0.2.0 — 2026-11-27

The right note on real strings, and a real strobe.

- Fewer wrong notes on real strings: an octave and twelfth decision by the
  harmonics of each candidate, a new note without a pluck waits (longer if
  it is a harmonic or an undertone of the note sounding), and with strings
  the search stays near them. On eleven guitar recordings, one false note
  where there were fifteen. The note or string held is kept until 10 cents
  past halfway to the next.
- A real strobe: each band follows the phase of a partial, in vernier mode
  (the clearest partial at three speeds) or harmonics mode (partials 1, 2
  and 3), and fades when the partial is lost in the noise.
- The history of the deviation, in the window and the terminal.
- Note offsets, the names transposed, a capo, and a reference tone
  (`py-tuner tone`, the Tone button, `p` in the terminal).
- Credits to the tuners these ideas come from: Strobie, Entropy Piano
  Tuner, Tuneo and pianito (docs/THIRD-PARTY.md).
- `--once` waits for a reading of at least 0.3 seconds of sound before it
  takes it as steady (with one or two frames, a wrong one could pass, as on
  a slow machine), and a frame shorter than the analysis needs, or whose
  harmonics disagree with its period, gives no reading instead of a poor
  one.
- Pictures of the terminal interface and of the command line, in the
  READMEs and the manuals (tools/terminal_images.py).

## 0.1.0 — 2026-11-27

The first version.

- A tuner for guitar, bass, double bass and violin, with their usual
  tunings and others, and a chromatic mode; tunings of one's own in the
  settings.
- The pitch from all the harmonics of the string, with their
  inharmonicity: within a few hundredths of a cent on a steady string.
- A reference A from 380 to 480 Hz, in tenths of a hertz.
- A needle and a strobe, in a window (PySide6), in a full-screen terminal
  (curses) and on the command line, which also measures a WAV recording
  note by note.
- Note names in English, Latin or German, with sharps, flats or both
  (F♯/G♭); the interface in English or Spanish.
