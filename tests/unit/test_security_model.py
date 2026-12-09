from dataclasses import replace

import pytest

from tetra_test.security_model import (
    AIE,
    Authentication,
    Key,
    KeyState,
    KeyType,
    Model,
    SecurityClass,
    Source,
)


def verdicts(model):
    return {item["invariant"]: item["verdict"] for item in model.invariants()}


@pytest.mark.parametrize(
    ("klass", "aie", "status"),
    [
        (SecurityClass.CLASS_1, AIE.DISABLED, "pass"),
        (SecurityClass.CLASS_1, AIE.ENABLED, "fail"),
        (SecurityClass.CLASS_2, AIE.ENABLED, "pass"),
        (SecurityClass.CLASS_3, AIE.DISABLED, "fail"),
        (SecurityClass.CLASS_3, AIE.UNKNOWN, "unknown"),
    ],
)
def test_class_and_aie(klass, aie, status):
    report = Model(
        security_class=klass,
        class_source=Source.CONFIGURED,
        aie=aie,
        aie_source=Source.OBSERVED,
    ).invariants()
    assert report[0]["verdict"] == status
    assert report[0]["source"] == "observed"


def test_class_3_lifecycle():
    model = Model(
        security_class=SecurityClass.CLASS_3, cck_otar_supported=True
    ).provision(KeyType.DCK, 0)
    with pytest.raises(ValueError, match="successful authentication"):
        model.transition_key(0, KeyState.ACTIVE)
    pending = model.authenticate(Authentication.PENDING)
    failure = pending.authenticate(Authentication.FAILED)
    with pytest.raises(ValueError, match="successful authentication"):
        failure.transition_key(0, KeyState.ACTIVE)
    ready = pending.authenticate(Authentication.SUCCEEDED)
    active = ready.transition_key(0, KeyState.ACTIVE)
    assert active.keys[0].source == Source.INFERRED
    assert active.authentication_source == Source.INFERRED
    assert verdicts(active)["active_dck_follows_successful_authentication"] == "pass"
    with pytest.raises(ValueError, match="retire active"):
        active.authenticate(Authentication.PENDING)
    retired = active.transition_key(0, KeyState.RETIRED)
    assert (
        retired.authenticate(Authentication.PENDING).authentication
        == Authentication.PENDING
    )
    with pytest.raises(ValueError, match="invalid synthetic key transition"):
        retired.transition_key(0, KeyState.ACTIVE)
    with pytest.raises(ValueError, match="immutable|unique"):
        ready.provision(KeyType.CCK, 0)


def test_cell_configuration_and_key_inventory():
    cell = frozenset({SecurityClass.CLASS_2, SecurityClass.CLASS_3})
    report = verdicts(
        Model(
            security_class=SecurityClass.CLASS_3,
            supported_cell_classes=cell,
            cck_otar_supported=False,
        )
    )
    assert report["class_3_supports_cck_otar"] == "fail"
    assert report["cell_does_not_combine_classes_2_and_3"] == "fail"
    model = Model()
    for index, kind in enumerate(KeyType):
        model = model.provision(kind, index)
    assert {key.kind for key in model.keys} == set(KeyType)
    with pytest.raises(ValueError, match="abstract key handle"):
        Key("a secret", KeyType.SCK)


def test_observed_inconsistent_active_dck():
    model = Model(
        keys=(Key(7, KeyType.DCK, KeyState.ACTIVE, Source.OBSERVED),),
        authentication=Authentication.FAILED,
        authentication_source=Source.OBSERVED,
    )
    assert verdicts(model)["active_dck_follows_successful_authentication"] == "fail"
    assert (
        verdicts(replace(model, authentication=Authentication.UNKNOWN))[
            "active_dck_follows_successful_authentication"
        ]
        == "unknown"
    )
