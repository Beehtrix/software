"""Regression tests for empty NMEA fields in mainboard-v04 adafruit_gps."""
import os
import sys
import types
import unittest

# The module targets CircuitPython; stub the one MicroPython import it needs.
if "micropython" not in sys.modules:
    _mp = types.ModuleType("micropython")
    _mp.const = lambda value: value
    sys.modules["micropython"] = _mp

_LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib")
if _LIB not in sys.path:
    sys.path.insert(0, _LIB)

from adafruit_gps import GPS  # noqa: E402


class _FakeUart:
    def __init__(self, data=b""):
        self._buf = data

    @property
    def in_waiting(self):
        return len(self._buf)

    def readline(self):
        line, sep, rest = self._buf.partition(b"\r\n")
        if not sep:
            return b""
        self._buf = rest
        return line + sep

    def read(self, num_bytes):
        chunk, self._buf = self._buf[:num_bytes], self._buf[num_bytes:]
        return chunk

    def write(self, bytestr):
        return len(bytestr)


def _sentence(body):
    checksum = 0
    for char in body:
        checksum ^= ord(char)
    return ("$" + body + "*{:02X}\r\n".format(checksum)).encode("ascii")


class EmptyFieldTests(unittest.TestCase):
    def setUp(self):
        self.gps = GPS(_FakeUart())

    def test_gprmc_empty_time_does_not_raise(self):
        self.gps._parse_gprmc(",A,4916.45,N,12311.12,W,022.4,084.4,,003.1,W")
        self.assertIsNone(self.gps.timestamp_utc)
        self.assertIsNotNone(self.gps.latitude)
        self.assertEqual(self.gps.speed_knots, 22.4)

    def test_gpgga_empty_time_does_not_raise(self):
        self.gps._parse_gpgga(",4916.45,N,12311.12,W,1,08,0.9,545.4,M,46.9,M,,")
        self.assertIsNone(self.gps.timestamp_utc)
        self.assertIsNotNone(self.gps.latitude)
        self.assertEqual(self.gps.altitude_m, 545.4)

    def test_gpgll_empty_time_does_not_raise(self):
        self.gps._parse_gpgll("4916.45,N,12311.12,W,,A")
        self.assertIsNone(self.gps.timestamp_utc)
        self.assertIsNotNone(self.gps.latitude)
        self.assertEqual(self.gps.isactivedata, "A")

    def test_update_with_empty_time_sentence(self):
        body = "GPRMC,,A,4916.45,N,12311.12,W,022.4,084.4,,003.1,W"
        gps = GPS(_FakeUart(_sentence(body) + b"x" * 40))
        self.assertTrue(gps.update())
        self.assertIsNone(gps.timestamp_utc)
        self.assertIsNotNone(gps.latitude)

    def test_update_with_valid_time_still_parses(self):
        body = "GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W"
        gps = GPS(_FakeUart(_sentence(body) + b"x" * 40))
        self.assertTrue(gps.update())
        self.assertEqual(gps.timestamp_utc.tm_hour, 12)
        self.assertEqual(gps.timestamp_utc.tm_min, 35)
        self.assertEqual(gps.timestamp_utc.tm_sec, 19)


if __name__ == "__main__":
    unittest.main()
