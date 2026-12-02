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

    # --- data silently lost or mangled -------------------------------------

    @unittest.expectedFailure
    def test_hash_without_a_space_before_it_is_not_a_comment(self):
        # Arrange: YAML starts a comment only at a "#" after whitespace
        doc = "password: abc#123\n"

        # Act
        result = mpyaml.load(doc)

        # Assert: today it's "abc"
        self.assertEqual(result, {"password": "abc#123"})

    @unittest.expectedFailure
    def test_list_at_the_same_indent_as_its_key(self):
        # Arrange: valid YAML, and how PyYAML's safe_dump writes every list
        doc = ("items:\n"
               "- a\n"
               "- b\n"
               "after: 1\n")

        # Act
        result = mpyaml.load(doc)

        # Assert: today it's {"items": None}, and "after" is lost too
        self.assertEqual(result, {"items": ["a", "b"], "after": 1})

    @unittest.expectedFailure
    def test_sibling_after_a_list_item_key_holding_a_block(self):
        # Arrange
        doc = ("- name:\n"
               "    a: 1\n"
               "  other: 2\n")

        # Act
        result = mpyaml.load(doc)

        # Assert: today "other" is dropped
        self.assertEqual(result, [{"name": {"a": 1}, "other": 2}])

    @unittest.expectedFailure
    def test_list_item_with_a_colon_but_no_space_is_a_string(self):
        # Arrange: a mapping needs ": " or a trailing ":"
        doc = ("- http://example.org/a\n"
               "- 06:00\n")

        # Act
        result = mpyaml.load(doc)

        # Assert: today [{"http": "//example.org/a"}, {"06": 0}]
        self.assertEqual(result, ["http://example.org/a", "06:00"])

    @unittest.expectedFailure
    def test_quoted_key_holding_a_colon(self):
        # Act
        result = mpyaml.load('"a:b": 1\n')

        # Assert: today {'"a': 'b": 1'}
        self.assertEqual(result, {"a:b": 1})

    @unittest.expectedFailure
    def test_dash_without_a_space_is_a_scalar(self):
        # Act
        result = mpyaml.load("a:\n  -5\n")

        # Assert: today {"a": {}}
        self.assertEqual(result, {"a": -5})

    # --- malformed input accepted instead of rejected ----------------------

    @unittest.expectedFailure
    def test_over_indented_line_is_an_error(self):
        # Act / Assert: today "b" is skipped
        with self.assertRaises(ValueError):
            mpyaml.load("a: 1\n   b: 2\nc: 3\n")

    @unittest.expectedFailure
    def test_line_without_a_colon_is_an_error(self):
        # Act / Assert: today it's skipped
        with self.assertRaises(ValueError):
            mpyaml.load("a: 1\noops\nc: 3\n")

    @unittest.expectedFailure
    def test_tab_indentation_is_an_error(self):
        # Act / Assert: today {"a": None, "b": 1}, as if b were top-level
        with self.assertRaises(ValueError):
            mpyaml.load("a:\n\tb: 1\n")

    @unittest.expectedFailure
    def test_block_scalar_is_an_error(self):
        # Act / Assert: today {"a": "|"}, its lines skipped as over-indented
        with self.assertRaises(ValueError):
            mpyaml.load("a: |\n  line1\n  line2\n")

    @unittest.expectedFailure
    def test_top_level_scalar(self):
        # Act
        result = mpyaml.load("hello\n")

        # Assert: today {}
        self.assertEqual(result, "hello")

    # --- safe_dump output mpyaml can't read back ---------------------------

    def _round_trip(self, section):
        data = {"boiler": section}
        return mpyaml.load(yaml.safe_dump(data, default_flow_style=False)), data

    @unittest.skipUnless(yaml, "needs pyyaml (requirements.txt)")
    @unittest.expectedFailure
    def test_round_trip_hash_in_password(self):
        # Act: safe_dump writes it unquoted, which is valid YAML
        result, expected = self._round_trip({"password": "abc#123"})

        # Assert
        self.assertEqual(result, expected)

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

    @unittest.skipUnless(yaml, "needs pyyaml (requirements.txt)")
    @unittest.expectedFailure
    def test_round_trip_list(self):
        # Act: safe_dump writes a list at its key's indent (the bug above)
        result, expected = self._round_trip({"hosts": ["a", "b"]})

        # Assert
        self.assertEqual(result, expected)


if __name__ == "__main__":
    unittest.main()
