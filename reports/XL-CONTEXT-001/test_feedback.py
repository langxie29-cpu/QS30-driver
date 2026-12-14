"""Independent black-box checks for the contracted page API."""
import hashlib
import json
import unittest
from feedback import page


class ExactResults(unittest.TestCase):
    def test_reassembly(self):
        raw = ('中文🙂\n"\\\x01' * 128).encode()
        out = bytearray()
        args = {}
        for _ in range(len(raw)):
            wire = json.dumps(page(raw,"f",args,320),ensure_ascii=False,sort_keys=True).encode()
            self.assertLessEqual(len(wire),320)
            result = json.loads(wire)
            self.assertEqual(result["sha256"],hashlib.sha256(raw).hexdigest())
            self.assertEqual(result["offset"],len(out))
            out.extend(result["text"].encode())
            if result["next_offset"] is None:
                break
            self.assertEqual(result["next_offset"],len(out))
            self.assertGreater(len(out),result["offset"])
            args=dict(offset=len(out),version=result["version"],sha256=result["sha256"])
        self.assertEqual(bytes(out),raw)

    def test_stale(self):
        item=page(b"A"*1000,"f",{},320)
        with self.assertRaises(ValueError):
            page(b"B"*1000,"f",dict(offset=item["next_offset"],version=1,sha256=item["sha256"]),320)

    def test_empty(self):
        empty=page(b"","f",{},320)
        self.assertIsNone(empty["next_offset"])
        self.assertEqual(empty["bytes"],0)
        self.assertEqual(empty["text"],"")

    def test_cursor_pin(self):
        for args in (dict(offset=1),dict(offset=1,version=1),dict(offset=1,sha256=hashlib.sha256(b"ab").hexdigest())):
            with self.assertRaises(ValueError):
                page(b"ab","f",args,320)
