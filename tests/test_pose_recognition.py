import unittest
from itertools import product
from types import SimpleNamespace
from dataclasses import replace

from core.Finger import FingerName
from core.Hand import Hand
from core.HandPose import HandPose, recognize_pose


def make_hand(extended, side='Left'):
    points = [SimpleNamespace(x=0, y=0, z=0) for _ in range(21)]
    for number, (name, indices) in enumerate(Hand.FINGER_JOINTS.items()):
        chain = [(0, 0), (0, 1), (0, 2), (0, 3)] if name in extended else [(0, 0), (0, 1), (1, 1), (1, 0)]
        for index, (x, y) in zip(indices, chain):
            points[index] = SimpleNamespace(x=number * .05 + x*.01, y=y*.01, z=0)
    return Hand(points, side)


class RecognitionTests(unittest.TestCase):
    def test_thumb_and_middle_never_match_six(self):
        for side in ('Left', 'Right'):
            hand = make_hand({FingerName.THUMB, FingerName.MIDDLE}, side)
            self.assertFalse(HandPose.SIX.matches(hand))
            self.assertIsNone(recognize_pose(hand))

    def test_each_required_down_finger_must_be_folded(self):
        for pose in HandPose:
            from core.HandPose import POSE_PATTERNS
            for pattern in POSE_PATTERNS[pose]:
                for name in pattern.required_down:
                    hand = make_hand(pattern.required_up)
                    hand.fingers = dict(hand.fingers)
                    finger = hand.fingers[name]
                    midpoint = (finger.up_threshold + finger.down_threshold) / 2
                    hand.fingers[name] = replace(finger, angles=(midpoint, 175.0))
                    self.assertFalse(pose.matches(hand), (pose, name))
                    self.assertIsNone(recognize_pose(hand))

    def test_folded_threshold_and_invalid_angles(self):
        finger = make_hand(set()).fingers[FingerName.MIDDLE]
        self.assertTrue(replace(finger, angles=(140.0, 175.0)).is_folded())
        self.assertFalse(replace(finger, angles=(141.0, 175.0)).is_folded())
        self.assertFalse(replace(finger, angles=(90.0, float('nan'))).is_folded())

    def test_observed_index_up_sample(self):
        angles = [(160.8, 146.1), (162.1, 153.2), (96.0, 128.2), (112.3, 132.3), (130.8, 122.3)]
        for side in ('Left', 'Right'):
            hand = make_hand({FingerName.INDEX}, side)
            hand.fingers = {name: replace(hand.fingers[name], angles=pair)
                            for name, pair in zip(FingerName, angles)}
            self.assertEqual(recognize_pose(hand), HandPose.ONE)
            self.assertTrue(hand.is_extended(FingerName.INDEX))

    def test_all_combinations_on_both_hands(self):
        expected = {
            '00000': HandPose.FIST,
            '01000': HandPose.ONE,
            '01100': HandPose.TWO,
            '01110': HandPose.THREE,
            '00111': HandPose.THREE,
            '11100': HandPose.THREE,
            '01111': HandPose.FOUR,
            '11110': HandPose.FOUR,
            '11111': HandPose.FIVE,
            '10000': HandPose.SIX,
            '11000': HandPose.SEVEN,
        }
        for side in ('Left', 'Right'):
            for bits in product('01', repeat=5):
                with self.subTest(side=side, bits=bits):
                    extended = {name for name, bit in zip(FingerName, bits) if bit == '1'}
                    hand = make_hand(extended, side)
                    pose = expected.get(''.join(bits))
                    self.assertEqual(recognize_pose(hand), pose)
                    self.assertEqual([p for p in HandPose if p.matches(hand)], [] if pose is None else [pose])
                    self.assertEqual(hand.finger_count, len(extended))

    def test_invalid_geometry_is_not_a_fist(self):
        hand = Hand([SimpleNamespace(x=0, y=0, z=0) for _ in range(21)], 'Left')
        self.assertIsNone(recognize_pose(hand))
        self.assertFalse(HandPose.FIST.matches(hand))

    def test_rotation_preserves_three(self):
        hand = make_hand({FingerName.MIDDLE, FingerName.RING, FingerName.PINKY})
        points = [SimpleNamespace(x=2+z, y=3+x, z=-1+y) for x, y, z in hand.landmarks]
        self.assertEqual(recognize_pose(Hand(points, 'Right')), HandPose.THREE)
