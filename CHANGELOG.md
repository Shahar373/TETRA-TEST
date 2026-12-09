# Changelog

## 0.2.0

- Added absolute Type 5 coordinates and per-block CRC evidence for continuous
  downlink SYNC bursts.
- Added coordinate-based differential pairing and multi-SYSINFO fixtures
  with acquisition gaps, CRC failures and a trailing partial burst.

## 0.1.0

- Audited and pinned osmo-tetra and tetra-kit.
- Added offline decoder subprocesses and independent SYSINFO bit interpretation.
- Added schema-validated replay, audit logs, differential and golden verdicts.
- Added an offline TMO security reference model and defensive literature matrix.
- Added synthetic fixture generation, pytest, CTest, and Linux CI.
