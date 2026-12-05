import unittest
from types import SimpleNamespace

from core.Hand import Handedness
from core.HandPose import HandPose as P
from core.OctaveLever import OctaveLever
from core.PerformanceController import PerformanceController, left_palm_position


class LeverTests(unittest.TestCase):
    def test_tracked_unknown_or_fist_can_operate_lever(self):
        for pose in (None, P.FIST):
            c = PerformanceController(chord_hold_ms=100)
            c.update(P.FIST,P.FIST,0)
            c.update(P.FIST,P.FIST,100)
            for time, y in ((200,.5),(300,.5),(400,.2),(500,.2)):
                self.assertEqual(c.update(pose,None,time,left_palm_y=y),())
            self.assertEqual(c.candidate_octave,1)
            self.assertEqual(c.candidate_key.spelling,'C')
            c.update(pose,None,600,left_palm_y=None)
            self.assertFalse(c.octave_lever.armed)
            self.assertIsNone(c.octave_lever.position)

    def test_center_push_hold_and_return(self):
        lever = OctaveLever()
        self.assertEqual(lever.update(.2,0),0)
        self.assertEqual(lever.update(.2,1000),0)
        lever.update(.5,1100)
        lever.update(.5,1149)
        self.assertFalse(lever.armed)
        lever.update(.5,1150)
        self.assertTrue(lever.armed)
        self.assertEqual(lever.update(.2,1300),0)
        self.assertEqual(lever.update(.2,1349),0)
        self.assertEqual(lever.update(.2,1350),1)
        self.assertEqual(lever.update(.2,10000),0)
        self.assertEqual(lever.update(.8,10100),0)
        self.assertEqual(lever.update(.8,10200),0)
        lever.update(.5,10300)
        lever.update(.5,10400)
        lever.update(.8,10500)
        self.assertEqual(lever.update(.8,10600),-1)

    def test_tracking_loss_and_short_zone_visit(self):
        lever = OctaveLever()
        lever.update(.5,0)
        lever.update(.5,100)
        lever.update(.2,200)
        self.assertEqual(lever.update(.35,250),0)
        lever.update(.2,300)
        self.assertEqual(lever.update(.2,349),0)
        lever.update(None,400)
        lever.update(.2,500)
        self.assertEqual(lever.update(.2,1000),0)
        self.assertFalse(lever.armed)

    def test_confirm_range_and_silence(self):
        c = PerformanceController(chord_hold_ms=100)
        c.update(P.FIST,P.FIST,0)
        c.update(P.FIST,P.FIST,100)
        time = 200
        for destination, expected in ((.2,1),(.2,2),(.2,2),(.8,1),(.8,0),(.8,-1),(.8,-2),(.8,-2)):
            for y in (.5,.5,destination,destination):
                self.assertEqual(c.update(P.ONE,None,time,left_palm_y=y),())
                time += 100
            self.assertEqual(c.candidate_octave,expected)
            self.assertEqual(c.patch.octave_shift,0)
        c.update(P.FIST,P.FIST,time)
        c.update(P.FIST,P.FIST,time+100)
        self.assertEqual(c.patch.octave_shift,-2)
        c.update(P.ONE,None,time+200)
        self.assertEqual(c.update(P.ONE,None,time+300),(36,40,43))

    def test_palm_uses_unique_left_and_ignores_fingertips(self):
        left = SimpleNamespace(handedness=Handedness.LEFT)
        points = [SimpleNamespace(y=.9) for _ in range(21)]
        for index in (0,5,9,13,17):
            points[index].y = .5
        self.assertEqual(left_palm_position([left],[points]),.5)
        self.assertIsNone(left_palm_position([left,left],[points,points]))
