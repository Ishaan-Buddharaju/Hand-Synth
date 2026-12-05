import unittest
from types import SimpleNamespace
from core.Hand import Handedness
from core.HandPose import HandPose as P
from core.PerformanceController import PerformanceController, left_hand_anchors
from core.InversionLever import InversionLever
from core.Voicing import closest_voicing, step_inversion
from utils.drawing import chord_symbol


class InversionTests(unittest.TestCase):
    def test_wider_neutral_band_arms_without_triggering(self):
        for top, wrist in ((.15, .65), (.35, .85)):
            lever = InversionLever()
            self.assertEqual(lever.update(top, wrist, 0), 0)
            self.assertEqual(lever.update(top, wrist, 100), 0)
            self.assertTrue(lever.armed)

    def test_full_octave_endpoints_and_bounds(self):
        c = PerformanceController(chord_hold_ms=100)
        c.toggle_auto_inversion()
        c.update(P.ONE,None,0)
        c.update(P.ONE,None,100)
        time = 200
        sequence = [(1,(64,67,72)), (1,(67,72,76)), (1,(72,76,79)), (1,(72,76,79)),
                    (-1,(67,72,76)), (-1,(64,67,72)), (-1,(60,64,67)),
                    (-1,(55,60,64)), (-1,(52,55,60)), (-1,(48,52,55)), (-1,(48,52,55))]
        for direction, expected in sequence:
            edge = (.1,.5) if direction > 0 else (.4,.9)
            for top,wrist in ((.4,.6),(.4,.6),edge,edge):
                c.update(P.ONE,None,time,left_top_y=top,left_wrist_y=wrist)
                time += 100
            self.assertEqual(c.target_notes,expected)

    def test_tall_index_pose_can_arm_and_shift_in_both_directions(self):
        c = PerformanceController(chord_hold_ms=100)
        c.toggle_auto_inversion()
        c.update(P.ONE,None,0)
        c.update(P.ONE,None,100)
        for time in (200,300):
            c.update(P.ONE,None,time,left_top_y=.25,left_wrist_y=.75)
        self.assertTrue(c.inversion_lever.armed)
        c.update(P.ONE,None,400,left_top_y=.14,left_wrist_y=.64)
        self.assertEqual(c.update(P.ONE,None,500,left_top_y=.14,left_wrist_y=.64),(64,67,72))
        self.assertEqual(c.update(P.ONE,None,1000,left_top_y=.14,left_wrist_y=.64),(64,67,72))
        for time in (1100,1200):
            c.update(P.ONE,None,time,left_top_y=.25,left_wrist_y=.75)
        c.update(P.ONE,None,1300,left_top_y=.36,left_wrist_y=.86)
        self.assertEqual(c.update(P.ONE,None,1400,left_top_y=.36,left_wrist_y=.86),(60,64,67))

    def test_nearest_chords_and_register(self):
        self.assertEqual(closest_voicing((60,64,67),()),(60,64,67))
        self.assertEqual(closest_voicing((65,69,72),(60,64,67)),(60,65,69))
        self.assertEqual(closest_voicing((65,69,72),(64,67,72)),(65,69,72))
        self.assertEqual(closest_voicing((65,69,72),(72,76,79)),(72,77,81))
        self.assertEqual(step_inversion((60,64,67),1),(64,67,72))
        self.assertEqual(step_inversion((60,64,67),-1),(55,60,64))
        self.assertEqual(step_inversion((0,4,7),-1),(0,4,7))
        self.assertEqual(step_inversion((120,124,127),1),(120,124,127))

    def test_controller_hold_toggle_and_manual_shift_persists(self):
        c=PerformanceController(chord_hold_ms=100)
        c.toggle_auto_inversion()
        c.update(P.ONE,None,0)
        self.assertEqual(c.target_notes,())
        c.update(P.ONE,None,99)
        self.assertEqual(c.target_notes,())
        self.assertEqual(c.update(P.ONE,None,100),(60,64,67))
        c.update(P.ONE,None,200,left_top_y=.4,left_wrist_y=.6)
        c.update(P.ONE,None,300,left_top_y=.4,left_wrist_y=.6)
        c.update(P.ONE,None,400,left_top_y=.1,left_wrist_y=.5)
        self.assertEqual(c.update(P.ONE,None,500,left_top_y=.1,left_wrist_y=.5),(64,67,72))
        self.assertEqual(chord_symbol(c),'C/E')
        self.assertEqual(c.update(P.ONE,None,1000,left_top_y=.1,left_wrist_y=.5),(64,67,72))
        self.assertEqual(c.update(P.FOUR,None,1100),(64,67,72))
        self.assertEqual(c.update(P.FOUR,None,1200),(65,69,72))
        c.update(P.ONE,None,1300)
        self.assertEqual(c.update(P.ONE,None,1400),(64,67,72))
        c.toggle_auto_inversion()
        self.assertEqual(c.target_notes,(60,64,67))

    def test_inversions_disabled_and_key_lever_unchanged(self):
        c=PerformanceController(chord_hold_ms=100)
        for time,y in ((0,.4),(100,.4),(200,.1),(300,.1)):
            c.update(P.ONE,None,time,left_top_y=y,left_wrist_y=.6)
        self.assertEqual(c.target_notes,(60,64,67))
        c.toggle_auto_inversion()
        c.update(P.FIST,P.FIST,400)
        c.update(P.FIST,P.FIST,500)
        for time,y in ((600,.5),(700,.5),(800,.2),(900,.2)):
            c.update(P.ONE,None,time,left_palm_y=y,left_top_y=.4,left_wrist_y=.6)
        self.assertEqual(c.candidate_octave,1)
        self.assertEqual(c.target_notes,())

    def test_anchors_and_single_step_rearm(self):
        left=SimpleNamespace(handedness=Handedness.LEFT)
        points=[SimpleNamespace(y=.4) for _ in range(21)]
        points[0].y=.65
        points[12].y=.12
        self.assertEqual(left_hand_anchors([left],[points]),(.12,.65))
        self.assertEqual(left_hand_anchors([left,left],[points,points]),(None,None))
        lever=InversionLever()
        for time in (0,100,1000):
            self.assertEqual(lever.update(.1,.5,time),0)
        lever.update(.4,.6,1100); lever.update(.4,.6,1200)
        lever.update(.1,.5,1300)
        self.assertEqual(lever.update(.1,.5,1400),1)
        self.assertEqual(lever.update(.1,.5,5000),0)
        lever.update(.4,.6,5100); lever.update(.4,.6,5200)
        lever.update(.4,.9,5300)
        self.assertEqual(lever.update(.4,.9,5400),-1)
        lever.update(None,None,5500)
        self.assertFalse(lever.armed)

    def test_fist_and_key_change_reset_voicing_reference(self):
        c=PerformanceController(chord_hold_ms=100)
        c.toggle_auto_inversion()
        c.update(P.SEVEN,None,0); c.update(P.SEVEN,None,100)
        c.update(P.FIST,None,200); c.update(P.FIST,None,300)
        c.update(P.ONE,None,400)
        self.assertEqual(c.update(P.ONE,None,500),(60,64,67))
