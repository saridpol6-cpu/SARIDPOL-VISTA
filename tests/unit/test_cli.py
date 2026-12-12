"""The ``vista`` entry point must run, not just exist."""

from __future__ import annotations

from saridpol_vista import __version__
from saridpol_vista.__main__ import build_parser, main
from tests.conftest import ROOT


def test_version_flag(capsys):
    assert main(["--version"]) == 0
    output = capsys.readouterr().out
    assert __version__ in output
    assert "SARIDPOL VISTA" in output


def test_check_config_on_the_reference_file(capsys):
    assert main(["--check-config", "configs/default.yaml"]) == 0
    output = capsys.readouterr().out
    assert "config OK" in output
    assert "config hash:" in output
    assert "live trading is blocked" in output


def test_check_config_default_path(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(ROOT)
    assert main([]) == 0
    assert "config OK" in capsys.readouterr().out


def test_invalid_config_returns_exit_code_2(tmp_path, capsys):
    bad = tmp_path / "bad.yaml"
    bad.write_text("version: 1\nmode: backtest\n", encoding="utf-8")
    assert main(["--check-config", str(bad)]) == 2
    assert "config error" in capsys.readouterr().err


def test_missing_config_returns_exit_code_2(capsys):
    assert main(["--check-config", "does/not/exist.yaml"]) == 2
    assert "not found" in capsys.readouterr().err


def test_parser_help_text():
    parser = build_parser()
    assert parser.prog == "vista"
