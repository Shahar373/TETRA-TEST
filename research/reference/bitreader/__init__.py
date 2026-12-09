"""Bit fixtures and bounded, offset-aware read operations."""
import re


class ParseError(ValueError):
    def __init__(self, code, offset, detail, *, requested=None, available=None):
        super().__init__(detail)
        self.code = code
        self.offset = offset
        self.detail = detail
        self.requested = requested
        self.available = available

    def as_dict(self):
        result = {"code": self.code, "offset": self.offset, "detail": self.detail}
        if self.requested is not None:
            result["requested"] = self.requested
        if self.available is not None:
            result["available"] = self.available
        return result


def bit_record(bits):
    padding = (-len(bits)) % 8
    padded = bits + "0" * padding
    packed = bytes(int(padded[i:i + 8], 2) for i in range(0, len(padded), 8))
    return {"bits": bits, "bit_count": len(bits), "hex": packed.hex()}


class BitReader:
    """Buffer stores bits in stream order. Field significance is a separate option."""

    def __init__(self, bits, offset=0):
        if re.fullmatch("[01]*", bits) is None:
            raise ParseError("invalid_fixture", 0, "binary fixture requires only 0 and 1")
        if not 0 <= offset <= len(bits):
            raise ParseError("invalid_offset", offset, "offset is outside fixture")
        self.bits = bits
        self.offset = offset

    @classmethod
    def from_fixture(cls, value, encoding="bin", bit_count=None, offset=0, order="msb"):
        if order not in ("msb", "lsb"):
            raise ParseError("invalid_order", 0, "expected msb or lsb")
        if encoding == "bin":
            if order != "msb":
                raise ParseError("invalid_order", 0, "binary text already specifies stream order")
            bits = value
        elif encoding == "hex":
            if re.fullmatch("[0-9a-fA-F]*", value) is None:
                raise ParseError("invalid_fixture", 0, "hex fixture requires hexadecimal digits")
            if order == "lsb" and len(value) % 2:
                raise ParseError("invalid_fixture", 0, "LSB byte packing requires whole octets")
            width = 8 if order == "lsb" else 4
            digits = width // 4
            chunks = [format(int(value[i:i + digits], 16), f"0{width}b")
                      for i in range(0, len(value), digits)]
            bits = "".join(chunk[::-1] if order == "lsb" else chunk for chunk in chunks)
        else:
            raise ParseError("invalid_encoding", 0, "expected bin or hex")
        if re.fullmatch("[01]*", bits) is None:
            raise ParseError("invalid_fixture", 0, "binary fixture requires only 0 and 1")
        if bit_count is not None:
            if not 0 <= bit_count <= len(bits):
                raise ParseError("invalid_length", 0, "bit count is outside fixture")
            bits = bits[:bit_count]
        return cls(bits, offset)

    @property
    def remaining(self):
        return len(self.bits) - self.offset

    def read_bits(self, width):
        if width < 0:
            raise ParseError("invalid_length", self.offset, "negative field width")
        if width > self.remaining:
            raise ParseError("truncated", self.offset, "field exceeds input",
                             requested=width, available=self.remaining)
        start = self.offset
        self.offset += width
        return self.bits[start:self.offset]

    def read_int(self, width, *, order="msb", signed=False):
        if width <= 0:
            raise ParseError("invalid_length", self.offset, "integer width must be positive")
        if order not in ("msb", "lsb"):
            raise ParseError("invalid_order", self.offset, "expected msb or lsb")
        bits = self.read_bits(width)
        ordered = bits if order == "msb" else bits[::-1]
        value = int(ordered, 2)
        return value - (1 << width) if signed and ordered[0] == "1" else value

    def read_bool(self):
        return bool(self.read_int(1))

    def read_enum(self, width, labels, *, order="msb"):
        value = self.read_int(width, order=order)
        return {"value": value, "name": labels.get(value)}

    def read_remaining(self):
        return bit_record(self.read_bits(self.remaining))
