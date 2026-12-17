How py-tuner was made
=====================

py-tuner is a tuner for guitar, bass, double bass and violin, with a
chromatic mode for any other instrument.  Nicolas Vaughan made it in
November 2026.  Its starting point was the study of FMIT (Free Music
Instrument Tuner), the C++ and Qt tuner that Gilles Degottex wrote from
2004; nothing of its code was copied, but reading it showed what a tuner
needs and where its precision is lost.  Here I explain how it was made, in
eleven stages.

py-tuner is free software, under the GNU General Public License, version 3
or later.  It uses numpy (BSD licence) for the analysis, sounddevice (MIT
licence) with PortAudio (an MIT-style licence) for the sound card, and
PySide6, the Qt bindings for Python, under the GNU Lesser General Public
License, version 3, for the window; the terminal interface uses Python's
curses module and ncurses (an MIT-style licence), and Python itself is
under the Python Software Foundation License.

Nicolas Vaughan is Associate Professor of Literature at the School of Arts
and Humanities of the Universidad de los Andes, Bogotá, Colombia.

1. Reading FMIT
---------------

FMIT finds the fundamental in three steps.  A Fourier transform of a Hann
window gives the strongest peak of the spectrum, and a second transform of
the magnitudes (a "comb") decides which harmonic that peak is, so that the
fundamental is the peak divided by its number.  Then the result is refined,
either by averaging f_n/n over the first harmonics or by measuring the
distance between zero crossings of the wave.  Finally a "quantizer" keeps
the estimates of the last 125 ms, groups them by the nearest note and shows
the mean of the largest group, in hertz.

Each of these steps leaves something on the table.  The average of f_n/n
gives a weak, noisy eighth harmonic the same weight as the fundamental,
and it ignores that a real string is inharmonic: its partials are at
n·f0·√(1+B·n²), so the upper ones are sharp, and on a guitar's sixth string
the eighth partial is already several cents above eight times the
fundamental.  The average comes out sharp.  Zero crossings are easily
displaced by strong harmonics and by noise.  And the averaging was done in
hertz, with no rejection of single wrong values.  There was also no test
that measured the error against a known frequency, which is the only way to
say that a tuner is accurate.

I decided to keep the general shape (a coarse estimate that cannot be
wrong by an octave, followed by a fine one) and to change each part, and to
measure everything against synthetic strings of known pitch from the
beginning.  Of what FMIT offers, I left out the historical temperaments
and the Scala scales: the instruments in question are tuned in equal
temperament, and what a player of them needs to change is the reference A.

2. The pitch engine
-------------------

The coarse step is McLeod's method: the normalized square difference
function of the signal, computed with the Fourier transform, whose first
high peak (not the highest one) is the period.  Taking the first peak whose
height reaches nine tenths of the highest avoids picking twice the period,
and the height itself says how periodic the sound is, which serves to
reject noise.

The fine step works on a longer frame, sixteen periods of the note found,
with a four-term Blackman-Harris window, whose side lobes are 92 dB down,
so a neighbouring harmonic hardly moves the peak of another.  Instead of
interpolating between the bins of a Fourier transform, which has a bias of
its own, each harmonic is located at the exact maximum of the transform of
the windowed frame, evaluated at any frequency: Newton's method on
|X(f)|², with the first and second derivatives computed in the same pass,
for all the harmonics at once.  The low harmonics are found first; from
them come a first f0 and B, which predict where the upper ones are.  Then
f0 and B are fitted by weighted least squares, with weights (n·A_n)²,
which follow how the variance of each estimate falls, and the reading is
the first partial, f0·√(1+B).

Three problems appeared when I measured it.  The first version of the fit
used the approximation √(1+B·n²) ≈ 1 + B·n²/2, and with a very inharmonic
string (B = 5·10⁻⁴) it left a bias of a tenth of a cent; written as
(f_n/n)² = f0² + f0²·B·n², the model is exactly linear, and the bias went
away.  The second: with noise only 20 dB below the signal, the upper
harmonics were buried, Newton's method found peaks of noise there, and
their large weights pulled the fit; the median of the spectrum gives the
level of the noise, and a peak that does not rise 12 dB above it is now
left out.  The third was speed: building the matrix of complex exponentials
took 65 ms per frame for the low strings of a bass.  Built as the product
of a coarse grid and a fine one, the same matrix takes about a ninth of the
time, with errors near 10⁻¹³, and a frame of a low string now takes around
10 ms.

