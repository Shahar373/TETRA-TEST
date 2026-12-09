"""Independently construct synthetic vectors without importing the code under test."""
import argparse
import json
from pathlib import Path

AI = "EN 300 392-2 V3.8.1"
VOICE = "EN 300 395-2 V1.3.3"
TARGET = Path(__file__).with_name("manifest.json")


def binary(value, width):
    return f"{value:0{width}b}"


def bsch_encoder(payload, *, wrong_crc=False):
    # Direct polynomial long division per equations 8.14–8.18.
    dividend = (int(payload, 2) << 16) ^ (0xFFFF << len(payload))
    while dividend.bit_length() > 16:
        dividend ^= 0x11021 << (dividend.bit_length() - 17)
    check = dividend ^ 0xFFFF ^ int(wrong_crc)
    block = payload + binary(check, 16) + "0000"
    generator_indices = ((0, 1, 4), (0, 2, 3, 4), (0, 1, 2, 4), (0, 1, 3, 4))
    history = "0000" + block
    punctured = []
    for i in range(4, len(history)):
        taps = generator_indices[:2] if i % 2 == 0 else generator_indices[:1]
        punctured.extend(sum(history[i - step] == "1" for step in row) % 2 for row in taps)
    # Modular inverse of 11 modulo 120 is 11.
    interleaved = [punctured[(11 * i - 1) % 120] for i in range(120)]
    feedback = 0xDB710641
    register = 3
    result = []
    for bit in interleaved:
        mask = (register & feedback).bit_count() % 2
        register = (register >> 1) | (mask << 31)
        result.append(str(bit ^ mask))
    return "".join(result), binary(check, 16)


