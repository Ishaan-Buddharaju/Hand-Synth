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
