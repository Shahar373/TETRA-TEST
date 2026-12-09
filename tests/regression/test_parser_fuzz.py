import random

import pytest

from tetra_test.core import InputError, load_fixture
from tetra_test.protocol import parse_mac


def test_seeded_bit_mutations(vectors):
    rng = random.Random(2733)
    fixture, _ = load_fixture(vectors / "sysinfo-baseline.json")
    original = fixture["expected_bits"]
    for index in range(2500):
        bits = list(original[: rng.randrange(0, 125)] if index % 2 else original)
        if bits:
            position = rng.randrange(len(bits))
            bits[position] = rng.choice("01x")
        text = "".join(bits)
        if "x" in text:
            with pytest.raises(InputError):
                parse_mac(text)
            continue
        record = parse_mac(text, "fail")
        assert not record["verified"]
        assert all(
            field["offset"] + field["length"] <= len(text)
            for field in record["fields"].values()
        )
        assert text.endswith(record["uninterpreted_bits"])
