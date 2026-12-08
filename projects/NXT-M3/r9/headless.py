"""Host-only R9 headless fixture. No hardware commands are issued by the API."""
from collections import deque
from dataclasses import asdict, dataclass, replace
import json
import re
from threading import Lock
from typing import Protocol

from low_voltage_display import cathode_bits


class LocalDisplay(Protocol):
    def blank_digits(self) -> None: ...
    def latch(self, bitmask: int) -> None: ...
    def enable_digits(self) -> None: ...
    def set_status(self, state: str) -> None: ...


@dataclass(frozen=True)
class Protection:
    # None represents an unavailable local indication. These are fixture inputs.
    lv_good: bool | None = None
    stop_closed: bool | None = None
    fault_latched: bool | None = None
    armed: bool | None = None
    residual_ok: bool | None = None
    ready_window: bool | None = None

    @property
    def healthy(self):
        return self.lv_good is True and self.stop_closed is True and self.fault_latched is False


@dataclass(frozen=True)
class Config:
    alias: str
    revision: int = 0


class ConfigStore(Protocol):
    def load(self) -> Config: ...
    def save(self, config: Config) -> None: ...


class HeadlessModule:
    def __init__(self, identity, firmware, boot_id, display: LocalDisplay, store: ConfigStore):
        self.identity, self.firmware, self.boot_id = identity, firmware, boot_id
        self.display, self.store = display, store
        self.lock = Lock()
        self.display.blank_digits()
        self.display.set_status("inhibited")
        self.config = self.store.load()
        self.protection = Protection()
        self.mode = "standalone"
        self.wifi = False
        self.digits = None
        self.visible = None
        self._saw_disarmed = False
        self._local_arm_seen = False
        self.faults = deque(maxlen=16)
        self.fault_seq = 0

    def sample_protection(self, inputs: Protection):
        with self.lock:
            old = self.protection
            self.protection = inputs
            if inputs.fault_latched is True and old.fault_latched is not True:
                self.fault_seq += 1
                self.faults.append({"seq": self.fault_seq, "code": "local_fault_latched"})
            lost_window = old.ready_window is True and inputs.ready_window is not True
            if not inputs.healthy or inputs.armed is not True or lost_window:
                self._local_arm_seen = False
                self._saw_disarmed = inputs.healthy and inputs.armed is False
                self.digits = None
            elif self._saw_disarmed and old.armed is False and old.residual_ok is True:
                self._saw_disarmed = False
                self._local_arm_seen = True
            self._render()

    @property
    def state(self):
        p = self.protection
        if p.fault_latched is True:
            return "fault"
        if p.stop_closed is False:
            return "stopped"
        if p.healthy and self._local_arm_seen and p.ready_window is True:
            return "running"
        return "inhibited"

    def local_digits(self, digits):
        cathode_bits(digits, 0, 1)
        with self.lock:
            if self.state != "running":
                return False
            self.digits = digits
            self._render()
            return True

    def wifi_changed(self, connected):
        with self.lock:
            self.wifi = connected

    def _render(self):
        target = self.digits if self.state == "running" else None
        if target != self.visible:
            self.display.blank_digits()
            if target is not None:
                self.display.latch(cathode_bits(target, 0, 1))
                self.display.enable_digits()
            self.visible = target
        self.display.set_status(self.state)

    def _etag(self):
        return f'"{self.boot_id}-{self.config.revision}"'

    def resources(self, path):
        with self.lock:
            context = {"api": 1, "module_id": self.identity, "boot_id": self.boot_id}
            if path == "/v1/status":
                return 200, context | {
                    "firmware": self.firmware, "mode": self.mode, "local_state": self.state,
                    "display": {"digits": self.visible, "decimal_scale": 0,
                                "source": "local" if self.visible is not None else None,
                                "kind": "logic", "feedback": "commanded"},
                    "wifi_associated": self.wifi,
                    "protection": {name: {"kind": "logic" if value is not None else "unavailable",
                                          "value": value}
                                   for name, value in asdict(self.protection).items()},
                    "telemetry": {name: {"kind": "unavailable", "value": None, "unit": unit}
                                  for name, unit in (("hv_bus", "V"), ("input_current", "A"),
                                                     ("temperature", "°C"))},
                }, None
            if path == "/v1/faults":
                return 200, context | {"persisted": False, "latest_seq": self.fault_seq,
                                       "records": list(self.faults)}, None
            if path == "/v1/config":
                return 200, context | asdict(self.config), self._etag()
            return 404, {"error": "unknown_resource"}, None

    def local_alias(self, alias):
        with self.lock:
            return self._replace_alias(alias, self._etag())

    def replace_alias(self, alias, expected):
        with self.lock:
            return self._replace_alias(alias, expected)

    def _replace_alias(self, alias, expected):
        if not isinstance(alias, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,23}", alias):
            return 400, {"error": "invalid_config"}, None
        if expected != self._etag():
            return 412, {"error": "stale_config"}, None
        p = self.protection
        if not (p.healthy and p.armed is False and p.residual_ok is True):
            return 409, {"error": "local_state_blocks_write"}, None
        if alias != self.config.alias:
            updated = replace(self.config, alias=alias, revision=self.config.revision + 1)
            try:
                self.store.save(updated)
            except OSError:
                return 503, {"error": "config_store_unavailable"}, None
            self.config = updated
        return 200, {"api": 1, "module_id": self.identity, "boot_id": self.boot_id,
                     **asdict(self.config)}, self._etag()


def _unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def request(module, method, path, *, authorized=False, can_write=False, etag=None, body=b""):
    """Protocol draft on already authenticated input. The test transport is loopback."""
    if not authorized:
        return 401, {"error": "authentication_required"}, None
    if method == "GET":
        return module.resources(path)
    if path != "/v1/config" or method != "PUT":
        return 404, {"error": "unknown_resource"}, None
    if not can_write:
        return 403, {"error": "write_role_required"}, None
    if etag is None:
        return 428, {"error": "if_match_required"}, None
    if len(body) > 256:
        return 413, {"error": "body_too_large"}, None
    try:
        payload = json.loads(body.decode("utf-8"), object_pairs_hook=_unique_keys)
        if type(payload) is not dict or payload.keys() != {"alias"}:
            raise ValueError("invalid alias")
    except (ValueError, RecursionError):
        return 400, {"error": "invalid_config"}, None
    return module.replace_alias(payload["alias"], etag)
