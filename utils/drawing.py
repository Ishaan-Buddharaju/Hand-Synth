import cv2
from math import isfinite
from core.HandPose import HandPose
from core.Finger import Finger


def hand_debug_lines(hand):
    """Report joint angles and the exact states used by pose matching."""
    lines = [f'{hand.handedness.value} hand: {hand.geometry_space} angles (degrees)']
    for name, finger in hand.fingers.items():
        if not all(isfinite(angle) for angle in finger.angles):
            state = 'Invalid'
        elif finger.is_extended():
            state = 'Up'
        elif finger.is_folded():
            state = 'Down (tucked)' if finger.tucked_across_palm else 'Down'
        else:
            state = 'Uncertain'
        angles = ' / '.join(f'{angle:.1f}' for angle in finger.angles)
        lines.append(f'{name.value}: {angles}  {state}')
    return lines


def draw_hand_debug(frame, hands):
    """Draw per-hand diagnostic panels on the final, mirrored display frame."""
    height, width = frame.shape[:2]
    scale = min(width / 640, height / 480)
    font_scale = 0.40 * scale
    spacing = max(1, round(22 * scale))
    margin = max(1, round(8 * scale))
    thickness = max(1, round(scale))
    cv2.rectangle(frame, (0, 0), (width - 1, spacing * 8 + margin), (25, 25, 25), -1)
    thresholds = (f'Debug [d]: Up/Down {Finger.UP_THRESHOLD:g}/{Finger.DOWN_THRESHOLD:g}; '
                  f'thumb {Finger.THUMB_UP_THRESHOLD:g}/{Finger.THUMB_DOWN_THRESHOLD:g}')
    cv2.putText(frame, thresholds,
                (margin, spacing), cv2.FONT_HERSHEY_SIMPLEX, font_scale,
                (255, 255, 255), thickness)
    panels = [hand_debug_lines(hand) for hand in hands] or [['No hands detected']]
    for index, lines in enumerate(panels):
        x = margin + index * (width // max(2, len(panels)))
        for row, line in enumerate(lines):
            color = (0, 200, 255) if line.endswith(('Uncertain', 'Invalid')) else (230, 230, 230)
            cv2.putText(frame, line, (x, spacing * (row + 2)),
                        cv2.FONT_HERSHEY_SIMPLEX, font_scale, color, thickness)

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),          # thumb
    (0, 5), (5, 6), (6, 7), (7, 8),          # index
    (5, 9), (9, 10), (10, 11), (11, 12),     # middle
    (9, 13), (13, 14), (14, 15), (15, 16),   # ring
    (13, 17), (17, 18), (18, 19), (19, 20),  # pinky
    (0, 17),                                 # palm base
]
TIPS = {4, 8, 12, 16, 20}

def draw_landmarks(frame, result, reference_size=(640, 480)):
    """Draw hand connections and points onto frame (in place), without labels."""
    if result is None:
        return
    h, w = frame.shape[:2]
    # Uniform sizing keeps dots circular when capture and inference aspect ratios differ.
    scale = min(w / reference_size[0], h / reference_size[1])
    thickness = max(1, round(2 * scale))
    radius = max(1, round(4 * scale))
    for landmarks in result.hand_landmarks:
        pts = [(int(lm.x * w), int(lm.y * h)) for lm in landmarks]
        for a, b in HAND_CONNECTIONS:
            cv2.line(frame, pts[a], pts[b], (255, 255, 255), thickness)
        for i, p in enumerate(pts):
            cv2.circle(frame, p, radius, (0, 200, 255) if i in TIPS else (0, 255, 0), -1)

def draw_labels(frame, result, reference_size=(640, 480), mirrored=False, poses=None):
    """Draw readable labels with optional poses in the same order as detected hands."""
    if result is None:
        return
    if poses is not None and len(poses) != len(result.hand_landmarks):
        raise ValueError("poses must contain one entry per detected hand")
    h, w = frame.shape[:2]
    scale = min(w / reference_size[0], h / reference_size[1])
    thickness = max(1, round(2 * scale))
    for index, (landmarks, handedness) in enumerate(zip(result.hand_landmarks, result.handedness)):
        x, y = int(landmarks[0].x * w), int(landmarks[0].y * h)
        if mirrored:
            x = w - 1 - x
        cat = handedness[0]
        label = f"{cat.category_name} {cat.score:.2f}"
        if poses is not None:
            pose = poses[index]
            pose_label = 'Unknown' if pose is None else ('Fist' if pose is HandPose.FIST else str(pose.value))
            label += f" | Pose: {pose_label}"
        cv2.putText(frame, label,
                    (x - round(20 * scale), y + round(25 * scale)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6 * scale, (255, 255, 255), thickness)
