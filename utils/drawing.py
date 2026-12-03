from math import isfinite

import cv2

from core.HandPose import HandPose
from core.PerformanceController import PerformanceMode


def _highlight(frame, text, x, y, scale, *, right=False, large=False, centered=False):
    font = cv2.FONT_HERSHEY_SIMPLEX
    size = (1.15 if large else .42) * scale
    thickness = max(1, round((2 if large else 1) * scale))
    padding = max(2, round(5 * scale))
    (width, height), baseline = cv2.getTextSize(text, font, size, thickness)
    box_width, box_height = width + 2 * padding, height + baseline + 2 * padding
    if centered:
        x -= box_width // 2
        y -= box_height // 2
    elif right:
        x -= box_width
    x, y = max(0, x), max(0, y)
    x2, y2 = min(frame.shape[1], x + box_width), min(frame.shape[0], y + box_height)
    region = frame[y:y2, x:x2]
    if region.size:
        cv2.convertScaleAbs(region, alpha=.2, dst=region)
    cv2.putText(frame, text, (x + padding, y + padding + height), font,
                size, (255, 255, 255), thickness, cv2.LINE_AA)
    return box_height


def chord_symbol(controller):
    """Return the active major-key triad in lead-sheet notation, or an empty string when silent."""
    degree = controller.active_degree
    if not controller.target_notes or degree is None:
        return ''
    harmony = controller.harmony
    letters = 'CDEFGAB'
    letter = letters[(letters.index(harmony.spelling[0]) + degree - 1) % 7]
    natural = dict(zip(letters, (0, 2, 4, 5, 7, 9, 11)))[letter]
    delta = (harmony.note(degree) - natural + 6) % 12 - 6
    accidental = '#' * delta if delta >= 0 else 'b' * -delta
    suffix = {1: '', 2: 'm', 3: 'm', 4: '', 5: '', 6: 'm', 7: 'dim'}[degree]
    return letter + accidental + suffix


def draw_performance(frame, controller, underflows=0, debug_hands=None, show_hints=True):
    """Draw corner-anchored text with tight 80%-opaque black highlights."""
    height, width = frame.shape[:2]
    scale = min(width / 640, height / 480)
    margin = max(2, round(12 * scale))
    gap = max(2, round(4 * scale))
    selecting = controller.mode is PerformanceMode.KEY
    if selecting:
        _highlight(frame, controller.mode.value, width-margin, margin, scale, right=True)
    harmony = controller.candidate_key if selecting else controller.harmony
    octave = controller.candidate_octave if selecting else controller.patch.octave_shift
    y = margin
    y += _highlight(frame, harmony.key_label + (' (candidate)' if selecting else ''),
                    margin, y, scale) + gap
    y += _highlight(frame, f'Octave {octave:+d}', margin, y, scale) + gap
    if selecting and show_hints:
        lever = controller.octave_lever
        status = 'Push up/down' if lever.armed else 'Return to center'
        _highlight(frame, status, margin, y, scale)
        rail_x = width-margin
        cv2.line(frame, (rail_x, round(.3*height)), (rail_x, round(.7*height)), (255,255,255), 1)
        for position in (.3,.4,.6,.7):
            cv2.line(frame, (rail_x-round(5*scale), round(position*height)),
                        (rail_x, round(position*height)), (255,255,255), 1)
        if lever.position is not None:
            cv2.circle(frame, (rail_x, round(lever.position*height)), max(2,round(3*scale)), (255,255,255), -1)
        controls = ['Left 1-7: C-B | Right 1: flat, 2: sharp',
                    'Center then up/down: octave | Both fists: confirm']
    else:
        controls = ['Left 1-7: chord | Fist: stop', 'Both fists: Key Selection']
    controls.append('h: hide hints | d: diagnostics | q: quit')
    if underflows:
        controls.append(f'Audio underruns: {underflows}')
    if debug_hands is not None:
        controls = [line for hand in debug_hands for line in hand_debug_lines(hand)] + controls
        if not debug_hands:
            controls.insert(0, 'No hands detected')
    if not show_hints:
        controls = []
    line_height = cv2.getTextSize('Ag', cv2.FONT_HERSHEY_SIMPLEX, .42*scale, max(1,round(scale)))
    step = line_height[0][1] + line_height[1] + 2*max(2,round(5*scale)) + gap
    y = height-margin-step*len(controls)+gap
    for line in controls:
        _highlight(frame, line, width-margin, y, scale, right=True)
        y += step
    chord_height = cv2.getTextSize('Ag', cv2.FONT_HERSHEY_SIMPLEX, 1.15*scale, max(1,round(2*scale)))
    box_height = chord_height[0][1] + chord_height[1] + 2*max(2,round(5*scale))
    symbol = chord_symbol(controller)
    if symbol:
        if show_hints:
            _highlight(frame, symbol, margin, height-margin-box_height, scale, large=True)
        else:
            _highlight(frame, symbol, width//2, height-margin-box_height//2,
                       scale, large=True, centered=True)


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
