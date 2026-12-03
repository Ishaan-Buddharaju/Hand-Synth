"""Timed hand gestures controlling harmony and desired notes."""
from dataclasses import replace
from enum import Enum

from core.Hand import Handedness
from core.HandPose import HandPose
from core.Harmony import Harmony
from core.OctaveLever import OctaveLever
from core.SynthPatch import SynthPatch


class PerformanceMode(str, Enum):
    """Current interpretation of hand gestures."""

    PERFORMANCE = 'Performance'
    KEY = 'Key Selection'


class PerformanceController:
    """Resolve stable poses to notes; no audio or MediaPipe dependency."""

    def __init__(self, harmony: Harmony | None = None, patch: SynthPatch | None = None):
        self.harmony = harmony or Harmony()
        self.patch = patch or SynthPatch()
        self.mode = PerformanceMode.PERFORMANCE
        self.candidate_key = self.harmony
        self.candidate_octave = self.patch.octave_shift
        self.octave_lever = OctaveLever()
        self.active_degree = None
        self.target_notes = ()
        self._pending = None
        self._pending_since = 0
        self._last_timestamp = None
        self._toggle_armed = True
        self._release_since = None

    def update(self, left_pose: HandPose | None, right_pose: HandPose | None,
               timestamp_ms: int, *, left_palm_y: float | None = None) -> tuple[int, ...]:
        """Apply gestures held for 100 ms and return the desired MIDI notes."""
        if self._last_timestamp is not None and timestamp_ms < self._last_timestamp:
            raise ValueError('Timestamps must be monotonic')
        self._last_timestamp = timestamp_ms
        both_fists = left_pose is HandPose.FIST and right_pose is HandPose.FIST
        if self.mode is PerformanceMode.KEY:
            position = None if both_fists else left_palm_y
            step = self.octave_lever.update(position, timestamp_ms)
            self.candidate_octave = max(-2, min(2, self.candidate_octave + step))
        released = any(pose is not None and pose is not HandPose.FIST for pose in (left_pose, right_pose))
        if not self._toggle_armed:
            if released:
                if self._release_since is None:
                    self._release_since = timestamp_ms
                if timestamp_ms - self._release_since >= 100:
                    self._toggle_armed = True
            else:
                self._release_since = None
        if both_fists:
            if self._toggle_armed and self._stable(('toggle',), timestamp_ms):
                if self.mode is PerformanceMode.PERFORMANCE:
                    self.mode = PerformanceMode.KEY
                    self.candidate_key = self.harmony
                    self.candidate_octave = self.patch.octave_shift
                    self.octave_lever.reset()
                    self.target_notes = ()
                else:
                    self.harmony = self.candidate_key
                    self.patch = replace(self.patch, octave_shift=self.candidate_octave)
                    self.octave_lever.reset()
                    self.mode = PerformanceMode.PERFORMANCE
                    self.target_notes = ()
                self.active_degree = None
                self._toggle_armed = False
                self._release_since = None
                self._pending = None
            return self.target_notes
        if left_pose is HandPose.FIST:
            if self._stable(('stop',), timestamp_ms):
                self.active_degree = None
                self.target_notes = ()
            return self.target_notes
        if self.mode is PerformanceMode.PERFORMANCE:
            token = ('chord', left_pose) if left_pose is not None else None
            if self._stable(token, timestamp_ms):
                self.active_degree = left_pose.value
                self.target_notes = self.patch.notes(self.harmony, self.active_degree)
        else:
            modifiers = {None: 0, HandPose.FIST: 0, HandPose.ONE: -1, HandPose.TWO: 1}
            valid = left_pose is not None and left_pose is not HandPose.FIST and right_pose in modifiers
            token = ('key', left_pose.value, modifiers[right_pose]) if valid else None
            if self._stable(token, timestamp_ms):
                self.candidate_key = Harmony.from_letter(token[1], token[2])
                self.target_notes = ()
        return self.target_notes

    def _stable(self, token, timestamp):
        if token is None:
            self._pending = None
            return False
        if token != self._pending:
            self._pending = token
            self._pending_since = timestamp
            return False
        return timestamp - self._pending_since >= 100


def select_hand_poses(hands, poses):
    """Select a unique detection per side; duplicates are ambiguous, hence None."""
    selected = []
    for side in (Handedness.LEFT, Handedness.RIGHT):
        matches = [pose for hand, pose in zip(hands, poses) if hand.handedness == side]
        selected.append(matches[0] if len(matches) == 1 else None)
    return tuple(selected)


def left_palm_position(hands, image_landmarks):
    """Return the unique left palm's image y, averaging wrist and knuckle bases."""
    matches = [points for hand, points in zip(hands, image_landmarks)
               if hand.handedness == Handedness.LEFT]
    if len(matches) != 1:
        return None
    return sum(matches[0][index].y for index in (0, 5, 9, 13, 17)) / 5
