import cv2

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

def draw_labels(frame, result, reference_size=(640, 480), mirrored=False):
    """Draw readable labels, mapping wrist positions if the display is mirrored."""
    if result is None:
        return
    h, w = frame.shape[:2]
    scale = min(w / reference_size[0], h / reference_size[1])
    thickness = max(1, round(2 * scale))
    for landmarks, handedness in zip(result.hand_landmarks, result.handedness):
        x, y = int(landmarks[0].x * w), int(landmarks[0].y * h)
        if mirrored:
            x = w - 1 - x
        cat = handedness[0]
        cv2.putText(frame, f"{cat.category_name} {cat.score:.2f}",
                    (x - round(20 * scale), y + round(25 * scale)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6 * scale, (255, 255, 255), thickness)
