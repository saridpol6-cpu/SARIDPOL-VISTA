"""ExecutionPort protocol (DEC-01 Option A).

No real or demo broker adapter exists in PHASE 3. Tests use FakeBroker only.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class OrderRequest:
    client_order_id: str
    setup_id: str
    symbol: str
    side: str
    quantity: float
    entry_price: float
    stop_price: float
    target_price: float | None
    submitted_at: datetime


@dataclass(frozen=True)
class OrderResponse:
    client_order_id: str
    broker_ticket: str | None
    status: str  # FILLED | REJECTED
    filled_qty: float
    fill_price: float
    message: str


class ExecutionPort(Protocol):
    def submit(self, request: OrderRequest) -> OrderResponse: ...

    def query_order(self, client_order_id: str) -> OrderResponse | None: ...

    def list_open_positions(self) -> tuple[OrderResponse, ...]: ...
