# Proposed integration contract

Use [stage-record-v1.json](../../research/protocol/schema/stage-record-v1.json) as an adapter boundary. This is a proposal for Session A review. A producer emits one record for each processing stage it can substantiate. The parser can be called on a type-1 lab fixture or a supplied layer PDU after it passes applicable prerequisites. The integration engine can exchange records and consume outputs without importing the Python implementation.

| Group | Required information | Rules |
|---|---|---|
| Identity | `fixture_id`, unique `record_id`, decoder `name` and exact `revision` | Use `parent_record_id` to retain parent scope for nested or next-stage records. |
| Stage | `processing_stage`, `layer`, `frame_type`, `logical_channel`, `direction`, `mode` | Nullable mode-specific descriptors use null for unknown values where allowed. A raw bit source uses a separately declared direction and mode. |
| Bits | `bit_count`, `bit_order`, optional `raw_hex` | `raw_hex` encodes whole octets. The record specifies packing. Pad the final byte with zero bits after the meaningful stream bits in the chosen packing order. Require exactly ceil(bit_count/8) bytes when raw is present. |
| Validation | Separately categorised `validation.channel` and `validation.protocol`, structured `errors[]` | Report no CRC when the profile does not define one. Channel pass never promotes protection state or protocol pass. |
| Protection | `protection.status`, `evidence` and optional `scope` | Default to unknown. Gate plaintext/application stages on effective fixture or specifically trusted public-control evidence. A nested E2EE SDS payload is a separate opaque record. |
| Interpretation | `fields[]`, `specification_references[]` | Field positions are zero-based in the current record. Bound fields within the real bit count. Preserve reserved/unknown bytes through raw representation. Keep every normatively verified entry tied to the exact revision and clause. |
| Provenance | `source_type` and SHA-256 of the source fixture | Record source authorisation or applicable public-field rule in evidence. External official-vector files use archive/file provenance rather than copied data. |

Prefer bit counts over padded hex length and keep validation/provenance through adapters. Team A can supply additional timing, soft metrics and RF capture metadata through its own schema and a stable mapping layer. In schema v1, fields extracted from an explicitly approved control container and its opaque child carry independent protection labels.

[Session A handoff](SESSION_A_HANDOFF.md) · [Protection boundaries](AIE_PROCESSING_BOUNDARIES.md)
