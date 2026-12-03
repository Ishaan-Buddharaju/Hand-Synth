import unittest

import numpy as np

from core.HandPose import HandPose as P
from core.Harmony import Harmony
from core.PerformanceController import PerformanceController
from utils.drawing import _highlight, chord_symbol, draw_performance


class OverlayTests(unittest.TestCase):
    def test_enharmonic_key_labels(self):
        self.assertEqual(Harmony().key_label, 'C / B#')
        self.assertEqual(Harmony.from_letter(6,-1).key_label, 'Ab / G#')
        self.assertEqual(Harmony.from_letter(7,1).key_label, 'B# / C')
        self.assertEqual(Harmony.from_letter(2).key_label, 'D / C##')

    def test_hidden_hints_center_chord_and_silence_draws_nothing(self):
        controller = PerformanceController()
        frame = np.full((480,640,3),200,dtype=np.uint8)
        draw_performance(frame,controller,show_hints=False)
        self.assertTrue(np.all(frame[100:] == 200))
        controller.update(P.TWO,None,0)
        controller.update(P.TWO,None,100)
        frame.fill(200)
        draw_performance(frame,controller,show_hints=False)
        self.assertTrue(np.any(frame[400:480,260:380] != 200))
        self.assertTrue(np.all(frame[150:350] == 200))

    def test_chord_symbols_follow_key_spelling(self):
        for harmony, expected in ((Harmony(), ('C','Dm','Em','F','G','Am','Bdim')),
                                  (Harmony.from_letter(6,-1), ('Ab','Bbm','Cm','Db','Eb','Fm','Gdim')),
                                  (Harmony.from_letter(4,1), ('F#','G#m','A#m','B','C#','D#m','E#dim'))):
            controller = PerformanceController(harmony=harmony)
            for degree, symbol in enumerate(expected,1):
                controller.update(P(degree),None,degree*1000)
                controller.update(P(degree),None,degree*1000+100)
                self.assertEqual(chord_symbol(controller),symbol)
        self.assertEqual(chord_symbol(PerformanceController()),'')

    def test_highlight_opacity_and_untouched_center(self):
        frame = np.full((480,640,3),200,dtype=np.uint8)
        _highlight(frame,'C',10,10,1)
        np.testing.assert_array_equal(frame[10,10], [40,40,40])
        frame.fill(200)
        draw_performance(frame,PerformanceController())
        self.assertTrue(np.all(frame[150:300,150:450] == 200))
