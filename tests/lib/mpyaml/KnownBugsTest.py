"""Bugs in mpyaml, each as an expected failure that asserts the right answer.

Found 2026-12-02 while writing this suite. Each one loses or mangles data
without an error. The right answer is PyYAML's, or an error where PyYAML
raises. When a fix lands, its test reports as an "unexpected success": take
the decorator off and move the test to where it belongs. The list, with
causes, is docs/todos/known-bugs.md.
"""
import unittest

import mpyaml

try:
    import yaml
except ImportError:
    yaml = None


class KnownBugsTest(unittest.TestCase):

    # --- safe_dump output mpyaml can't read back ---------------------------

    def _round_trip(self, section):
        data = {"boiler": section}
        return mpyaml.load(yaml.safe_dump(data, default_flow_style=False)), data

    @unittest.skipUnless(yaml, "needs pyyaml (requirements.txt)")
    @unittest.expectedFailure
    def test_round_trip_non_ascii(self):
        # Act: without allow_unicode=True safe_dump writes "\xFCn..." escapes
        result, expected = self._round_trip({"password": "ünïcödé"})

        # Assert
        self.assertEqual(result, expected)

    @unittest.skipUnless(yaml, "needs pyyaml (requirements.txt)")
    @unittest.expectedFailure
    def test_round_trip_tab(self):
        # Act: safe_dump writes a tab as a "\t" escape
        result, expected = self._round_trip({"password": "tab\there"})

        # Assert
        self.assertEqual(result, expected)

    @unittest.skipUnless(yaml, "needs pyyaml (requirements.txt)")
    @unittest.expectedFailure
    def test_round_trip_long_value(self):
        # Act: safe_dump folds a line past 80 columns onto the next line
        result, expected = self._round_trip({"token": "x" * 100 + " " + "y" * 100})

        # Assert
        self.assertEqual(result, expected)

    @unittest.skipUnless(yaml, "needs pyyaml (requirements.txt)")
    @unittest.expectedFailure
    def test_round_trip_empty_mapping(self):
        # Act: safe_dump writes an empty mapping as flow-style "{}"
        result, expected = self._round_trip({"network": {}})

        # Assert
        self.assertEqual(result, expected)



if __name__ == "__main__":
    unittest.main()
