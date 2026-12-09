# SDS text encoding

For simple text (§29.5.2.3), an eight-bit application PID precedes a zero reserved bit and the seven-bit text coding scheme. The remaining bounded field contains the encoded text. The first octet of a complete SDS type-4 payload names the application rather than the character encoding.

The reference handles schemes 1–13 from Table 29.29 using the corresponding ISO/IEC 8859 codecs, including ISO-8859-8 Hebrew. Incoming octets are never reordered, including mixed-direction text. Decoding enforces octet alignment and reports the source offset of an invalid character. The application result retains the raw text field.

GSM default 7-bit alphabet has its own packing and extension rules (§29.5.4.3 and TS 100 900). UCS-2/UTF-16BE, additional code pages and language tables require separate vectors. Untested schemes report `unsupported_text_encoding` and carry the original representation. SDS-TL text has timestamp and transfer framing as described in §§29.4 and 29.5.3. Its stateful transport remains separate from the simple-text parser.

[Standards index](../../research/etsi/STANDARDS_INDEX.md)
