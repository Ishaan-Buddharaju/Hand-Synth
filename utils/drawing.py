from math import isfinite

import cv2

from core.HandPose import HandPose
from core.Harmony import note_name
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
    """Return the active chord in lead-sheet notation, or an empty string when silent."""
    degree = controller.active_degree
    if not controller.target_notes or degree is None:
        return ''
    harmony = controller.harmony
    letters = 'CDEFGAB'
    letter = letters[(letters.index(harmony.spelling[0]) + degree - 1) % 7]
    natural = dict(zip(letters, (0, 2, 4, 5, 7, 9, 11)))[letter]
    delta = (harmony.note(degree) - natural + 6) % 12 - 6
    accidental = '#' * delta if delta >= 0 else 'b' * -delta
    _, suffix, offsets = controller.patch.chord_spec(
        harmony, degree, controller.active_structure, controller.quality_lever.quality)
    symbol = letter + accidental + suffix
    bass = controller.target_notes[0] % 12
    if bass != harmony.note(degree) % 12:
        tone_index = next(i for i, note in enumerate(controller.chord_root_notes()) if note % 12 == bass)
        bass_degree = degree + offsets[tone_index]
        bass_letter = letters[(letters.index(harmony.spelling[0]) + bass_degree - 1) % 7]
        natural = dict(zip(letters, (0, 2, 4, 5, 7, 9, 11)))[bass_letter]
        delta = (bass - natural + 6) % 12 - 6
        symbol += '/' + bass_letter + ('#' * delta if delta >= 0 else 'b' * -delta)
    return symbol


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
    if not selecting and (show_hints or controller.quality_lever.quality is not None):
        quality = ('Fixed structure' if controller.active_structure in (2,3,4,7)
                   else controller.quality_lever.quality or 'Auto')
        label = f'Quality: {quality}'
        if show_hints and controller.quality_lever.angle is not None:
            label += f' | Right tilt {controller.quality_lever.angle:+.0f} deg'
        y += _highlight(frame, label, margin, y, scale) + gap
    guide = None
    if selecting:
        lever = controller.octave_lever
        if show_hints:
            status = 'Push up/down' if lever.armed else 'Return to center'
            _highlight(frame, status, margin, y, scale)
        guide = ((lever.UP_ZONE, lever.CENTER_MIN, lever.CENTER_MAX, lever.DOWN_ZONE),
                 (lever.position,))
        controls = ['Left 1-7: C-B | Right 1: flat, 2: sharp',
                    'Center then up/down: octave | Both fists: confirm']
    else:
        controls = ['Left 1-7: chord | Fist: stop', 'Both fists: Key Selection']
        controls.append('Right 1: 7th  2: dom7  3: m7b5  4: dim7')
        controls.append('Right 5: 9th  6: 6th  7: 7sus4 | Tilt: minor/major')
    if controller.auto_inversion and not selecting:
        lever = controller.inversion_lever
        label = 'Auto inversion'
        if controller.target_notes:
            label += f' | Bass {note_name(controller.target_notes[0])}'
        if show_hints:
            status = ('No left hand tracked' if lever.top is None else
                      'Push top/wrist' if lever.armed else 'Center hand to arm')
            label += ' | ' + status
            controls.append('Hand top: invert up | Wrist: invert down')
            if lever.top is not None:
                controls.append(f'Top {lever.top:.0%} | Wrist {lever.wrist:.0%} | Center {(lever.top+lever.wrist)/2:.0%}')
        guide = ((lever.TOP_TRIGGER, lever.CENTER_MIN, lever.CENTER_MAX, lever.BOTTOM_TRIGGER),
                 (lever.top, lever.wrist))
        _highlight(frame, label, margin, y, scale)
    controls.append('i: auto inversion | h: hints | d: diagnostics | q: quit')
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
        anchor = width-margin-(round(18*scale) if guide else 0)
        _highlight(frame, line, anchor, y, scale, right=True)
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
    if guide is not None:
        _draw_lever_guide(frame, guide[0], guide[1], scale, margin)


def _draw_lever_guide(frame, zones, positions, scale, margin):
    height, width = frame.shape[:2]
    x = width-margin
    thickness = max(2, round(2*scale))
    cyan, green, yellow = (255, 220, 0), (80, 240, 80), (0, 220, 255)
    start, end = (x, round(zones[0]*height)), (x, round(zones[-1]*height))
    cv2.line(frame, start, end, (0, 0, 0), thickness+2, cv2.LINE_AA)
    cv2.line(frame, start, end, cyan, thickness, cv2.LINE_AA)
    cv2.line(frame, (x, round(zones[1]*height)), (x, round(zones[2]*height)),
             green, thickness+2, cv2.LINE_AA)
    for position in zones:
        a, b = (x-round(8*scale), round(position*height)), (x, round(position*height))
        cv2.line(frame, a, b, (0, 0, 0), thickness+2, cv2.LINE_AA)
        cv2.line(frame, a, b, cyan, thickness, cv2.LINE_AA)
    radius = max(4, round(5*scale))
    for position in positions:
        if position is not None:
            center = (x, round(position*height))
            cv2.circle(frame, center, radius+2, (0, 0, 0), -1, cv2.LINE_AA)
            cv2.circle(frame, center, radius, yellow, -1, cv2.LINE_AA)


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
