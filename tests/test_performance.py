import unittest
from types import SimpleNamespace

from core.Hand import Handedness
from core.HandPose import HandPose as P
from core.Harmony import Harmony
from core.PerformanceController import (
    PerformanceController,
    PerformanceMode,
    select_hand_poses,
)
from core.SynthPatch import SynthPatch


class HarmonyTests(unittest.TestCase):
    def test_all_chords(self):
        patch = SynthPatch()
        expected = [(60,64,67), (62,65,69), (64,67,71), (65,69,72), (67,71,74), (69,72,76), (71,74,77)]
        for degree, notes in enumerate(expected, 1):
            self.assertEqual(patch.notes(Harmony(), degree), notes)
            self.assertEqual(patch.notes(Harmony(62, 'D'), degree), tuple(n+2 for n in notes))

    def test_keys_and_octaves(self):
        self.assertEqual(Harmony.from_letter(1,-1), Harmony(59,'Cb'))
        self.assertEqual(Harmony.from_letter(7,1), Harmony(72,'B#'))
        self.assertEqual(Harmony.from_letter(6,-1), Harmony(68,'Ab'))
        self.assertEqual(Harmony.from_letter(4,1), Harmony(66,'F#'))
        self.assertEqual(SynthPatch(octave_shift=-1).notes(Harmony(),1), (48,52,55))


class ControllerTests(unittest.TestCase):
    def test_default_chord_delay_is_250ms_but_stop_and_modes_remain_100ms(self):
        c = PerformanceController()
        self.assertEqual(c.update(P.ONE,None,0), ())
        self.assertEqual(c.update(P.ONE,None,100), ())
        self.assertEqual(c.update(P.ONE,None,249), ())
        self.assertEqual(c.update(P.ONE,None,250), (60,64,67))
        c.update(P.TWO,None,300)
        self.assertEqual(c.update(P.TWO,None,549), (60,64,67))
        self.assertEqual(c.update(P.TWO,None,550), (62,65,69))
        c.update(P.FIST,None,600)
        self.assertEqual(c.update(P.FIST,None,700), ())
        c.update(P.FIST,P.FIST,800)
        c.update(P.FIST,P.FIST,900)
        self.assertEqual(c.mode,PerformanceMode.KEY)
        c.update(P.FOUR,P.TWO,1000)
        c.update(P.FOUR,P.TWO,1100)
        self.assertEqual(c.candidate_key.spelling,'F#')

    def setUp(self):
        self.c = PerformanceController(chord_hold_ms=100)

    def hold(self, left, right, start):
        self.c.update(left,right,start)
        return self.c.update(left,right,start+100)

    def test_stability_gaps_and_release(self):
        self.assertEqual(self.c.update(P.ONE,None,0), ())
        self.assertEqual(self.c.update(P.ONE,None,99), ())
        self.assertEqual(self.c.update(P.ONE,None,100), (60,64,67))
        self.c.update(P.TWO,None,200)
        self.c.update(None,None,250)
        self.assertEqual(self.c.update(P.TWO,None,300), (60,64,67))
        self.assertEqual(self.c.update(P.TWO,None,400), (62,65,69))
        self.assertEqual(self.c.update(None,None,5000), (62,65,69))
        self.assertEqual(self.hold(P.FIST,None,6000), ())

    def test_silent_key_entry_confirm_and_rearm(self):
        self.hold(P.THREE,None,0)
        self.assertEqual(self.hold(P.FIST,P.FIST,200), ())
        self.assertEqual(self.c.mode, PerformanceMode.KEY)
        self.c.update(P.FIST,P.FIST,2000)
        self.assertEqual(self.c.mode, PerformanceMode.KEY)
        self.assertEqual(self.hold(P.SIX,P.ONE,2100), ())
        self.assertEqual(self.c.candidate_key.spelling, 'Ab')
        self.assertEqual(self.c.harmony.spelling, 'C')
        self.assertEqual(self.hold(P.FIST,P.FIST,2300), ())
        self.assertEqual(self.c.harmony.spelling, 'Ab')
        self.assertEqual(self.c.mode, PerformanceMode.PERFORMANCE)
        self.c.update(P.FIST,P.FIST,4000)
        self.assertEqual(self.c.target_notes, ())
        self.assertEqual(self.c.mode, PerformanceMode.PERFORMANCE)
        self.assertEqual(self.hold(P.TWO,None,4100), (70,73,77))

    def test_modifiers_and_invalid_candidates(self):
        self.hold(P.FIST,P.FIST,0)
        self.hold(P.FOUR,P.TWO,200)
        self.assertEqual(self.c.candidate_key.spelling,'F#')
        self.hold(P.SEVEN,P.THREE,400)
        self.assertEqual(self.c.candidate_key.spelling,'F#')
        self.hold(None,P.ONE,600)
        self.assertEqual(self.c.candidate_key.spelling,'F#')
        self.hold(P.FOUR,None,800)
        self.assertEqual(self.c.candidate_key.spelling,'F')
        self.hold(P.SIX,P.FIST,1000)
        self.assertEqual(self.c.candidate_key.spelling,'A')

    def test_short_release_does_not_rearm(self):
        self.hold(P.FIST,P.FIST,0)
        self.c.update(P.ONE,None,200)
        self.c.update(P.FIST,P.FIST,250)
        self.c.update(P.FIST,P.FIST,1000)
        self.assertEqual(self.c.mode,PerformanceMode.KEY)

    def test_key_selection_and_fist_remain_silent_without_committing(self):
        self.hold(P.FIST,P.FIST,0)
        self.hold(P.SIX,P.ONE,200)
        preview = ()
        self.assertEqual(self.c.update(P.FIST,P.ONE,400), preview)
        self.assertEqual(self.c.update(P.FIST,P.ONE,499), preview)
        self.assertEqual(self.c.update(P.FIST,P.ONE,500), ())
        self.assertEqual(self.c.mode,PerformanceMode.KEY)
        self.assertEqual(self.c.harmony.spelling,'C')
        self.assertEqual(self.c.candidate_key.spelling,'Ab')
        self.assertEqual(self.c.update(None,None,600), ())
        self.assertEqual(self.hold(P.SIX,P.ONE,700), preview)

    def test_left_fist_stops_with_any_non_fist_right_pose(self):
        for right in (None, P.ONE, P.TWO, P.THREE, P.FOUR, P.FIVE, P.SIX, P.SEVEN):
            for key_mode in (False, True):
                self.c = PerformanceController(chord_hold_ms=100)
                if key_mode:
                    self.hold(P.FIST,P.FIST,0)
                else:
                    self.hold(P.ONE,None,0)
                self.assertEqual(bool(self.c.target_notes), not key_mode)
                self.assertEqual(self.hold(P.FIST,right,200), ())

    def test_timestamp_reversal(self):
        self.c.update(None,None,10)
        with self.assertRaises(ValueError):
            self.c.update(None,None,9)

    def test_unique_handedness_only(self):
        left = SimpleNamespace(handedness=Handedness.LEFT)
        right = SimpleNamespace(handedness=Handedness.RIGHT)
        self.assertEqual(select_hand_poses([right,left],[P.SEVEN,P.ONE]),(P.ONE,P.SEVEN))
        self.assertEqual(select_hand_poses([left,left],[P.ONE,P.TWO]),(None,None))
        self.assertEqual(select_hand_poses([right],[P.THREE]),(None,P.THREE))
