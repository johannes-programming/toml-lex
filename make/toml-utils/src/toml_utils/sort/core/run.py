"""Apply sorting instructions to TOML data and files."""

from __future__ import annotations

__all__: list[str] = ["run"]

import tomllib
from typing import TYPE_CHECKING, Any, overload

import filelisting
import tomli_w

from ..enum.Instruction import Instruction
from ..enum.Selector import Selector

if TYPE_CHECKING:
    import io
    from collections import abc


def parse_instructions(
    instructions: abc.Iterable[Instruction | Selector | int | str] = (),
) -> list[tuple[Instruction, list[Selector | int | str]]]:
    """Group sorting instructions with their path selectors."""
    ans: list[tuple[Instruction, list[Selector | int | str]]]
    x: Instruction | Selector | int | str
    ans = list()
    for x in instructions:
        if isinstance(x, Instruction):
            ans.append((x, list()))
        elif len(ans):
            ans[-1][1].append(x)
    return ans


def run(
    *include: str,
    exclude: abc.Iterable[str] = (),
    instructions: abc.Iterable[Instruction | Selector | int | str] = (),
) -> None:
    """Apply sorting instructions to all matching TOML files."""
    file: str
    parsed: list[tuple[Instruction, list[Selector | int | str]]]
    parsed = parse_instructions(instructions)
    for file in filelisting.file_list(*include, exclude=exclude):
        run_instructions_on_file(file, parsed=parsed)


def run_instruction_on_data(
    *,
    data: dict[str, Any],
    instruction: Instruction,
    keys: list[Selector | int | str],
) -> dict[str, Any]:
    """Apply a sorting instruction to a TOML document."""
    return run_instruction_along_keys(  # type: ignore[no-any-return]
        data,
        instruction=instruction,
        keys=list(keys),
    )


def run_instruction_along_keys(
    data: Any,
    *,
    instruction: Instruction,
    keys: list[Selector | int | str],
) -> Any:
    """Apply a sorting instruction along a selector path."""
    head: Selector | int | str
    rest: list[Selector | int | str]
    if not len(keys):
        return run_instruction_on_value(data, reverse=instruction.value)
    head = keys[0]
    rest = keys[1:]
    if head is Selector.ALL_KEYS:
        return run_instruction_on_all_keys(
            data,
            instruction=instruction,
            keys=rest,
        )
    if head is Selector.ALL_INDICES:
        return run_instruction_on_all_indices(
            data,
            instruction=instruction,
            keys=rest,
        )
    data[head] = run_instruction_along_keys(
        data[head],
        instruction=instruction,
        keys=rest,
    )
    return data


def run_instruction_on_all_keys(
    data: dict[str, Any],
    *,
    instruction: Instruction,
    keys: list[Selector | int | str],
) -> dict[str, Any]:
    """Apply a sorting instruction to every table entry."""
    key: str
    if not isinstance(data, dict):
        raise TypeError(
            f"Value {data!r} of type {type(data).__name__} has no keys to expand!"
        )
    for key in list(data.keys()):
        data[key] = run_instruction_along_keys(
            data[key],
            instruction=instruction,
            keys=keys,
        )
    return data


def run_instruction_on_all_indices(
    data: list[Any],
    *,
    instruction: Instruction,
    keys: list[Selector | int | str],
) -> list[Any]:
    """Apply a sorting instruction to every list element."""
    index: int
    if not isinstance(data, list):
        raise TypeError(
            f"Value {data!r} of type {type(data).__name__} has no indices to expand!"
        )
    for index in range(len(data)):
        data[index] = run_instruction_along_keys(
            data[index],
            instruction=instruction,
            keys=keys,
        )
    return data


@overload
def run_instruction_on_value(
    data: dict[str, Any], *, reverse: bool
) -> dict[str, Any]:
    """Sort a table by its keys."""


@overload
def run_instruction_on_value(data: list[Any], *, reverse: bool) -> list[Any]:
    """Sort a list by its values."""


def run_instruction_on_value(
    data: dict[str, Any] | list[Any], *, reverse: bool
) -> dict[str, Any] | list[Any]:
    """Sort a table by its keys or a list by its values."""
    if isinstance(data, dict):
        return dict(sorted(data.items(), reverse=reverse))
    if isinstance(data, list):
        return list(sorted(data, reverse=reverse))
    raise TypeError(
        f"Value {data!r} of type {type(data).__name__} cannot be sorted!"
    )


def run_instructions_on_file(
    file: str,
    *,
    parsed: list[tuple[Instruction, list[Selector | int | str]]],
) -> None:
    """Apply sorting instructions to a TOML file in place."""
    data: dict[str, Any]
    instruction: Instruction
    istream: io.BufferedReader
    keys: list[Selector | int | str]
    ostream: io.BufferedWriter
    with open(file, "rb") as istream:
        data = tomllib.load(istream)
    for instruction, keys in parsed:
        data = run_instruction_on_data(
            data=data,
            instruction=instruction,
            keys=keys,
        )
    with open(file, "wb") as ostream:
        tomli_w.dump(data, ostream)
