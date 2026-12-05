# Hand Synth

Hand-controlled chord synthesizer using OpenCV, MediaPipe, and generated sine waves.

Install dependencies with `python -m pip install -r requirements.txt`. Place the
MediaPipe Hand Landmarker model at `models/hand_landmarker.task`, then run:

```sh
python -m src.main
```

The camera currently uses device index 1 and the macOS AVFoundation backend.
Audio uses the system default output device. Recognition runs on CPU; pose
geometry uses 2D image coordinates. No sound recordings are required.

## Playing

- Starts silent in **C major**.
- Hold a left-hand number **1–7** for 250 ms to sustain its diatonic triad.
- Hold a **left fist** to release the chord.
- Unknown poses and tracking gaps **keep the previous chord sounding**.
- Right-hand numbers select the jazz chord structure below. Right-hand tilt
  controls major/minor for triads, sevenths, ninths, and sixths.
- Press **d** to toggle finger diagnostics and **q** to quit and stop audio.

## Right-hand jazz structures

| Right pose | Structure | Example on C |
|---|---|---|
| Fist / missing / Unknown | Triad | C or Cm |
| 1 | Seventh | Cmaj7 or Cm7 |
| 2 | Dominant seventh | C7 |
| 3 | Half-diminished | Cm7b5 |
| 4 | Diminished seventh | Cdim7 |
| 5 | Ninth | Cmaj9 or Cm9 |
| 6 | Sixth | C6 or Cm6 |
| 7 | Dominant suspended | C7sus4 |

A structure change must remain stable for 250 ms. The selected major/minor tilt
persists while the left-hand degree is unchanged, including when the right hand
returns to a fist or disappears. Missing/Unknown right poses select a triad after
that hold. Left-hand tracking gaps keep the current chord unchanged.

Neutral triads, sevenths, and ninths follow the selected major scale, including
dominant sevenths on degree 5 and flat ninths where the scale supplies them.
Inward/outward tilt forces minor/major variants. Sixth chords always use a major
sixth: Cm6 is C-Eb-G-A. Dominant, half-diminished, diminished, and suspended
structures ignore tilt; the latched choice is retained for later flexible structures.

For a minor ii-V-i in C, use left/right 2/3 for Dm7b5, 5/2 for G7, then 1/6
and an inward tilt for Cm6. In Key Selection, right 1/2 remain flat/sharp controls.
The engine supports up to five simultaneous target notes. Automatic voicing and
manual inversions also support sevenths and ninths; common pitches remain sustained.

## Right-hand quality lever

In performance mode, center the right hand upright first. Its wrist-to-middle-
knuckle axis determines tilt in the 2D image, with neutral within 5 degrees of
vertical. Tilt inward toward your body center to 10 degrees for minor, or
outward to 10 degrees for major. Hold a zone for 100 ms; angles beyond 90 degrees
are ignored. Overrides change the selected flexible structure to its major/minor variant.

The quality latches: returning upright does not undo it. To restore automatic
scale-derived quality, return upright, revisit the currently selected side, then
return upright again. Moving to the opposite side directly selects that quality.
A right fist, missing hand, or Unknown pose does not clear the override. A tracked
Unknown finger pose can still operate the tilt lever; a fist pauses it.

The override applies only to the current left-hand chord. It survives inversions
and tracking gaps, but resets on an accepted chord change, left-fist stop, or mode
change. After a chord change, return the right hand to neutral before overriding
again. Key Selection's existing right-hand accidental controls are unchanged.

## Automatic inversions

Press **i** (or **I**) to toggle automatic inversion, initially off. The first
chord uses root position. Later chords select a closed-position inversion and
octave that minimize total semitone movement from the sounding notes. Ties prefer
the smaller largest movement, then more shared notes, then proximity to the
selected register. The candidate is calculated during the 250 ms chord-selection hold.

While enabled in performance mode, return your left hand to neutral, then push:

- **Up:** the highest hand landmark enters the top 20% of the image. The lowest
  chord note moves up an octave, producing the next higher inversion.
