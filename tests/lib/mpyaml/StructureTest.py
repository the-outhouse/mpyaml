"""Mappings, lists, nesting, comments and whole documents."""
import io
import os
import unittest

import mpyaml

FIXTURE = os.path.join(os.path.dirname(__file__), "..", "..", "fixtures", "board.yaml")


class LoadTest(unittest.TestCase):

    def test_accepts_a_string(self):
        # Act
        result = mpyaml.load("a: 1\n")

        # Assert
        self.assertEqual(result, {"a": 1})

    def test_accepts_a_stream(self):
        # Arrange
        stream = io.StringIO("a: 1\n")

        # Act
        result = mpyaml.load(stream)

        # Assert
        self.assertEqual(result, {"a": 1})

    def test_accepts_an_open_file(self):
        # Arrange / Act
        with open(FIXTURE) as f:
            result = mpyaml.load(f)

        # Assert
        self.assertEqual(result["id"], "e6614c311b7a3f2d")

    def test_safe_load_is_load(self):
        # Act / Assert: code written against PyYAML's safe_load runs unchanged
        self.assertIs(mpyaml.safe_load, mpyaml.load)

    def test_empty_document_is_none(self):
        # Act / Assert
        self.assertIsNone(mpyaml.load(""))
        self.assertIsNone(mpyaml.load("\n\n"))
        self.assertIsNone(mpyaml.load("# only a comment\n\n# another\n"))

    def test_no_trailing_newline(self):
        # Act
        result = mpyaml.load("a: 1\nb: 2")

        # Assert
        self.assertEqual(result, {"a": 1, "b": 2})

    def test_crlf_line_endings(self):
        # Arrange
        doc = "a: 1\r\nb:\r\n  c: 2\r\n"

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"a": 1, "b": {"c": 2}})

    def test_top_level_scalar(self):
        # Act
        result = mpyaml.load("hello\n")

        # Assert
        self.assertEqual(result, "hello")

    def test_version(self):
        # Act / Assert
        self.assertIsInstance(mpyaml.__version__, str)


