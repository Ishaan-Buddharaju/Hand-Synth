"""One octave step per center-to-edge excursion."""
from math import isfinite


class OctaveLever:
    """Arm in the center, fire once at an edge, and require a return to center."""

    CENTER_MIN = 0.4
    CENTER_MAX = 0.6
    UP_ZONE = 0.3
    DOWN_ZONE = 0.7
    DWELL_MS = 100

    def __init__(self):
        self.reset()

    def reset(self):
        """Require a fresh center hold after loss of tracking or a mode change."""
        self.armed = False
        self.position = None
        self._zone = None
        self._since = 0

    def update(self, position: float | None, timestamp_ms: int) -> int:
        """Consume normalized image y (top=0); return -1, 0, or +1 octave."""
        if position is None or not isfinite(position) or not 0 <= position <= 1:
            self.reset()
            return 0
        self.position = position
        zone = ('center' if self.CENTER_MIN <= position <= self.CENTER_MAX else
                'up' if position <= self.UP_ZONE else
                'down' if position >= self.DOWN_ZONE else None)
        if zone != self._zone:
            self._zone, self._since = zone, timestamp_ms
        if zone is None or timestamp_ms - self._since < self.DWELL_MS:
            return 0
        if zone == 'center':
            self.armed = True
        elif self.armed:
            self.armed = False
            return 1 if zone == 'up' else -1
        return 0