- **Down:** the wrist enters the bottom 20%. The highest chord note moves down
  an octave, producing the next lower inversion.

Neutral means the midpoint between the highest landmark and wrist is at 40–60%
of the frame height. This allows a tall raised-finger pose to arm without fitting
the entire hand inside a narrow band. Neutral and trigger zones each require 100 ms.
Each push fires once; return to neutral to rearm. Loss of tracking, fists, or mode
changes disarm the inversion lever. Unknown finger poses can still move a held
chord if the left hand remains uniquely tracked. Up/down pushes must also move
the midpoint above/below neutral, so a large centered hand cannot trigger a step.
Hints display top, wrist, and midpoint percentages for diagnosis.

The inversion range includes root position one octave below and one octave above
the selected register. A triad has three steps from the starting root position
to either endpoint. Further pushes at the limit do nothing until you push back.
The auto-inversion label shows the bass pitch and octave to distinguish registers.

Manual inversions persist, and the next chord follows their register. Fist release
or key confirmation clears the voicing reference. Turning auto inversion off
returns the sounding chord to root position. The keyboard toggle also disables
manual inversion gestures. Key Selection's palm-based octave lever is unchanged.
Chord labels show inversion bass notes, such as **C/E** or **Dm/A**. These gestures
move one chord tone by an octave; they do not change the selected octave setting.

## Changing the key

1. Hold **both fists** for 100 ms to enter **Key Selection**. The current chord fades out; key selection is silent.
2. Left **1–7** selects **C, D, E, F, G, A, B**.
3. Right **1** means flat; right **2** means sharp. Right fist, missing, or Unknown
   means natural. Other recognized right poses leave the candidate unchanged.
4. Hold the selection for 100 ms to update the displayed candidate key.
5. To shift octaves, move the left palm to the center, then push up or down.
   Each push changes the candidate octave once, within **-2 to +2**. Return to
   center before another push; holding at an edge does not repeat. The lever follows
   the tracked left palm even if its finger pose is Unknown or a fist.
6. Hold **both fists** again to confirm the key and octave and return to performance
   mode in silence.

The octave lever uses palm position, not fingertips. Center is 40–60% of frame
height; the upper trigger is at 30% or above, and the lower trigger at 70% or below.
Center and trigger zones each require a 50 ms hold to reject jitter. The rail
shows the palm position and whether the lever is ready. Tracking loss or both fists
requires centering again. The active octave persists when reopening Key Selection.

Key Selection never triggers notes. Both fists confirm the displayed candidate and
return to performance mode; a new left-hand number then plays in that key.

Release the both-fists gesture into a recognized non-fist pose for 100 ms before
using it again. Holding both fists continuously only changes mode once.

Corner labels show Key Selection at top right, key and octave at top left, and the
lead-sheet chord symbol at bottom left (for example C, Dm, or Bdim). No chord label is drawn while silent. Press **h** to hide hints and diagnostics
and center the chord symbol; press it again to restore the corner layout. Text uses white lettering over tight black highlights at 80% opacity.
Controls and optional diagnostics sit at bottom right; diagnostics start hidden.
Major keys use uppercase enharmonic labels such as C / B# or Ab / G#.
Chord symbols preserve the key's note spelling. Chords share continuous notes
during transitions.

## Structure

- `Harmony`: major scale and tonic, including octave wrapping.
- `SynthPatch`: scale-relative chord tones and octave placement.
- `PerformanceController`: stable gestures, modes, and final MIDI notes.
- `SynthEngine`: sine oscillators, attack/release envelopes, mixing, and audio output.

The default structure is a triad, with 48 kHz mono audio, 512-sample blocks, 10 ms
attack, 300 ms release, and 0.05 gain per note. Only one chord is selected at a time.
Waveform and volume are static engine settings; this version implements sine only.

Run automated tests without a camera or speakers:

```sh
python -m unittest discover -s tests -v
```

## Future Work
- Predetect sequences in a mode. Then detect a hit gesture to play through the sequence. Could be used alongside wind instruments.
