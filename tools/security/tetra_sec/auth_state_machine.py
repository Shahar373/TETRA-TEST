"""An abstract model of TETRA air-interface authentication -> DCK derivation.

Anchored to TS 100 392-7 V4.2.1 cl.4.1 / 4.2.1 / 4.4.1. This is a MODEL for
reasoning about security invariants (state-machine analysis, Phase C5). It uses
a toy DCK-combination function and proves nothing about a real network; it does
NOT implement TAA1 / TB4.

Modelled facts (STANDARDS-DEFINED):
  * DCK = TB4(DCK1, DCK2); DCK1 from MS-auth, DCK2 from infra-auth (cl.4.2.1.2).
  * Unilateral auth sets the unused half to 0 by specification (cl.4.2.1.2).

Modelled weakness (SOURCE-DOCUMENTED, CVE-2022-24400):
  * If the active challenge (RAND) is predictable, the attacker can drive the
    active DCK half to 0; combined with the spec-zeroed other half this yields
    DCK = 0 in UNILATERAL auth. Mutual auth resists a single predicted RAND.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class AuthMode(Enum):
    MS_ONLY = "ms_only"        # infrastructure authenticates the MS (DCK2 = 0)
    INFRA_ONLY = "infra_only"  # MS authenticates the infrastructure (DCK1 = 0)
    MUTUAL = "mutual"          # both halves derived


class AuthState(Enum):
    IDLE = "idle"
    CHALLENGED = "challenged"
    AUTHENTICATED = "authenticated"
    FAILED = "failed"


def _mix(x: int) -> int:
    """Toy nonzero-preserving mix: mix(0)==0, mix(x)!=0 for x!=0 (mod 2^32)."""
    x &= 0xFFFFFFFF
    if x == 0:
        return 0
    x ^= (x << 13) & 0xFFFFFFFF
    x ^= (x >> 17)
    x ^= (x << 5) & 0xFFFFFFFF
    return x & 0xFFFFFFFF or 1  # never collapse a nonzero input to 0


def tb4(dck1: int, dck2: int) -> int:
    """Toy DCK combiner. tb4(0,0)=0; otherwise nonzero (models non-degeneracy)."""
    return (_mix(dck1) ^ _mix(dck2)) & 0xFFFFFFFF


@dataclass
class AuthResult:
    state: AuthState
    dck: Optional[int]
    dck_is_zero: bool
    weakness_triggered: bool  # True iff the modelled CVE-2022-24400 condition held


class AuthSession:
    """Minimal auth FSM: IDLE -> CHALLENGED -> AUTHENTICATED | FAILED."""

    def __init__(self, mode: AuthMode):
        self.mode = mode
        self.state = AuthState.IDLE

    def run(self, *, responses_valid: bool, rand_predicted: bool,
            ms_secret: int = 0x11111111, infra_secret: int = 0x22222222) -> AuthResult:
        # IDLE -> CHALLENGED
        self.state = AuthState.CHALLENGED
        if not responses_valid:
            self.state = AuthState.FAILED
            return AuthResult(self.state, None, False, False)

        # Derive the two halves (spec zeroes the unused half in unilateral auth).
        dck1 = 0 if self.mode is AuthMode.INFRA_ONLY else (ms_secret & 0xFFFFFFFF)
        dck2 = 0 if self.mode is AuthMode.MS_ONLY else (infra_secret & 0xFFFFFFFF)

        # CVE-2022-24400: a predicted RAND lets the attacker force the ACTIVE
        # half to 0. In mutual auth, predicting one RAND only zeroes one half.
        weakness = False
        if rand_predicted:
            if self.mode is AuthMode.MS_ONLY:
                dck1 = 0; weakness = True       # both halves now 0 -> DCK 0
            elif self.mode is AuthMode.INFRA_ONLY:
                dck2 = 0; weakness = True        # both halves now 0 -> DCK 0
            elif self.mode is AuthMode.MUTUAL:
                dck1 = 0                          # only one half; DCK stays nonzero

        dck = tb4(dck1, dck2)
        self.state = AuthState.AUTHENTICATED
        return AuthResult(self.state, dck, dck == 0, weakness)


# ---- security invariants over the model (used by tests) --------------------

def invariant_dck_requires_auth(res: AuthResult) -> bool:
    """A DCK must only exist in the AUTHENTICATED state."""
    if res.dck is None:
        return res.state is AuthState.FAILED
    return res.state is AuthState.AUTHENTICATED


def invariant_dck_nonzero_unless_weakness(res: AuthResult) -> bool:
    """DCK==0 may ONLY occur when the modelled weakness condition held."""
    if res.dck == 0:
        return res.weakness_triggered
    return True


def invariant_mutual_resists_single_prediction(mode: AuthMode, res: AuthResult) -> bool:
    """Mutual auth must not yield DCK==0 from a single predicted RAND."""
    if mode is AuthMode.MUTUAL and res.dck is not None:
        return res.dck != 0
    return True
