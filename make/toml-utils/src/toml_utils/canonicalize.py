"""Canonicalize project configuration in pyproject.toml files."""

from __future__ import annotations

__all__: list[str] = ["main", "parse_args", "run"]

import argparse
import logging
import string
import sys
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final

import filelisting
import tomli_w
from open_arg import open_arg
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

if TYPE_CHECKING:
    import io
    from collections import abc


SELECT: Final[tuple[str, ...]] = (
    "ANN001",
    "ANN002",
    "ANN003",
    "F401",
    "F402",
    "F403",
    "F404",
    "F405",
    "F406",
    "F407",
    "F501",
    "F502",
    "F503",
    "F504",
    "F505",
    "F506",
    "F507",
    "F508",
    "F509",
    "F521",
    "F522",
    "F523",
    "F524",
    "F525",
    "F541",
    "F601",
    "F602",
    "F621",
    "F622",
    "F631",
    "F632",
    "F633",
    "F634",
    "F701",
    "F702",
    "F704",
    "F706",
    "F707",
    "F722",
    "F811",
    "F821",
    "F822",
    "F823",
    "F841",
    "F842",
    "F901",
    "FURB105",
    "FURB110",
    "FURB116",
    "FURB122",
    "FURB129",
    "FURB132",
    "FURB136",
    "FURB157",
    "FURB161",
    "FURB162",
    "FURB163",
    "FURB164",
    "FURB166",
    "FURB167",
    "FURB168",
    "FURB169",
    "FURB171",
    "FURB177",
    "FURB181",
    "FURB187",
    "FURB188",
    "FURB192",
    "I001",
    "I002",
    "PLE0604",
    "PLE0605",
    "RUF001",
    "RUF002",
    "RUF003",
    "RUF005",
    "RUF008",
    "RUF009",
    "RUF010",
    "RUF012",
    "RUF013",
    "RUF015",
    "RUF016",
    "RUF017",
    "RUF018",
    "RUF019",
    "RUF020",
    "RUF021",
    "RUF022",
    "RUF023",
    "RUF024",
    "RUF026",
    "RUF028",
    "RUF030",
    "RUF032",
    "RUF033",
    "RUF034",
    "RUF036",
    "RUF037",
    "RUF040",
    "RUF041",
    "RUF043",
    "RUF046",
    "RUF048",
    "RUF049",
    "RUF051",
    "RUF053",
    "RUF057",
    "RUF058",
    "RUF059",
    "RUF060",
    "RUF061",
    "RUF063",
    "RUF064",
    "RUF068",
    "RUF071",
    "RUF100",
    "RUF101",
    "RUF102",
    "RUF103",
    "RUF104",
    "RUF200",
    "TC001",
    "TC002",
    "TC003",
    "TC004",
    "TC005",
    "TC006",
    "TC007",
    "TC010",
    "UP001",
    "UP003",
    "UP004",
    "UP006",
    "UP007",
    "UP008",
    "UP009",
    "UP010",
    "UP012",
    "UP015",
    "UP018",
    "UP019",
    "UP025",
    "UP029",
    "UP034",
    "UP035",
    "UP037",
    "UP039",
    "UP050",
)


def get_scripts(file: str, /) -> dict[str, str]:
    """Discover entry points for Python packages with a main module."""
    ans: dict[str, str]
    mainfile: Path
    name: str
    pattern: Path
    ans = dict()
    pattern = Path(file).parent / "src" / "*" / "__main__.py"
    for mainfile in map(Path, filelisting.file_list(str(pattern))):
        name = mainfile.parent.name
        ans[name] = f"{name}:main"
    return ans


def main(args: abc.Iterable[str] | None = None) -> int:
    """Run the project canonicalization command-line interface."""
    space: argparse.Namespace
    try:
        space = parse_args(args)
        run(*space.include)
    except SystemExit as exit:
        if isinstance(exit.code, int):
            return int(exit.code)
        else:
            return int(exit.code is not None)
    except BaseException as exc:
        logging.exception(exc)
        return 1
    else:
        return 0


