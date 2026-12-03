"""Named poses independent of hand geometry and synth actions."""
from enum import Enum
from dataclasses import dataclass
from math import isfinite
from types import MappingProxyType

from core.Finger import FingerName
from core.Hand import Hand


@dataclass(frozen=True)
class FingerPattern:
    """Required up fingers; every remaining finger must be positively folded."""

    required_up: frozenset[FingerName]

    @property
    def required_down(self) -> frozenset[FingerName]:
        """Return the complementary fingers that must be folded."""
        return frozenset(FingerName) - self.required_up

    def matches(self, hand: Hand) -> bool:
        """Reject intermediate finger positions instead of treating them as down."""
        return all(hand.fingers[name].is_extended() for name in self.required_up) and all(
            hand.fingers[name].is_folded() for name in self.required_down
        )


class HandPose(Enum):
    """Recognizable finger patterns shared by left and right hands."""

    FIST = 0
    ONE = 1
    TWO = 2
    THREE = 3
    FOUR = 4
    FIVE = 5
    SIX = 6
    SEVEN = 7

    def matches(self, hand: Hand) -> bool:
        """Match exact combinations; invalid geometry never matches."""
        if not all(isfinite(angle) for finger in hand.fingers.values() for angle in finger.angles):
            return False
        return any(pattern.matches(hand) for pattern in POSE_PATTERNS[self])


POSE_PATTERNS = MappingProxyType({pose: tuple(FingerPattern(up) for up in combinations) for pose, combinations in {
    HandPose.FIST: (frozenset(),),
    HandPose.ONE: (frozenset({FingerName.INDEX}),),
    HandPose.TWO: (frozenset({FingerName.INDEX, FingerName.MIDDLE}),),
    HandPose.THREE: (
        frozenset({FingerName.THUMB, FingerName.INDEX, FingerName.MIDDLE}),
        frozenset({FingerName.INDEX, FingerName.MIDDLE, FingerName.RING}),
        frozenset({FingerName.MIDDLE, FingerName.RING, FingerName.PINKY}),
    ),
    HandPose.FOUR: (
        frozenset({FingerName.INDEX, FingerName.MIDDLE, FingerName.RING, FingerName.PINKY}),
        frozenset({FingerName.THUMB, FingerName.INDEX, FingerName.MIDDLE, FingerName.RING}),
    ),
    HandPose.FIVE: (frozenset(FingerName),),
    HandPose.SIX: (frozenset({FingerName.THUMB}),),
    HandPose.SEVEN: (frozenset({FingerName.THUMB, FingerName.INDEX}),),
}.items()})


def recognize_pose(hand: Hand) -> HandPose | None:
    """Return the matched pose, or None for unmatched or invalid geometry."""
    return next((pose for pose in HandPose if pose.matches(hand)), None)
