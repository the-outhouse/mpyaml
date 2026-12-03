"""How a single plain or quoted value is typed: `key: <value>`."""
import unittest

import mpyaml


def _value(text):
    return mpyaml.load("v: " + text + "\n")["v"]


class ScalarTest(unittest.TestCase):

    # --- integers ----------------------------------------------------------

    def test_integers(self):
        # Arrange
        doc = "a: 0\nb: 80\nc: -5\nd: +5\n"

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"a": 0, "b": 80, "c": -5, "d": 5})

    def test_hex_integers_either_case(self):
        # Arrange
        doc = "a: 0x3e\nb: 0X3E\nrom: 0x28ff4c1e00000123\n"

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"a": 0x3e, "b": 0x3e, "rom": 0x28ff4c1e00000123})

    def test_a_bare_or_bad_0x_is_a_string(self):
        # Act / Assert
        self.assertEqual(_value("0x"), "0x")
        self.assertEqual(_value("0xZZ"), "0xZZ")

    def test_leading_zero_is_decimal_not_octal(self):
        # Act
        result = _value("017")

        # Assert: YAML 1.2 reads 017 as 17. PyYAML (YAML 1.1) reads octal 15,
        # see PyyamlParityTest.test_leading_zero_differs
        self.assertEqual(result, 17)

    # --- booleans and null -------------------------------------------------

    def test_booleans(self):
        # Act / Assert
        for text in ("true", "True", "TRUE"):
            self.assertIs(_value(text), True, text)
        for text in ("false", "False", "FALSE"):
            self.assertIs(_value(text), False, text)

    def test_null_spellings(self):
        # Act / Assert
        for text in ("null", "Null", "NULL", "~"):
            self.assertIsNone(_value(text), text)

    def test_an_empty_value_is_null(self):
        # Arrange
        doc = "a:\nb: 2\n"

        # Act
        result = mpyaml.load(doc)

        # Assert
        self.assertEqual(result, {"a": None, "b": 2})

    def test_yes_no_on_off_stay_strings(self):
        # Act / Assert: PyYAML makes these booleans, see PyyamlParityTest
        for text in ("yes", "no", "on", "off", "y", "n"):
            self.assertEqual(_value(text), text)

    # --- strings -----------------------------------------------------------

    def test_floats_stay_strings(self):
        # Act / Assert: not parsed, a caller that wants a number converts it
        self.assertEqual(_value("1.5"), "1.5")
        self.assertEqual(_value("1e3"), "1e3")

    def test_dotted_values_stay_strings(self):
        # Act / Assert
        self.assertEqual(_value("192.168.1.1"), "192.168.1.1")
        self.assertEqual(_value("1.2.3"), "1.2.3")

    def test_unquoted_strings(self):
        # Act / Assert
        for text in ("DEBUG", "boiler.example.lan", "/api/health", "W5500-EVB-Pico2", "15m"):
            self.assertEqual(_value(text), text)

    def test_a_value_may_hold_colons(self):
        # Act / Assert
        self.assertEqual(_value("http://h:80/p"), "http://h:80/p")
        self.assertEqual(_value("06:00"), "06:00")
        self.assertEqual(_value("16:00"), "16:00")

    def test_inner_spaces_kept_outer_spaces_dropped(self):
        # Act / Assert
        self.assertEqual(_value("Home Net"), "Home Net")
        self.assertEqual(_value("x   "), "x")

    # --- quoted strings ----------------------------------------------------

    def test_double_and_single_quotes_are_stripped(self):
        # Act / Assert
        self.assertEqual(_value('"0.0.0.0"'), "0.0.0.0")
        self.assertEqual(_value("'0.0.0.0'"), "0.0.0.0")

    def test_quoting_keeps_a_value_a_string(self):
        # Act / Assert
        self.assertEqual(_value('"80"'), "80")
        self.assertEqual(_value("'true'"), "true")
        self.assertEqual(_value('"null"'), "null")
        self.assertEqual(_value('"0x3e"'), "0x3e")

    def test_quotes_keep_outer_spaces(self):
        # Act
        result = _value("'  x '")

        # Assert
        self.assertEqual(result, "  x ")

    def test_empty_quotes_are_an_empty_string(self):
        # Act / Assert
        self.assertEqual(_value("''"), "")
        self.assertEqual(_value('""'), "")

    def test_the_other_quote_inside_is_kept(self):
        # Act / Assert
        self.assertEqual(_value("'he said \"hi\"'"), 'he said "hi"')
        self.assertEqual(_value('"it\'s"'), "it's")

    def test_doubled_single_quote_is_one_quote(self):
        # Act / Assert: YAML's only escape inside single quotes
        self.assertEqual(_value("'it''s'"), "it's")
        self.assertEqual(_value("''''"), "'")
        self.assertEqual(_value("'x'''"), "x'")

    # --- escapes in double quotes ------------------------------------------

    def test_single_character_escapes(self):
        # Act
        result = _value('"\\0\\a\\b\\t\\n\\v\\f\\r\\e\\ \\"\\/\\\\\\N\\_\\L\\P"')

        # Assert
        self.assertEqual(result, '\x00\x07\b\t\n\x0b\x0c\r\x1b "/\\\x85\xa0\u2028\u2029')

    def test_hex_and_unicode_escapes(self):
        # Act
        result = _value('"\\x41\\u00e9\\U0001F600"')

        # Assert
        self.assertEqual(result, "A\u00e9\U0001F600")

    def test_escaped_backslash_before_a_letter(self):
        # Act
        result = _value('"C:\\\\new"')

        # Assert: "\\\\" is one backslash, so the "n" is just an "n"
        self.assertEqual(result, "C:\\new")

    def test_no_escapes_in_single_quotes_or_plain_values(self):
        # Act / Assert
        self.assertEqual(_value("'x\\ty'"), "x\\ty")
        self.assertEqual(_value("x\\ty"), "x\\ty")

    def test_bad_escape_is_an_error(self):
        # Act / Assert: an unknown letter, too few hex digits, a bad hex digit
        for text in ('"\\q"', '"\\x4"', '"\\u12G4"'):
            with self.assertRaisesRegex(ValueError, "^line 1: bad escape"):
                _value(text)

    def test_unterminated_quote_is_an_error(self):
        # Act / Assert: the last also ends in an escaped quote
        for text in ('"abc', "'abc", "'it''", '"abc\\"'):
            with self.assertRaisesRegex(ValueError, "^line 1: unterminated quote"):
                _value(text)

    def test_text_after_the_closing_quote_is_an_error(self):
        # Act / Assert
        with self.assertRaisesRegex(ValueError, "^line 1: unterminated quote"):
            _value("'a' b")


if __name__ == "__main__":
    unittest.main()