def parse_args(args: abc.Iterable[str] | None = None) -> argparse.Namespace:
    """Parse project canonicalization command-line arguments."""
    parser: argparse.ArgumentParser
    parser = argparse.ArgumentParser(
        description="Canonicalize project.",
        fromfile_prefix_chars="@",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
    )
    parser.add_argument("include", nargs="*")
    return parser.parse_args(args)


def run(*include: str, exclude: abc.Iterable[str] = ()) -> None:
    """Canonicalize all matching project files."""
    file: str
    for file in filelisting.file_list(*include, exclude=exclude):
        run_file(file)


def run_file(pyproject: str, /) -> None:
    """Canonicalize a project file in place."""
    data: dict[str, Any]
    instream: io.BufferedReader
    outstream: io.BufferedWriter
    with open_arg(pyproject, "rb") as instream:
        data = tomllib.load(instream)
    data["project"] = run_file_project(
        data.get("project", dict()), file=pyproject
    )
    data["tool"] = run_file_tool(data.get("tool", dict()))
    with open_arg(pyproject, "wb") as outstream:
        tomli_w.dump(data, outstream)


def run_file_project(data: dict[str, Any], /, *, file: str) -> dict[str, Any]:
    """Canonicalize the project metadata table."""
    name: str
    name = canonicalize_name(data["name"])
    data.setdefault("dependencies", [])
    data["dependencies"] = list(
        map(run_file_project_dependency, data["dependencies"])
    )
    data["name"] = name
    if not isinstance(data["readme"], dict):
        data["readme"] = {"file": data["readme"]}
    data["readme"]["content-type"] = "text/x-rst"
    data["urls"]["Download"] = f"https://pypi.org/project/{name}/#files"
    data["urls"]["Index"] = f"https://pypi.org/project/{name}/"
    data["urls"]["Source"] = f"https://github.com/johannes-programming/{name}/"
    data["urls"]["Website"] = f"https://{name}.johannes-programming.online/"
    data["scripts"] = get_scripts(file)
    return data


def run_file_project_dependency(dependency: str) -> str:
    """Canonicalize a dependency requirement name."""
    req: Requirement
    req = Requirement(dependency)
    req.name = canonicalize_name(req.name)
    return str(req)


def run_file_tool(data: dict[str, Any], /) -> dict[str, Any]:
    """Canonicalize the tool configuration table."""
    data["mypy"] = run_file_tool_mypy(data.get("mypy", dict()))
    data["pyproject-fmt"] = run_file_tool_pyproject_fmt(
        data.get("pyproject-fmt", dict())
    )
    data["ruff"] = run_file_tool_ruff(data.get("ruff", dict()))
    return data


def run_file_tool_mypy(data: dict[str, Any], /) -> dict[str, Any]:
    """Set default mypy configuration values."""
    data.setdefault("files", ["."])
    data.setdefault("python_version", "3.11")
    data.setdefault("strict", True)
    return data


def run_file_tool_pyproject_fmt(data: dict[str, Any], /) -> dict[str, Any]:
    """Set default pyproject-fmt configuration values."""
    data.setdefault("indent", 4)
    data.setdefault("keep_full_version", True)
    data.setdefault("max_supported_python", "3.15")
    return data


def run_file_tool_ruff(data: dict[str, Any], /) -> dict[str, Any]:
    """Set default Ruff settings and required lint rules."""
    data.setdefault("indent-width", 4)
    data.setdefault("line-length", 79)
    data.setdefault("preview", False)
    data.setdefault("format", dict())
    data["format"].setdefault("indent-style", "space")
    data.setdefault("lint", dict())
    data["lint"]["select"] = run_file_tool_ruff_select(
        data["lint"].get("select", [])
    )
    data.setdefault("required-version", "<1,>=0.17")
    return data


def run_file_tool_ruff_select(data: list[str]) -> list[str]:
    """Merge numeric lint rule codes with the required rules."""
    ans: list[str]
    ans = [x for x in data if (set(string.digits) & set(x))]
    ans = list(sorted({*ans, *SELECT}))
    return ans


if __name__ == "__main__":
    sys.exit(main())