With synthetic strings at 40 dB of signal to noise, from B0 of a
five-string bass to E5 of the violin, single frames fall within a few
hundredths of a cent; with a fundamental at 2% of its normal level, or
with none at all, the harmonics are enough.  At 20 dB the frames scatter
by a tenth or two of a cent, but their mean has no bias.

3. Notes, instruments and the reference A
-----------------------------------------

A note is its MIDI number, and from it come its frequency, for any
reference A between 380 and 480 Hz (in tenths of a hertz), and its name,
in English, Latin (Do, Re, Mi) or German (with H and B), with sharps or
flats and the scientific octave.  Each instrument has its usual tuning and
some others: on the guitar, Drop D, DADGAD and the open tunings; on the
bass, the five- and six-string ones; on the double bass, the orchestral and
the solo tunings and the low B and low C extensions; on the violin, two
scordature.  The user can add more in the settings.  The instrument also
fixes the range where the fundamental is searched for, a little beyond its
lowest string, so that a very slack string is still found.

4. A steady reading
-------------------

A single frame has its noise, and a tuner must not tremble.  The reading
shown is the trimmed mean (the central half) of the last half second of
estimates, measured in cents: it resists an isolated wrong value and at
the same time is more precise than any single frame.  A jump of more than a
third of a semitone that repeats is a new note and empties the history; a
jump that does not repeat is discarded.  After 0.4 s without pitch the note
goes off.  The string compared against is the nearest one of the tuning,
unless the user locks one.

5. Three interfaces
-------------------

The analysis runs in a thread of its own, forty times a second, over a
ring buffer that the sound card (or a WAV file played at the pace of the
clock) keeps filling, and the three interfaces only read its last result.

The command line writes the reading in one line that rewrites itself; with
`--once` it waits for the first steady reading, prints it and exits; and
with a WAV file it analyses the whole recording and prints one line for
each note in it.  The terminal interface, with curses, shows the note in
big letters of its own font, a text needle, a strobe of three bands and the
strings, and the keys change the reference A, the instrument and the rest.
Here the arrow keys did not work in the first test: I had given the Escape
key the function of quitting, and curses, receiving an arrow sequence it
did not expect, passed on the Escape alone.  Now only `q` quits.  The
window, with PySide6, has a needle with a green zone for the tolerance, a
strobe of three bands that move at one, two and four times the speed of
the deviation, and a button for each string.  Every change in the window or
in the terminal is saved in the settings at once.

6. In Spanish, and packaged
---------------------------

My other programs speak English and Spanish, and this one had to as well.
Every text of the interface goes through one function, `tr()`, which looks
it up in `locale/es.xml`, as in py-slowdown; a test checks that every text
of the program is in that file, and nothing else.  The language follows
the system's unless the settings say otherwise, and in Spanish the numbers
take a decimal comma, in the window, the terminal and the command line
alike.  The notes can now also be written with both accidentals at once
(F♯/G♭), and the program starts in chromatic mode, which serves any
instrument, until another is chosen.

Then came what all my programs have: an icon, drawn as an SVG and turned
into every size by Inkscape; a menu entry and the AppStream metadata;
manual pages in both languages, made from the program's own help, so that
they cannot say anything it does not; user manuals in LaTeX, in both
languages, with pictures of the window drawn by a script from fixed
readings; an RPM, built and tested with Fedora's own packages and signed,
for Copr; and an AppImage with its own Python.  The AppImage needed one
thing more.  sounddevice, on Linux, does not bring PortAudio, and Fedora's
needs a glibc too new for older systems; so PortAudio is compiled for
glibc 2.28 with zig's compiler, from its source checked by its SHA-256,
and `audio.py` points sounddevice at the copy inside the package when there
is one.  Every file of a release is signed with my key, and each signature
is checked with only the published public key before anything is
published.

7. Lessons from other tuners
----------------------------

After the first release I read four other free tuners: Tuneo, by Braulio
Ríos, a phone app for the guitar; Strobie, by Davorin Šego, a strobe tuner;
pianito, by Axel Stevens, a piano tuner for the terminal; and Entropy Piano
Tuner, by Haye Hinrichsen and Christoph Wick.  Their sources were read, not
copied, and each is credited in [THIRD-PARTY.md](THIRD-PARTY.md) for what it
taught.

