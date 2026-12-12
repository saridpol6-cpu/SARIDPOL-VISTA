"""Supply-chain hygiene checks for committed SBOM and license inventory."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
LICENSE_JSON = REPO_ROOT / "sbom" / "dependency-licenses.json"
CDX_JSON = REPO_ROOT / "sbom" / "saridpol-vista.cdx.json"

FORBIDDEN_PATH_PATTERNS = (
    ("windows_drive_backslash", re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:\\")),
    ("windows_drive_slash", re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:/")),
    ("file_uri", re.compile(r"file:///", re.IGNORECASE)),
    ("unix_home", re.compile(r"(?:/Users/|/home/|/root/)[^\s\"'<>]*")),
    ("venv_path", re.compile(r"(?:\.venv|site-packages|dist-packages)", re.IGNORECASE)),
)


@pytest.mark.parametrize("path", [LICENSE_JSON, CDX_JSON], ids=lambda p: p.name)
def test_sbom_file_is_valid_json_without_local_paths(path: Path) -> None:
    assert path.is_file(), f"Missing expected file: {path}"
    raw = path.read_text(encoding="utf-8")
    data = json.loads(raw)
    assert data is not None

    matches: list[str] = []
    for label, pattern in FORBIDDEN_PATH_PATTERNS:
        for found in pattern.finditer(raw):
            snippet = raw[max(0, found.start() - 10) : found.end() + 30]
            matches.append(f"[{label}] {snippet!r}")

    workspace_str = str(REPO_ROOT)
    if workspace_str in raw:
        matches.append(f"[workspace_path] {workspace_str!r}")
    workspace_posix = REPO_ROOT.as_posix()
    if workspace_posix in raw:
        matches.append(f"[workspace_posix] {workspace_posix!r}")

    assert not matches, f"Machine-specific path(s) found in {path.name}:\n" + "\n".join(
        matches[:10]
    )


def test_dependency_licenses_preserves_metadata_without_file_paths() -> None:
    entries = json.loads(LICENSE_JSON.read_text(encoding="utf-8"))
    assert isinstance(entries, list)
    assert len(entries) > 0

    required_keys = {"Name", "Version", "License", "URL", "LicenseText", "NoticeText"}
    forbidden_keys = {"LicenseFile", "NoticeFile"}

    for entry in entries:
        assert isinstance(entry, dict)
        assert required_keys.issubset(entry.keys()), entry.get("Name")
        assert not forbidden_keys.intersection(entry.keys()), entry.get("Name")
        assert entry["Name"]
        assert entry["Version"]
        assert entry["License"]


def test_dependency_licenses_has_no_pyc_license_text() -> None:
    entries = json.loads(LICENSE_JSON.read_text(encoding="utf-8"))
    for entry in entries:
        text = entry.get("LicenseText", "")
        assert "\\xa7" not in text and "\x00" not in text, (
            f"Binary/bytecode detected in LicenseText for {entry.get('Name')}"
        )


def test_cyclonedx_sbom_structure() -> None:
    sbom = json.loads(CDX_JSON.read_text(encoding="utf-8"))
    assert isinstance(sbom, dict)
    assert sbom.get("bomFormat") == "CycloneDX"
    assert sbom.get("specVersion") == "1.6"
    components = sbom.get("components")
    assert isinstance(components, list)
    assert len(components) > 0
    for comp in components:
        for ref in comp.get("externalReferences", []):
            url = ref.get("url", "")
            assert not url.lower().startswith("file:"), (
                f"Local file URI in component {comp.get('name')}: {url}"
            )
