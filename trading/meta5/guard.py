"""Risk gate for the META5 (MetaTrader 5) demo-account adapter.

Pure logic: no broker calls, no network. The executor gathers the numbers
(account info, open positions, the loss at the stop) and asks this module
whether an order may go out. Every check is a hard block; nothing here
places orders.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import json
from typing import Iterable, List, Optional


@dataclasses.dataclass
class Limits:
    max_risk_per_trade: float = 50.0       # account currency, loss at stop
    max_daily_loss: float = 200.0          # equity drop since day start
    max_total_drawdown: float = 1000.0     # equity drop since start balance
    max_open_positions: int = 3
    max_volume_per_order: float = 1.0      # lots
    allowed_symbols: List[str] = dataclasses.field(default_factory=lambda: ["EURUSD", "GBPUSD", "XAUUSD"])
    require_stop_loss: bool = True

    @classmethod
    def from_json(cls, path: str) -> "Limits":
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        known = {f.name for f in dataclasses.fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclasses.dataclass
class Proposal:
    symbol: str
    side: str                      # "buy" or "sell"
    volume: float                  # lots
    price: Optional[float]         # None = market
    stop_loss: Optional[float]
    take_profit: Optional[float]
    loss_at_stop: Optional[float]  # account currency, computed by the executor via MT5


@dataclasses.dataclass
class AccountState:
    is_demo: bool
    balance: float
    equity: float
    start_balance: float           # balance when the challenge/account started
    day_start_equity: float        # equity at today's first bar (server time)
    open_positions: int


@dataclasses.dataclass
class Verdict:
    allowed: bool
    reasons: List[str]

    def __str__(self) -> str:
        if self.allowed:
            return "PASS"
        return "BLOCKED: " + "; ".join(self.reasons)


def check(proposal: Proposal, account: AccountState, limits: Limits) -> Verdict:
    """Return PASS only if every rule holds. All failing reasons are reported."""
    reasons: List[str] = []

    if not account.is_demo:
        reasons.append("account is not a demo account; this adapter only trades demo accounts")

    if proposal.symbol.upper() not in {s.upper() for s in limits.allowed_symbols}:
        reasons.append("symbol %s is not on the allowed list" % proposal.symbol)

    if proposal.side not in ("buy", "sell"):
        reasons.append("side must be buy or sell")

    if proposal.volume <= 0:
        reasons.append("volume must be positive")
    elif proposal.volume > limits.max_volume_per_order:
        reasons.append("volume %.2f exceeds max %.2f lots per order" % (proposal.volume, limits.max_volume_per_order))

    if limits.require_stop_loss and proposal.stop_loss is None:
        reasons.append("order has no stop-loss and the limits require one")

    if proposal.loss_at_stop is None:
        reasons.append("loss at the stop could not be computed, so the risk cannot be checked")
    elif proposal.loss_at_stop > limits.max_risk_per_trade:
        reasons.append("loss at stop %.2f exceeds max risk per trade %.2f" % (proposal.loss_at_stop, limits.max_risk_per_trade))

    daily_loss = account.day_start_equity - account.equity
    if daily_loss >= limits.max_daily_loss:
        reasons.append("daily loss %.2f has reached the limit %.2f" % (daily_loss, limits.max_daily_loss))

    total_dd = account.start_balance - account.equity
    if total_dd >= limits.max_total_drawdown:
        reasons.append("total drawdown %.2f has reached the limit %.2f" % (total_dd, limits.max_total_drawdown))

    if account.open_positions >= limits.max_open_positions:
        reasons.append("already %d open positions (max %d)" % (account.open_positions, limits.max_open_positions))

    return Verdict(allowed=not reasons, reasons=reasons)


def fingerprint(proposal: Proposal) -> str:
    """Stable id for a proposal, so an approval cannot be reused for a different order."""
    import hashlib

    blob = json.dumps(dataclasses.asdict(proposal), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
