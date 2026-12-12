"""Config loader: strict validation, defaults and config hash."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
import yaml

from saridpol_vista.config.loader import config_hash, load_config, parse_config
from saridpol_vista.data.symbols import load_symbol_spec
from saridpol_vista.errors import ConfigError

ROOT = Path(__file__).resolve().parents[2]
CONFIG_FILE = ROOT / "configs" / "default.yaml"
SYMBOL_FILE = ROOT / "configs" / "symbols" / "BTCUSD.yaml"


def raw_config() -> dict:
    return yaml.safe_load(CONFIG_FILE.read_text(encoding="utf-8"))


def test_reference_config_loads():
    cfg = load_config(CONFIG_FILE)

    assert cfg.version == 1
    assert cfg.mode == "backtest"
    assert cfg.risk.risk_per_trade_pct == pytest.approx(0.5)
    assert cfg.objective.min_net_rr == pytest.approx(1.5)
    assert cfg.execution.allow_live is False
    assert cfg.backtest.start == date(2024, 1, 1)
    assert cfg.dashboard.host == "127.0.0.1"
    assert cfg.candle.ha_seed == "synthetic"
    assert len(config_hash(cfg)) == 64


def test_config_hash_is_stable_and_sensitive():
    first = load_config(CONFIG_FILE)
    second = load_config(CONFIG_FILE)
    assert config_hash(first) == config_hash(second)

    raw = raw_config()
    raw["risk"]["risk_per_trade_pct"] = 1.0
    assert config_hash(parse_config(raw)) != config_hash(first)


def test_defaults_fill_optional_fields():
    raw = raw_config()
    raw["mode"] = "paper"
    del raw["backtest"]
    del raw["dashboard"]
    cfg = parse_config(raw)
    assert cfg.backtest is None
    assert cfg.dashboard.enabled is False


def test_unknown_keys_are_rejected():
    raw = raw_config()
    raw["risk"]["surprise"] = 1
    with pytest.raises(ConfigError, match="unknown keys"):
        parse_config(raw)

    raw = raw_config()
    raw["surprise"] = 1
    with pytest.raises(ConfigError, match="unknown top-level keys"):
        parse_config(raw)


def test_missing_required_key_is_rejected():
    raw = raw_config()
    del raw["entry"]
    with pytest.raises(ConfigError, match="required key is missing"):
        parse_config(raw)

    raw = raw_config()
    del raw["backtest"]
    with pytest.raises(ConfigError, match="required when mode = backtest"):
        parse_config(raw)


def test_type_and_range_checks():
    raw = raw_config()
    raw["risk"]["risk_per_trade_pct"] = 500
    with pytest.raises(ConfigError, match="maximum"):
        parse_config(raw)

    raw = raw_config()
    raw["data"]["max_bars_in_memory"] = "5000"
    with pytest.raises(ConfigError, match="expected an integer"):
        parse_config(raw)

    raw = raw_config()
    raw["candle"]["ha_seed"] = "invented"
    with pytest.raises(ConfigError, match="expected one of"):
        parse_config(raw)


def test_paths_must_be_relative():
    raw = raw_config()
    raw["data"]["dir"] = "/var/vista/history"
    with pytest.raises(ConfigError, match="absolute paths"):
        parse_config(raw)

    raw = raw_config()
    raw["symbol"]["spec_file"] = "C:/vista/BTCUSD.yaml"
    with pytest.raises(ConfigError, match="absolute paths|drive paths"):
        parse_config(raw)


def test_live_execution_is_blocked():
    raw = raw_config()
    raw["mode"] = "live"
    with pytest.raises(ConfigError, match="live mode requires"):
        parse_config(raw)

    raw["execution"]["allow_live"] = True
    with pytest.raises(ConfigError, match="PHASE 6"):
        parse_config(raw)

    raw = raw_config()
    raw["execution"]["allow_live"] = True
    with pytest.raises(ConfigError, match="must stay false"):
        parse_config(raw)


def test_consistency_checks():
    raw = raw_config()
    raw["indicators"]["ema_fast"] = 100
    with pytest.raises(ConfigError, match="ema_fast < ema_slow < ema_trend"):
        parse_config(raw)

    raw = raw_config()
    raw["regime"]["weights"].pop("ha")
    with pytest.raises(ConfigError, match="missing weights"):
        parse_config(raw)

    raw = raw_config()
    raw["entry"]["active_mode"] = "A_proactive"
    raw["entry"]["allowed_modes"] = ["B_confirmed"]
    with pytest.raises(ConfigError, match="allowed_modes"):
        parse_config(raw)


def test_symbol_spec_loads_without_hardcoded_broker_values():
    spec = load_symbol_spec(SYMBOL_FILE)
    assert spec.symbol == "BTCUSD"
    assert spec.aliases == ("BTCUSDm",)
    # Audit F-01: BTC trades 24/7, so the spec carries one continuous session
    # with an explicit daily reset timezone instead of exchange windows.
    assert len(spec.sessions) == 1
    assert spec.sessions[0].name == "crypto_24_7"
    assert spec.sessions[0].continuous is True
    assert spec.sessions[0].timezone == "UTC"
    assert spec.value_per_price_unit == pytest.approx(1.0)
