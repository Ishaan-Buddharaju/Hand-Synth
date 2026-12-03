"""Scale-relative pitch selection."""
from dataclasses import dataclass
from typing import ClassVar


@dataclass(frozen=True)
class Harmony:
    """A major key rooted at a MIDI pitch, preserving the chosen tonic spelling."""

    tonic: int = 60
    spelling: str = 'C'
    SCALE: ClassVar[tuple[int, ...]] = (0, 2, 4, 5, 7, 9, 11)

    def note(self, degree: int) -> int:
        """Resolve a one-based scale degree, including octave wrapping."""
        octave, index = divmod(degree - 1, len(self.SCALE))
        return self.tonic + 12 * octave + self.SCALE[index]

    @classmethod
    def from_letter(cls, degree: int, accidental: int = 0):
        """Choose C through B with a flat (-1), natural (0), or sharp (+1)."""
        if degree not in range(1, 8) or accidental not in (-1, 0, 1):
            raise ValueError('Invalid key selection')
        suffix = {-1: 'b', 0: '', 1: '#'}[accidental]
        return cls(60 + cls.SCALE[degree - 1] + accidental, 'CDEFGAB'[degree - 1] + suffix)

    @property
    def name(self) -> str:
        """Return the selected major-key name."""
        return f'{self.spelling} major'

    @property
    def key_label(self) -> str:
        """Show uppercase major-key roots with an enharmonic equivalent."""
        spellings = (
            ('C', 'B#'), ('C#', 'Db'), ('D', 'C##'), ('D#', 'Eb'),
            ('E', 'Fb'), ('F', 'E#'), ('F#', 'Gb'), ('G', 'F##'),
            ('G#', 'Ab'), ('A', 'G##'), ('A#', 'Bb'), ('B', 'Cb'),
        )[self.tonic % 12]
        equivalent = next(name for name in spellings if name != self.spelling)
        return f'{self.spelling} / {equivalent}'


def note_name(note: int) -> str:
    """Format a MIDI pitch using chromatic sharp spelling and an octave number."""
    return ('C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B')[note % 12] + str(note // 12 - 1)
