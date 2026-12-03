import math
import unittest
from types import SimpleNamespace

from core.Hand import Hand
from core.Finger import FingerName


class ImageGeometryTests(unittest.TestCase):
    def test_image_angles_ignore_depth_and_preserve_rotation(self):
        world = [SimpleNamespace(x=i*.01, y=0, z=i*.1) for i in range(21)]
        for theta in (0, .7, 1.8, math.pi):
            for mirror in (-1, 1):
                points = [SimpleNamespace(x=.5, y=.5, z=999) for _ in range(21)]
                for index, (x, y) in zip((5, 6, 7, 8), ((0,0), (40,0), (40,40), (40,80))):
                    x, y = mirror*x, y
                    rx, ry = x*math.cos(theta)-y*math.sin(theta), x*math.sin(theta)+y*math.cos(theta)
                    points[index] = SimpleNamespace(x=(320+rx)/640, y=(240+ry)/480, z=index*100)
                hand = Hand(world, 'Left', image_landmarks=points, image_size=(640,480))
                angles = hand.fingers[FingerName.INDEX].angles
                self.assertAlmostEqual(angles[0], 90)
                self.assertAlmostEqual(angles[1], 180)
                self.assertEqual(hand.world_landmarks[8][2], .8)
                self.assertEqual(hand.geometry_space, '2D')

    def test_image_parameters_must_be_paired(self):
        points = [SimpleNamespace(x=0,y=0,z=0) for _ in range(21)]
        with self.assertRaises(ValueError):
            Hand(points, 'Left', image_landmarks=points)
        with self.assertRaises(ValueError):
            Hand(points, 'Left', image_landmarks=points, image_size=(0,480))
