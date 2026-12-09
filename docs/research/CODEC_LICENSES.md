# Codec origin and licensing

| Component | Origin and packaging | Reuse in this branch |
|---|---|---|
| Published EN 300 395-2 C-CODE | ETSI attachment and part of the codec deliverable. EN copyright and ETSI IPR notices apply; redistribution and any patent rights need independent review. | Builds only from the exact user-supplied official archive in temporary storage. |
| EN 300 395-4 fixture archive | ETSI Annex B and C ORIGNL and AMR vectors, with reference converters. | External fixture path, hash and results only. |
| osmo-tetra voice | Project source under AGPL-3.0-or-later in relevant headers. Its separately downloaded reference codec is EN 300 395-2 V1.3.1. Patches and build wrappers are in `etsi_codec-patches/`; tetra-rx emits channel material for external speech processing. | Audited packaging and source interfaces. |
| tetra-kit voice | Project root GPLv3 license. `codec/` ships the ETSI-style C source files; the default recorder additionally uses a C++ port under `recorder/audio/`. The top-level project license alone does not establish rights for separately sourced ETSI code or attachments. | Audited source and codec lineage. No upstream codec is linked into our reference tooling. |

The ETSI archive being freely downloadable establishes availability. Before distributing any codec binaries or generated material sourced from official vectors, verify rights and applicable IPR for that use. The Git branch contains original wrappers, generated synthetic fixtures, reference parser code, hashes and measured results. Audio from the official fixtures is generated locally only on request.

[ETSI standards index](../../research/etsi/STANDARDS_INDEX.md) · [Decoder source map](ETSI_TO_SOURCE_MAP.md)
