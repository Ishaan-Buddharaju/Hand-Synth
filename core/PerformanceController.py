"""Timed hand gestures controlling harmony and desired notes."""
from dataclasses import replace
from enum import Enum
from math import atan2, degrees, hypot

from core.Hand import Handedness
from core.HandPose import HandPose
from core.Harmony import Harmony
from core.OctaveLever import OctaveLever
from core.SynthPatch import SynthPatch
from core.InversionLever import InversionLever
from core.Voicing import closest_voicing, step_inversion
from core.QualityLever import QualityLever


class PerformanceMode(str, Enum):
    """Current interpretation of hand gestures."""

    PERFORMANCE = 'Performance'
    KEY = 'Key Selection'


class PerformanceController:
    """Resolve stable poses to notes; no audio or MediaPipe dependency."""

    def __init__(self, harmony: Harmony | None = None, patch: SynthPatch | None = None,
                 *, chord_hold_ms: int = 250):
        if chord_hold_ms <= 0:
            raise ValueError('Chord hold duration must be positive')
        self.chord_hold_ms = chord_hold_ms
        self.harmony = harmony or Harmony()
        self.patch = patch or SynthPatch()
        self.mode = PerformanceMode.PERFORMANCE
        self.candidate_key = self.harmony
        self.candidate_octave = self.patch.octave_shift
        self.octave_lever = OctaveLever()
        self.active_degree = None
        self.active_structure = 0
        self.target_notes = ()
        self._pending = None
        self._pending_since = 0
        self._last_timestamp = None
        self._toggle_armed = True
        self._release_since = None
        self.auto_inversion = False
        self.inversion_lever = InversionLever()
        self._prepared_chord = None
        self.quality_lever = QualityLever()

    def chord_root_notes(self):
        """Return the active chord in root position with its latched quality."""
        if self.active_degree is None:
            return ()
        return self.patch.chord_notes(self.harmony, self.active_degree,
                                      self.active_structure, self.quality_lever.quality)

    def toggle_auto_inversion(self):
        """Toggle automatic voicing and manual inversion gestures."""
        self.auto_inversion = not self.auto_inversion
        self.inversion_lever.reset()
        self._prepared_chord = None
        if not self.auto_inversion and self.active_degree is not None:
            self.target_notes = self.chord_root_notes()

    def update(self, left_pose: HandPose | None, right_pose: HandPose | None,
               timestamp_ms: int, *, left_palm_y: float | None = None,
               left_top_y: float | None = None, left_wrist_y: float | None = None,
               right_angle: float | None = None) -> tuple[int, ...]:
        """Debounce chords for chord_hold_ms and other gestures for 100 ms."""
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
            self.inversion_lever.reset()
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
                self._prepared_chord = None
                self.quality_lever.reset()
            return self.target_notes
        if left_pose is HandPose.FIST:
            self.inversion_lever.reset()
            self._prepared_chord = None
            if self._stable(('stop',), timestamp_ms):
                self.active_degree = None
                self.target_notes = ()
                self.quality_lever.reset()
            return self.target_notes
        if self.mode is PerformanceMode.PERFORMANCE:
            structure = right_pose.value if right_pose is not None else 0
            token = ('chord', left_pose, structure) if left_pose is not None else None
            changed = left_pose is not None and (left_pose.value != self.active_degree or structure != self.active_structure)
            if changed and (token != self._pending or self._prepared_chord is None):
                quality = self.quality_lever.quality if left_pose.value == self.active_degree else None
                root = self.patch.chord_notes(self.harmony, left_pose.value, structure, quality)
                self._prepared_chord = closest_voicing(root, self.target_notes) if self.auto_inversion else root
            if self._stable(token, timestamp_ms, self.chord_hold_ms) and changed:
                if left_pose.value != self.active_degree:
                    self.quality_lever.reset()
                self.active_degree = left_pose.value
                self.active_structure = structure
                self.target_notes = self._prepared_chord
                self._prepared_chord = None
            if self.target_notes:
                previous_quality = self.quality_lever.quality
                previous_root = self.chord_root_notes()
                self.quality_lever.update(None if right_pose is HandPose.FIST or self.active_structure in (2,3,4,7) else right_angle, timestamp_ms)
                if self.quality_lever.quality != previous_quality:
                    new_root = self.chord_root_notes()
                    changes = {old % 12: new-old for old,new in zip(previous_root,new_root)}
                    self.target_notes = tuple(note + changes[note % 12] for note in self.target_notes)
                    self._prepared_chord = None
            if self.auto_inversion and self.target_notes:
                step = self.inversion_lever.update(left_top_y, left_wrist_y, timestamp_ms)
                if step:
                    root = self.chord_root_notes()
                    self.target_notes = step_inversion(self.target_notes, step, root)
                    self._prepared_chord = None
        else:
            modifiers = {None: 0, HandPose.FIST: 0, HandPose.ONE: -1, HandPose.TWO: 1}
            valid = left_pose is not None and left_pose is not HandPose.FIST and right_pose in modifiers
            token = ('key', left_pose.value, modifiers[right_pose]) if valid else None
            if self._stable(token, timestamp_ms):
                self.candidate_key = Harmony.from_letter(token[1], token[2])
                self.target_notes = ()
        return self.target_notes

    def _stable(self, token, timestamp, hold_ms=100):
        if token is None:
            self._pending = None
            return False
        if token != self._pending:
            self._pending = token
            self._pending_since = timestamp
            return False
        return timestamp - self._pending_since >= hold_ms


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


def left_hand_anchors(hands, image_landmarks):
    """Return highest image landmark and wrist y for a unique left hand."""
    matches = [points for hand, points in zip(hands, image_landmarks)
               if hand.handedness == Handedness.LEFT]
    if len(matches) != 1:
        return None, None
    return min(point.y for point in matches[0]), matches[0][0].y


def right_hand_angle(hands, image_landmarks, image_size):
    """Measure right wrist-to-middle-knuckle tilt, positive inward in mirrored view."""
    matches = [points for hand, points in zip(hands, image_landmarks)
               if hand.handedness == Handedness.RIGHT]
    if len(matches) != 1:
        return None
    wrist, knuckle = matches[0][0], matches[0][9]
    dx = (knuckle.x-wrist.x)*image_size[0]
    dy = (knuckle.y-wrist.y)*image_size[1]
    if hypot(dx,dy) < 1e-6:
        return None
    return degrees(atan2(dx,-dy))