The most useful thing in Tuneo was not its code but eleven recordings of
guitar strings, from a phone.  py-tuner had only been measured on synthetic
strings, and those recordings showed what the synthetic ones never did:
notes that were not there, an octave or a twelfth under the real one (the
period shared by two partials of strings ringing in sympathy, or the thump
of the pluck), and octave errors upwards on steel strings whose fundamental
the phone hardly picked up.  To measure them I wrote `tools/evaluate.py`.
It counts the notes that are more than 120 cents from any string the file
should hold, and it borrows a trick from Strobie: the same recording,
declared at another sample rate, sounds as many cents higher or lower as
one wants, so the readings of the shifted copy must move by exactly that
much, and what does not is error, without knowing how the guitar was tuned.
In guitar mode py-tuner 0.1.0 heard 15 false notes, 9.1 seconds of them; in
chromatic mode, 26.

Four changes brought them to one (0.4 s) and two (0.7 s).  An octave
decision scores the candidates around the coarse pitch (a third, a half,
the pitch itself, twice and three times it) by how far their harmonics stand
over the spectrum's local background, as Strobie's harmonic stack does,
less what stands at their half-harmonics, as the negative weights of Entropy
Piano Tuner's key recognizer; a candidate above the period is only taken if
the sound also repeats at its lag.  The note sounding is preferred while it
decays, as Tuneo narrows its search.  A new note without a pluck must hold
for 0.3 s, or 0.6 s if it is a harmonic or an undertone of the note sounding
or of one that has just ended; a pluck is the level rising 1.5 times over
its envelope, as in Strobie.  And with an instrument's strings the search
goes only from a fourth below the lowest to a fifth above the highest, as
pianito and Tuneo clamp it.  The first version of the octave decision made
things worse in one way: it flipped between candidates in the tails, and the
shifted copies disagreed three times as often; the periodicity check and the
continuity put that right, and in the end 95% of the shifted readings agree
within 0.23 cents.

The strobe became a real one.  Each band demodulates the sound at a partial
of the target, as Entropy Piano Tuner's stroboscope does, and its stripes
move with the phase of that partial, scaled so that a cent is a stripe per
second, and fade when the partial does not stand over the noise between
partials, as in Strobie.  A single average let the neighbouring partials
leak in and the phase trembled by a degree; two averages in cascade made it
steady.  The partials are looked for where the string's measured
inharmonicity puts them, so on a stiff string in tune every band stands
still.  Then came what the others offered and py-tuner lacked: a trace of
the deviation over the last seconds, offsets of a few cents for each note,
the transposition of the names, a capo, and a reference tone that sounds
through the computer, as pianito plays one.

8. Three more ideas
-------------------

Three ideas of the review were left for later, and came after 0.2.0.  The
first is Strobie's noise floor: py-tuner learns the level of the room while
nothing plays, following it when it moves and only creeping up under a
sound, and never during a note, which would otherwise become the
background; a sound must then stand 10 dB over it.  On the guitar
recordings it took away the last false note in guitar mode.  It also ends
sooner the very faint tail of a string that rings into the noise of a
phone's microphone, which is why it can be turned off.  The second is a
spectrum, as Strobie shows one: the sound on a logarithmic axis of
frequency, its clearest peaks named as notes with their cents, and the
harmonics of the note sought marked, in the window and, as a row of bars,
in the terminal.  The third is Tuneo's gauge: a fine scale for the needle,
an arctangent, on which the last five cents take half of each side and the
rest up to fifty the other half.

9. A steady response for the double bass
----------------------------------------

On my own acoustic double bass the reading was never quiet: the needle
wandered some cents while the string sounded.  The detector was not the
cause.  On a synthetic string with the same weak fundamental, the two
slightly different vibrations of a real string beating together, the
other open strings ringing in sympathy and the rumble of a room, each
frame still came within a few hundredths of a cent.  What moves is the
string itself.  A plucked low string is stretched by its own swing, so it
starts sharp, several cents if the pluck is strong, and goes down as it
fades; the bow, too, moves the pitch a little.  The reading followed all
of it faithfully, and the needle with it.

