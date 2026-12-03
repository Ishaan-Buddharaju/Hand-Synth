from contextlib import contextmanager
from pathlib import Path

import mediapipe as mp

WIDTH, HEIGHT = 640, 480  # MediaPipe processing resolution
MODEL_PATH = Path(__file__).parent.parent / 'models' / 'hand_landmarker.task'
BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
RunningMode = mp.tasks.vision.RunningMode

@contextmanager
def mediapipe_init(confidence=0.50):
    if not 0.0 < confidence <= 1.0:
        raise ValueError("confidence must be greater than 0 and at most 1")
    if not MODEL_PATH.exists():
        raise SystemExit(f"Model not found at {MODEL_PATH} - see README.md")
    # CPU avoids the macOS GPU tracking failures observed with this model.
    # base_options = BaseOptions(
    #     model_asset_path=str(MODEL_PATH),
    #     delegate=BaseOptions.Delegate.GPU,
    # )
    base_options = BaseOptions(
        model_asset_path=str(MODEL_PATH),
        delegate=BaseOptions.Delegate.CPU,
    )

    options = HandLandmarkerOptions(
        base_options=base_options,
        running_mode=RunningMode.VIDEO,      # synchronous: one result per frame, in order
        num_hands=2,
        min_hand_detection_confidence=confidence,
        min_hand_presence_confidence=confidence,
        # Hand association requires a strictly positive similarity threshold.
        min_tracking_confidence=confidence,
    )
    with HandLandmarker.create_from_options(options) as landmarker:
        yield landmarker
