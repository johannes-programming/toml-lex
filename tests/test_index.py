"""..."""

from __future__ import annotations

__all__: list[str] = ["TestJoin", "TestQuote", "TestSplit"]

import sys
import tomllib
import unittest
from functools import partial
from typing import TYPE_CHECKING, Protocol, Self

import toml_lex

if TYPE_CHECKING:
    from collections import abc


join: partial[str]
quote: partial[str]
split: partial[list[int | str]]

join = partial(toml_lex.join, supports_index=True)
quote = partial(toml_lex.quote, supports_index=True)
split = partial(toml_lex.split, supports_index=True)


class _DecodeErrorContext(Protocol):
    """Expose the exception captured by assertRaises."""

    exception: tomllib.TOMLDecodeError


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
            (42, "42"),
            (False, "0"),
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
        self.assertEqual(split(token), [text])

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
        self.assertEqual(join([]), "")
        self.assertFalse(join([]))
        self.assertEqual(join(iter(())), "")
        self.assertFalse(join(iter(())))

    def test_empty_component_is_a_key(self: Self, /) -> None:
        """Distinguish empty key components from an empty iterable."""
        self.assertEqual(join([""]), '""')
        self.assertEqual(join(["", "x", ""]), '""."x".""')

    def test_single_component(self: Self, /) -> None:
        """Distinguish a literal dot from a component separator."""
        self.assertEqual(join(["a.b"]), '"a.b"')
        self.assertEqual(join(["a", "b"]), '"a"."b"')

    def test_generator_of_objects(self: Self, /) -> None:
        """Check that a generator of mixed objects is accepted."""
        keys: abc.Iterator[object]
        keys = (key for key in (CustomKey(), 0, False, None))
        self.assertEqual(join(keys), r'"a.b\"c".0.0."None"')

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
        """Propagate encoding errors."""
        with self.assertRaises(UnicodeEncodeError):
            join(["first", "\udfff", "last"])


