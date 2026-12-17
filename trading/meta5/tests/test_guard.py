import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from guard import AccountState, Limits, Proposal, check, fingerprint  # noqa: E402


def good_proposal(**kw):
    base = dict(symbol="EURUSD", side="buy", volume=0.1, price=None,
                stop_loss=1.0800, take_profit=1.0950, loss_at_stop=20.0)
    base.update(kw)
    return Proposal(**base)


def good_account(**kw):
    base = dict(is_demo=True, balance=10000.0, equity=10000.0, start_balance=10000.0,
                day_start_equity=10000.0, open_positions=0)
    base.update(kw)
    return AccountState(**base)


def test_clean_order_passes():
    v = check(good_proposal(), good_account(), Limits())
    assert v.allowed, v.reasons


def test_live_account_is_blocked():
    v = check(good_proposal(), good_account(is_demo=False), Limits())
    assert not v.allowed
    assert any("not a demo account" in r for r in v.reasons)


def test_symbol_not_allowed():
    v = check(good_proposal(symbol="USDJPY"), good_account(), Limits())
    assert not v.allowed


def test_missing_stop_blocked_when_required():
    v = check(good_proposal(stop_loss=None), good_account(), Limits())
    assert not v.allowed


def test_risk_over_limit_blocked():
    v = check(good_proposal(loss_at_stop=80.0), good_account(), Limits(max_risk_per_trade=50))
    assert not v.allowed


def test_unknown_risk_blocked():
    v = check(good_proposal(loss_at_stop=None), good_account(), Limits())
    assert not v.allowed


def test_daily_loss_limit_blocks():
    acct = good_account(equity=9800.0, day_start_equity=10000.0)
    v = check(good_proposal(), acct, Limits(max_daily_loss=200))
    assert not v.allowed


def test_total_drawdown_blocks():
    acct = good_account(equity=9000.0, start_balance=10000.0, day_start_equity=9000.0)
    v = check(good_proposal(), acct, Limits(max_total_drawdown=1000))
    assert not v.allowed


def test_max_open_positions_blocks():
    v = check(good_proposal(), good_account(open_positions=3), Limits(max_open_positions=3))
    assert not v.allowed


def test_volume_cap():
    v = check(good_proposal(volume=2.0), good_account(), Limits(max_volume_per_order=1.0))
    assert not v.allowed


def test_all_reasons_reported():
    v = check(good_proposal(symbol="XXX", stop_loss=None, loss_at_stop=999),
              good_account(is_demo=False), Limits())
    assert len(v.reasons) >= 4


def test_fingerprint_changes_with_any_field():
    a = fingerprint(good_proposal())
    b = fingerprint(good_proposal(volume=0.2))
    assert a != b
    assert a == fingerprint(good_proposal())
