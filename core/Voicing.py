"""Closed-position chord voicings and minimum-motion selection."""


def step_inversion(notes: tuple[int, ...], direction: int,
                   root_notes: tuple[int, ...] | None = None) -> tuple[int, ...]:
    """Raise the lowest note or lower the highest note by one octave."""
    if not notes or direction not in (-1, 1):
        return notes
    if root_notes is not None:
        choices = voicing_range(root_notes)
        if notes not in choices:
            return notes
        index = choices.index(notes) + direction
        return choices[index] if 0 <= index < len(choices) else notes
    candidate = tuple(sorted(notes[1:] + (notes[0] + 12,) if direction > 0
                             else (notes[-1] - 12,) + notes[:-1]))
    return candidate if all(0 <= note <= 127 for note in candidate) else notes


def voicing_range(root_notes: tuple[int, ...]) -> tuple[tuple[int, ...], ...]:
    """Closed voicings spanning root position minus/plus one octave, inclusively."""
    candidates = {root_notes}
    lower = tuple(n-12 for n in root_notes)
    upper = tuple(n+12 for n in root_notes)
    for direction in (-1, 1):
        notes = root_notes
        for _ in range(len(root_notes)*2):
            notes = step_inversion(notes, direction)
            if all(low <= n <= high for low,n,high in zip(lower,notes,upper)):
                candidates.add(notes)
        endpoint = lower if direction < 0 else upper
        if all(0 <= n <= 127 for n in endpoint):
            candidates.add(endpoint)
    return tuple(sorted(candidates))


def closest_voicing(root_notes: tuple[int, ...], previous: tuple[int, ...]) -> tuple[int, ...]:
    """Minimize voice movement within one octave of the selected root voicing."""
    if not previous:
        return root_notes
    candidates = voicing_range(root_notes)

    def cost(notes):
        if len(notes) == len(previous):
            movements = tuple(abs(a-b) for a, b in zip(notes, previous))
        else:
            movements = tuple(min(abs(a-b) for b in previous) for a in notes) + tuple(
                min(abs(a-b) for a in notes) for b in previous)
        return (sum(movements), max(movements), -len(set(notes) & set(previous)),
                sum(abs(a-b) for a,b in zip(notes, root_notes)), notes)

    return min(candidates, key=cost)
