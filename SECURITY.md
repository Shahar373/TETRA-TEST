# Security

The platform processes synthetic and preapproved offline plaintext fixtures.
Treat fixtures and native decoder output as potentially malformed. Use an
isolated runner for laboratory data. The CLI treats inputs tagged opaque as
metadata-only records. Keep recordings, cryptographic secrets, and real
subscriber identities out of Git and issue reports.

For a security issue in this repository, use GitHub private vulnerability
reporting if it is enabled. Otherwise contact the repository owner
privately and include the version and a sanitized description. Issues in
upstream projects should be disclosed through the corresponding upstream
channel. The public advisory inventory is in
[docs/SECURITY_RESEARCH_MATRIX.md](docs/SECURITY_RESEARCH_MATRIX.md).
