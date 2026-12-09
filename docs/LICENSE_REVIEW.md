# License review

| Component | License evidence | Distribution decision |
| --- | --- | --- |
| Independent TETRA-TEST sources | AGPL-3.0-only selected for Phase 1 | Root LICENSE contains the license text. |
| osmo-tetra | `COPYING` is AGPL v3. Several source files grant v3 or later. `AUTHORS` and per-file notices identify contributors. | Preserve its full tree through the pinned gitlink. This repository distributes neither upstream source copies nor binaries. |
| tetra-kit | Root `LICENSE` is GPL v3. Several application sources grant v3 or later. `decoder/mac/viterbi.h` carries an Apache-2.0 notice and attribution to Min Xu. The codec has separate provenance. | Preserve upstream notices, including component-specific terms. The build wrapper builds the decoder target only. |
| System/runtime dependencies | libosmocore, talloc, zlib, RapidJSON and jsonschema are system or package dependencies. Their package notices govern their respective copies. | Install separately. Preserve package and transitive notices if future distributions include them. |
| ETSI material and public research | Each publisher retains its own terms. | Keep specification references, independently written code and synthetic data. No standards PDFs or publisher figures are included. |

The independent code runs unmodified upstream executables as separate
processes with an offline file and diagnostic text. It neither links
their libraries nor imports their source. Build products are local.
Future binary packaging or a linked adapter warrants a fresh review of
the actual source and artifacts. If upstream binaries are conveyed,
the corresponding-source, notice, and license obligations of the
applicable terms must be met. If a modified AGPL-covered program is
offered to users over a network, review AGPL §13 as well. Do not assign
the root license to a component with independent terms.

[osmo-tetra COPYING](https://github.com/osmocom/osmo-tetra/blob/59fb603999ca1c0302366e07253fd65b2d1fe7ca/COPYING) ·
[tetra-kit LICENSE](https://github.com/sct-wavelab/tetra-kit/blob/7306a08c2dc753de636aaea8187e6ac5a3a99d02/LICENSE) ·
[GNU AGPL v3](https://www.gnu.org/licenses/agpl-3.0.html)
