from __future__ import annotations

from dataclasses import dataclass
import json
import os
import urllib.request
from typing import Any


@dataclass(frozen=True)
class Position:
    symbol: str
    quantity: int
    price: float

    @property
    def market_value(self) -> float:
        return self.quantity * self.price


@dataclass(frozen=True)
class Account:
    cash: float
    positions: list[Position]

    @property
    def equity(self) -> float:
        return self.cash + sum(position.market_value for position in self.positions)


@dataclass(frozen=True)
class Order:
    symbol: str
    side: str
    quantity: int
    price: float
    reason: str = "rebalance"

    @property
    def notional(self) -> float:
        return self.quantity * self.price

    def to_dict(self) -> dict[str, Any]:
        return {
            "symbol": self.symbol,
            "side": self.side,
            "quantity": self.quantity,
            "price": self.price,
            "notional": self.notional,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class RiskLimits:
    max_gross_exposure: float = 1.0
    max_symbol_weight: float = 0.5
    max_order_notional: float = 25000.0
    min_cash_after_trade: float = 0.0


def position_map(account: Account) -> dict[str, Position]:
    return {position.symbol: position for position in account.positions}


def generate_rebalance_orders(
    account: Account,
    target_weights: dict[str, float],
    prices: dict[str, float],
    min_trade_notional: float = 100.0,
) -> list[Order]:
    if abs(sum(target_weights.values()) - 1.0) > 1e-6:
        raise ValueError("target weights must sum to 1.0")
    positions = position_map(account)
    equity = account.equity
    orders: list[Order] = []
    for symbol, target_weight in target_weights.items():
        price = prices[symbol]
        current_qty = positions.get(symbol, Position(symbol, 0, price)).quantity
        target_qty = int((equity * target_weight) // price)
        delta = target_qty - current_qty
        notional = abs(delta) * price
        if delta == 0 or notional < min_trade_notional:
            continue
        side = "BUY" if delta > 0 else "SELL"
        orders.append(Order(symbol=symbol, side=side, quantity=abs(delta), price=price))
    return orders


def check_order(account: Account, order: Order, limits: RiskLimits) -> tuple[bool, str]:
    if order.notional > limits.max_order_notional:
        return False, "order_notional_limit"

    cash_after = account.cash - order.notional if order.side == "BUY" else account.cash + order.notional
    if cash_after < limits.min_cash_after_trade:
        return False, "cash_limit"

    projected_positions = {position.symbol: position.quantity for position in account.positions}
    signed_qty = order.quantity if order.side == "BUY" else -order.quantity
    projected_positions[order.symbol] = projected_positions.get(order.symbol, 0) + signed_qty

    gross = 0.0
    symbol_value = abs(projected_positions.get(order.symbol, 0) * order.price)
    for position in account.positions:
        price = order.price if position.symbol == order.symbol else position.price
        gross += abs(projected_positions.get(position.symbol, 0) * price)
    if order.symbol not in {position.symbol for position in account.positions}:
        gross += symbol_value

    equity = max(account.equity, 1e-9)
    if gross / equity > limits.max_gross_exposure:
        return False, "gross_exposure_limit"
    if symbol_value / equity > limits.max_symbol_weight:
        return False, "symbol_weight_limit"
    return True, "ok"


def risk_check_orders(account: Account, orders: list[Order], limits: RiskLimits) -> list[dict[str, Any]]:
    return [
        {
            **order.to_dict(),
            "approved": approved,
            "risk_reason": reason,
        }
        for order in orders
        for approved, reason in [check_order(account, order, limits)]
    ]


def alpaca_order_payload(order: Order, tif: str = "day") -> dict[str, Any]:
    return {
        "symbol": order.symbol,
        "qty": str(order.quantity),
        "side": order.side.lower(),
        "type": "market",
        "time_in_force": tif,
        "client_order_id": f"qt-{order.symbol.lower()}-{order.side.lower()}-{order.quantity}",
    }


def alpaca_order_payloads(checked_orders: list[dict[str, Any]], tif: str = "day") -> list[dict[str, Any]]:
    payloads: list[dict[str, Any]] = []
    for row in checked_orders:
        if not row.get("approved"):
            continue
        order = Order(
            symbol=str(row["symbol"]),
            side=str(row["side"]),
            quantity=int(row["quantity"]),
            price=float(row["price"]),
            reason=str(row.get("reason", "rebalance")),
        )
        payloads.append(alpaca_order_payload(order, tif=tif))
    return payloads


def submit_alpaca_order(
    payload: dict[str, Any],
    api_key: str | None = None,
    secret_key: str | None = None,
    base_url: str | None = None,
) -> dict[str, Any]:
    api_key = api_key or os.getenv("ALPACA_API_KEY")
    secret_key = secret_key or os.getenv("ALPACA_SECRET_KEY")
    base_url = (base_url or os.getenv("ALPACA_BASE_URL") or "https://paper-api.alpaca.markets").rstrip("/")
    if not api_key or not secret_key:
        raise RuntimeError("ALPACA_API_KEY and ALPACA_SECRET_KEY are required to submit paper orders.")
    request = urllib.request.Request(
        f"{base_url}/v2/orders",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "APCA-API-KEY-ID": api_key,
            "APCA-API-SECRET-KEY": secret_key,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))
