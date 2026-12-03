"""What unsupported syntax does today: it comes back as its literal text.

Empty `{}` and `[]` are the exception: they're read as an empty mapping and
list (StructureTest). That's visible rather than silent (a caller expecting a
list gets a string),
but it isn't an error. If mpyaml starts raising on these instead, these tests
change on purpose. Syntax whose content would otherwise be dropped (block
scalars, a second document) raises ValueError: see also StructureTest's
MalformedTest.
"""
import unittest

import mpyaml


class UnsupportedTest(unittest.TestCase):

    def test_flow_list_is_literal_text(self):
        # Act
        result = mpyaml.load("a: [1, 2]\n")

        # Assert
        self.assertEqual(result, {"a": "[1, 2]"})

    def test_flow_with_space_inside_is_literal_text(self):
        # Act: only exactly "{}" and "[]" are read; PyYAML reads these empty
        result = mpyaml.load("a: { }\nb: [ ]\n")

        # Assert
        self.assertEqual(result, {"a": "{ }", "b": "[ ]"})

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

    def test_leading_document_marker_is_skipped(self):
        # Act
        result = mpyaml.load("# c\n---\na: 1\n")

        # Assert
        self.assertEqual(result, {"a": 1})

    def test_second_document_is_an_error(self):
        # Act / Assert: a multi-document stream isn't supported
        with self.assertRaisesRegex(ValueError, "^line 2: "):
            mpyaml.load("a: 1\n---\nb: 2\n")


if __name__ == "__main__":
    unittest.main()
