"""State-machine analysis of the authentication -> DCK model (Phase C5)."""
import random

from tetra_sec.auth_state_machine import (
    AuthMode, AuthState, AuthSession,
    invariant_dck_requires_auth,
    invariant_dck_nonzero_unless_weakness,
    invariant_mutual_resists_single_prediction,
    tb4,
)


def test_tb4_degeneracy():
    assert tb4(0, 0) == 0
    assert tb4(0x12345678, 0) != 0
    assert tb4(0, 0x9abcdef0) != 0


def test_invalid_responses_fail_no_dck():
    for mode in AuthMode:
        res = AuthSession(mode).run(responses_valid=False, rand_predicted=False)
        assert res.state is AuthState.FAILED
        assert res.dck is None


def test_mutual_auth_resists_single_predicted_rand():
    res = AuthSession(AuthMode.MUTUAL).run(responses_valid=True, rand_predicted=True)
    assert res.state is AuthState.AUTHENTICATED
    assert res.dck not in (None, 0), "mutual auth must not collapse to DCK=0"


def test_cve_2022_24400_modelled_on_unilateral():
    # Models CVE-2022-24400: unilateral auth + predicted RAND -> DCK = 0.
    for mode in (AuthMode.MS_ONLY, AuthMode.INFRA_ONLY):
        res = AuthSession(mode).run(responses_valid=True, rand_predicted=True)
        assert res.dck == 0
        assert res.dck_is_zero and res.weakness_triggered


def test_unilateral_without_prediction_is_nonzero():
    for mode in (AuthMode.MS_ONLY, AuthMode.INFRA_ONLY):
        res = AuthSession(mode).run(responses_valid=True, rand_predicted=False)
        assert res.dck not in (None, 0)
        assert not res.weakness_triggered


def test_invariants_hold_over_random_runs():
    """Property-based (seeded): invariants hold across the whole input space."""
    rnd = random.Random(20231209)
    for _ in range(5000):
        mode = rnd.choice(list(AuthMode))
        valid = rnd.random() < 0.8
        predicted = rnd.random() < 0.5
        res = AuthSession(mode).run(
            responses_valid=valid, rand_predicted=predicted,
            ms_secret=rnd.randint(0, 0xFFFFFFFF), infra_secret=rnd.randint(0, 0xFFFFFFFF))
        assert invariant_dck_requires_auth(res)
        assert invariant_dck_nonzero_unless_weakness(res)
        assert invariant_mutual_resists_single_prediction(mode, res)
        # DCK=0 implies the weakness condition AND a unilateral mode
        if res.dck == 0 and res.dck is not None:
            assert res.weakness_triggered
            assert mode in (AuthMode.MS_ONLY, AuthMode.INFRA_ONLY)
