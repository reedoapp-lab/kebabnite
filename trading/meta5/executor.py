"""META5 (MetaTrader 5) demo-account executor.

Runs on the computer where the MetaTrader 5 terminal is installed (Windows).
The MetaTrader5 Python package only works there.

Gates, in order, for every order:
  1. propose  -> guard.check() must PASS (demo account, limits, stop-loss, loss at stop).
  2. approve  -> you type "yes" for that one ticket id (the CLI records it).
  3. execute  -> sends only if approved, not already executed, and --send is given.

Credentials are read from environment variables, never from files in this repo:
  MT5_LOGIN, MT5_PASSWORD, MT5_SERVER
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import json
import os
import sys
from typing import Any, Dict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import guard  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
STATE_PATH = os.path.join(HERE, "state.json")       # local, git-ignored
LIMITS_PATH = os.path.join(HERE, "limits.json")
MAGIC = 20260101


def _load_state() -> Dict[str, Any]:
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH, "r", encoding="utf-8") as fh:
            return json.load(fh)
    return {"tickets": {}, "start_balance": None, "day": None, "day_start_equity": None}


def _save_state(state: Dict[str, Any]) -> None:
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2)
    os.replace(tmp, STATE_PATH)


def _mt5():
    try:
        import MetaTrader5 as mt5  # type: ignore
    except ImportError:
        raise SystemExit("MetaTrader5 package not installed. On Windows run: pip install MetaTrader5")
    return mt5


def connect():
    mt5 = _mt5()
    login = os.environ.get("MT5_LOGIN")
    password = os.environ.get("MT5_PASSWORD")
    server = os.environ.get("MT5_SERVER")
    if not (login and password and server):
        raise SystemExit("Set MT5_LOGIN, MT5_PASSWORD and MT5_SERVER in the environment first.")
    if not mt5.initialize():
        raise SystemExit("MT5 initialize failed: %s" % (mt5.last_error(),))
    if not mt5.login(int(login), password=password, server=server):
        mt5.shutdown()
        raise SystemExit("MT5 login failed: %s" % (mt5.last_error(),))
    return mt5


def account_state(mt5, state: Dict[str, Any]) -> guard.AccountState:
    info = mt5.account_info()
    if info is None:
        raise SystemExit("Could not read account info: %s" % (mt5.last_error(),))
    is_demo = info.trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO
    today = dt.date.today().isoformat()
    if state.get("start_balance") is None:
        state["start_balance"] = info.balance
    if state.get("day") != today or state.get("day_start_equity") is None:
        state["day"] = today
        state["day_start_equity"] = info.equity
    positions = mt5.positions_total() or 0
    return guard.AccountState(
        is_demo=is_demo,
        balance=info.balance,
        equity=info.equity,
        start_balance=state["start_balance"],
        day_start_equity=state["day_start_equity"],
        open_positions=positions,
    )


def loss_at_stop(mt5, p: guard.Proposal) -> float | None:
    if p.stop_loss is None:
        return None
    action = mt5.ORDER_TYPE_BUY if p.side == "buy" else mt5.ORDER_TYPE_SELL
    tick = mt5.symbol_info_tick(p.symbol)
    if tick is None:
        return None
    entry = p.price if p.price else (tick.ask if p.side == "buy" else tick.bid)
    profit = mt5.order_calc_profit(action, p.symbol, p.volume, entry, p.stop_loss)
    if profit is None:
        return None
    return abs(min(profit, 0.0))


def build_request(mt5, p: guard.Proposal) -> Dict[str, Any]:
    tick = mt5.symbol_info_tick(p.symbol)
    is_buy = p.side == "buy"
    price = tick.ask if is_buy else tick.bid
    req: Dict[str, Any] = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": p.symbol,
        "volume": float(p.volume),
        "type": mt5.ORDER_TYPE_BUY if is_buy else mt5.ORDER_TYPE_SELL,
        "price": float(price),
        "deviation": 20,
        "magic": MAGIC,
        "comment": "meta5-adapter",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_IOC,
    }
    if p.stop_loss is not None:
        req["sl"] = float(p.stop_loss)
    if p.take_profit is not None:
        req["tp"] = float(p.take_profit)
    return req


def cmd_propose(args) -> int:
    limits = guard.Limits.from_json(LIMITS_PATH) if os.path.exists(LIMITS_PATH) else guard.Limits()
    proposal = guard.Proposal(
        symbol=args.symbol.upper(), side=args.side.lower(), volume=args.volume,
        price=args.price, stop_loss=args.sl, take_profit=args.tp, loss_at_stop=None,
    )
    mt5 = connect()
    try:
        state = _load_state()
        acct = account_state(mt5, state)
        proposal.loss_at_stop = loss_at_stop(mt5, proposal)
        verdict = guard.check(proposal, acct, limits)
        _save_state(state)
    finally:
        mt5.shutdown()

    fp = guard.fingerprint(proposal)
    state = _load_state()
    state["tickets"][fp] = {
        "proposal": dataclasses.asdict(proposal),
        "verdict": verdict.allowed,
        "reasons": verdict.reasons,
        "approved_reply": None,
        "executed": False,
        "created": guard.utc_now(),
    }
    _save_state(state)
    print("TICKET %s" % fp)
    print("  %s %.2f %s  sl=%s tp=%s  loss at stop ~ %s" % (
        proposal.side.upper(), proposal.volume, proposal.symbol,
        proposal.stop_loss, proposal.take_profit, proposal.loss_at_stop))
    print("  risk gate: %s" % verdict)
    if verdict.allowed:
        print("  Reply yes to approve this ticket:  approve --id %s --reply yes" % fp)
    return 0 if verdict.allowed else 1


def cmd_approve(args) -> int:
    state = _load_state()
    t = state["tickets"].get(args.id)
    if not t:
        print("No such ticket."); return 1
    if not t["verdict"]:
        print("Not approved: the risk gate blocked this ticket (%s)." % "; ".join(t["reasons"])); return 1
    if t["executed"]:
        print("Already executed; a ticket can only be sent once."); return 1
    if args.reply.strip().lower() not in ("yes", "y"):
        print("Not recorded: approval needs an explicit yes for this ticket."); return 1
    t["approved_reply"] = args.reply.strip()
    t["approved_at"] = guard.utc_now()
    _save_state(state)
    print("Recorded approval for ticket %s." % args.id)
    return 0


def cmd_execute(args) -> int:
    state = _load_state()
    t = state["tickets"].get(args.id)
    if not t or not t["verdict"] or not t["approved_reply"] or t["executed"]:
        print("Refusing: ticket must be risk-PASS, approved, and not yet executed."); return 1
    p = guard.Proposal(**t["proposal"])
    mt5 = connect()
    try:
        if guard.fingerprint(p) != args.id:
            print("Refusing: ticket contents changed since approval."); return 1
        # Re-run the gate with fresh account data: limits may have been hit since propose.
        limits = guard.Limits.from_json(LIMITS_PATH) if os.path.exists(LIMITS_PATH) else guard.Limits()
        p.loss_at_stop = loss_at_stop(mt5, p)
        state = _load_state()
        acct = account_state(mt5, state)
        _save_state(state)
        verdict = guard.check(p, acct, limits)
        if not verdict.allowed:
            print("Refusing: risk gate now blocks this ticket (%s)." % verdict); return 1
        req = build_request(mt5, p)
        if not args.send:
            print("DRY RUN (no --send). Would send:"); print(json.dumps(req, indent=2)); return 0
        res = mt5.order_send(req)
        ok = res is not None and res.retcode == mt5.TRADE_RETCODE_DONE
        print("retcode=%s order=%s deal=%s price=%s" % (
            getattr(res, "retcode", None), getattr(res, "order", None),
            getattr(res, "deal", None), getattr(res, "price", None)))
        if ok:
            state = _load_state()
            state["tickets"][args.id]["executed"] = True
            state["tickets"][args.id]["result"] = {"retcode": res.retcode, "order": res.order, "deal": res.deal, "price": res.price}
            _save_state(state)
            return 0
        print("Order not filled: %s" % (getattr(res, "comment", "no response"),))
        return 1
    finally:
        mt5.shutdown()


def cmd_status(args) -> int:
    mt5 = connect()
    try:
        state = _load_state()
        acct = account_state(mt5, state)
        _save_state(state)
        print(json.dumps(dataclasses.asdict(acct), indent=2))
        return 0
    finally:
        mt5.shutdown()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="meta5")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("status", help="read-only: show account state (demo check included)")
    s.set_defaults(fn=cmd_status)

    pr = sub.add_parser("propose", help="build a ticket and run the risk gate (sends nothing)")
    pr.add_argument("--symbol", required=True)
    pr.add_argument("--side", required=True, choices=["buy", "sell"])
    pr.add_argument("--volume", required=True, type=float)
    pr.add_argument("--price", type=float, default=None)
    pr.add_argument("--sl", type=float, required=True)
    pr.add_argument("--tp", type=float, default=None)
    pr.set_defaults(fn=cmd_propose)

    ap_ = sub.add_parser("approve", help="record your yes for one ticket")
    ap_.add_argument("--id", required=True)
    ap_.add_argument("--reply", required=True)
    ap_.set_defaults(fn=cmd_approve)

    ex = sub.add_parser("execute", help="send an approved ticket once (dry run unless --send)")
    ex.add_argument("--id", required=True)
    ex.add_argument("--send", action="store_true")
    ex.set_defaults(fn=cmd_execute)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