class MappingTest(unittest.TestCase):

    def test_flat(self):
        # Act
        result = mpyaml.load("a: 1\nb: x\nc: true\n")

        # Assert
        self.assertEqual(result, {"a": 1, "b": "x", "c": True})

    def test_keys_keep_document_order(self):
        # Act
        result = mpyaml.load("z: 1\na: 2\nm: 3\n")

        # Assert
        self.assertEqual(list(result), ["z", "a", "m"])

    def test_nested(self):
        # Arrange
        doc = ("network:\n"
               "  static:\n"
               "    ip: 192.0.2.1\n"
               "  dhcp: false\n"
               "port: 80\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"network": {"static": {"ip": "192.0.2.1"}, "dhcp": False},
                                  "port": 80})

    def test_any_consistent_indent_width(self):
        # Act / Assert
        self.assertEqual(mpyaml.load("a:\n    b:\n        c: 1\n"), {"a": {"b": {"c": 1}}})
        self.assertEqual(mpyaml.load("a:\n b: 1\n"), {"a": {"b": 1}})

    def test_dedent_returns_to_the_outer_mapping(self):
        # Arrange
        doc = ("a:\n"
               "  b:\n"
               "    c: 1\n"
               "  d: 2\n"
               "e: 3\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"a": {"b": {"c": 1}, "d": 2}, "e": 3})

    def test_key_with_no_value_at_the_end_is_null(self):
        # Act
        result = mpyaml.load("a: 1\nb:\n")

        # Assert
        self.assertEqual(result, {"a": 1, "b": None})

    def test_key_with_no_value_before_a_sibling_is_null(self):
        # Act
        result = mpyaml.load("a:\n  b:\n  c: 1\n")

        # Assert
        self.assertEqual(result, {"a": {"b": None, "c": 1}})

    def test_keys_are_strings(self):
        # Act
        result = mpyaml.load("1: a\n0x10: b\n")

        # Assert: PyYAML makes these int keys, see PyyamlParityTest
        self.assertEqual(result, {"1": "a", "0x10": "b"})

    def test_keys_may_hold_spaces_and_dashes(self):
        # Act
        result = mpyaml.load("my key: 1\nlcd-display: 2\n")

        # Assert
        self.assertEqual(result, {"my key": 1, "lcd-display": 2})

    def test_value_splits_at_the_first_colon(self):
        # Act
        result = mpyaml.load("url: http://h:80/p\n")

        # Assert
        self.assertEqual(result, {"url": "http://h:80/p"})

    def test_key_ends_at_the_first_colon_followed_by_a_space(self):
        # Act
        result = mpyaml.load("a:b: 1\n")

        # Assert
        self.assertEqual(result, {"a:b": 1})

    def test_block_holding_a_value_with_colons_but_no_key(self):
        # Act
        result = mpyaml.load("a:\n  http://x\nb: 1\n")

        # Assert
        self.assertEqual(result, {"a": "http://x", "b": 1})

    def test_quoted_key_holding_a_colon(self):
        # Act
        result = mpyaml.load('"a:b": 1\n\'c: d\': 2\n')

        # Assert
        self.assertEqual(result, {"a:b": 1, "c: d": 2})

    def test_quoted_key_with_an_escaped_quote(self):
        # Act
        result = mpyaml.load("'it''s': 1\n\"say \\\"hi\\\"\": 2\n")

        # Assert
        self.assertEqual(result, {"it's": 1, 'say "hi"': 2})

    def test_quoted_key_with_an_escape(self):
        # Act
        result = mpyaml.load('"a\\tb": 1\n')

        # Assert
        self.assertEqual(result, {"a\tb": 1})

    def test_block_holding_one_plain_value(self):
        # Act
        result = mpyaml.load("a:\n  -5\nb:\n  \"x: y\"\n")

        # Assert
        self.assertEqual(result, {"a": -5, "b": "x: y"})

    def test_empty_mapping_and_list_values(self):
        # Act
        result = mpyaml.load("a: {}\nb: []\nc:\n- {}\n- []\n")

        # Assert
        self.assertEqual(result, {"a": {}, "b": [], "c": [{}, []]})

    def test_empty_values_are_separate_objects(self):
        # Act
        result = mpyaml.load("a: {}\nb: {}\n")

        # Assert
        self.assertIsNot(result["a"], result["b"])

    def test_duplicate_key_last_wins(self):
        # Act
        result = mpyaml.load("a: 1\na: 2\n")

        # Assert
        self.assertEqual(result, {"a": 2})


class ListTest(unittest.TestCase):

    def test_top_level_list(self):
        # Act
        result = mpyaml.load("- 1\n- two\n- null\n")

        # Assert
        self.assertEqual(result, [1, "two", None])

    def test_indented_list_under_a_key(self):
        # Arrange
        doc = ("servers:\n"
               "  - a\n"
               "  - b\n"
               "port: 1\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"servers": ["a", "b"], "port": 1})

    def test_quoted_items_may_hold_colons_and_braces(self):
        # Arrange
        doc = ("lines:\n"
               '  - "Tank: {sensor.tank.value:.2f}C"\n'
               "  - 'Heater: {device.heater.status}'\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"lines": ["Tank: {sensor.tank.value:.2f}C",
                                            "Heater: {device.heater.status}"]})

    def test_list_of_mappings(self):
        # Arrange
        doc = ("devices:\n"
               "  - name: Tank\n"
               "    rom: 0x28\n"
               "  - name: Outlet\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"devices": [{"name": "Tank", "rom": 0x28}, {"name": "Outlet"}]})

    def test_list_item_mapping_holding_blocks(self):
        # Arrange
        doc = ("connections:\n"
               "  - expect_env: client\n"
               "    subscribe:\n"
               "      - command.device\n"
               "    binding:\n"
               "      pin: 2\n"
               "  - expect_env: busmon\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"connections": [
            {"expect_env": "client", "subscribe": ["command.device"], "binding": {"pin": 2}},
            {"expect_env": "busmon"},
        ]})

    def test_list_item_whose_only_key_holds_a_block(self):
        # Act
        result = mpyaml.load("- binding:\n    pin: 2\n")

        # Assert
        self.assertEqual(result, [{"binding": {"pin": 2}}])

    def test_list_item_key_with_no_value(self):
        # Act
        result = mpyaml.load("- server_host:\n")

        # Assert
        self.assertEqual(result, [{"server_host": None}])

    def test_sibling_after_a_list_item_key_holding_a_block(self):
        # Arrange
        doc = ("- name:\n"
               "    a: 1\n"
               "  other: 2\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, [{"name": {"a": 1}, "other": 2}])

    def test_list_item_key_with_no_value_before_a_sibling(self):
        # Arrange: "a" lines up with "name", so it's a sibling, not its value
        doc = ("- name:\n"
               "  a: 1\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, [{"name": None, "a": 1}])

    def test_list_item_keys_line_up_after_extra_spaces(self):
        # Act
        result = mpyaml.load("-   k: 1\n    j: 2\n")

        # Assert
        self.assertEqual(result, [{"k": 1, "j": 2}])

    def test_list_item_with_a_colon_but_no_space_is_a_string(self):
        # Arrange: a mapping needs ": " or a trailing ":"
        doc = ("- http://example.org/a\n"
               "- 06:00\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, ["http://example.org/a", "06:00"])

    def test_quoted_list_item_holding_a_colon_space_is_a_string(self):
        # Act
        result = mpyaml.load('- "a: b"\n')

        # Assert
        self.assertEqual(result, ["a: b"])

    def test_list_item_that_is_a_list(self):
        # Arrange
        doc = ("- - a\n"
               "  - b\n"
               "- - k: 1\n"
               "- c\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, [["a", "b"], [{"k": 1}], "c"])

    def test_bare_dash_takes_the_block_below(self):
        # Act / Assert
        self.assertEqual(mpyaml.load("-\n  - a\n  - b\n"), [["a", "b"]])
        self.assertEqual(mpyaml.load("-\n  a: 1\n"), [{"a": 1}])

    def test_bare_dash_alone_is_null(self):
        # Act
        result = mpyaml.load("-\n- 1\n")

        # Assert
        self.assertEqual(result, [None, 1])

    # --- a list at its key's indent ("key:" / "- a"), how safe_dump writes lists

    def test_list_at_the_same_indent_as_its_key(self):
        # Arrange
        doc = ("items:\n"
               "- a\n"
               "- b\n"
               "after: 1\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"items": ["a", "b"], "after": 1})

    def test_list_at_its_keys_indent_inside_a_mapping(self):
        # Arrange
        doc = ("outer:\n"
               "  hosts:\n"
               "  - a\n"
               "  - b\n"
               "  port: 1\n"
               "end: 2\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"outer": {"hosts": ["a", "b"], "port": 1}, "end": 2})

    def test_list_at_its_keys_indent_inside_a_list_item(self):
        # Arrange
        doc = ("- name: x\n"
               "  hosts:\n"
               "  - a\n"
               "  port: 1\n"
               "- name: y\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, [{"name": "x", "hosts": ["a"], "port": 1}, {"name": "y"}])

    def test_list_of_mappings_at_its_keys_indent(self):
        # Arrange
        doc = ("items:\n"
               "- name: x\n"
               "  sub:\n"
               "  - a\n"
               "- name: y\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"items": [{"name": "x", "sub": ["a"]}, {"name": "y"}]})

    def test_list_at_its_keys_indent_after_blank_and_comment_lines(self):
        # Arrange
        doc = "a:\n\n  # c\n- 1\n- 2\n"

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"a": [1, 2]})

    def test_empty_key_does_not_take_the_next_items_dash(self):
        # Arrange: the "- b" belongs to the outer list, at a shallower indent
        doc = ("- x: 1\n"
               "  a:\n"
               "- b\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, [{"x": 1, "a": None}, "b"])

    def test_empty_key_before_a_sibling_key_with_a_list(self):
        # Act
        result = mpyaml.load("a:\nb:\n- 1\n")

        # Assert
        self.assertEqual(result, {"a": None, "b": [1]})

    def test_nested_lists_of_mappings(self):
        # Arrange
        doc = ("pages:\n"
               "  - name: index\n"
               "    lines:\n"
               "      - line: Boiler Room\n"
               "      - line: V{version}\n"
               "  - name: tank\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"pages": [
            {"name": "index", "lines": [{"line": "Boiler Room"}, {"line": "V{version}"}]},
            {"name": "tank"},
        ]})


class CommentTest(unittest.TestCase):

    def test_whole_line_comments_and_blank_lines_anywhere(self):
        # Arrange
        doc = ("# header\n"
               "\n"
               "a:\n"
               "  # inside a block\n"
               "\n"
               "  b: 1\n"
               "    # over-indented comment\n"
               "list:\n"
               "  # before an item\n"
               "  - x\n"
               "\n"
               "  - y\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"a": {"b": 1}, "list": ["x", "y"]})

    def test_trailing_comments(self):
        # Arrange
        doc = ("a: 1  # one\n"
               "b: x # ex\n"
               "c:   # block follows\n"
               "  - y  # why\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"a": 1, "b": "x", "c": ["y"]})

    def test_hash_inside_quotes_is_kept(self):
        # Act / Assert
        self.assertEqual(mpyaml.load('a: "x # y"  # z\n'), {"a": "x # y"})
        self.assertEqual(mpyaml.load("a: 'x # y'\n"), {"a": "x # y"})

    def test_hash_without_a_space_before_it_is_not_a_comment(self):
        # Arrange: YAML starts a comment only at a "#" after whitespace
        doc = ("password: abc#123\n"
               "url: http://h/p#frag\n"
               "c#: 1\n"
               "list:\n"
               "  - a#b\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"password": "abc#123", "url": "http://h/p#frag", "c#": 1,
                                  "list": ["a#b"]})

    def test_hash_after_a_tab_is_a_comment(self):
        # Act
        result = mpyaml.load("a: x\t# c\n")

        # Assert
        self.assertEqual(result, {"a": "x"})

    def test_comment_straight_after_the_colon(self):
        # Act
        result = mpyaml.load("a: # c\nb: 1\n")

        # Assert
        self.assertEqual(result, {"a": None, "b": 1})

    def test_apostrophe_inside_a_word_does_not_hide_a_comment(self):
        # Arrange: a quote only opens a quoted value where a value can start
        doc = "a: it's  # c\nb: x\"y # c\n"

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"a": "it's", "b": 'x"y'})

    def test_hash_inside_single_quotes_with_an_escaped_quote(self):
        # Arrange: "a" is how safe_dump writes "it's # x"
        doc = ("a: 'it''s # x'  # c\n"
               "b:\n"
               "  - 'a''b' # c\n")

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"a": "it's # x", "b": ["a'b"]})

    def test_escaped_double_quote_does_not_end_the_quoted_span(self):
        # Act
        result = mpyaml.load('a: "x\\" # y"  # c\nb: "z\\\\" # c\n')

        # Assert
        self.assertEqual(result, {"a": 'x" # y', "b": "z\\"})

    def test_a_comment_after_a_quoted_value_holding_the_other_quote(self):
        # Act
        result = mpyaml.load('a: "it\'s"  # c\n')

        # Assert
        self.assertEqual(result, {"a": "it's"})


class MalformedTest(unittest.TestCase):
    """Input PyYAML rejects raises ValueError naming the line, rather than
    being skipped: a typo must not silently remove config."""

    def test_over_indented_line_is_an_error(self):
        # Act / Assert
        with self.assertRaisesRegex(ValueError, "^line 2: "):
            mpyaml.load("a: 1\n   b: 2\nc: 3\n")

    def test_over_indented_list_item_key_is_an_error(self):
        # Act / Assert
        with self.assertRaisesRegex(ValueError, "^line 2: "):
            mpyaml.load("- a: 1\n    b: 2\n")

    def test_continuation_line_is_an_error(self):
        # Act / Assert: PyYAML reads ["a - b"], a plain scalar continued onto
        # the next line; mpyaml doesn't do multi-line scalars
        with self.assertRaisesRegex(ValueError, "^line 2: "):
            mpyaml.load("- a\n  - b\n")

    def test_line_without_a_colon_is_an_error(self):
        # Act / Assert
        with self.assertRaisesRegex(ValueError, "^line 2: "):
            mpyaml.load("a: 1\noops\nc: 3\n")

    def test_colon_without_a_space_is_not_a_key(self):
        # Act / Assert: "b:c" is a plain value, not "b: c"
        with self.assertRaisesRegex(ValueError, "^line 2: "):
            mpyaml.load("a: 1\nb:c\n")

    def test_list_item_among_mapping_keys_is_an_error(self):
        # Act / Assert
        with self.assertRaisesRegex(ValueError, "^line 2: "):
            mpyaml.load("a: 1\n- x\n")

    def test_mapping_key_after_a_list_is_an_error(self):
        # Act / Assert
        with self.assertRaisesRegex(ValueError, "^line 3: "):
            mpyaml.load("- x\n- y\nb: 1\n")

    def test_dedent_past_the_first_line_is_an_error(self):
        # Act / Assert
        with self.assertRaisesRegex(ValueError, "^line 2: "):
            mpyaml.load("  a: 1\nb: 2\n")

    def test_tab_indentation_is_an_error(self):
        # Act / Assert
        with self.assertRaisesRegex(ValueError, "^line 2: tab"):
            mpyaml.load("a:\n\tb: 1\n")

    def test_block_scalar_is_an_error(self):
        # Act / Assert
        with self.assertRaisesRegex(ValueError, "^line 1: block scalars"):
            mpyaml.load("a: |\n  line1\n  line2\n")
        with self.assertRaisesRegex(ValueError, "^line 2: block scalars"):
            mpyaml.load("b: 1\nc: >-\n  folded\n")
        with self.assertRaisesRegex(ValueError, "^line 1: block scalars"):
            mpyaml.load("- |\n  text\n")

    def test_quoted_block_scalar_indicator_is_a_string(self):
        # Act
        result = mpyaml.load("a: '|'\nb: \">\"\n")

        # Assert
        self.assertEqual(result, {"a": "|", "b": ">"})

    def test_whole_document_indented_is_fine(self):
        # Act
        result = mpyaml.load("  a: 1\n  b:\n    c: 2\n")

        # Assert
        self.assertEqual(result, {"a": 1, "b": {"c": 2}})


class FixtureTest(unittest.TestCase):
    """The whole board config, spot-checked. Its full parity with PyYAML is in
    PyyamlParityTest."""

    @classmethod
    def setUpClass(cls):
        with open(FIXTURE) as f:
            cls.cfg = mpyaml.load(f)

    def test_top_level_keys_in_order(self):
        # Act / Assert
        self.assertEqual(list(self.cfg), [
            "utc_offset_hours", "id", "trust_key", "network", "ntp", "server", "peering",
            "log_level", "inputs", "sensors", "output_devices", "datasources",
            "controller_vars"])

    def test_values(self):
        # Arrange
        cfg = self.cfg

        # Act / Assert
        self.assertEqual(cfg["utc_offset_hours"], 2)
        self.assertEqual(cfg["network"]["static"]["ip"], "192.0.2.48")
        self.assertEqual(cfg["ntp"]["servers"], ["0.pool.ntp.org", "1.pool.ntp.org"])
        self.assertEqual(cfg["sensors"][0]["devices"][0]["rom"], 0x28ff4c1e00000123)
        self.assertEqual(cfg["peering"]["connections"][0]["subscribe"], ["command.device"])
        self.assertEqual(cfg["output_devices"][1]["pages"][1]["lines"][0],
                         "Tank: {sensor.tank.value:.2f}C")
        self.assertEqual(cfg["datasources"][0]["cadence"], {"every": "15m"})
        self.assertEqual(cfg["controller_vars"]["client_idle_timeout"], -1)
        self.assertIsNone(cfg["controller_vars"]["server_host"])
        self.assertEqual(cfg["controller_vars"]["note"], "a # inside quotes is not a comment")


if __name__ == "__main__":
    unittest.main()
