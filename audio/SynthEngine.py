"""Continuous sine synthesis with bounded per-note state."""
import math

import numpy as np


class SynthEngine:
    """Generate one chord with release tails; output can also be rendered offline."""

    def __init__(self, sample_rate=48000, block_size=512, waveform='sine', volume=0.05):
        if waveform != 'sine':
            raise ValueError('Only sine synthesis is supported initially')
        if sample_rate <= 0 or block_size <= 0 or not 0 <= volume <= 1:
            raise ValueError('Invalid audio settings')
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.waveform = waveform
        self.volume = volume
        self._desired = frozenset()
        self._phase = np.zeros(128)
        self._level = np.zeros(128)
        self._step = 2 * np.pi * (440 * 2 ** ((np.arange(128) - 69) / 12)) / sample_rate
        self._indices = np.arange(block_size, dtype=np.float64)
        self._ramp_indices = self._indices + 1
        self._wave = np.empty(block_size)
        self._envelope = np.empty(block_size)
        self._attack_step = 1 / (0.010 * sample_rate)
        self._release_step = 1 / (0.300 * sample_rate)
        self._stream = None
        self.callback_error = None
        self.underflows = 0

    def set_notes(self, notes):
        """Publish up to three MIDI notes without resetting shared oscillators."""
        desired = frozenset(notes)
        if len(desired) > 3 or any(not isinstance(n, int) or not 0 <= n <= 127 for n in desired):
            raise ValueError('Expected up to three integer MIDI notes in 0..127')
        self._desired = desired

    def render_into(self, output):
        """Fill a mono float buffer, advancing phase and envelopes without audio hardware."""
        frames = len(output)
        if not 0 < frames <= self.block_size:
            raise ValueError('Output size must be within the configured block size')
        output.fill(0)
        desired = self._desired
        wave, envelope = self._wave[:frames], self._envelope[:frames]
        for note in range(128):
            target = note in desired
            level = self._level[note]
            if not target and level == 0:
                continue
            np.multiply(self._indices[:frames], self._step[note], out=wave)
            np.add(wave, self._phase[note], out=wave)
            np.sin(wave, out=wave)
            step = self._attack_step if target else -self._release_step
            np.multiply(self._ramp_indices[:frames], step, out=envelope)
            np.add(envelope, level, out=envelope)
            np.clip(envelope, 0, 1, out=envelope)
            self._level[note] = envelope[-1]
            np.multiply(wave, envelope, out=wave)
            np.multiply(wave, self.volume, out=wave)
            np.add(output, wave, out=output)
            self._phase[note] = (self._phase[note] + frames*self._step[note]) % (2*math.pi)
            if self._level[note] == 0:
                self._phase[note] = 0
        np.clip(output, -1, 1, out=output)

    def _callback(self, outdata, frames, time_info, status):
        if status.output_underflow:
            self.underflows += 1
        try:
            self.render_into(outdata[:, 0])
        except Exception as error:
            outdata.fill(0)
            self.callback_error = error

    def check_health(self):
        """Report callback failures from the application thread."""
        if self.callback_error is not None:
            raise RuntimeError('Audio rendering failed') from self.callback_error
        if self._stream is not None and not self._stream.active:
            raise RuntimeError('Audio output stopped unexpectedly')

    def start(self):
        """Open the audio device and begin continuous playback."""
        if self._stream is not None:
            return self
        import sounddevice as sd
        self.callback_error = None
        try:
            self._stream = sd.OutputStream(samplerate=self.sample_rate, blocksize=self.block_size,
                                           channels=1, dtype='float32', callback=self._callback)
            self._stream.start()
        except Exception as error:
            self.close()
            raise RuntimeError(f'Cannot start audio output: {error}') from error
        return self

    def close(self):
        """Stop playback and release the device, including after failures."""
        stream, self._stream = self._stream, None
        try:
            if stream is not None:
                try:
                    stream.stop()
                finally:
                    stream.close()
        finally:
            self._desired = frozenset()
            self._level.fill(0)
            self._phase.fill(0)

    def __enter__(self):
        """Start playback within a context manager."""
        return self.start()

    def __exit__(self, exc_type, exc_value, traceback):
        """Release the audio device when leaving the context."""
        self.close()