class TestSplit(unittest.TestCase):
    """Test TOML 1.1 key parsing and both round trips."""

    def test_empty_paths_and_keys(self: Self, /) -> None:
        """Only the empty string denotes a path with no components."""
        self.assertEqual(split(""), [])
        self.assertEqual(split('""'), [""])
        self.assertEqual(split("''"), [""])
        self.assertEqual(split('"" . x . ""'), ["", "x", ""])

    def test_mixed_components(self: Self, /) -> None:
        """Ignore spaces and tabs only outside quoted components."""
        self.assertEqual(
            split("\t a-B_9 .\t' x.y ' . \"é\t#=\" . 001  "),
            ["a-B_9", " x.y ", "é\t#=", "001"],
        )
        self.assertEqual(
            split(r"""'a\b".c'."a\".b".c"""),
            ['a\\b".c', 'a".b', "c"],
        )
        self.assertEqual(split("3.14159"), [3, 14159])

    def test_integer_indices(self: Self, /) -> None:
        """Accept decimal signs and underscores between digits in each base."""
        self.assertEqual(
            split("\t+1_000 . items . -2 . 0xDe_Ad . 0o0_17 . 0b10_01\t"),
            [1000, "items", -2, 0xDEAD, 15, 9],
        )
        self.assertEqual(split("0.-0.+0"), [0, 0, 0])
        self.assertEqual(
            split("-9223372036854775808.9223372036854775807"),
            [-(2**63), 2**63 - 1],
        )

    def test_quoted_indices_are_keys(self: Self, /) -> None:
        """Keep numeric strings distinct from indices even after decoding."""
        self.assertEqual(
            split(r"""items.0x10."16".'0x10'."\u0031".'+2'"""),
            ["items", 16, "16", "0x10", "1", "+2"],
        )

    def test_non_integer_bare_keys(self: Self, /) -> None:
        """Match only complete integers and keep other bare keys intact."""
        path: str
        path = "00.-01.0_1._1.1_.1__2.0x.0x_1.0XFF.-0x1.0o8.0b2.1e3.123abc.1-2"
        self.assertEqual(split(path), path.split("."))

    def test_invalid_plus_sign(self: Self, /) -> None:
        """A leading plus is only legal for decimal indices."""
        token: str
        for token in ("+", "+01", "+0x1", "+1__2", "+1a", "+inf", "++2"):
            with self.subTest(token=token):
                self.assert_decode_error(token)
                self.assert_decode_error(f"items.{token}")

    def test_converts_objects_with_str(self: Self, /) -> None:
        """Accept keyword arguments and parse the object's spelling."""
        self.assertEqual(split(string=42), [42])
        self.assertEqual(split(None), ["None"])
        self.assertEqual(split(1.5), [1, 5])

    def test_escapes(self: Self, /) -> None:
        """Decode escapes once, and only in basic strings."""
        self.assertEqual(
            split(r'"\b\t\n\f\r\e\"\\\x00\xE9\u002e\U0001F600"'),
            ['\b\t\n\f\r\x1b"\\\x00é.😀'],
        )
        self.assertEqual(split(r'"\x5cn.\\e"'), [r"\n.\e"])
        self.assertEqual(split(r"'\e\x41\u0041'"), [r"\e\x41\u0041"])
        self.assertEqual(split(r'"\U0010FFFF"'), ["\U0010ffff"])

    def test_split_after_join(self: Self, /) -> None:
        """Preserve keys and indices through both operations."""
        path: list[object]
        paths: tuple[list[object], ...]
        result: list[str | int]
        paths = (
            [],
            [""],
            ["a.b", "", 'x"y', "\n", "😀", "\\", "\x00\x7f"],
            ["42", 42, -1, "0x10", 16],
        )
        for path in paths:
            with self.subTest(path=path):
                result = split(join(iter(path)))
                self.assertEqual(result, path)
                self.assertEqual(split(join(result)), result)
        self.assertEqual(
            split(join([CustomKey(), 42, False, None])),
            ['a.b"c', 42, 0, "None"],
        )

    def test_join_after_split(self: Self, /) -> None:
        """Normalize a key once and preserve its canonical spelling."""
        expected: str
        result: str
        text: str
        for text, expected in (
            ("", ""),
            ("''", '""'),
            (" a . 'b.c' . 0 ", '"a"."b.c".0'),
            ("items.0x10.'16'.+1_000", '"items".16."16".1000'),
            (r'"\e\x41".b', r'"\u001bA"."b"'),
        ):
            with self.subTest(text=text):
                result = join(split(text))
                self.assertEqual(result, expected)
                self.assertEqual(join(split(result)), result)

    def test_invalid_paths(self: Self, /) -> None:
        """Require a complete key without document syntax."""
        text: str
        for text in (
            ".",
            ".a",
            "a.",
            "a. ",
            "a..b",
            "a. .b",
            "a b",
            "a'b'",
            '"a"b',
            "é",
            "a\u00a0.b",
            "a\n.b",
            "a = 1",
            "a # comment",
            "[a]",
            "'open",
            '"open',
            '"""a"""',
            "'''a'''",
            r'"\/"',
            r'"\q"',
            r'"\x1"',
            r'"\xGG"',
            r'"\u123"',
            r'"\U00110000"',
            r'"\uD800"',
            r'"\uD83D\uDE00"',
            r'"\U0000DFFF"',
            r'"\UFFFFFFFF"',
        ):
            with self.subTest(text=text):
                self.assertRaises(tomllib.TOMLDecodeError, split, text)

    def assert_decode_error(self: Self, /, text: str) -> None:
        """Compare the same malformed key with the running tomllib."""
        actual: _DecodeErrorContext
        reference: _DecodeErrorContext
        with self.assertRaises(tomllib.TOMLDecodeError) as reference:
            tomllib.loads(text)
        with self.assertRaises(tomllib.TOMLDecodeError) as actual:
            split(text)
        self.assertIs(type(actual.exception), type(reference.exception))
        self.assertEqual(actual.exception.args, reference.exception.args)
        self.assertEqual(vars(actual.exception), vars(reference.exception))

    def test_tomllib_errors(self: Self, /) -> None:
        """Compare messages, positions and, on Python 3.14+, metadata."""
        text: str
        for text in (
            ".a",
            "é",
            "a.",
            "a. \t",
            "a..b",
            "a. .b",
            "a b",
            "a # comment",
            "'open",
            '"open',
            'a."trailing\\',
            'a."b\r\nc"',
            "a.'b\r\nc'",
            r'"é". "\q"',
            r'"\u12G4"',
            r'"\U00110000"',
            r'"\ud800\udc00"',
            r'"\UFFFFFFFF"',
            r'"bad\q\UFFFFFFFF"',
        ):
            with self.subTest(text=text):
                self.assert_decode_error(text)

    def test_toml_11_errors(self: Self, /) -> None:
        """Report errors after valid 1.1 escapes even on older Python."""
        self.assert_toml_11_error(
            r'"\xG0"', "Invalid hex value (at line 1, column 4)"
        )
        self.assert_toml_11_error(
            r'"\e\x41\q"', "Unescaped '\\' in a string (at line 1, column 10)"
        )

    def assert_toml_11_error(self: Self, /, text: str, message: str) -> None:
        """Check one invalid TOML 1.1 escape."""
        error: _DecodeErrorContext
        with self.subTest(text=text):
            if sys.version_info >= (3, 15):
                self.assert_decode_error(text)
                return
            with self.assertRaises(tomllib.TOMLDecodeError) as error:
                split(text)
            self.assertEqual(str(error.exception), message)

    def test_raw_control_characters(self: Self, /) -> None:
        """Allow a raw tab but reject other ASCII controls and DEL."""
        self.assert_raw_controls("'")
        self.assert_raw_controls('"')

    def assert_raw_controls(self: Self, /, delimiter: str) -> None:
        """Check raw control characters for one quote delimiter."""
        codepoint: int
        text: str
        self.assertEqual(split(f"{delimiter}\t{delimiter}"), ["\t"])
        for codepoint in (*range(9), *range(10, 32), 127):
            text = f"{delimiter}{chr(codepoint)}{delimiter}"
            with self.subTest(text=text):
                self.assert_decode_error(text)

    def test_raw_surrogates(self: Self, /) -> None:
        """Reject keys that cannot be joined as valid UTF-8."""
        text: str
        for text in ('"\ud800"', "'\udfff'", '"\ud83d\ude00"'):
            with self.subTest(text=text):
                self.assertRaises(tomllib.TOMLDecodeError, split, text)

    def test_whitespace(self: Self, /) -> None:
        """..."""
        text: str
        texts: list[str]
        texts = [
            " ",
            "\t",
            "\n",
            "\r",
            "\v",
            "\f",
            "\u00a0",
            "\u2003",
            "\u2028",
            "\u3000",
            "  ",
            " \t",
            " \n",
            " \r",
            " \v",
            " \f",
            " \u00a0",
            " \u2003",
            " \u2028",
            " \u3000",
            "\t ",
            "\t\t",
            "\t\n",
            "\t\r",
            "\t\v",
            "\t\f",
            "\t\u00a0",
            "\t\u2003",
            "\t\u2028",
            "\t\u3000",
            "\n ",
            "\n\t",
            "\n\n",
            "\n\r",
            "\n\v",
            "\n\f",
            "\n\u00a0",
            "\n\u2003",
            "\n\u2028",
            "\n\u3000",
            "\r ",
            "\r\t",
            "\r\n",
            "\r\r",
            "\r\v",
            "\r\f",
            "\r\u00a0",
            "\r\u2003",
            "\r\u2028",
            "\r\u3000",
            "\v ",
            "\v\t",
            "\v\n",
            "\v\r",
            "\v\v",
            "\v\f",
            "\v\u00a0",
            "\v\u2003",
            "\v\u2028",
            "\v\u3000",
            "\f ",
            "\f\t",
            "\f\n",
            "\f\r",
            "\f\v",
            "\f\f",
            "\f\u00a0",
            "\f\u2003",
            "\f\u2028",
            "\f\u3000",
            "\u00a0 ",
            "\u00a0\t",
            "\u00a0\n",
            "\u00a0\r",
            "\u00a0\v",
            "\u00a0\f",
            "\u00a0\u00a0",
            "\u00a0\u2003",
            "\u00a0\u2028",
            "\u00a0\u3000",
            "\u2003 ",
            "\u2003\t",
            "\u2003\n",
            "\u2003\r",
            "\u2003\v",
            "\u2003\f",
            "\u2003\u00a0",
            "\u2003\u2003",
            "\u2003\u2028",
            "\u2003\u3000",
            "\u2028 ",
            "\u2028\t",
            "\u2028\n",
            "\u2028\r",
            "\u2028\v",
            "\u2028\f",
            "\u2028\u00a0",
            "\u2028\u2003",
            "\u2028\u2028",
            "\u2028\u3000",
        ]
        for text in texts:
            self.assertListEqual(split(text), [])


if __name__ == "__main__":
    unittest.main()
