"""Musical voicing independent of oscillator timbre."""
from dataclasses import dataclass

from core.Harmony import Harmony


@dataclass(frozen=True)
class SynthPatch:
    """Scale-relative chord tones and their shared octave displacement."""

    tone_offsets: tuple[int, ...] = (0, 2, 4)
    octave_shift: int = 0

    def notes(self, harmony: Harmony, degree: int) -> tuple[int, ...]:
        """Resolve this voicing to unique, ascending MIDI pitches."""
        notes = tuple(sorted({harmony.note(degree + offset) + 12 * self.octave_shift
                              for offset in self.tone_offsets}))
        if any(not 0 <= note <= 127 for note in notes):
            raise ValueError('Voicing exceeds the MIDI pitch range')
        return notes

    def chord_spec(self, harmony, degree, structure=0, quality=None):
        """Return semitone intervals, lead-sheet suffix, and diatonic tone offsets."""
        root = harmony.note(degree)
        if structure in (2,3,4,7):
            return {
                2: ((0,4,7,10),'7',(0,2,4,6)),
                3: ((0,3,6,10),'m7b5',(0,2,4,6)),
                4: ((0,3,6,9),'dim7',(0,2,4,6)),
                7: ((0,5,7,10),'7sus4',(0,3,4,6)),
            }[structure]
        if structure == 6:
            minor = quality == 'minor' or (quality is None and harmony.note(degree+2)-root == 3)
            return (0,3 if minor else 4,7,9), 'm6' if minor else '6', (0,2,4,5)
        offsets = {0:(0,2,4),1:(0,2,4,6),5:(0,2,4,6,8)}[structure]
        if quality is None:
            intervals = tuple(harmony.note(degree+i)-root for i in offsets)
        else:
            intervals = ((0,3,7,10,14) if quality == 'minor' else (0,4,7,11,14))[:len(offsets)]
        if structure == 0:
            suffix = {(0,4,7):'',(0,3,7):'m',(0,3,6):'dim'}[intervals]
        else:
            suffix = {(0,4,7,11):'maj7',(0,4,7,10):'7',
                      (0,3,7,10):'m7',(0,3,6,10):'m7b5'}[intervals[:4]]
            if structure == 5:
                if intervals[4] == 14 and suffix != 'm7b5':
                    suffix = suffix.replace('7','9')
                else:
                    suffix += '(b9)' if intervals[4] == 13 else '(9)'
        return intervals, suffix, offsets

    def chord_notes(self, harmony, degree, structure=0, quality=None):
        """Build a jazz chord with an optional absolute major/minor override."""
        intervals, _, _ = self.chord_spec(harmony,degree,structure,quality)
        root = harmony.note(degree) + 12*self.octave_shift
        notes = tuple(root+i for i in intervals)
        if any(not 0 <= note <= 127 for note in notes):
            raise ValueError('Voicing exceeds the MIDI pitch range')
        return notes
