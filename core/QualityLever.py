"""Latched major/minor selection from right-hand tilt."""
from math import isfinite


class QualityLever:
    """Select on an edge; revisit that edge then neutral to restore automatic."""

    def __init__(self):
        self.reset()

    def reset(self):
        """Clear the chord-specific override and require neutral before selection."""
        self.quality = None
        self.angle = None
        self.armed = False
        self._zone = None
        self._since = 0
        self._handled = False
        self._returned = False
        self._restore = False

    def update(self, angle, timestamp_ms):
        """Consume degrees from vertical: positive inward, negative outward."""
        self.angle = angle
        if angle is None or not isfinite(angle):
            self._zone = None
            self._handled = False
            return self.quality
        zone = ('neutral' if abs(angle) <= 5 else
                'minor' if 10 <= angle <= 90 else
                'major' if -90 <= angle <= -10 else None)
        if zone != self._zone:
            self._zone, self._since, self._handled = zone, timestamp_ms, False
        if zone is None or self._handled or timestamp_ms-self._since < 100:
            return self.quality
        self._handled = True
        if zone == 'neutral':
            self.armed = True
            if self._restore:
                self.quality = None
                self._restore = False
            self._returned = True
        elif self.armed:
            if zone == self.quality:
                if self._returned:
                    self._restore = True
            else:
                self.quality = zone
                self._restore = False
            self._returned = False
        return self.quality
