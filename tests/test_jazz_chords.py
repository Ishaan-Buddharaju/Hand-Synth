import unittest
import numpy as np
from core.SynthPatch import SynthPatch
from core.Harmony import Harmony
from core.HandPose import HandPose as P
from core.PerformanceController import PerformanceController
from core.Voicing import closest_voicing, step_inversion
from audio.SynthEngine import SynthEngine
from utils.drawing import chord_symbol


class JazzTests(unittest.TestCase):
    def test_all_structures_and_symbols(self):
        expected = [((60,64,67), 'C'), ((60,64,67,71),'Cmaj7'),
                    ((60,64,67,70),'C7'), ((60,63,66,70),'Cm7b5'),
                    ((60,63,66,69),'Cdim7'), ((60,64,67,71,74),'Cmaj9'),
                    ((60,64,67,69),'C6'), ((60,65,67,70),'C7sus4')]
        c=PerformanceController()
        for number,(notes,symbol) in enumerate(expected):
            right=P(number)
            t=number*1000
            c.update(P.ONE,right,t)
            c.update(P.ONE,right,t+249)
            c.update(P.ONE,right,t+250)
            self.assertEqual(c.target_notes,notes)
            self.assertEqual(chord_symbol(c),symbol)

    def test_explicit_qualities_ignore_tilt_and_minor_sixth(self):
        patch=SynthPatch()
        for structure in (2,3,4,7):
            expected=patch.chord_notes(Harmony(),1,structure)
            for quality in ('major','minor'):
                self.assertEqual(patch.chord_notes(Harmony(),1,structure,quality),expected)
        self.assertEqual(patch.chord_notes(Harmony(),1,6,'minor'),(60,63,67,69))
        self.assertEqual(patch.chord_notes(Harmony(),2,1),(62,65,69,72))
        self.assertEqual(patch.chord_notes(Harmony(),5,1),(67,71,74,77))
        self.assertEqual(patch.chord_spec(Harmony(),3,5)[1],'m7(b9)')

    def test_minor_251_and_missing_right_restores_triad(self):
        c=PerformanceController()
        c.update(P.TWO,P.THREE,0);c.update(P.TWO,P.THREE,250)
        self.assertEqual(chord_symbol(c),'Dm7b5')
        c.update(P.FIVE,P.TWO,500);c.update(P.FIVE,P.TWO,750)
        self.assertEqual(chord_symbol(c),'G7')
        c.update(P.ONE,P.SIX,1000,right_angle=0)
        c.update(P.ONE,P.SIX,1250,right_angle=0)
        c.update(P.ONE,P.SIX,1350,right_angle=0)
        c.update(P.ONE,P.SIX,1400,right_angle=40)
        c.update(P.ONE,P.SIX,1500,right_angle=40)
        self.assertEqual(c.target_notes,(60,63,67,69))
        self.assertEqual(chord_symbol(c),'Cm6')
        c.update(P.ONE,None,1600);c.update(P.ONE,None,1850)
        self.assertEqual(c.target_notes,(60,63,67))
        self.assertEqual(chord_symbol(c),'Cm')

    def test_five_note_audio_and_inversion_endpoints(self):
        root=(60,64,67,71,74)
        engine=SynthEngine()
        engine.set_notes(root)
        audio=np.zeros(512,dtype=np.float32)
        engine.render_into(audio)
        self.assertTrue(np.isfinite(audio).all())
        self.assertGreater(np.max(np.abs(audio)),0)
        self.assertLessEqual(np.max(np.abs(audio)),.25)
        notes=root
        for _ in range(20):
            notes=step_inversion(notes,1,root)
        self.assertEqual(notes,tuple(n+12 for n in root))
        for _ in range(30):
            notes=step_inversion(notes,-1,root)
        self.assertEqual(notes,tuple(n-12 for n in root))
        chosen=closest_voicing(root,(72,76,79))
        self.assertEqual(len(chosen),5)
        self.assertEqual(set(n%12 for n in chosen),set(n%12 for n in root))

    def test_key_selection_right_controls_still_select_accidentals(self):
        c=PerformanceController()
        c.update(P.FIST,P.FIST,0);c.update(P.FIST,P.FIST,100)
        c.update(P.SIX,P.ONE,200);c.update(P.SIX,P.ONE,300)
        self.assertEqual(c.candidate_key.spelling,'Ab')
        self.assertEqual(c.target_notes,())
