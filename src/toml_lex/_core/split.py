"""Split dotted TOML keys, optionally interpreting integers as indices."""

from __future__ import annotations

__all__: list[str] = ["split"]

import re
import sys
from string import hexdigits
from tomllib import TOMLDecodeError
from typing import Final, overload

_ESCAPES: Final[dict[str, str]] = {
    "b": "\b",
    "t": "\t",
    "n": "\n",
    "f": "\f",
    "r": "\r",
    "e": "\x1b",
    '"': '"',
    "\\": "\\",
}
_HEX_LENGTH: Final[dict[str, int]] = {"x": 2, "u": 4, "U": 8}
_BARE: Final[re.Pattern[str]] = re.compile(r"[A-Za-z0-9_-]+")
# Require a whole component so that e.g. 123abc remains a bare key.
_INTEGER: Final[re.Pattern[str]] = re.compile(
    r"(?:[+-]?(?:0|[1-9](?:_?[0-9])*)"
    r"|0x[0-9A-Fa-f](?:_?[0-9A-Fa-f])*"
    r"|0o[0-7](?:_?[0-7])*"
    r"|0b[01](?:_?[01])*)(?=[. \t]|\Z)"
)
# Reject raw surrogates too, since join() requires valid UTF-8.
_ILLEGAL: Final[str] = r"\x00-\x08\x0a-\x1f\x7f\ud800-\udfff"
_LITERAL_ILLEGAL: Final[re.Pattern[str]] = re.compile(rf"[{_ILLEGAL}]")
_BASIC_SPECIAL: Final[re.Pattern[str]] = re.compile(rf'["\\{_ILLEGAL}]')


def _error(text: str, pos: int, msg: str) -> TOMLDecodeError:
    """Use the TOMLDecodeError constructor of the running Python."""
    column: int
    line: int
    if sys.version_info >= (3, 14):
        return TOMLDecodeError(msg, text, pos)
    if pos >= len(text):
        return TOMLDecodeError(f"{msg} (at end of document)")
    line = text.count("\n", 0, pos) + 1
    column = pos - text.rfind("\n", 0, pos)
    return TOMLDecodeError(f"{msg} (at line {line}, column {column})")


def _skip_space(text: str, pos: int) -> int:
    """Skip only the horizontal whitespace allowed around key parts."""
    ans: int
    ans = pos
    while ans < len(text) and text[ans] in " \t":
        ans += 1
    return ans


def _literal(text: str, pos: int) -> tuple[str, int]:
    """Read a literal key starting just after the opening apostrophe."""
    end: int
    invalid: re.Match[str] | None
    end = text.find("'", pos)
    if end == -1:
        raise _error(text, len(text), 'Expected "\'"')
    invalid = _LITERAL_ILLEGAL.search(text, pos, end)
    if invalid:
        raise _error(
            text, invalid.start(), f"Found invalid character {invalid[0]!r}"
        )
    return text[pos:end], end + 1


def _escape(text: str, start: int) -> tuple[str, int]:
    """Read a TOML 1.1 escape starting just after the backslash."""
    codepoint: int
    digits: str
    end: int
    kind: str
    pos: int
    pos = start + 1
    kind = text[start:pos]
    if kind in _ESCAPES:
        return _ESCAPES[kind], pos
    if kind not in _HEX_LENGTH:
        raise _error(text, pos, "Unescaped '\\' in a string")
    end = pos + _HEX_LENGTH[kind]
    digits = text[pos:end]
    if end > len(text) or any(c not in hexdigits for c in digits):
        raise _error(text, pos, "Invalid hex value")
    codepoint = int(digits, 16)
    if 0xD800 <= codepoint <= 0xDFFF or codepoint > 0x10FFFF:
        raise _error(
            text, end, "Escaped character is not a Unicode scalar value"
        )
    return chr(codepoint), end


def _basic(text: str, start: int) -> tuple[str, int]:
    """Read a basic key, reporting the first error at its source offset."""
    char: str
    chunks: list[str]
    match: re.Match[str] | None
    pos: int
    chunks = []
    pos = start
    while match := _BASIC_SPECIAL.search(text, pos):
        chunks.append(text[pos : match.start()])
        if match[0] == '"':
            return "".join(chunks), match.end()
        if match[0] != "\\":
            raise _error(
                text, match.start(), f"Illegal character {match[0]!r}"
            )
        char, pos = _escape(text, match.end())
        chunks.append(char)
    raise _error(text, len(text), "Unterminated string")


@overload
def split(string: object, /) -> list[str]:
    """Parse str(string) as a TOML 1.1 dotted key."""


@overload
def split(string: object, /, *, supports_index: bool) -> list[str | int]:
    """Parse str(string) as a TOML 1.1 dotted key."""


def split(
    string: object, /, *, supports_index: bool = False
) -> list[str] | list[str | int]:
    """Parse str(string) as a TOML 1.1 dotted key."""
    bare: re.Match[str] | None
    integer: re.Match[str] | None
    key: str | int
    keys: list[str | int]
    pos: int
    text: str
    text = str(string).replace("\r\n", "\n")
    if not text.strip():
        return []
    keys = []
    pos = 0
    while True:
        pos = _skip_space(text, pos)
        if text.startswith('"', pos):
            key, pos = _basic(text, pos + 1)
        elif text.startswith("'", pos):
            key, pos = _literal(text, pos + 1)
        elif supports_index and (integer := _INTEGER.match(text, pos)):
            try:
                key = int(integer[0], 0)
            except ValueError as exc:
                raise _error(text, pos, "Integer index too large") from exc
            pos = integer.end()
        elif bare := _BARE.match(text, pos):
            key, pos = bare[0], bare.end()
        elif not keys and pos < len(text):
            raise _error(text, pos, "Invalid statement")
        else:
            raise _error(text, pos, "Invalid initial character for a key part")
        keys.append(key)
        pos = _skip_space(text, pos)
        if pos == len(text):
            return keys
        if text[pos] == "=":
            raise _error(text, pos, "Expected end of key")
        if text[pos] != ".":
            raise _error(
                text, pos, "Expected '=' after a key in a key/value pair"
            )
        pos += 1