So there is now a setting, the response, normal or steady.  The steady
response leaves out the attack of each pluck, the first half second from
its first onset, and keeps the note that was sounding on the screen
meanwhile.  The onset of py-tuner stays on for about a third of a second
while its envelope catches up, so the attack had to be counted from the
first onset of a run, not from the last one.  The reading then averages
at least a second and a half, and the needle follows it with a lag of
0.3 s instead of 0.06.  With an instrument's strings, the tail of the
note is still read at a lower clarity (0.6 instead of 0.75), as the
other strings ringing with it make the sound less periodic.  In the
chromatic mode it is not: there the search goes below the lowest A, and
the lower clarity let through 24.5 Hz, the undertone that D2 and G2 share
(D2/3, G2/4) when both ring.

Two rules were needed for the lower clarity.  The grace that lets a new
string be taken quickly after a pluck now ends as soon as the pluck's own
note is taken; before that, a harmonic of the E string ringing beside an
A (its octave, a fifth above the A) could replace the A just after the
attack.  And a note that rises from silence without a pluck must last 0.3
s, as a jump between notes must; without this, the dying tail of a guitar
D string gave a false note of 0.4 s.

I measured it on sequences of four plucks of each open string, of
different strengths, with a knock at each pluck, the polarisations
beating, the other strings ringing and a room before the first note.
Within each pluck the reading moved 11 cents from end to end with the
normal response and 2 with the steady one, its drift fell from 9 to 1.4
cents per second, and it lasted as long.  On a bowed note it moved 1.2
cents instead of 3.5.  On the eleven guitar recordings the steady
response gave no false note, and its largest error over the shifted
recordings was 1.7 cents, against 4.0 with the normal one.  The normal
response is what it was.

10. Low notes through a weak microphone
--------------------------------------

The Android version of py-tuner, on a phone, read the low E of my bass
guitar badly: late after the pluck, and lost again while the string
still sounded, where other tuners on the same phone kept it.  The fault
was in the analysis, which is the same here, so I made the problem again
on the computer and fixed it in both.  The synthetic recording is a
plucked E1, a little sharp at first, with stiff upper partials that die
first, through the high-pass that a phone's microphone puts under 150 or
200 Hz, and with white noise 20 dB under the note.  py-tuner never chose
a wrong octave on it, but it showed the note only about two thirds of
the time, and the first reading came after more than half a second.

Two stages threw the frames away.  The first was the clarity of the
coarse period.  With the fundamental 20 or 30 dB down, the upper
partials rule the frame; a stiff string puts them sharp, which breaks
the repetition of the waveform, and they are the first to sink into the
noise.  The clarity in the attack was 0.46 to 0.79, under the 0.75 a
frame needs, although the period found was right; low-passed at a few
hundred hertz, the same frames gave 0.94 to 0.99.  The detector now
measures the clarity a second time, on the frame low-passed at twelve
times the pitch found (and never under 200 Hz), and keeps the higher of
the two.  The period, and everything after it, still come from the whole
band.  The new `lowpass` works as `highpass` already did, by its
magnitude in the frequency domain, without any phase shift.

The second stage was the level gate.  The level of a frame was its RMS
over the whole band, and it had to stand 10 dB over the noise learned
from the room; but a low note keeps its sound in a few narrow partials,
and in the whole band its level falls into the noise long before they
do.  The level is now measured only in the band of the notes, up to
twice the highest note searched (and never under 500 Hz), both for the
note and for the floor.

Before choosing, I read how other free tuners treat low notes: Strobie,
Tuner by Michael Moessner, Lingot, aubio, Tartini and Tuneo.  None needs
the fundamental, and none asks for clarity over the whole band: Strobie
low-passes what it detects at 5 kHz, and Lingot analyses only up to
about three times its highest note.  The first versions were worse on
the real guitar recordings of `tools/evaluate.py`, and I took back two
things.  Taking the period too from the filtered frame, with the corner
at eight times the pitch, gave one shifted reading 46 cents off and more
false notes in the chromatic mode.  A third change, that the noise floor
should not learn the fading tail of a note, let the tail of a noisy
guitar E through as a false note; it went.  With what remains, the
recordings give what they gave before in all four cases (guitar and
chromatic, normal and steady), one shifted reading fewer on the guitar.
On the synthetic bass, the first reading comes after 0.1 s and the note
is shown 92 to 100 % of the time, in the bass's strings and in the
chromatic mode; the room alone gives no pitch.


