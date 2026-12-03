"""Finger measurements for one hand detection."""

from dataclasses import dataclass
from enum import Enum
from math import isfinite
from typing import ClassVar


class FingerName(str, Enum):
    """Anatomical finger identifiers independent of handedness."""

    THUMB = "thumb"
    INDEX = "index"
    MIDDLE = "middle"
    RING = "ring"
    PINKY = "pinky"


@dataclass(frozen=True)
class Finger:
    """Cached joint measurements for a finger in one detection."""

    UP_THRESHOLD: ClassVar[float] = 150.0
    DOWN_THRESHOLD: ClassVar[float] = 140.0
    THUMB_UP_THRESHOLD: ClassVar[float] = 160.0
    THUMB_DOWN_THRESHOLD: ClassVar[float] = 150.0

    name: FingerName
    joint_indices: tuple[int, int, int, int]
    # Interior angles in degrees at the two intermediate joints; straight = 180.
    angles: tuple[float, float]
    tucked_across_palm: bool = False

    @property
    def up_threshold(self) -> float:
        """Return the extension threshold appropriate to this finger."""
        return self.THUMB_UP_THRESHOLD if self.name == FingerName.THUMB else self.UP_THRESHOLD

    @property
    def down_threshold(self) -> float:
        """Return the folding threshold appropriate to this finger."""
        return self.THUMB_DOWN_THRESHOLD if self.name == FingerName.THUMB else self.DOWN_THRESHOLD

    def is_extended(self, threshold: float | None = None) -> bool:
        """Require straight joints and exclude a thumb tucked across the palm."""
        if threshold is None:
            threshold = self.up_threshold
        if not isfinite(threshold) or not 0 < threshold <= 180:
            raise ValueError("threshold must be greater than 0 and at most 180 degrees")
        return not self.tucked_across_palm and all(
            isfinite(angle) and angle >= threshold for angle in self.angles
        )

    def is_folded(self, threshold: float | None = None) -> bool:
        """Require a clearly bent joint; uncertain or invalid angles are not folded."""
        if threshold is None:
            threshold = self.down_threshold
        if not isfinite(threshold) or not 0 < threshold < self.up_threshold:
            raise ValueError("folded threshold must be positive and below the extension threshold")
        return all(isfinite(angle) for angle in self.angles) and (
            self.tucked_across_palm or any(angle <= threshold for angle in self.angles)
        )
