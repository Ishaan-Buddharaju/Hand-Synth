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
- Hold a left-hand number **1–7** for 100 ms to sustain its diatonic triad.
- Hold a **left fist** to release the chord.
- Unknown poses and tracking gaps **keep the previous chord sounding**.
- Right-hand numbers do not affect chords in performance mode.
- Press **d** to toggle finger diagnostics and **q** to quit and stop audio.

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
Center and trigger zones each require a 100 ms hold to reject jitter. The rail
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

Defaults are root-position triads, 48 kHz mono audio, 512-sample blocks, 10 ms
attack, 300 ms release, and 0.05 gain per note. Only one chord is selected at a time.
Waveform and volume are static engine settings; this version implements sine only.

Run automated tests without a camera or speakers:

```sh
python -m unittest discover -s tests -v
```
