"""Mechanical architecture boundary enforcement tests (ARCH-01)."""

from __future__ import annotations

import ast
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parent.parent.parent / "src" / "saridpol_vista"
CORE_ROOT = SRC_ROOT / "core"

FORBIDDEN_IN_CORE = {
    "MetaTrader5",
    "sqlite3",
    "yaml",
    "fastapi",
    "uvicorn",
    "requests",
    "urllib",
    "socket",
}
FORBIDDEN_INTERNAL_IN_CORE = {
    "data",
    "config",
    "store",
    "strategy",
    "risk",
    "execution",
    "persistence",
    "api",
    "presentation",
}


def _imported_modules(tree: ast.AST) -> list[str]:
    mods: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                mods.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                mods.append(node.module)
    return mods


def test_core_domain_has_no_forbidden_imports() -> None:
    violations: list[str] = []
    for py_file in CORE_ROOT.rglob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for mod in _imported_modules(tree):
            top = mod.split(".")[0]
            if top in FORBIDDEN_IN_CORE:
                violations.append(f"{py_file.relative_to(SRC_ROOT)} imports {mod}")
            if mod.startswith("saridpol_vista."):
                parts = mod.split(".")
                if len(parts) > 1 and parts[1] in FORBIDDEN_INTERNAL_IN_CORE:
                    violations.append(f"{py_file.relative_to(SRC_ROOT)} imports {mod}")
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level >= 2 and node.module:
                first = node.module.split(".")[0]
                if first in FORBIDDEN_INTERNAL_IN_CORE:
                    violations.append(f"{py_file.relative_to(SRC_ROOT)} rel-imports {node.module}")
    assert not violations, "Core domain isolation violated:\n" + "\n".join(violations)


def test_core_domain_uses_no_wall_clock() -> None:
    violations: list[str] = []
    for py_file in CORE_ROOT.rglob("*.py"):
        src = py_file.read_text(encoding="utf-8")
        for forbidden in ("datetime.now(", "datetime.utcnow(", "time.time("):
            if forbidden in src:
                violations.append(f"{py_file.relative_to(SRC_ROOT)} calls {forbidden}")
    assert not violations, "Wall-clock call found inside core/:\n" + "\n".join(violations)


def test_no_metatrader5_import_anywhere_in_python_src() -> None:
    violations: list[str] = []
    for py_file in SRC_ROOT.rglob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for mod in _imported_modules(tree):
            if mod.split(".")[0].lower() == "metatrader5":
                violations.append(f"{py_file.relative_to(SRC_ROOT)} imports {mod}")
    assert not violations, "MT5 imported in Python source:\n" + "\n".join(violations)
