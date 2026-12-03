import unittest
from types import SimpleNamespace

from core.Finger import FingerName
from core.Hand import Hand


def palm_points(tucked=True):
    points = [(0.0, 0.0, 0.0)] * 21
    points[5], points[9], points[17] = (-.03, .08, 0), (0, .09, 0), (.03, .08, 0)
    for i in range(1, 5):
        x = -.06 + .02*i if tucked else -.02 - .02*i
        points[i] = (x, .025 + .005*i, .01)
    return points


class ThumbPositionTests(unittest.TestCase):
    def test_straight_tucked_thumb_is_down_for_rotations_and_both_hands(self):
        for mirror, side in ((1, 'Left'), (-1, 'Right')):
            for rotate in (False, True):
                points = []
                for x, y, z in palm_points():
                    x *= mirror
                    if rotate:
                        x, y, z = 2 + 3*z, -1 + 3*x, 4 + 3*y
                    points.append(SimpleNamespace(x=x, y=y, z=z))
                thumb = Hand(points, side).fingers[FingerName.THUMB]
                self.assertTrue(thumb.tucked_across_palm)
                self.assertTrue(thumb.is_folded())
                self.assertFalse(thumb.is_extended())
                self.assertAlmostEqual(thumb.angles[0], 180)

    def test_outward_thumb_is_still_extended(self):
        hand = Hand([SimpleNamespace(x=x, y=y, z=z) for x, y, z in palm_points(False)], 'Left')
        thumb = hand.fingers[FingerName.THUMB]
        self.assertFalse(thumb.tucked_across_palm)
        self.assertTrue(thumb.is_extended())
        self.assertFalse(thumb.is_folded())
