"""Shared error types (see docs/engine-interfaces.md, section 10)."""


class SaridpolError(Exception):
    """Base class for all project errors."""


class ConfigError(SaridpolError):
    """An invalid configuration value. The process must refuse to start."""


class DataIntegrityError(SaridpolError):
    """Bad market data: duplicate bar, gap, or an invalid OHLC value."""


class BrokerTimeout(SaridpolError):
    """Execution port did not respond in time; query state, never blind-resend."""


class BrokerRejection(SaridpolError):
    """Execution port refused an order request."""


class RiskBlocked(SaridpolError):
    """Portfolio Risk Supervisor (Engine 08) rejected an order intent."""