11. A tuning fork
-----------------

The reference tone lasts three seconds and fades as a plucked string does,
which is right for comparing a string by ear once, but short for tuning
by it: the hands are on the peg while the tone dies.  So I added a
tuning fork, a note that sounds until it is stopped.  In the window it is
a button with a tuning fork, which stays pressed while it sounds, and a
row of controls that shows while it sounds, to choose its note (A, A♯,
B...) and its octave, or to move it a semitone with ♭ and ♯; in the
terminal, `k`, the keys `[` and `]` (a semitone) and `{` and `}` (an
octave);
on the command line, `py-tuner fork`, which sounds until Ctrl+C.  It
starts on the note the tone would play: the locked string, or else the
note shown, or else A4.  The buttons of the tone, the fork and the
settings, which had been words, became icons drawn for the program (a
quarter note, a tuning fork, a gear), painted in the colour of the
desktop's text.

A tone that must last has to be made while it plays, not before.  The
fork is a `Fork` in `tone.py`, which an output stream of sounddevice calls
for each block of samples; it keeps its phase from one block to the next,
so the frequency can change while it sounds (another string, a semitone,
another A or a capo) without a click, and it rises and falls in 30 ms
when it starts and stops.  The first idea was a loop of a second, but a
loop holds a whole number of periods, and on E1 the nearest one is up to
20 cents away, more than a tuner may err by.

A real fork gives an almost pure sine, which on a laptop's loudspeaker is
silent for the low strings of a bass: E1 is at 41 Hz.  The fork here has
a second and a third harmonic, at 0.3 and 0.12 of the fundamental, which
let the ear hear the note from them when the fundamental is lost, and
still sound plain enough to hear the beats with a string.  The tuner goes
on listening while the fork sounds, since one may want the needle and
the ear together; the manual advises headphones, as the microphone hears
the loudspeaker too.


12. «Línea de comandos»
-----------------------

In Spanish, the command line is now «línea de comandos» everywhere, in the
interface and in the documentation, never «línea de órdenes». The release
script, at the same time, began sending the source RPM to Copr first, and
waiting for its builds, which run the tests again on each Fedora: the tag
and the release on GitHub come only once they pass. Codeberg was left at
the same time: the releases are published on GitHub alone.

13. A steadier reading
----------------------

I was still not satisfied with how steady the reading was on real
strings, so I went back to the other tuners, and measured.  On synthetic
strings each frame was already within a hundredth of a cent; on the real
guitar recordings, the reading shown moved 0.2 cents from one frame to
the next on average, and up to 2 cents on the A string.  The frames of
that string told why.  Their first partial, the loudest, wandered 4 cents
either way, while the fourth and the fifth held within less than one:
the fundamental of a real string beats, from its two planes of vibration
and the body, and the upper partials much less.  The fit weighted each
partial by its loudness only, so the fundamental ruled it.  And fitted in
one frame, the pitch and the inharmonicity B trade off: a frame that read
B high read the note low, and B went from 0 to 6·10⁻⁴ between frames of
the same string.

Now a `StringModel` learns the string sounding, over its frames.  B is
averaged (a plain mean at first, then one that forgets slowly), and once
four frames have told it, each frame takes its first partial from all
its partials with B held there.  For each partial, the model also learns
how much it wanders around its own mean, and its weight in the fit is
multiplied by V/(V + its variance), with V one cent squared.  Measured
around the reading, instead of around its own mean, this fed on itself:
the partials that led at the start kept the lead, and two runs of the
same recording settled differently.  A partial that has no history yet
gets the lowest trust of the others, or a noise peak in the faint tail
of a note would count fully.  Another note starts everything over.

On the guitar recordings the reading now moves 0.12 cents from frame to
frame instead of 0.21, with no new false notes; in the chromatic mode,
0.11 instead of 0.18.  The shifted recordings agree within 0.12 cents in
95 % of the readings, as before, except in the chromatic mode with the
normal response (0.23 instead of 0.13): what is learnt depends a little
on where a recording starts.  On a synthetic string whose fundamental
wavers 4 cents, the frames are now within 0.2 cents of the truth instead
of 1.9.  I also tried, as Strobie does, to average the reading with
exponential weights, or to fit a line through it, which follows a peg
turning with less delay; at the same delay, the trimmed mean of the last
half second was the steadiest, and it stays.

