"""Screen-edge inversion gestures using the hand top and wrist."""
from math import isfinite


class InversionLever:
    """Fire once per neutral-to-edge push, independently of the octave lever."""

    TOP_TRIGGER = .20
    BOTTOM_TRIGGER = .80
    CENTER_MIN = .40
    CENTER_MAX = .60
    DWELL_MS = 100

    def __init__(self):
        self.reset()

    def reset(self):
        """Disarm until the tracked hand returns to the neutral region."""
        self.armed = False
        self.top = None
        self.wrist = None
        self._zone = None
        self._since = 0

    def update(self, top, wrist, timestamp_ms):
        """Return +1 at the upper edge, -1 at the lower edge, or zero."""
        if any(v is None or not isfinite(v) or not 0 <= v <= 1 for v in (top, wrist)):
            self.reset()
            return 0
        self.top, self.wrist = top, wrist
        midpoint = (top + wrist) / 2
        # A raised finger can make the hand taller than the neutral band.
        # Center its midpoint rather than requiring both endpoints inside it.
        neutral = self.CENTER_MIN <= midpoint <= self.CENTER_MAX
        up = top <= self.TOP_TRIGGER and midpoint < self.CENTER_MIN
        down = wrist >= self.BOTTOM_TRIGGER and midpoint > self.CENTER_MAX
        zone = 'neutral' if neutral else 'up' if up else 'down' if down else None
        if zone != self._zone:
            self._zone, self._since = zone, timestamp_ms
        if zone is None or timestamp_ms - self._since < self.DWELL_MS:
            return 0
        if zone == 'neutral':
            self.armed = True
        elif self.armed:
            self.armed = False
            return 1 if zone == 'up' else -1
        return 0
