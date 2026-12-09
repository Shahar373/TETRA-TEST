from pathlib import Path
import tempfile
import unittest
import wave

from research.reference.voice import serial_metrics, write_wav


class VoiceTests(unittest.TestCase):
    def test_bfi_counts_as_invalid_with_expected_concealment_samples(self):
        record = b"\x01\x00" + bytes(274)
        result = serial_metrics(record * 3)
        self.assertEqual(result["invalid_frames_bfi"], 3)
        self.assertEqual(result["expected_samples"], 720)
        self.assertEqual(result["duration_seconds"], 0.09)

    def test_partial_serial_record(self):
        with self.assertRaisesRegex(ValueError, "partial"):
            serial_metrics(bytes(275))

    def test_nonbinary_word(self):
        with self.assertRaisesRegex(ValueError, "values 0 or 1"):
            serial_metrics(bytes(274) + b"\x02\x00")

    def test_wav_precise_pcm(self):
        pcm = b"\x00\x80\xff\x7f" * 120
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tone.wav"
            write_wav(pcm, path)
            with wave.open(str(path), "rb") as result:
                self.assertEqual((result.getnchannels(),result.getsampwidth(),result.getframerate()), (1,2,8000))
                self.assertEqual(result.getnframes(), 240)
                self.assertEqual(result.readframes(240), pcm)

    def test_wav_rejects_partial_sample(self):
        with self.assertRaisesRegex(ValueError, "complete"):
            write_wav(b"a", "unused.wav")