def vectors():
    records = []

    def add(id, operation, input_, expected, clause, method, spec=AI):
        records.append({"id": id, "operation": operation, "input": input_, "expected": expected,
                        "specification": spec, "clause": clause, "generation_method": method,
                        "provenance": "independently_derived_synthetic", "verification": "run vectors CLI"})
    def pdu(id, name, bits, expected, clause, *, protection="plaintext_lab", direction="downlink"):
        add(id, "parse", {"pdu": name, "bits": bits, "protection": protection, "direction": direction},
            expected, clause, "Pack declared fields by normative order. Expected values are original literals.")

    add("read-msb-offset", "read", {"encoding":"hex","value":"a4","bit_count":7,"offset":1,"width":4},
        {"value":4}, "E.1.1", "1010010 offset 1 yields 0100.")
    add("read-lsb-packed", "read", {"encoding":"hex","order":"lsb","value":"a1","width":4},
        {"value":8}, "E.1.1 (fixture packing negative control)", "Reverse byte into 10000101, read 1000.")
    add("read-length-invalid", "read", {"encoding":"bin","value":"101","bit_count":4,"width":1},
        {"error":{"code":"invalid_length","offset":0}}, "E.1.1", "Declared bit count exceeds fixture.")
    mle = binary(1,10) + binary(12,14) + "10011"
    sync = "0011" + binary(18,6) + "10" + binary(18,5) + binary(60,6) + "10101010" + mle
    pdu("sync-tmo", "SYNC", sync, {"timeslot_number":3,"ts_reserved_frames_applies":True,
         "fields":{"colour_code":18,"frame_number":18,"multiframe_number":60},
         "mle":{"fields":{"mcc":1,"mnc":12,"late_entry_supported":True}}}, "21.4.4.2; 18.4.2.1")
    pdu("mle-sync", "D-MLE-SYNC", mle, {"fields":{"mcc":1,"mnc":12,"cell_load_ca":{"value":1}}},
        "18.4.2.1")
    pdu("llc-bl-udata", "BL-UDATA", "001010100", {"fields":{"tl_sdu":{"bits":"10100"}}}, "21.2.2.4")
    pdu("llc-truncated", "BL-UDATA", "001", {"error":{"code":"truncated","offset":0}}, "21.2.2.4")
    pdu("llc-wrong-type", "BL-UDATA", "011000000", {"error":{"code":"invalid_field","offset":0}}, "21.2.2.4")
    ssi, extension = binary(123,24), binary(456,24)
    sds = binary(15,5) + "01" + ssi
    sds_tsi = binary(15,5) + "10" + ssi + extension
    status = binary(8,5) + "01" + ssi + binary(49152,16)
    pdu("d-status", "D-STATUS", status+"0", {"fields":{"pre_coded_status":49152}}, "14.7.1.11; 14.8.34")
    pdu("d-status-optional", "D-STATUS", status+"1"+"1"+"1111"+binary(5,11)+"10110"+"0",
        {"validation":"partial","unknown_tail":{"bit_count":22}}, "14.7.1.11; E.1.1")
    pdu("d-status-empty-option", "D-STATUS", status+"10",
        {"error":{"code":"invalid_optional_tail","offset":49}}, "14.7.1.11; E.1.1")
    pdu("d-status-hidden-tail", "D-STATUS", status+"01",
        {"error":{"code":"unexpected_trailing_bits","offset":48}}, "14.7.1.11; E.1.1")
    for i, width in enumerate((16,32,64)):
        pdu(f"sds-type-{i+1}", "D-SDS-DATA", sds+binary(i,2)+binary(1234,width)+"0",
            {"fields":{f"user_data_{i+1}":{"bit_count":width}}}, "14.7.1.10; 14.8.38")

    def type4(head, content, length=None, last="0"):
        return head + "11" + binary(len(content) if length is None else length,11) + content + last

    message = "0000001000000001" + "".join(binary(byte, 8) for byte in b"TETRA")
    pdu("sds-4-latin", "D-SDS-DATA", type4(sds_tsi, message),
        {"fields":{"calling_party_extension":456,"length_indicator":56},
         "application":{"status":"decoded","parsed":{"application":{"text":"TETRA"}}}}, "14.7.1.10; 29.5.2.3")
    hebrew = "0000100100001000" + binary(0xF9,8) + binary(0xEC,8) + binary(0xE5,8) + binary(0xED,8)
    pdu("sds-4-hebrew", "SDS-SIMPLE-TEXT", hebrew,
        {"application":{"status":"decoded","text":"שלום"}}, "29.4.3.9; 29.5.2.3; 29.5.4.1")
    pdu("sds-4-unhandled-pid", "D-SDS-DATA", type4(sds, "01111111101"),
        {"application":{"status":"unsupported_or_unknown_pid","protocol_id":127}}, "14.7.1.10; 29.4.3.9")
    pdu("sds-4-opaque-e2ee", "D-SDS-DATA", type4(sds, "000010001010"),
        {"validation":"partial","application":{"status":"opaque_e2ee","protocol_id":8}}, "29.4.3.9")
    pdu("sds-4-sds-tl", "D-SDS-DATA", type4(sds, "100000101010"),
        {"application":{"status":"unsupported_sds_tl","protocol_id":130}}, "29.4.1; 29.4.3.9")
    pdu("sds-4-unsupported-encoding", "SDS-SIMPLE-TEXT", "0000001000000000"+"1111111",
        {"application":{"status":"unsupported_text_encoding"}}, "29.5.4.1")
    pdu("sds-4-unaligned-text", "SDS-SIMPLE-TEXT", "0000001000000001"+"1111111",
        {"error":{"code":"unaligned_text","offset":16}}, "29.5.2.3; 29.5.4.1")
    pdu("sds-4-length-limit", "D-SDS-DATA", type4(sds,"0"*2047),
        {"fields":{"length_indicator":2047,"user_data_4":{"bit_count":2047}}}, "14.8.24; 14.8.38")
    pdu("sds-4-too-short", "D-SDS-DATA", type4(sds, "101", length=12),
        {"error":{"code":"truncated","offset":44,"requested":12,"available":4}}, "14.7.1.10; 14.8.24")
    pdu("sds-reserved-address", "D-SDS-DATA", binary(15,5)+"00",
        {"error":{"code":"invalid_field","offset":5}}, "14.8.9")
    pdu("sds-wrong-direction", "D-SDS-DATA", sds,
        {"error":{"code":"wrong_direction","offset":0}}, "14.7.1.10", direction="uplink")
    pdu("sndcp-unitdata", "SN-UNITDATA", "0100001100000000"+"0000010101111101",
        {"fields":{"nsapi":3},"network_payload":{"status":"opaque_network_pdu","raw":{"hex":"057d"}}}, "28.4.4.14")
    pdu("sndcp-compressed", "SN-UNITDATA", "0100001100010000"+"00000101",
        {"network_payload":{"status":"opaque_compressed"}}, "28.4.4.14; 28.4.5.27")
    pdu("sndcp-nsapi-reserved", "SN-UNITDATA", "0100111100000000",
        {"error":{"code":"invalid_field","offset":4}}, "28.4.5.22")
    for state in ("ciphertext","unknown"):
        pdu("protection-"+state, "D-SDS-DATA", type4(sds,message),
            {"validation":"opaque","fields":[]}, "EN 300 392-7 V3.5.1 §6 (project policy)", protection=state)

    for name, payload, bad, flip in (("bsch-sync",sync,False,None),
          ("bsch-one-hard-error",sync,False,53),("bsch-crc-negative",sync,True,None),
          ("bsch-zero-type1","0"*60,False,None)):
        coded, check = bsch_encoder(payload, wrong_crc=bad)
        if flip is not None:
            coded = coded[:flip] + str(1-int(coded[flip])) + coded[flip+1:]
        add(name, "bsch", {"bits":coded},
            {"type_1":{"bits":payload},"crc_valid":not bad,"received_crc":check,
             "distance":int(flip is not None),"unique_path":True,"validation":"fail" if bad else "pass"},
            "8.2.3.1; 8.2.3.3; 8.2.4.1; 8.2.5; 8.3.1.2",
            "Equation-based encoder, polynomial CRC division, inverse permutation and feedback register.")
    add("voice-bfi-artificial", "voice_metrics", {"hex":"0000"*138 + "0100" + "0000"*137},
        {"speech_frames":2,"invalid_frames_bfi":1,"expected_samples":480,"duration_seconds":0.06},
        "8; 4.3", "Two artificial serial records, BFI values 0 and 1. Parameters are synthetic.", VOICE)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    bundle = {"schema_version":1, "independently_derived":vectors(),
              "official_external":[{"id":"etsi-acelp-option1", "specification":"EN 300 395-4 V1.3.1",
               "clause":"7.3, Annex B and Annex C", "input":"ORIGNL.ZIP seq1_72.in / seq1_an.in",
               "expected":"seq4_72.out and Annex C intermediates", "generation_method":"ETSI supplied",
               "provenance":"external ETSI archive, see standards manifest",
               "verification":"run voice-conformance CLI"}],
              "upstream_regressions":[]}
    result = json.dumps(bundle, indent=2, ensure_ascii=False)+"\n"
    if args.check:
        if TARGET.read_text(encoding="utf-8") != result:
            parser.exit(1, "golden manifest differs from independent generator\n")
    else:
        TARGET.write_text(result, encoding="utf-8")


if __name__ == "__main__":
    main()
