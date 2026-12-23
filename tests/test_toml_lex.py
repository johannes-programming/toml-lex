"""..."""

from __future__ import annotations

__all__: list[str] = ["TestJoin", "TestQuote"]

import tomllib
import unittest
from typing import TYPE_CHECKING, Self

from toml_lex import join, quote

if TYPE_CHECKING:
    from collections import abc


class CustomKey:
    """Provide a key whose string contains a dot and a quote."""

    def __str__(self: Self, /) -> str:
        """Return the key text."""
        return 'a.b"c'


class TestQuote(unittest.TestCase):
    """Test quoting of TOML keys and string values."""

    def test_always_double_quotes_strings(self: Self, /) -> None:
        """Check that every string gets double quotes."""
        text: str
        for text in (
            "",
            "simple",
            "123",
            "a.b",
            " a ",
            "it's",
            "é",
            "e\u0301",
            "😀",
        ):
            with self.subTest(text=text):
                self.assertEqual(quote(text), f'"{text}"')

    def test_exact_escapes(self: Self, /) -> None:
        """Check the spelling of escape sequences."""
        cases: tuple[tuple[str, str], ...]
        controls: str
        expected: str
        text: str
        controls = "\x00\x01\x0b\x1b\x1f\x7f"
        cases = (
            ('a"b\\c', r'"a\"b\\c"'),
            ("\b\t\n\f\r", r'"\b\t\n\f\r"'),
            (controls, r'"\u0000\u0001\u000b\u001b\u001f\u007f"'),
            (r"\n\u007f", r'"\\n\\u007f"'),
        )
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(quote(text), expected)

    def test_converts_objects_with_str(self: Self, /) -> None:
        """Check that objects are converted with str before quoting."""
        expected: str
        obj: object
        for obj, expected in (
            (42, '"42"'),
            (False, '"False"'),
            (None, '"None"'),
            (CustomKey(), r'"a.b\"c"'),
        ):
            with self.subTest(obj=obj):
                self.assertEqual(quote(obj), expected)

    def assert_round_trip(self: Self, /, text: str) -> None:
        """Parse the same token as a key and a value."""
        document: bytes
        token: str
        token = quote(text)
        document = f"{token} = {token}".encode()
        self.assertEqual(tomllib.loads(document.decode("utf-8")), {text: text})

    def test_round_trip_as_key_and_value(self: Self, /) -> None:
        """Check that parsing recovers each original string."""
        text: str
        for text in (
            "",
            ".",
            "a.b",
            'x" = 1\nother = "y',
            '"""\r\n\\',
            r"\u0000",
            "\x00\x7f",
            "日本語 🐍",
        ):
            with self.subTest(text=text):
                self.assert_round_trip(text)

    def test_every_unicode_scalar_in_batches(self: Self, /) -> None:
        """Check every Unicode scalar value in batches."""
        # Split at the surrogate range. Short batches keep failures local.
        self.assert_scalar_range(0, 0xD800)
        self.assert_scalar_range(0xE000, 0x110000)

    def assert_scalar_range(self: Self, /, start: int, stop: int) -> None:
        """Round-trip batches of scalar values from start up to stop."""
        end: int
        first: int
        for first in range(start, stop, 1024):
            end = min(first + 1024, stop)
            with self.subTest(first=f"U+{first:04X}", last=f"U+{end - 1:04X}"):
                self.assert_round_trip("".join(map(chr, range(first, end))))

    def test_rejects_every_surrogate(self: Self, /) -> None:
        """Check that each surrogate raises an encoding error."""
        codepoint: int
        for codepoint in range(0xD800, 0xE000):
            with self.subTest(codepoint=f"U+{codepoint:04X}"):
                self.assertRaises(UnicodeEncodeError, quote, chr(codepoint))

    def test_rejects_surrogate_pair_in_string(self: Self, /) -> None:
        """Reject two surrogate code points even when paired."""
        with self.assertRaises(UnicodeEncodeError):
            quote("before\ud83d\ude00after")


class TestJoin(unittest.TestCase):
    """Test dotted TOML keys and defaults."""

    def test_empty_iterable_returns_none(self: Self, /) -> None:
        """Check the implicit default for empty iterables."""
        self.assertIsNone(join([]))
        self.assertIsNone(join(iter(())))

    def test_returns_default_unchanged(self: Self, /) -> None:
        """Check that the exact default object is returned."""
        default: object
        for default in (object(), [], False, 0, "", "fallback"):
            with self.subTest(default=default):
                self.assertIs(join(iter(()), default=default), default)

    def test_empty_component_is_a_key(self: Self, /) -> None:
        """Distinguish empty key components from an empty iterable."""
        self.assertEqual(join([""], "fallback"), '""')
        self.assertEqual(join(["", "x", ""]), '""."x".""')

    def test_single_component(self: Self, /) -> None:
        """Distinguish a literal dot from a component separator."""
        self.assertEqual(join(["a.b"]), '"a.b"')
        self.assertEqual(join(["a", "b"]), '"a"."b"')

    def test_generator_of_objects(self: Self, /) -> None:
        """Check that a generator of mixed objects is accepted."""
        keys: abc.Iterator[object]
        keys = (key for key in (CustomKey(), 0, False, None))
        self.assertEqual(
            join(keys, "fallback"), r'"a.b\"c"."0"."False"."None"'
        )

    def test_string_iterates_over_characters(self: Self, /) -> None:
        """Check that each character becomes a component."""
        self.assertEqual(join("ab"), '"a"."b"')

    def test_parsed_path_preserves_component_boundaries(self: Self, /) -> None:
        """Check the nested mapping produced by parsing a dotted key."""
        path: str | None
        path = join(["a.b", "", 'c"d', "\n", "😀"])
        self.assertIsInstance(path, str)
        self.assertEqual(
            tomllib.loads(f"{path} = 42"),
            {"a.b": {"": {'c"d': {"\n": {"😀": 42}}}}},
        )

    def test_default_does_not_hide_encoding_errors(self: Self, /) -> None:
        """Propagate encoding errors even with a default."""
        with self.assertRaises(UnicodeEncodeError):
            join(["first", "\udfff", "last"], default="fallback")


if __name__ == "__main__":
    unittest.main()
