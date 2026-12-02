"""What unsupported syntax does today: it comes back as its literal text.

That's visible rather than silent (a caller expecting a list gets a string),
but it isn't an error. If mpyaml starts raising on these instead, these tests
change on purpose. Unsupported syntax whose content is *dropped* is a bug, and
is in KnownBugsTest.
"""
import unittest

import mpyaml


class UnsupportedTest(unittest.TestCase):

    def test_flow_list_is_literal_text(self):
        # Act
        result = mpyaml.load("a: [1, 2]\n")

        # Assert
        self.assertEqual(result, {"a": "[1, 2]"})

    def test_flow_mapping_is_literal_text(self):
        # Act
        result = mpyaml.load("a: {b: 1}\n")

        # Assert
        self.assertEqual(result, {"a": "{b: 1}"})

    def test_anchor_and_alias_are_literal_text(self):
        # Act
        result = mpyaml.load("a: &x 1\nb: *x\n")

        # Assert
        self.assertEqual(result, {"a": "&x 1", "b": "*x"})

    def test_tag_is_literal_text(self):
        # Act
        result = mpyaml.load("a: !!str 80\n")

        # Assert
        self.assertEqual(result, {"a": "!!str 80"})

    def test_document_markers_are_not_understood(self):
        # Act
        result = mpyaml.load("---\na: 1\n")

        # Assert: the "---" line has no colon and is skipped
        self.assertEqual(result, {"a": 1})


if __name__ == "__main__":
    unittest.main()
