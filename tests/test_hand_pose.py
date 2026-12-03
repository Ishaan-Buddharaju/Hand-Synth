import math
import unittest
from types import SimpleNamespace

from core.Finger import FingerName
from core.Hand import Handedness, Hand


def straight_hand():
    points = [SimpleNamespace(x=0.0, y=0.0, z=0.0) for _ in range(21)]
    for finger_number, indices in enumerate(Hand.FINGER_JOINTS.values()):
        for joint_number, index in enumerate(indices):
            points[index] = SimpleNamespace(x=finger_number * .02, y=joint_number * .01, z=0.0)
    return points


class HandTests(unittest.TestCase):
    def test_straight_fingers_and_handedness(self):
        for side in Handedness:
            hand = Hand(straight_hand(), side.value)
            self.assertEqual(hand.handedness, side)
            self.assertEqual(hand.finger_count, 5)
            for finger in hand.fingers.values():
                for angle in finger.angles:
                    self.assertAlmostEqual(angle, 180)

    def test_bent_index_is_not_extended(self):
        points = straight_hand()
        points[7] = SimpleNamespace(x=.03, y=.01, z=0.0)
        points[8] = SimpleNamespace(x=.04, y=.01, z=0.0)
        hand = Hand(points, "Left")
        self.assertFalse(hand.is_extended(FingerName.INDEX))
        self.assertEqual(hand.finger_count, 4)

    def test_rotation_translation_and_scale_preserve_angles(self):
        points = straight_hand()
        rotated = [SimpleNamespace(x=2 + 3*p.z, y=-1 + 3*p.x, z=4 + 3*p.y) for p in points]
        hand = Hand(rotated, "Right")
        self.assertEqual(hand.finger_count, 5)
        for finger in hand.fingers.values():
            for angle in finger.angles:
                self.assertAlmostEqual(angle, 180)

    def test_degenerate_bones_do_not_count_as_extended(self):
        points = [SimpleNamespace(x=0, y=0, z=0) for _ in range(21)]
        hand = Hand(points, "Left")
        self.assertEqual(hand.finger_count, 0)
        self.assertTrue(math.isnan(hand.fingers[FingerName.THUMB].angles[0]))

    def test_copied_landmarks_and_read_only_mapping(self):
        points = straight_hand()
        hand = Hand(points, "Left")
        points[8].x = 100
        self.assertEqual(hand.finger_count, 5)
        with self.assertRaises(TypeError):
            Hand.FINGER_JOINTS[FingerName.INDEX] = (0, 1, 2, 3)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            Hand([], "Left")
        with self.assertRaises(ValueError):
            Hand(straight_hand(), "Unknown")
        hand = Hand(straight_hand(), "Left")
        with self.assertRaises(ValueError):
            hand.is_extended("index", threshold=0)


if __name__ == "__main__":
    unittest.main()
