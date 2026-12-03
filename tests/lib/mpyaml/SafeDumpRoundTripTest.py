"""YAML written by PyYAML's safe_dump, read back by mpyaml.

The Outhouse Framework's deploy narrows `secrets.yaml` to one board's section
on the host, writes it with `yaml.safe_dump(data, default_flow_style=False)`
(its `tools/deploy/stage.py:filter_secrets`), and the board reads that with
mpyaml. So `mpyaml.load(safe_dump(x)) == x` is a real contract for secrets:
WiFi passwords and the like. The values that break it today are in
KnownBugsTest.
"""
import unittest

import mpyaml

try:
    import yaml
except ImportError:
    yaml = None


def _round_trip(section):
    data = {"boiler": section}
    return mpyaml.load(yaml.safe_dump(data, default_flow_style=False)), data


@unittest.skipUnless(yaml, "needs pyyaml (requirements.txt)")
class SafeDumpRoundTripTest(unittest.TestCase):

    def test_typical_wifi_section(self):
        # Arrange
        section = {"network": {"ssid": "Home Net", "password": "plain123"}}

        # Act
        result, expected = _round_trip(section)

        # Assert
        self.assertEqual(result, expected)

    def test_passwords_that_round_trip(self):
        # Arrange: values safe_dump must quote, and values it leaves plain
        passwords = [
            "it's", 'he said "hi"', "a #b", "a: b", "  lead", "trail  ", "- dash",
            "yes", "null", "0123", "0x1f", "", "@at", "%pct", "*star", "&amp", "!bang",
            "back\\slash", "{brace}", "[bracket]", "x" * 63,
            "abc#123", "#lead", "a#", "url#frag x", "it's # not a comment",
        ]

        # Act / Assert
        for password in passwords:
            result, expected = _round_trip({"password": password})
            self.assertEqual(result, expected, repr(password))

    def test_values_safe_dump_writes_with_escapes(self):
        # Arrange: without allow_unicode safe_dump escapes anything non-ASCII,
        # and it always escapes control characters
        passwords = [
            "\u00fcn\u00efc\u00f6d\u00e9", "tab\there", "emoji \U0001F600", "nul\x00bell\x07",
            "esc\x1b", "nbsp\xa0", 'quote " and \\ backslash \ttab', "\x85",
        ]

        # Act / Assert
        for password in passwords:
            result, expected = _round_trip({"password": password})
            self.assertEqual(result, expected, repr(password))

    def test_ints_and_null(self):
        # Arrange
        section = {"port": 8080, "pin": 0, "n": None}

        # Act
        result, expected = _round_trip(section)

        # Assert
        self.assertEqual(result, expected)

    def test_empty_mapping_and_list(self):
        # Arrange: safe_dump writes these flow-style, as "{}" and "[]"
        section = {"network": {}, "hosts": [], "nested": {"a": {}}}

        # Act
        result, expected = _round_trip(section)

        # Assert
        self.assertEqual(result, expected)

    def test_lists(self):
        # Arrange: safe_dump writes these at the key's own indent
        section = {"hosts": ["a", "b"], "ports": [80, 443],
                   "peers": [{"env": "client", "offer": ["sensor", "device"]}]}

        # Act
        result, expected = _round_trip(section)

        # Assert
        self.assertEqual(result, expected)

    def test_nested_mappings(self):
        # Arrange
        section = {"network": {"static": {"ip": "192.0.2.1"}}, "ntp": {"server": "pool"}}

        # Act
        result, expected = _round_trip(section)

        # Assert
        self.assertEqual(result, expected)


if __name__ == "__main__":
    unittest.main()
