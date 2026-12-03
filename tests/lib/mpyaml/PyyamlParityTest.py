"""mpyaml against PyYAML, the reference parser.

Within the supported subset the two must agree. Where they don't, the
difference is listed here with both results, so that changing either side is
a decision and not an accident: a board's config would parse differently
after an upgrade. The differences in plain values are mpyaml following YAML
1.2 where PyYAML follows YAML 1.1. The rest is input PyYAML rejects and
mpyaml reads without losing anything (tabs outside indentation). Where mpyaml is simply wrong, the test
is in KnownBugsTest instead.
"""
import os
import unittest

import mpyaml

try:
    import yaml
except ImportError:
    yaml = None

FIXTURE = os.path.join(os.path.dirname(__file__), "..", "..", "fixtures", "board.yaml")


@unittest.skipUnless(yaml, "needs pyyaml (requirements.txt)")
class PyyamlParityTest(unittest.TestCase):

    def _both(self, doc):
        return mpyaml.load(doc), yaml.safe_load(doc)

    # --- agreement ---------------------------------------------------------

    def test_board_config_fixture_agrees(self):
        # Arrange
        with open(FIXTURE) as f:
            doc = f.read()

        # Act
        ours, theirs = self._both(doc)

        # Assert
        self.assertEqual(ours, theirs)

    def test_small_documents_agree(self):
        # Arrange
        docs = [
            "a: 1\n",
            "- 1\n- two\n",
            "a:\n  b:\n    c: x\n",
            "a:\n  - name: t\n    rom: 0x28\n  - name: f\n",
            "a: null\nb: ~\nc:\nd: true\ne: False\n",
            "a: '  x'\nb: \"0.0.0.0\"\nc: ''\n",
            "a: http://h:80/p\nb: 192.168.1.1\nc: x # c\n",
            "-\n  - a\n-\n  b: 1\n",
            "a: {}\nb: []\nc:\n- {}\n",
            'a: "t\\tn\\n\\x41\\u00e9\\\\ \\" # x"  # c\n"k\\"ey": 1\n',
            "a: 'x\\ty'\nb: x\\ty\n",
            "",
            "# only a comment\n",
        ]

        # Act / Assert
        for doc in docs:
            ours, theirs = self._both(doc)
            self.assertEqual(ours, theirs, doc)

    # --- intended differences (YAML 1.2 vs PyYAML's 1.1) -------------------

    def test_on_off_keys_differ(self):
        # Arrange: the Outhouse Framework's cron jobs are written like this
        doc = "times:\n  - on: 00:00\n    off: 08:30\n"

        # Act
        ours, theirs = self._both(doc)

        # Assert: PyYAML makes the keys booleans
        self.assertEqual(ours, {"times": [{"on": "00:00", "off": "08:30"}]})
        self.assertEqual(theirs, {"times": [{True: "00:00", False: "08:30"}]})

    def test_yes_no_on_off_values_differ(self):
        # Act
        ours, theirs = self._both("a: yes\nb: no\nc: on\nd: off\n")

        # Assert
        self.assertEqual(ours, {"a": "yes", "b": "no", "c": "on", "d": "off"})
        self.assertEqual(theirs, {"a": True, "b": False, "c": True, "d": False})

    def test_hh_mm_without_a_leading_zero_differs(self):
        # Act
        ours, theirs = self._both("a: 6:00\nb: 16:00\nc: 06:00\n")

        # Assert: PyYAML reads base-60 (6 * 60, 16 * 60), but only when the
        # first digit isn't 0, so it keeps "06:00" a string like mpyaml does
        self.assertEqual(ours, {"a": "6:00", "b": "16:00", "c": "06:00"})
        self.assertEqual(theirs, {"a": 360, "b": 960, "c": "06:00"})

    def test_leading_zero_differs(self):
        # Act
        ours, theirs = self._both("a: 017\n")

        # Assert: PyYAML reads octal
        self.assertEqual(ours, {"a": 17})
        self.assertEqual(theirs, {"a": 15})

    def test_int_looking_keys_differ(self):
        # Act
        ours, theirs = self._both("1: a\n0x10: b\n")

        # Assert: mpyaml keys are always strings
        self.assertEqual(ours, {"1": "a", "0x10": "b"})
        self.assertEqual(theirs, {1: "a", 16: "b"})

    def test_floats_differ(self):
        # Act
        ours, theirs = self._both("a: 1.5\n")

        # Assert: mpyaml doesn't parse floats
        self.assertEqual(ours, {"a": "1.5"})
        self.assertEqual(theirs, {"a": 1.5})

    # --- input PyYAML rejects and mpyaml accepts ---------------------------

    def _rejected_by_pyyaml(self, doc):
        with self.assertRaises(yaml.YAMLError):
            yaml.safe_load(doc)
        return mpyaml.load(doc)

    def test_tab_inside_a_plain_value(self):
        # Act
        ours = self._rejected_by_pyyaml("a: x\ty\n")

        # Assert
        self.assertEqual(ours, {"a": "x\ty"})

    def test_tab_before_a_whole_line_comment(self):
        # Act
        ours = self._rejected_by_pyyaml("a: 1\n\t# comment\nb: 2\n")

        # Assert
        self.assertEqual(ours, {"a": 1, "b": 2})


if __name__ == "__main__":
    unittest.main()
