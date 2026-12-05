import time
from contextlib import ExitStack

import cv2
import mediapipe as mp

from audio.SynthEngine import SynthEngine
from core.Hand import Hand
from core.HandPose import recognize_pose
from core.PerformanceController import (
    PerformanceController,
    left_palm_position,
    left_hand_anchors,
    right_hand_angle,
    select_hand_poses,
)
from utils.drawing import draw_landmarks, draw_performance
from utils.mediapipe import mediapipe_init

WIDTH, HEIGHT = 640, 480  # MediaPipe processing resolution
WINDOW = 'Hand Synth'

def main():
    controller = PerformanceController()
    with ExitStack() as resources, SynthEngine() as synth, mediapipe_init() as landmarker:
        resources.callback(cv2.destroyAllWindows)
        cv2.namedWindow(WINDOW)
        cap = cv2.VideoCapture(1, cv2.CAP_AVFOUNDATION)
        resources.callback(cap.release)
        last_ts = -1
        show_debug = False
        show_hints = True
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
            hands = [
                Hand(world, handedness[0].category_name,
                     image_landmarks=image, image_size=(frame.shape[1], frame.shape[0]))
                for world, image, handedness in zip(
                    results.hand_world_landmarks, results.hand_landmarks, results.handedness
                )
            ]
            poses = [recognize_pose(hand) for hand in hands]
            left_pose, right_pose = select_hand_poses(hands, poses)
            top_y, wrist_y = left_hand_anchors(hands, results.hand_landmarks)
            synth.set_notes(controller.update(
                left_pose, right_pose, ts,
                left_palm_y=left_palm_position(hands, results.hand_landmarks),
                left_top_y=top_y, left_wrist_y=wrist_y,
                right_angle=right_hand_angle(hands, results.hand_landmarks,
                                             (frame.shape[1],frame.shape[0])),
            ))
            synth.check_health()

            # Normalized landmarks map directly onto the full-resolution frame.
            draw_landmarks(frame, results, reference_size=(WIDTH, HEIGHT))
            frame = cv2.flip(frame, 1)
            draw_performance(frame, controller, synth.underflows,
                             debug_hands=hands if show_debug and show_hints else None,
                             show_hints=show_hints)
            cv2.imshow(WINDOW, frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord('d'):
                show_debug = not show_debug
            elif key == ord('h'):
                show_hints = not show_hints
            elif key in (ord('i'), ord('I')):
                controller.toggle_auto_inversion()
                synth.set_notes(controller.target_notes)
            elif key == ord('q'):
                break

if __name__ == "__main__":
    main()
