"""No OLED methods exist on the fixture. Network I/O stays on Linux loopback."""
from dataclasses import replace
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from threading import Event, Thread
import unittest

from headless import Config, HeadlessModule, Protection, request
from low_voltage_display import Frame, Node, Transaction, cathode_bits

SAFE = Protection(lv_good=True, stop_closed=True, fault_latched=False, armed=False,
                  residual_ok=True, ready_window=False)
ACTIVE = replace(SAFE, armed=True, ready_window=True, residual_ok=False)


class DigitsOnly:
    def __init__(self):
        self.bits = self.visible = self.status = None

    def blank_digits(self):
        self.visible = None

    def latch(self, bits):
        assert self.visible is None
        self.bits = bits

    def enable_digits(self):
        self.visible = self.bits

    def set_status(self, state):
        self.status = state

    def inhibit_power(self):
        self.blank_digits()


class Store:
    def __init__(self):
        self.config, self.writes, self.fail = Config("Left"), 0, False

    def load(self):
        return self.config

    def save(self, config):
        if self.fail:
            raise OSError("fixture storage unavailable")
        self.config, self.writes = config, self.writes + 1


class HeadlessRegression(unittest.TestCase):
    def setUp(self):
        self.store = Store()
        self.module = self.boot("boot-a")

    def boot(self, boot_id, identity="module-1"):
        return HeadlessModule(identity, "test", boot_id, DigitsOnly(), self.store)

    def start(self, module):
        module.sample_protection(SAFE)
        module.sample_protection(ACTIVE)
        self.assertTrue(module.local_digits("073"))

    def get(self, path="/v1/status"):
        return request(self.module, "GET", path, authorized=True)

    def put(self, body=b'{"alias":"Bench"}', etag=None):
        return request(self.module, "PUT", "/v1/config", authorized=True, can_write=True,
                       body=body, etag=etag)

    def test_no_panel_boot_and_local_display_while_offline(self):
        self.assertIsNone(self.module.display.visible)
        self.assertEqual(self.module.display.status, "inhibited")
        self.assertFalse(self.module.local_digits("0"))
        self.start(self.module)
        self.assertEqual(self.module.display.visible, cathode_bits("073", 0, 1))
        self.assertFalse(self.get()[1]["wifi_associated"])
        self.assertEqual(self.get()[1]["display"]["digits"], "073")
        self.assertEqual(self.module.display.status, "running")

    def test_peers_and_controller_loss_and_reconnect(self):
        peer = self.boot("peer-boot", "module-2")
        self.start(self.module)
        self.start(peer)
        self.module.wifi_changed(True)
        self.assertTrue(self.get()[1]["wifi_associated"])
        self.module.wifi_changed(False)
        peer.sample_protection(replace(ACTIVE, lv_good=False))
        self.assertIsNone(peer.display.visible)
        self.assertTrue(self.module.local_digits("099"))
        self.module.wifi_changed(True)
        status = self.get()[1]
        self.assertEqual((status["module_id"], status["boot_id"], status["display"]["digits"]),
                         ("module-1", "boot-a", "099"))
        self.assertTrue(status["wifi_associated"])
        self.assertEqual(status["telemetry"]["hv_bus"],
                         {"kind": "unavailable", "value": None, "unit": "V"})

    def test_headless_group_width_and_lease_loss(self):
        for count, digits in ((2, "012345"), (3, "123456789")):
            with self.subTest(count=count):
                members = ("left", "mid", "right")[:count]
                nodes = [Node(name, DigitsOnly(), "group-session", "g", members, headless=True)
                         for name in members]
                self.start(self.module)
                for index, node in enumerate(nodes):
                    frame = Frame(node.module_id, "g", 1, digits, 0, "Count", "", "peer", 0,
                                  5000, "ok")
                    tx = Transaction(frame, "group-session", members, 200)
                    self.assertFalse(node.prepare(replace(tx, frame=replace(frame, decimal_scale=1)), 20))
                    self.assertTrue(node.prepare(tx, 20))
                    self.assertTrue(node.commit(tx, 50))
                    node.tick(200)
                    self.assertEqual(node.display.visible, cathode_bits(digits, index, count))
                nodes[0].link_down()
                self.assertIsNone(nodes[0].display.visible)
                for node in nodes[1:]:
                    node.tick(1200)
                    self.assertIsNone(node.display.visible)
                self.assertEqual(self.module.display.visible, cathode_bits("073", 0, 1))

    def test_illegal_duplicate_and_unauthorized_commands(self):
        self.module.sample_protection(SAFE)
        tag = self.get("/v1/config")[2]
        self.assertEqual(self.put()[0], 428)
        for body in (b'{"alias":"Bench","alias":"Other"}', b'{"alias":"Bench","arm":true}',
                     b'{"alias":false}', b'{"alias":"?"}', b'\xff'):
            self.assertEqual(self.put(body, tag)[0], 400)
        self.assertEqual(self.put(b" " * 257, tag)[0], 413)
        self.assertEqual(request(self.module, "GET", "/v1/status")[0], 401)
        self.assertEqual(request(self.module, "PUT", "/v1/config", authorized=True)[0], 403)
        self.assertEqual(self.put(etag=tag)[0], 200)
        self.assertEqual(self.put(etag=tag)[0], 412)
        self.assertEqual(self.put(etag=self.get("/v1/config")[2])[0], 200)
        self.assertEqual(self.store.writes, 1)

    def test_local_config_save_and_no_arm_with_unverified_residual(self):
        self.module.sample_protection(replace(SAFE, residual_ok=None))
        self.assertEqual(self.module.local_alias("Preset 1")[0], 409)
        self.module.sample_protection(ACTIVE)
        self.assertFalse(self.module.local_digits("073"))
        self.module.sample_protection(SAFE)
        self.assertEqual(self.module.local_alias("Preset 1")[0], 200)
        self.assertEqual(self.boot("next-boot").config.alias, "Preset 1")
        self.module.sample_protection(ACTIVE)
        self.assertTrue(self.module.local_digits("073"))

    def test_save_failure_and_reset_persistence(self):
        self.module.sample_protection(SAFE)
        tag = self.get("/v1/config")[2]
        self.store.fail = True
        self.assertEqual(self.put(etag=tag)[0], 503)
        self.assertEqual(self.get("/v1/config")[2], tag)
        self.store.fail = False
        self.assertEqual(self.put(etag=tag)[0], 200)
        old_tag = self.get("/v1/config")[2]
        self.start(self.module)
        self.module = self.boot("boot-b")
        self.module.sample_protection(ACTIVE)
        self.assertFalse(self.module.local_digits("073"))
        self.assertIsNone(self.module.display.visible)
        self.assertEqual(self.get("/v1/config")[1]["alias"], "Bench")
        self.module.sample_protection(SAFE)
        self.assertEqual(self.put(etag=old_tag)[0], 412)
        self.module.sample_protection(ACTIVE)
        self.assertTrue(self.module.local_digits("073"))

    def test_fault_stop_residual_and_ready_take_priority(self):
        for bad, state in (({"fault_latched": True}, "fault"), ({"stop_closed": False}, "stopped"),
                           ({"lv_good": False}, "inhibited"), ({"ready_window": None}, "inhibited")):
            with self.subTest(bad=bad):
                self.module = self.boot("fault-test")
                self.start(self.module)
                self.module.sample_protection(replace(ACTIVE, **bad))
                self.assertIsNone(self.module.display.visible)
                self.assertEqual(self.module.display.status, state)
                self.assertFalse(self.module.local_digits("073"))
                self.assertEqual(self.put(etag=self.get("/v1/config")[2])[0], 409)
                for path in ("/v1/arm", "/v1/clear-fault", "/v1/protection", "/v1/residual"):
                    self.assertEqual(request(self.module, "PUT", path,
                                             authorized=True, can_write=True)[0], 404)
                if state == "fault":
                    self.module.sample_protection(replace(ACTIVE, **bad))
                    self.assertEqual(self.get("/v1/faults")[1]["records"],
                                     [{"seq": 1, "code": "local_fault_latched"}])
                self.module.sample_protection(ACTIVE)
                self.assertIsNone(self.module.display.visible)
        self.module.sample_protection(replace(SAFE, residual_ok=False))
        self.assertEqual(self.put(etag=self.get("/v1/config")[2])[0], 409)

    def test_loopback_http_timeout_and_recovery_do_not_drive_outputs(self):
        self.start(self.module)
        self.module.wifi_changed(True)
        release = Event()
        entered = Event()
        module = self.module

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if not entered.is_set():
                    entered.set()
                    if not release.wait(5):
                        return
                status, payload, _ = request(module, "GET", self.path, authorized=True)
                data = json.dumps(payload).encode()
                try:
                    self.send_response(status)
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                except (BrokenPipeError, ConnectionResetError):
                    pass

            def log_message(self, *_):
                pass

        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = Thread(target=server.serve_forever)
            thread.start()
            try:
                connection = HTTPConnection(*server.server_address, timeout=2)
                try:
                    connection.request("GET", "/v1/status")
                    self.assertTrue(entered.wait(2))
                    connection.sock.settimeout(.05)
                    with self.assertRaises(TimeoutError):
                        connection.getresponse()
                    self.assertEqual(module.display.visible, cathode_bits("073", 0, 1))
                finally:
                    connection.close()
                    release.set()
                module.sample_protection(replace(ACTIVE, fault_latched=True))
                self.assertIsNone(module.display.visible)
                connection = HTTPConnection(*server.server_address, timeout=2)
                try:
                    connection.request("GET", "/v1/status")
                    response = connection.getresponse()
                    self.assertEqual(response.status, 200)
                    self.assertEqual(json.load(response)["local_state"], "fault")
                finally:
                    connection.close()
            finally:
                release.set()
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
