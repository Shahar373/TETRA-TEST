import copy
from pathlib import Path
import unittest

from research.cli import ROOT, run_vectors
from research.reference.bitreader import BitReader, ParseError
from research.reference.protocol import parse_pdu
from research.reference.protocol.registry import load_registry, validate_registry


class RegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load_registry()

    def modify(self, pdu, field, **changes):
        registry = copy.deepcopy(self.registry)
        target = next(p for p in registry["pdus"] if p["id"] == pdu)
        next(f for f in target["fields"] if f["id"] == field).update(changes)
        return registry

    def test_valid_registry(self):
        self.assertEqual(validate_registry(self.registry), 7)

    def test_overlap(self):
        with self.assertRaisesRegex(ValueError, "overlapping"):
            validate_registry(self.modify("SYNC","timeslot_index",offset=9))

    def test_invalid_width(self):
        with self.assertRaisesRegex(ValueError, "impossible width"):
            validate_registry(self.modify("SYNC","frame_number",width=0))

    def test_unreachable_condition(self):
        with self.assertRaisesRegex(ValueError, "invalid presence"):
            validate_registry(self.modify("D-SDS-DATA","user_data_3",
                                           present_if={"field":"short_data_type","in":[4]}))

    def test_length_cap(self):
        with self.assertRaisesRegex(ValueError, "invalid length reference"):
            validate_registry(self.modify("D-SDS-DATA","user_data_4",width={"from":"length_indicator","max":1}))

    def test_field_after_variability_with_fixed_offset(self):
        with self.assertRaisesRegex(ValueError, "overlapping"):
            validate_registry(self.modify("D-SDS-DATA","optional_elements_present",offset=44))

    def test_unknown_protection_default(self):
        result = parse_pdu("BL-UDATA", BitReader("111111"))
        self.assertEqual(result["fields"], [])
        self.assertEqual(result["raw"]["bits"], "111111")
        self.assertEqual(result["validation"], "opaque")

    def test_bad_discriminator_reports_absolute_offset(self):
        with self.assertRaises(ParseError) as result:
            parse_pdu("BL-UDATA", BitReader("11000001",offset=2), protection="plaintext_lab")
        self.assertEqual(result.exception.offset, 2)

    def test_nested_error_reports_absolute_position(self):
        bits = "11" + "0111101" + "0"*24 + "11" + format(17, "011b") + "0000001000000001" + "10"
        with self.assertRaises(ParseError) as result:
            parse_pdu("D-SDS-DATA", BitReader(bits, offset=2), protection="plaintext_lab")
        self.assertEqual((result.exception.code, result.exception.offset), ("unaligned_text", 62))

    def test_vectors(self):
        result = run_vectors(Path(ROOT)/"vectors/manifest.json")
        self.assertGreaterEqual(result["passed"], 36)
        self.assertEqual(result["failed"], 0, result["results"])
