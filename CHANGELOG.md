# Changelog

## 0.5.0

- Added blind continuous downlink SYNC acquisition with independent BSCH CRC confirmation.
- Added rational IQ resampling with input and processing sample coordinates in reports.
- Added approved offline plaintext laboratory IQ replay and an observational result without golden data.
- Verified the laboratory workflow with synthetic IQ. SDR capture verification is pending.

## 0.4.0

- Added synthetic π/4-DQPSK IQ generation, matched-filter reception and
  coarse symbol timing and constant-frequency-offset recovery.
- Added an end-to-end IQ comparison against Type 5 golden bits and the
  downstream BSCH, CRC and SYSINFO evidence.

## 0.3.0

- Compared a Track B BSCH reference and parsed accepted SYNC and D-MLE-SYNC.
- Added continuous normal SCH/F CRC evidence and a framed clear BL-UDATA path.
- Added hosted ARM64 parity jobs and a pinned runner for ETSI speech software checks.

## 0.2.0

- Added absolute Type 5 coordinates and per-block CRC evidence for continuous
  downlink SYNC bursts.
- Added coordinate-based differential pairing and multi-SYSINFO fixtures
  with acquisition gaps, CRC failures and a trailing partial burst.
- Added expected per-burst CRC checks and a zero-SYSINFO rejection fixture.

## 0.1.0

- Audited and pinned osmo-tetra and tetra-kit.
- Added offline decoder subprocesses and independent SYSINFO bit interpretation.
- Added schema-validated replay, audit logs, differential and golden verdicts.
- Added an offline TMO security reference model and defensive literature matrix.
- Added synthetic fixture generation, pytest, CTest, and Linux CI.