Trying it on the phone, I found that a note fading out was dropped while I
could still hear it. Two thresholds stood in its way: the fixed level of
-60 dBFS, and the 10 dB a sound had to stand over the room's learned
noise. On a string fading in a quiet room, with the hiss at -70 dBFS, the
fixed level cut the reading at 6.7 s; at -80 dBFS the margin over the
noise decided, and it cut at -68 dB with 10 dB, at -72 with 6, and at -76
with none at all, where the clarity of the frames took over. The room
alone gave no pitch with any of them, and the guitar recordings gave the
same notes. So the fixed level is now -80 dBFS and the margin 6 dB, and
the margin became a setting, "Over the noise" (`--noise-margin`). A saved
settings file stores every value, so a lower default would not have
reached anyone who had used the program; a file that has no margin yet and
still holds the -60 that came with it takes the new level. The onset of a
pluck had its own test against the fixed level, and with that level so
low a bump of the room's noise could have passed for a pluck, which lets
a new note in sooner; it now uses the same gate as the analysis.


14. The AppImage on a new Ubuntu
--------------------------------

In 0.7.1 the AppImage learnt to open on a new Ubuntu.  Tried in a
container like the one where the catalogue of AppImages tests each
program (Ubuntu 22.04, without network), it ended at once with "no Qt
platform plugin could be initialized": since 6.5, the plugin of Qt for X11
needs `libxcb-cursor` and seven other small libraries that many systems do
not install, and the AppImage counted on the system for them.  Fedora has
them all, so I never saw it.  The AppImage now carries them, from Debian
10, and loads each one only when the system lacks it, from the
`sitecustomize.py` of its Python, before Qt starts; `libxkbcommon` and its
x11 library come together, or both from the system, since mixing their
versions makes Qt crash.  The packages are pinned by their SHA256 sums,
and their copyright notices go with them.


Testing
-------

The program has 252 tests, which run all at once with `tools/test.py`,
each file in a process of its own, in about eight seconds.  Most of them
measure: the open strings of the four instruments must come out within a
tenth of a cent of their known pitch, with noise the mean error must stay
near zero, a weak or missing fundamental and a strongly inharmonic string
must not change the result, and noise and silence must give no note.
Others check the octave decision on a string whose odd partials are weak
(the period alone reads it an octave up), the waits for a new note with and
without a pluck, the strobe's bands moving one, two and four stripes per
second for each cent and standing still on a stiff string in tune, the
offsets, the capo and the transposition, the reference tone, the tuning
fork (its pitch on E1, a change of note without a click, its fades, the
window's buttons, the terminal's keys and the command), a bass's low E
through a phone's microphone (read within 0.2 s of the pluck and shown
most of the time while it fades, and the room alone without a pitch), the
low-pass, the noise floor (which learns the room, never a note, and lets through a tone 25 dB
over the noise but not one 5 dB over it), the spectrum's peaks, the
needle's scales, a string whose fundamental wavers (read from its steady
partials), a fading string read under the old level of -60 dBFS, and the steady response (an attack left out from its
first onset while the note stays, a new string taken at once after it
but a fifth from a ringing string not, and a gliding double bass string
held to less than half the movement of the normal response).  Others
check the names and frequencies of the notes, the tunings, the
reading's response to wrong values and new notes, the settings, the WAV
files of 8 to 32 bits, the options of the command line, a whole recording
analysed note by note, the terminal interface running in a
pseudo-terminal, where the test presses keys and reads the screen, and the
window drawn off screen.  Others check that the Spanish file has every
text, that the versions of the program, the spec and the metadata agree,
that the manual pages are up to date, that the AppImage finds its own
PortAudio, and the signing of a release and its deposit on Zenodo, with a
key made for the test.  I also looked at the window and at the terminal
as a user sees them, in both languages, while a WAV file of six detuned
guitar strings played; ran the command line with the computer's
microphone; and ran the AppImage, which found the sound devices through its
own PortAudio.  The real recordings, which cannot be distributed with it,
measure it on this computer with `tools/evaluate.py`, with either
response.  The program has 50 files of Python, around 10,100 lines, of
which some 2,900 are tests.
