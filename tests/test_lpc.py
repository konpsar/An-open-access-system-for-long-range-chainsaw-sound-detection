"""Regression checks against the frame-by-frame implementation in modernization-v2."""
import unittest

import librosa
import numpy as np
from scipy.signal import lfilter

from functions.pitch_srh_preselect_vad import lpcresidual


def reference(audio, length, hop, order):
    result = np.zeros(len(audio))
    window = np.hanning(length)
    for start in range(0, len(audio) - length, hop):
        frame = audio[start:start + length] * window
        taps = librosa.lpc(frame, order=order)
        inv = lfilter(taps, 1, frame)
        scale = np.sqrt(np.sum(np.power(frame, 2)) / np.sum(np.power(inv, 2)))
        result[start:start + length] += inv * scale
    return result


class ResidualTest(unittest.TestCase):
    def test_frame_and_batch_boundaries(self):
        rng = np.random.default_rng(42)
        for size in (0, 199, 200, 201, 240, 241, 10439, 10440, 10441, 23456):
            with self.subTest(size=size):
                audio = rng.normal(size=size).astype(np.float32)
                np.testing.assert_array_equal(lpcresidual(audio, 200, 40, 6),
                                              reference(audio, 200, 40, 6))

    def test_tonal_and_silent_frames(self):
        audio = np.sin(np.arange(16000) * 0.1)
        audio[8000:9000] = 0
        # The legacy normalization produces NaNs for zero-energy windows.
        with np.errstate(invalid="ignore"):
            np.testing.assert_array_equal(lpcresidual(audio, 200, 40, 6),
                                          reference(audio, 200, 40, 6))
