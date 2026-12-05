import unittest
from types import SimpleNamespace
from core.QualityLever import QualityLever
from core.PerformanceController import PerformanceController, right_hand_angle
from core.Hand import Handedness
from core.HandPose import HandPose as P
from utils.drawing import chord_symbol


class QualityTests(unittest.TestCase):
    def test_ten_degree_trigger_with_neutral_deadband(self):
        for direction, expected in ((1,'minor'),(-1,'major')):
            lever = QualityLever()
            lever.update(0,0)
            lever.update(0,100)
            lever.update(direction*9,200)
            self.assertIsNone(lever.update(direction*9,300))
            lever.update(direction*10,400)
            self.assertEqual(lever.update(direction*10,500),expected)

    def test_latch_return_revisit_and_opposite(self):
        lever=QualityLever()
        def hold(a,t):
            lever.update(a,t)
            return lever.update(a,t+100)
        self.assertIsNone(hold(40,0))
        hold(0,200)
        self.assertEqual(hold(40,400),'minor')
        self.assertEqual(hold(0,600),'minor')
        self.assertEqual(hold(None,800),'minor')
        self.assertEqual(hold(40,1000),'minor')
        self.assertIsNone(hold(0,1200))
        self.assertEqual(hold(-40,1400),'major')
        self.assertEqual(hold(40,1600),'minor')

    def test_controller_quality_preserves_inversion_and_resets_new_chord(self):
        c=PerformanceController(chord_hold_ms=100)
        c.toggle_auto_inversion()
        for t in (0,100,200):
            c.update(P.ONE,None,t,right_angle=0)
        for t in (300,400):
            c.update(P.ONE,None,t,right_angle=40)
        self.assertEqual(c.target_notes,(60,63,67))
        self.assertEqual(chord_symbol(c),'Cm')
        for t,top,wrist in ((500,.4,.6),(600,.4,.6),(700,.1,.5),(800,.1,.5)):
            c.update(P.ONE,None,t,left_top_y=top,left_wrist_y=wrist)
        self.assertEqual(c.target_notes,(63,67,72))
        self.assertEqual(chord_symbol(c),'Cm/Eb')
        c.update(P.ONE,P.FIST,900)
        self.assertEqual(c.target_notes,(63,67,72))
        for t in (1000,1100):
            c.update(P.ONE,None,t,right_angle=-40)
        self.assertEqual(c.target_notes,(64,67,72))
        self.assertEqual(chord_symbol(c),'C/E')
        c.update(P.TWO,None,1200,right_angle=-40)
        c.update(P.TWO,None,1300,right_angle=-40)
        self.assertIsNone(c.quality_lever.quality)
        self.assertEqual(set(n%12 for n in c.target_notes),{2,5,9})
        self.assertTrue(chord_symbol(c).startswith('Dm'))
        c.update(P.TWO,None,1500,right_angle=-40)
        self.assertIsNone(c.quality_lever.quality)

    def test_angle_uses_aspect_corrected_axis_and_unique_right(self):
        hand=SimpleNamespace(handedness=Handedness.RIGHT)
        points=[SimpleNamespace(x=.5,y=.5) for _ in range(21)]
        points[9]=SimpleNamespace(x=.6,y=.3)
        angle=right_hand_angle([hand],[points],(1000,500))
        self.assertAlmostEqual(angle,45)
        self.assertIsNone(right_hand_angle([hand,hand],[points,points],(1000,500)))
