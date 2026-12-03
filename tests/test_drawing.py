import unittest
from types import SimpleNamespace
from unittest.mock import patch

from core.HandPose import HandPose
from utils.drawing import draw_labels


class LabelTests(unittest.TestCase):
    def setUp(self):
        self.frame = SimpleNamespace(shape=(960, 1280, 3))
        self.result = SimpleNamespace(
            hand_landmarks=[[SimpleNamespace(x=.25, y=.5)], [SimpleNamespace(x=.75, y=.5)]],
            handedness=[[SimpleNamespace(category_name='Left', score=.9)],
                        [SimpleNamespace(category_name='Right', score=.8)]],
        )

    @patch('utils.drawing.cv2.putText')
    def test_two_hand_labels_follow_mirrored_wrists(self, put_text):
        draw_labels(self.frame, self.result, mirrored=True, poses=[HandPose.THREE, HandPose.SEVEN])
        self.assertEqual(put_text.call_count, 2)
        left, right = [call.args for call in put_text.call_args_list]
        self.assertEqual(left[1:3], ('Left 0.90 | Pose: 3', (919, 530)))
        self.assertEqual(right[1:3], ('Right 0.80 | Pose: 7', (279, 530)))

    @patch('utils.drawing.cv2.putText')
    def test_fist_unknown_and_no_hands(self, put_text):
        draw_labels(self.frame, self.result, poses=[HandPose.FIST, None])
        self.assertIn('Pose: Fist', put_text.call_args_list[0].args[1])
        self.assertIn('Pose: Unknown', put_text.call_args_list[1].args[1])
        put_text.reset_mock()
        draw_labels(self.frame, SimpleNamespace(hand_landmarks=[], handedness=[]), poses=[])
        put_text.assert_not_called()
