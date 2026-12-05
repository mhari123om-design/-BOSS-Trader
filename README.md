# BOSS TRADER (Upstox Desktop App)

Lightweight Python desktop app for Upstox trading with a fixed daily amount (default INR 100).

## Important safety note (read this)
- **No app can guarantee daily profit or "no negative" results.** Stock prices are unpredictable and losses are possible.
- Start in **PAPER** mode first. REAL mode places actual orders on your Upstox account.
- You are responsible for all trades, charges, and taxes.

## What it does
- Desktop GUI (Tkinter) with BOSS logo.
- Modes: **PAPER** (simulation) and **REAL** (Upstox).
- Fixed amount per trade (default INR 100).
- Watchlist-based auto picker: refreshes prices and selects the stock with strongest recent momentum.
- Auto cycle: BUY -> monitor -> SELL on target/stop-loss/time exit -> repeat.
- Risk controls: target profit %, stop loss %, max daily loss, max daily profit, manual stop/sell.
- Saves settings to config.json and logs trades to 	rade_log.csv.

## Run
1. Install Python 3.10+ (you already have Python).
2. Make sure equests and pillow are installed:
   `powershell
   python -m pip install requests pillow
   `
3. Run:
   `powershell
   python app.py
   `
   Or double-click un_boss_trader.bat.

## Upstox REAL mode setup
1. Create an Upstox developer app and get API Key and API Secret.
2. Set Redirect URI to http://127.0.0.1:5000/callback (same in Upstox app and this app).
3. In the app, enter API key/secret/redirect URI and click **Save Settings**.
4. Click **Open Upstox Login**, log in, then copy the code from the redirected URL.
5. Click **Paste Auth Code -> Get Token**. Token is saved to config.json.
6. Switch to **REAL** mode and press **START AUTO**.

## Notes
- Default watchlist uses NSE instrument keys for: RELIANCE, TCS, INFY, HDFCBANK, ICICIBANK, SBIN. You can edit config.json.
- With INR 100, high-priced stocks may result in **0 quantity** (you can't buy a fraction of a share). Increase daily_amount_inr or add lower-priced stocks to the watchlist.
- The app uses a simple momentum/exit-rule strategy for automation; it is **not a prediction guarantee**.
- For best safety, test in PAPER mode during market hours and verify behavior before using REAL mode.


## GitHub par dalne se pehle
- \config.json\ aur \	rade_log.csv\ commit mat karo (already .gitignore me hain).
- \config.example.json\ ko copy karke \config.json\ banao aur apni keys bharo.

