"""Offline TMO configuration reference with abstract lifecycle events."""

from dataclasses import dataclass, field, replace
from enum import Enum

SPEC = "ETSI TS 100 392-7 V4.1.1, 4.0 and table 4.1 (TEA set A subset)"


class SecurityClass(Enum):
    CLASS_1 = 1
    CLASS_2 = 2
    CLASS_3 = 3


class Authentication(Enum):
    UNKNOWN = "unknown"
    NOT_STARTED = "not-started"
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class Source(Enum):
    OBSERVED = "observed"
    CONFIGURED = "configured"
    INFERRED = "inferred"
    UNKNOWN = "unknown"


class AIE(Enum):
    ENABLED = "enabled"
    DISABLED = "disabled"
    UNKNOWN = "unknown"


class KeyType(Enum):
    SCK = "SCK"
    DCK = "DCK"
    CCK = "CCK"
    GCK = "GCK"
    MGCK = "MGCK"


class KeyState(Enum):
    UNKNOWN = "unknown"
    PROVISIONED = "provisioned"
    ACTIVE = "active"
    RETIRED = "retired"


@dataclass(frozen=True)
class Key:
    handle: int
    kind: KeyType
    state: KeyState = KeyState.PROVISIONED
    source: Source = Source.CONFIGURED

    def __post_init__(self):
        if type(self.handle) is not int or not 0 <= self.handle <= 65535:
            raise ValueError("abstract key handle must be an integer in 0..65535")


@dataclass(frozen=True)
class Model:
    security_class: SecurityClass | None = None
    class_source: Source = Source.UNKNOWN
    supported_cell_classes: frozenset = field(default_factory=frozenset)
    aie: AIE = AIE.UNKNOWN
    aie_source: Source = Source.UNKNOWN
    authentication: Authentication = Authentication.UNKNOWN
    authentication_source: Source = Source.UNKNOWN
    cck_otar_supported: bool | None = None
    cck_otar_source: Source = Source.UNKNOWN
    keys: tuple = ()
    specification: str = SPEC
    supported_features: tuple = (
        "single logical TMO link",
        "TEA set A abstract key types",
        "cell class consistency",
        "authentication-dependent DCK activation",
        "synthetic per-key lifecycle",
    )

    def authenticate(self, state):
        allowed = {
            Authentication.UNKNOWN: {
                Authentication.NOT_STARTED,
                Authentication.PENDING,
            },
            Authentication.NOT_STARTED: {Authentication.PENDING},
            Authentication.PENDING: {Authentication.SUCCEEDED, Authentication.FAILED},
            Authentication.FAILED: {Authentication.PENDING},
            Authentication.SUCCEEDED: {Authentication.PENDING},
        }
        if state not in allowed[self.authentication]:
            raise ValueError("invalid synthetic authentication transition")
        if state == Authentication.PENDING and any(
            key.kind == KeyType.DCK and key.state == KeyState.ACTIVE
            for key in self.keys
        ):
            raise ValueError(
                "retire active synthetic DCK before starting a new session"
            )
        return replace(
            self, authentication=state, authentication_source=Source.INFERRED
        )

    def provision(self, kind, handle):
        if any(key.handle == handle for key in self.keys):
            raise ValueError("abstract key handle must be unique")
        return replace(self, keys=(*self.keys, Key(handle, kind)))

    def transition_key(self, handle, state):
        key = next((item for item in self.keys if item.handle == handle), None)
        transitions = {
            KeyState.PROVISIONED: {KeyState.ACTIVE, KeyState.RETIRED},
            KeyState.ACTIVE: {KeyState.RETIRED},
        }
        if key is None or state not in transitions.get(key.state, set()):
            raise ValueError("invalid synthetic key transition")
        if (
            state == KeyState.ACTIVE
            and key.kind == KeyType.DCK
            and self.authentication != Authentication.SUCCEEDED
        ):
            raise ValueError("DCK activation requires successful authentication")
        return replace(
            self,
            keys=tuple(
                replace(item, state=state, source=Source.INFERRED)
                if item.handle == handle
                else item
                for item in self.keys
            ),
        )

    def invariants(self):
        def check(name, compliant, source):
            verdict = (
                "unknown" if compliant is None else "pass" if compliant else "fail"
            )
            return {
                "invariant": name,
                "verdict": verdict,
                "source": source.value,
                "spec": self.specification,
            }

        klass = self.security_class
        aie = (
            None
            if klass is None or self.aie == AIE.UNKNOWN
            else ((self.aie == AIE.ENABLED) == (klass != SecurityClass.CLASS_1))
        )
        cell = self.supported_cell_classes
        return [
            check("class_matches_link_aie_configuration", aie, self.aie_source),
            check(
                "cell_does_not_combine_classes_2_and_3",
                None
                if not cell
                else not {
                    SecurityClass.CLASS_2,
                    SecurityClass.CLASS_3,
                }.issubset(cell),
                self.class_source,
            ),
            check(
                "link_class_belongs_to_cell",
                None if not cell or klass is None else klass in cell,
                self.class_source,
            ),
            check(
                "class_3_supports_cck_otar",
                self.cck_otar_supported if klass == SecurityClass.CLASS_3 else None,
                self.cck_otar_source,
            ),
            check(
                "active_dck_follows_successful_authentication",
                None
                if not any(
                    key.kind == KeyType.DCK and key.state == KeyState.ACTIVE
                    for key in self.keys
                )
                or self.authentication == Authentication.UNKNOWN
                else self.authentication == Authentication.SUCCEEDED,
                self.authentication_source,
            ),
        ]
