"""Guard against deprecated Home Assistant names.

Home Assistant reports a deprecated constant with a log warning, not a Python
``DeprecationWarning``, so the tests would pass while the integration logs it.
"""

from __future__ import annotations

import ast
import importlib
from pathlib import Path

import pytest

SOURCE = Path(__file__).resolve().parent.parent / "custom_components" / "airing"
DEPRECATED_PREFIX = "_DEPRECATED_"


def _fallback_nodes(tree: ast.AST) -> set[int]:
    """Return the ids of the nodes inside ``except ImportError`` handlers.

    These only run on Home Assistant versions older than the replacement.
    """
    nodes: set[int] = set()
    for handler in ast.walk(tree):
        if (
            isinstance(handler, ast.ExceptHandler)
            and isinstance(handler.type, ast.Name)
            and handler.type.id == "ImportError"
        ):
            nodes.update(id(node) for node in ast.walk(handler))
    return nodes


def deprecated_imports(path: Path) -> list[str]:
    """Return the deprecated Home Assistant names imported by a source file."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    fallbacks = _fallback_nodes(tree)
    found: list[str] = []
    for node in ast.walk(tree):
        if (
            not isinstance(node, ast.ImportFrom)
            or not node.module
            or not node.module.startswith("homeassistant")
            or id(node) in fallbacks
        ):
            continue
        module = importlib.import_module(node.module)
        found.extend(
            f"{path.name}:{node.lineno} {node.module}.{alias.name}"
            for alias in node.names
            if DEPRECATED_PREFIX + alias.name in vars(module)
        )
    return found


@pytest.mark.parametrize(
    "path", sorted(SOURCE.rglob("*.py")), ids=lambda path: path.name
)
def test_no_deprecated_import(path: Path) -> None:
    assert deprecated_imports(path) == []


def test_detects_deprecated_import(tmp_path: Path) -> None:
    source = tmp_path / "sample.py"
    source.write_text(
        "try:\n"
        "    from homeassistant.const import UnitOfTime\n"
        "except ImportError:\n"
        "    from homeassistant.const import CONCENTRATION_PARTS_PER_BILLION\n"
        "from homeassistant.const import CONCENTRATION_PARTS_PER_MILLION\n",
        encoding="utf-8",
    )
    const = importlib.import_module("homeassistant.const")
    if DEPRECATED_PREFIX + "CONCENTRATION_PARTS_PER_MILLION" not in vars(const):
        pytest.skip("Constant not deprecated in this Home Assistant version")
    assert deprecated_imports(source) == [
        "sample.py:5 homeassistant.const.CONCENTRATION_PARTS_PER_MILLION"
    ]
