import unittest

from research.reference.bitreader import BitReader, ParseError, bit_record


class BitReaderTests(unittest.TestCase):
    def test_msb_hex_odd_nibble_and_offset(self):
        reader = BitReader.from_fixture("aBc", "hex", 11, 4)
        self.assertEqual(reader.read_int(4), 11)
        self.assertEqual(reader.read_remaining(), {"bits":"110","bit_count":3,"hex":"c0"})

    def test_lsb_octets(self):
        reader = BitReader.from_fixture("a104", "hex", order="lsb")
        self.assertEqual(reader.read_int(8), 0x85)
        self.assertEqual(reader.read_int(8, order="lsb"), 4)

    def test_lsb_field_unsigned(self):
        self.assertEqual(BitReader("0110").read_int(3, order="lsb"), 6)

    def test_lsb_field_signed(self):
        self.assertEqual(BitReader("101").read_int(3, order="lsb", signed=True), -3)

    def test_negative_minimum(self):
        self.assertEqual(BitReader("1000").read_int(4, signed=True), -8)

    def test_signed_non_negative(self):
        self.assertEqual(BitReader("0111").read_int(4, signed=True), 7)

    def test_bool_and_enum(self):
        reader = BitReader("110")
        self.assertIs(reader.read_bool(), True)
        self.assertEqual(reader.read_enum(2, {1:"one"}), {"value":2,"name":None})

    def test_condition_and_variable_length(self):
        reader = BitReader("1101100")
        field = reader.read_bits(reader.read_int(2)) if reader.read_bool() else ""
        self.assertEqual(field, "11")
        self.assertEqual(reader.read_remaining(), bit_record("00"))

    def test_zero_length_raw(self):
        self.assertEqual(BitReader("").read_bits(0), "")

    def test_invalid_input(self):
        for value, encoding, order in (("2","bin","msb"), ("xx","hex","msb"),
                                        ("f","hex","lsb"), ("01","bin","lsb")):
            with self.subTest(value=value, encoding=encoding, order=order):
                with self.assertRaises(ParseError):
                    BitReader.from_fixture(value, encoding, order=order)

    def test_invalid_offset(self):
        with self.assertRaises(ParseError) as result:
            BitReader("01", 3)
        self.assertEqual(result.exception.code, "invalid_offset")

    def test_overread_does_not_advance(self):
        reader = BitReader("1101", 1)
        with self.assertRaises(ParseError) as caught:
            reader.read_int(4)
        self.assertEqual(caught.exception.as_dict(),
                         {"code":"truncated","offset":1,"detail":"field exceeds input","requested":4,"available":3})
        self.assertEqual(reader.offset, 1)

    def test_integer_requires_positive_width(self):
        with self.assertRaises(ParseError):
            BitReader("1").read_int(0)
