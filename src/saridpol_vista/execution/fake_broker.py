"""Deterministic in-memory FakeBroker for automated tests ONLY (DEC-01 Option A).

Never connects to any network, MT5 terminal, or real/demo broker account.
"""

from __future__ import annotations

import hashlib

from ..errors import BrokerRejection, BrokerTimeout
from .ports import OrderRequest, OrderResponse


class FakeBroker:
    """In-memory test double supporting fill, reject, timeout-after-fill, and query."""

    def __init__(self, *, mode: str = "fill") -> None:
        if mode not in ("fill", "reject", "timeout_after_fill", "timeout_no_fill"):
            raise ValueError(f"unsupported FakeBroker mode: {mode!r}")
        self.mode = mode
        self._orders: dict[str, OrderResponse] = {}
        self.submit_calls: int = 0

    def submit(self, request: OrderRequest) -> OrderResponse:
        if request.stop_price <= 0:
            raise BrokerRejection("order without stop_price is refused")
        if request.quantity <= 0:
            raise BrokerRejection("order quantity must be > 0")

        # Idempotent by client_order_id
        if request.client_order_id in self._orders:
            return self._orders[request.client_order_id]

        self.submit_calls += 1
        ticket = "FAKE-" + hashlib.sha256(request.client_order_id.encode("utf-8")).hexdigest()[:10]

        if self.mode == "reject":
            resp = OrderResponse(
                client_order_id=request.client_order_id,
                broker_ticket=None,
                status="REJECTED",
                filled_qty=0.0,
                fill_price=0.0,
                message="simulated rejection",
            )
            self._orders[request.client_order_id] = resp
            return resp

        if self.mode == "timeout_no_fill":
            raise BrokerTimeout("simulated timeout before fill")

        resp = OrderResponse(
            client_order_id=request.client_order_id,
            broker_ticket=ticket,
            status="FILLED",
            filled_qty=request.quantity,
            fill_price=request.entry_price,
            message="simulated fill (FakeBroker test double)",
        )
        self._orders[request.client_order_id] = resp

        if self.mode == "timeout_after_fill":
            raise BrokerTimeout("simulated timeout after broker recorded fill")

        return resp

    def query_order(self, client_order_id: str) -> OrderResponse | None:
        return self._orders.get(client_order_id)

    def list_open_positions(self) -> tuple[OrderResponse, ...]:
        return tuple(r for r in self._orders.values() if r.status == "FILLED")
