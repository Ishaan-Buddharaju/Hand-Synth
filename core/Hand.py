"""Geometry of one detected hand, independent of display orientation."""

from collections.abc import Mapping, Sequence
from enum import Enum
from math import acos, degrees, dist, isfinite
from types import MappingProxyType
from typing import ClassVar, Protocol

from core.Finger import Finger, FingerName


class Landmark(Protocol):
    """A three-dimensional world landmark."""

    x: float
    y: float
    z: float


class Handedness(str, Enum):
    """The subject's left or right hand."""

    LEFT = "Left"
    RIGHT = "Right"


class Hand:
    """One frame's measurements, retaining world coordinates for motion analysis.

    Supply normalized image landmarks and (width, height) for 2D pose geometry.
    Without image landmarks, geometry uses the supplied world coordinates.

    Joint straightness is a building block for pose rules, not a complete gesture
    classifier: a straight thumb can still lie across the palm.
    """

    FINGER_JOINTS: ClassVar[Mapping[FingerName, tuple[int, int, int, int]]] = MappingProxyType({
        FingerName.THUMB: (1, 2, 3, 4),
        FingerName.INDEX: (5, 6, 7, 8),
        FingerName.MIDDLE: (9, 10, 11, 12),
        FingerName.RING: (13, 14, 15, 16),
        FingerName.PINKY: (17, 18, 19, 20),
    })

    def __init__(self, landmarks: Sequence[Landmark], handedness: Handedness | str,
                 *, image_landmarks: Sequence[Landmark] | None = None,
                 image_size: tuple[int, int] | None = None):
        if len(landmarks) != 21:
            raise ValueError("A hand must contain exactly 21 world landmarks")
        self.handedness = Handedness(handedness)
        # Copy coordinates so later changes to the result cannot stale cached angles.
        self.landmarks = tuple((float(p.x), float(p.y), float(p.z)) for p in landmarks)
        if not all(isfinite(value) for point in self.landmarks for value in point):
            raise ValueError("Landmark coordinates must be finite")
        self.world_landmarks = self.landmarks
        self.geometry_landmarks = self.world_landmarks
        self.geometry_space = '3D'
        if (image_landmarks is None) != (image_size is None):
            raise ValueError("image_landmarks and image_size must be supplied together")
        if image_landmarks is not None:
            if len(image_landmarks) != 21:
                raise ValueError("A hand must contain exactly 21 image landmarks")
            width, height = image_size
            if not all(isfinite(v) and v > 0 for v in (width, height)):
                raise ValueError("Image dimensions must be positive and finite")
            # Normalized x and y use different scales on non-square images.
            self.geometry_landmarks = tuple((p.x * width, p.y * height, 0.0) for p in image_landmarks)
            if not all(isfinite(v) for point in self.geometry_landmarks for v in point):
                raise ValueError("Image coordinates must be finite")
            self.geometry_space = '2D'
        self.fingers = self._calculate_finger_angles()

    @staticmethod
    def _joint_angle(a: tuple, b: tuple, c: tuple) -> float:
        """Return the interior angle at b, or NaN for a zero-length bone."""
        denominator = dist(a, b) * dist(c, b)
        if denominator <= 1e-12:
            return float("nan")
        cosine = sum((x - y) * (z - y) for x, y, z in zip(a, b, c)) / denominator
        return degrees(acos(max(-1.0, min(1.0, cosine))))

    def _calculate_finger_angles(self) -> Mapping[FingerName, Finger]:
        """Calculate both joint angles once and store them in each Finger."""
        fingers = {}
        for name, indices in self.FINGER_JOINTS.items():
            a, b, c, d = (self.geometry_landmarks[i] for i in indices)
            angles = (self._joint_angle(a, b, c), self._joint_angle(b, c, d))
            tucked = name == FingerName.THUMB and self._thumb_is_across_palm()
            fingers[name] = Finger(name, indices, angles, tucked_across_palm=tucked)
        return MappingProxyType(fingers)

    def _thumb_is_across_palm(self) -> bool:
        wrist, index, middle, pinky, tip = (self.geometry_landmarks[i] for i in (0, 5, 9, 17, 4))
        length = dist(wrist, middle)
        if length < 1e-6:
            return False
        forward = tuple((m - w) / length for m, w in zip(middle, wrist))
        across = tuple(p - i for p, i in zip(pinky, index))
        projection = sum(a * b for a, b in zip(across, forward))
        lateral = tuple(a - projection * b for a, b in zip(across, forward))
        width = dist(lateral, (0, 0, 0))
        if width < 1e-6:
            return False
        lateral = tuple(v / width for v in lateral)
        normal = (lateral[1]*forward[2] - lateral[2]*forward[1],
                  lateral[2]*forward[0] - lateral[0]*forward[2],
                  lateral[0]*forward[1] - lateral[1]*forward[0])
        sideways = sum((t-i)*a for t, i, a in zip(tip, index, lateral)) / width
        along = sum((t-w)*a for t, w, a in zip(tip, wrist, forward)) / length
        depth = abs(sum((t-w)*a for t, w, a in zip(tip, wrist, normal))) / width
        # Palm-relative bounds include a thumb resting over curled fingers,
        # where joint straightness alone cannot distinguish tucking from extension.
        return 0.0 <= sideways <= 1.15 and 0.15 <= along <= 1.5 and depth <= 0.75

    def is_extended(self, finger: FingerName | str, threshold: float | None = None) -> bool:
        """Check whether a finger is straight at the given angle threshold."""
        return self.fingers[FingerName(finger)].is_extended(threshold)

    @property
    def extended_fingers(self) -> frozenset[FingerName]:
        """Return fingers classified as extended at the default threshold."""
        return frozenset(name for name, finger in self.fingers.items() if finger.is_extended())

    @property
    def finger_count(self) -> int:
        """Return the number of extended fingers, independent of pose meaning."""
        return len(self.extended_fingers)
