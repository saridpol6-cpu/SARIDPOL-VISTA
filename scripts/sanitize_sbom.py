"""Sanitize generated SBOM and dependency-license JSON files for portability.

Removes machine-specific absolute filesystem paths (such as Windows drive paths,
virtual-environment locations, and ``file://`` local source URLs) while
preserving package names, installed versions, license identifiers, project URLs,
and substantive license/notice text.

Usage:
    python scripts/sanitize_sbom.py
    python scripts/sanitize_sbom.py --check
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LICENSE_JSON = REPO_ROOT / "sbom" / "dependency-licenses.json"
DEFAULT_CDX_JSON = REPO_ROOT / "sbom" / "saridpol-vista.cdx.json"

# Patterns that indicate machine-specific local paths in committed JSON.
FORBIDDEN_PATH_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("windows_drive_backslash", re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:\\")),
    ("windows_drive_slash", re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:/")),
    ("file_uri", re.compile(r"file:///", re.IGNORECASE)),
    ("unix_home", re.compile(r"(?:/Users/|/home/|/root/)[^\s\"'<>]*")),
    ("venv_path", re.compile(r"(?:\.venv|site-packages|dist-packages)", re.IGNORECASE)),
)

# Fields in pip-licenses JSON that contain local absolute file paths.
LICENSE_PATH_FIELDS = ("LicenseFile", "NoticeFile")


def sanitize_dependency_licenses(data: Any) -> tuple[list[dict[str, Any]], int]:
    """Return sanitized dependency-license entries and number of changes."""
    if not isinstance(data, list):
        raise ValueError("dependency-licenses.json must be a JSON array")

    changes = 0
    sanitized: list[dict[str, Any]] = []
    for entry in data:
        if not isinstance(entry, dict):
            sanitized.append(entry)
            continue

        item = dict(entry)
        license_file = item.get("LicenseFile")
        is_pyc_license = isinstance(license_file, str) and license_file.lower().endswith(".pyc")

        for field in LICENSE_PATH_FIELDS:
            if field in item:
                del item[field]
                changes += 1

        # pip-licenses can match a compiled __pycache__/license*.pyc module as a
        # license file; clear the binary garbage text rather than keeping it.
        if is_pyc_license and item.get("LicenseText"):
            item["LicenseText"] = ""
            changes += 1

        sanitized.append(item)

    return sanitized, changes


def sanitize_cyclonedx(data: Any) -> tuple[dict[str, Any], int]:
    """Return sanitized CycloneDX SBOM dict and number of changes."""
    if not isinstance(data, dict):
        raise ValueError("saridpol-vista.cdx.json must be a JSON object")

    changes = 0
    sbom = dict(data)
    components = sbom.get("components")
    if isinstance(components, list):
        new_components: list[dict[str, Any]] = []
        for comp in components:
            if not isinstance(comp, dict):
                new_components.append(comp)
                continue
            item = dict(comp)
            refs = item.get("externalReferences")
            if isinstance(refs, list):
                kept = [
                    ref
                    for ref in refs
                    if not (
                        isinstance(ref, dict)
                        and isinstance(ref.get("url"), str)
                        and ref["url"].lower().startswith("file:")
                    )
                ]
                if len(kept) != len(refs):
                    changes += len(refs) - len(kept)
                    if kept:
                        item["externalReferences"] = kept
                    else:
                        del item["externalReferences"]
            new_components.append(item)
        sbom["components"] = new_components

    return sbom, changes


def find_forbidden_paths(text: str, extra_patterns: tuple[str, ...] = ()) -> list[tuple[str, str]]:
    """Return list of (label, matched_snippet) for forbidden local paths."""
    findings: list[tuple[str, str]] = []
    for label, pattern in FORBIDDEN_PATH_PATTERNS:
        for match in pattern.finditer(text):
            start = max(0, match.start() - 10)
            end = min(len(text), match.end() + 40)
            findings.append((label, text[start:end]))
    for literal in extra_patterns:
        if literal and literal in text:
            findings.append(("workspace_path", literal))
    return findings


def _load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _dump_json(path: Path, data: Any) -> None:
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--licenses", type=Path, default=DEFAULT_LICENSE_JSON)
    parser.add_argument("--sbom", type=Path, default=DEFAULT_CDX_JSON)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate files contain no forbidden local paths without modifying them.",
    )
    args = parser.parse_args(argv)

    if args.check:
        errors = 0
        for path in (args.licenses, args.sbom):
            raw = path.read_text(encoding="utf-8")
            # Ensure valid JSON first.
            json.loads(raw)
            findings = find_forbidden_paths(raw)
            if findings:
                errors += len(findings)
                print(f"FAIL: {path} contains {len(findings)} forbidden local path(s):")
                for label, snippet in findings[:5]:
                    print(f"  - [{label}] {snippet!r}")
            else:
                print(f"OK: {path} has no forbidden local paths.")
        return 1 if errors else 0

    licenses_data = _load_json(args.licenses)
    sanitized_licenses, lic_changes = sanitize_dependency_licenses(licenses_data)
    _dump_json(args.licenses, sanitized_licenses)

    sbom_data = _load_json(args.sbom)
    sanitized_sbom, sbom_changes = sanitize_cyclonedx(sbom_data)
    _dump_json(args.sbom, sanitized_sbom)

    print(
        f"Sanitized {args.licenses.name} ({lic_changes} change(s)) "
        f"and {args.sbom.name} ({sbom_changes} change(s))."
    )

    # Verify immediately after writing.
    for path in (args.licenses, args.sbom):
        findings = find_forbidden_paths(path.read_text(encoding="utf-8"))
        if findings:
            print(f"ERROR: {path} still contains forbidden local path(s):", file=sys.stderr)
            for label, snippet in findings[:5]:
                print(f"  - [{label}] {snippet!r}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
