import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from node_check.core import PingStats, classify_ip, is_ip, parse_host


class TestParseHost(unittest.TestCase):
    def test_plain_host(self):
        self.assertEqual(parse_host("example.com"), ("example.com", None))

    def test_host_port(self):
        self.assertEqual(parse_host("1.1.1.1:8443"), ("1.1.1.1", 8443))

    def test_ipv6_port(self):
        self.assertEqual(parse_host("[2606:4700:4700::1111]:443"),
                         ("2606:4700:4700::1111", 443))

    def test_empty(self):
        with self.assertRaises(ValueError):
            parse_host("  ")


class TestPingStats(unittest.TestCase):
    def test_stats(self):
        s = PingStats(host="1.1.1.1", port=443, sent=5, received=4,
                      times_ms=[10.0, 12.0, 11.0, 13.0])
        self.assertEqual(s.loss_pct, 20.0)
        self.assertEqual(s.min_ms, 10.0)
        self.assertEqual(s.avg_ms, 11.5)
        self.assertEqual(s.max_ms, 13.0)
        self.assertEqual(s.jitter_ms, 1.67)

    def test_unreachable(self):
        s = PingStats(host="x", port=443, sent=3, received=0)
        self.assertEqual(s.loss_pct, 100.0)
        self.assertIsNone(s.avg_ms)
        self.assertIn("unreachable", s.summary())


class TestClassify(unittest.TestCase):
    def test_hosting(self):
        self.assertEqual(classify_ip({"hosting": True}), "hosting/datacenter")

    def test_proxy_wins(self):
        self.assertEqual(classify_ip({"proxy": True, "hosting": True}), "proxy/VPN exit")

    def test_mobile(self):
        self.assertEqual(classify_ip({"mobile": True}), "mobile carrier")

    def test_residential(self):
        self.assertIn("residential", classify_ip({}))


class TestIsIp(unittest.TestCase):
    def test_ipv4_ipv6(self):
        self.assertTrue(is_ip("1.1.1.1"))
        self.assertTrue(is_ip("2606:4700:4700::1111"))
        self.assertFalse(is_ip("example.com"))


if __name__ == "__main__":
    unittest.main()
