import unittest
from unittest.mock import Mock, patch

import numpy as np

from audio.SynthEngine import SynthEngine


class SynthTests(unittest.TestCase):
    def render(self, engine, count):
        output = np.zeros(count, dtype=np.float32)
        for start in range(0,count,engine.block_size):
            engine.render_into(output[start:min(start+engine.block_size,count)])
        return output

    def test_frequency_and_envelope(self):
        engine = SynthEngine()
        engine.set_notes((69,))
        audio = self.render(engine,48000)
        spectrum = np.abs(np.fft.rfft(audio))
        self.assertEqual(np.argmax(spectrum),440)
        self.assertLess(np.max(np.abs(audio[:100])), .02)
        self.assertLessEqual(np.max(np.abs(audio)), .050001)
        engine.set_notes(())
        release = self.render(engine,16000)
        self.assertGreater(np.max(np.abs(release[4800:9600])), .01)
        self.assertTrue(np.all(release[14401:] == 0))
        self.assertTrue(np.isfinite(release).all())

    def test_phase_is_continuous_across_blocks(self):
        a, b = SynthEngine(), SynthEngine(block_size=1024)
        a.set_notes((60,64,67))
        b.set_notes((60,64,67))
        np.testing.assert_allclose(self.render(a,4096),self.render(b,4096),atol=1e-6)

    def test_shared_notes_do_not_restart(self):
        a, b = SynthEngine(), SynthEngine()
        for engine in (a,b):
            engine.set_notes((60,))
            self.render(engine,1024)
        a.set_notes((60,))
        np.testing.assert_allclose(self.render(a,512),self.render(b,512),atol=1e-7)
        phase, level = a._phase[60], a._level[60]
        a.set_notes((60,65,69))
        self.assertEqual(a._phase[60],phase)
        self.assertEqual(a._level[60],level)
        self.assertLessEqual(np.max(np.abs(self.render(a,2048))), .150001)

    def test_lifecycle_and_start_error(self):
        with patch('sounddevice.OutputStream') as factory:
            stream = factory.return_value
            with SynthEngine():
                stream.start.assert_called_once()
            stream.stop.assert_called_once()
            stream.close.assert_called_once()
        with patch('sounddevice.OutputStream') as factory:
            factory.return_value.start.side_effect = RuntimeError('device unavailable')
            with self.assertRaisesRegex(RuntimeError,'Cannot start audio'):
                SynthEngine().start()
            factory.return_value.close.assert_called_once()

    def test_callback_failure_is_silent_and_reported(self):
        engine = SynthEngine()
        output = np.ones((513,1),dtype=np.float32)
        engine._callback(output,513,None,Mock(output_underflow=False))
        self.assertTrue(np.all(output==0))
        with self.assertRaisesRegex(RuntimeError,'Audio rendering failed'):
            engine.check_health()
