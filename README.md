# TETRA-TEST

Offline TETRA conformance and protocol research for synthetic and approved
plaintext laboratory fixtures. The platform compares two pinned downlink decoders
at a single verified boundary, the 124-bit SYSINFO MAC PDU. It includes an
independent Bit Inspector, a security-class reference model and experiment
exports with provenance.

## Build

Ubuntu x86-64 and ARM64 replay are covered by the CI matrix. WSL2 and
Raspberry Pi 5 device execution are pending.

```sh
git clone --branch phase-5-7-iq-acquisition --recurse-submodules https://github.com/Shahar373/TETRA-TEST.git
cd TETRA-TEST

sudo apt-get update
sudo apt-get install build-essential cmake pkg-config python3-venv \
  libosmocore-dev libtalloc-dev rapidjson-dev zlib1g-dev util-linux patch

python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev,iq]'

cmake -S . -B build -DTETRA_SANITIZE=ON -DTETRA_GCC_ANALYZER=ON
cmake --build build --parallel
ctest --test-dir build --output-on-failure

tools/build-upstreams
TETRA_REQUIRE_UPSTREAMS=1 pytest -q
ruff check src tests tools
```

The independent native and Python components can be tested without building
the upstream tools. The tests that require upstream binaries skip in that
case. The build wrapper checks both pins and compiles copies from
`git archive`, leaving the submodule worktrees untouched.

## CLI

```sh
tetra-test doctor
tetra-test capabilities
tetra-test fixture validate tests/vectors/downlink-baseline.json
tetra-test selftest

tetra-test inspect tests/vectors/sysinfo-offset.json --field-significance msb
tetra-test replay tests/vectors/sysinfo-baseline.json --out runs/reference

tetra-test replay tests/vectors/downlink-baseline.json \
  --mode osmo-tetra --out runs/osmo
tetra-test replay tests/vectors/downlink-baseline.json \
  --mode tetra-kit --out runs/kit

tetra-test compare tests/vectors/downlink-multi-sysinfo.json --out runs/comparison
tetra-test inspect runs/comparison --record 0
tetra-test report runs/comparison
tetra-test report runs/comparison --json
```

Replay requires a new output directory. It returns 0 for pass, 1 for a
failed experiment, and 2 for inconclusive, unavailable, or invalid input.
`doctor` verifies build metadata and the executable hash. Replay performs
runtime verification and preserves per-decoder stdout/stderr.
Instrumented SYNC observations are also exported as `blocks.jsonl`, including
CRC failures and absolute input coordinates. Fixtures can assert expected CRCs
per burst and intentionally require zero accepted SYSINFO payloads. See
[block evidence](docs/BLOCK_EVIDENCE.md) and the [reference integration and codec checks](docs/PHASE3_REFERENCE.md).
For a different build location, pass `--build-root`. The optional JSON run
configuration controls the decoder timeout. A differential review can
supply cited findings using `--review` and the review schema.

The decoder paths accept only unpacked offline continuous downlink hard
bits. A fixture manifest includes its format, scope, exact bit length,
SHA-256 of the ASCII binary representation and an optional expected Type 1
bit string. Type 1 and CRC-bearing Type 2 fixtures can use the reference
interpreter. Encrypted payloads are marked opaque. Run the native tools
inside an isolated Linux user/network namespace or the lab's isolated runner.
The upstream executables initialize localhost sockets during offline replay.

## Offline IQ

The optional `iq` extra supports synthetic π/4-DQPSK conformance, blind
SYNC acquisition, sample-rate conversion and approved offline laboratory
replay. The decoder pipeline receives recovered Type 5 bits and exports
separate IQ and protocol evidence.

```sh
tetra-test iq synthesize tests/vectors/downlink-blind-multi.json \
  --blind --leading-symbols 383 --sample-rate-hz 250000 --out runs/iq
tetra-test iq compare runs/iq --fixture tests/vectors/downlink-blind-multi.json --out runs/iq-check

tetra-test iq lab-replay /path/to/approved.capture.cf32 --sample-rate-hz 250000 \
  --approved-lab-plaintext --max-bursts 5 --out runs/lab
tetra-test report runs/lab
```

[IQ format, measured results and limits](docs/SYNTHETIC_IQ.md) · [Roadmap](docs/NEXT_STEPS.md)

## Repository map

| Path | Contents |
| --- | --- |
| `third_party/` | Two pinned decoder submodules |
| `src/tetra_test/adapters/` | Pinned executable interface and source evidence |
| `src/tetra_test/{core,protocol,inspector}.py` | Bounded bit handling and independent parser |
| `src/tetra_test/{analysis,replay,cli}.py` | Differential results, replay, export and CLI |
| `src/tetra_test/security_model.py` | TMO class and abstract key lifecycle invariants |
| `src/tetra_test/schemas/` | Versioned fixture, record, summary, config and review contracts |
| `src/core/` | Independent native CRC reference |
| `tests/{unit,integration,differential,regression,vectors}/` | Component tests, decoder integration and synthetic golden vectors |
| `tools/`, `configs/` | Upstream build, fixed vector generator and sample replay configuration |
| `docs/`, `.github/workflows/` | Audit, design, research matrix, handoff and CI |

[Architecture](docs/ARCHITECTURE.md) · [Upstream audit](docs/UPSTREAM_AUDIT.md) ·
[Capability matrix](docs/CAPABILITY_MATRIX.md) · [License review](docs/LICENSE_REVIEW.md) ·
[Security research matrix](docs/SECURITY_RESEARCH_MATRIX.md) · [Handoff](docs/HANDOFF.md)
