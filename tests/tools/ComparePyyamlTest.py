"""tools/compare_pyyaml.py: the mpyaml-vs-PyYAML table."""
import io
import os
import sys
import tempfile
import unittest

try:
    import yaml
except ImportError:
    yaml = None

TOOLS = os.path.join(os.path.dirname(__file__), "..", "..", "tools")


def _tool():
    sys.path.insert(0, TOOLS)
    try:
        import compare_pyyaml
    finally:
        sys.path.remove(TOOLS)
    return compare_pyyaml


@unittest.skipUnless(yaml, "needs pyyaml (requirements.txt)")
class ComparePyyamlTest(unittest.TestCase):

    def setUp(self):
        self.tool = _tool()

    def _compare(self, doc, only_diff=False):
        out = io.StringIO()
        differs = self.tool.compare("doc.yaml", doc, only_diff=only_diff, out=out)
        return differs, out.getvalue()

    def test_rows_walk_both_trees_together(self):
        # Arrange
        missing = self.tool.MISSING

        # Act
        result = list(self.tool.rows({"a": {"b": 1}, "c": [1, 2]}, {"a": {"b": 1}, "c": [1], "d": 3}))

        # Assert
        self.assertEqual(result, [("a/b", 1, 1), ("c[0]", 1, 1), ("c[1]", 2, missing),
                                  ("d", missing, 3)])

    def test_empty_containers_and_scalar_documents_are_leaves(self):
        # Act / Assert
        self.assertEqual(list(self.tool.rows({}, {})), [("(document)", {}, {})])
        self.assertEqual(list(self.tool.rows({"a": []}, {"a": []})), [("a", [], [])])
        self.assertEqual(list(self.tool.rows("x", "x")), [("(document)", "x", "x")])

    def test_non_string_keys_show_their_type(self):
        # Act
        result = [path for path, _, _ in self.tool.rows({"1": "a"}, {1: "a"})]

        # Assert
        self.assertEqual(result, ["1", "1 (int)"])

    def test_same_compares_types_too(self):
        # Act / Assert
        self.assertTrue(self.tool.same(1, 1))
        self.assertFalse(self.tool.same(1, True))
        self.assertFalse(self.tool.same("80", 80))

    def test_agreeing_document(self):
        # Act
        differs, out = self._compare("a: 1\nb: x\n")

        # Assert
        self.assertFalse(differs)
        self.assertEqual(out, "doc.yaml\n"
                              "    path  mpyaml  pyyaml\n"
                              "    a     1       1\n"
                              "    b     'x'     'x'\n"
                              "  2 values, 0 differ\n")

    def test_differences_are_marked(self):
        # Act
        differs, out = self._compare("a: 1\nt: 16:00\n")

        # Assert
        self.assertTrue(differs)
        self.assertIn("  ! t     '16:00'  960\n", out)
        self.assertIn("  2 values, 1 differ\n", out)

    def test_diff_prints_only_the_rows_that_differ(self):
        # Act
        differs, out = self._compare("a: 1\nt: 16:00\n", only_diff=True)

        # Assert
        self.assertTrue(differs)
        self.assertNotIn(" a ", out)
        self.assertIn("! t", out)

    def test_both_rejecting_is_agreement(self):
        # Act
        differs, out = self._compare("a: 1\n   b: 2\n")

        # Assert
        self.assertFalse(differs)
        self.assertIn("  both reject it\n  mpyaml: ValueError: line 2:", out)
        self.assertIn("  pyyaml: ScannerError:", out)

    def test_one_side_rejecting_differs(self):
        # Act: PyYAML rejects a tab inside a plain value; mpyaml keeps it
        differs, out = self._compare("a: x\ty\n")

        # Assert
        self.assertTrue(differs)
        self.assertIn("  mpyaml: loads\n", out)

    def test_long_values_are_truncated(self):
        # Act
        result = self.tool._show("x" * 100, 10)

        # Assert
        self.assertEqual(result, "'xxxxxx...")

    def test_main_exit_code(self):
        # Arrange
        with tempfile.TemporaryDirectory() as tmp:
            same = os.path.join(tmp, "same.yaml")
            different = os.path.join(tmp, "different.yaml")
            with open(same, "w") as f:
                f.write("a: 1\n")
            with open(different, "w") as f:
                f.write("a: 1.5\n")
            stdout, sys.stdout = sys.stdout, io.StringIO()
            try:
                # Act
                same_code = self.tool.main([same])
                different_code = self.tool.main([same, different])
            finally:
                sys.stdout = stdout

        # Assert
        self.assertEqual(same_code, 0)
        self.assertEqual(different_code, 1)


if __name__ == "__main__":
    unittest.main()
