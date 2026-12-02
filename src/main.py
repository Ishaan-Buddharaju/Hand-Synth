import time
from pathlib import Path

import cv2
import mediapipe as mp

from utils.drawing import draw_labels, draw_landmarks

WIDTH, HEIGHT = 640, 480  # MediaPipe processing resolution
MODEL_PATH = Path(__file__).parent.parent / 'models' / 'hand_landmarker.task'
BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
RunningMode = mp.tasks.vision.RunningMode

def main():
    if not MODEL_PATH.exists():
        raise SystemExit(f"Model not found at {MODEL_PATH} - see README.md")

    options = HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(MODEL_PATH)),
        running_mode=RunningMode.VIDEO,      # synchronous: one result per frame, in order
        num_hands=2,
        min_hand_detection_confidence=0.5,
        min_hand_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )

    cap = cv2.VideoCapture(1, cv2.CAP_AVFOUNDATION)
    last_ts = -1
    with HandLandmarker.create_from_options(options) as landmarker:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("Failed to read frame")
                break
            ts = int(time.monotonic() * 1000)
            if ts <= last_ts:
                continue
            last_ts = ts
            processing_frame = cv2.resize(frame, (WIDTH, HEIGHT), interpolation=cv2.INTER_AREA)
            rgb_frame = cv2.cvtColor(processing_frame, cv2.COLOR_BGR2RGB)
            results = landmarker.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame), ts)
            # Normalized landmarks map directly onto the full-resolution frame.
            draw_landmarks(frame, results, reference_size=(WIDTH, HEIGHT))
            frame = cv2.flip(frame, 1)
            draw_labels(frame, results, reference_size=(WIDTH, HEIGHT), mirrored=True)
            cv2.imshow('Hand Synth', frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
