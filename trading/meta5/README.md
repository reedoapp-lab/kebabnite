# META5 demo-account adapter

Places orders on a **MetaTrader 5 demo account** only, behind a risk gate and an explicit yes for each ticket.

## Safety rules (enforced in code)

- Refuses any account that is not a demo account (`ACCOUNT_TRADE_MODE_DEMO`).
- Every order must pass `guard.check()`: allowed symbol, stop-loss present, max risk per trade, max daily loss, max total drawdown, max open positions, max lots.
- A ticket is sent only if: it passed the gate, you approved that exact ticket, it was not sent before, and you pass `--send`. Without `--send` it prints the request and sends nothing.
- Ticket ids are fingerprints of the order. Changing any field after approval blocks the send.
- Credentials come from environment variables only (`MT5_LOGIN`, `MT5_PASSWORD`, `MT5_SERVER`). Nothing is stored in this repo.

## Requirements

- Windows computer with the MetaTrader 5 terminal installed and logged into your **demo** account.
- Python 3.10+ and `pip install MetaTrader5`.

## macOS

The official `MetaTrader5` Python package is Windows-only, and the MT5 terminal is Windows software. On a Mac, run both inside a Windows environment:

1. **Windows VM (recommended).** Parallels Desktop or VMware Fusion with Windows 11 (or UTM on Apple Silicon, if you have a Windows ARM image). Inside Windows: install the MT5 terminal from your broker, log into the demo account, install Python 3.10+ and `pip install MetaTrader5`, then run the commands in this README from inside the VM.
2. **Wine or CrossOver.** Not tested here. The Python package's link to the terminal may not work under Wine, so check with `python executor.py status` before relying on it.
3. **Cloud bridge (MetaApi and similar).** Not built here. It would send your demo login to a third party, which needs your explicit decision first.

The adapter's logic and tests run on macOS as-is (`python3 -m pytest -q tests/`). Only the MT5 calls need Windows.

## Setup (on your computer)

```bash
cp limits.example.json limits.json        # edit the limits to your firm's rules
set MT5_LOGIN=12345678                    # your demo login
set MT5_PASSWORD=...                      # demo password (this session never sees it)
set MT5_SERVER=YourBroker-Demo            # exact server name from MT5
python executor.py status
```

## Usage

```bash
python executor.py propose --symbol EURUSD --side buy --volume 0.10 --sl 1.0800 --tp 1.0950
python executor.py approve --id <ticket id> --reply yes
python executor.py execute --id <ticket id>            # dry run: prints the request
python executor.py execute --id <ticket id> --send     # sends to the demo account
```

## Tests (no MT5 needed)

```bash
cd trading/meta5 && python -m pytest -q tests/
```

## Not yet covered

- Trailing stops, partial closes and position management.
- Your firm's exact rules (for example the daily-loss definition, news blackout windows, and EA restrictions). Set the limits to match them before using the adapter for any evaluation.
- Live accounts: the adapter refuses them by design. Changing that is a separate decision.
