# 🟡🟢 BOSS TRADER

![BOSS TRADER banner](banner.png)

**Lightweight Upstox desktop auto-trader** — fixed daily amount, momentum-based stock pick, automatic BUY → monitor → SELL cycle, and hard risk limits. Comes with a **trendy yellow + green web dashboard** for paper-trading practice.

![Python](https://img.shields.io/badge/Python-3.10%2B-ffd400?style=for-the-badge&logo=python&logoColor=0b1200)
![Tkinter](https://img.shields.io/badge/GUI-Tkinter-22c55e?style=for-the-badge)
![HTML/CSS/JS](https://img.shields.io/badge/Web-HTML%20%7C%20CSS%20%7C%20JS-ffd400?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge)
![Mode](https://img.shields.io/badge/Default-PAPER-22c55e?style=for-the-badge)

### 👤 Connect & Share

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Hariom%20Mishra-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/mr-hariom-mishra-51a9332a8/)
[![Share project](https://img.shields.io/badge/Share%20this%20project-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/sharing/share-offsite/?url=https%3A%2F%2Fgithub.com%2Fmhari123om-design%2F-BOSS-Trader)

---

## ⚠️ Read this first

> **No app, strategy, or AI can guarantee daily profit.** Stock markets are risky and you **can lose money**.
> This project is for **learning and paper trading**. REAL mode places actual orders on your Upstox account — use it at your own risk, with money you can afford to lose. Nothing here is financial advice.

---

## ✨ Features

| | |
|---|---|
| 🪶 **Ultra light** | Pure Python + Tkinter desktop app. No Electron, no browser engine. |
| 💰 **Fixed amount** | Puts the same amount (default **₹100**) into each trade cycle. |
| 🧠 **Auto pick** | Refreshes prices and picks the strongest momentum stock that is **affordable** with your amount. |
| 🔁 **Auto cycle** | BUY → hold → SELL on target / stop-loss / time exit → repeat. |
| 🛑 **Risk limits** | Target %, stop-loss %, max daily loss, max daily profit, manual STOP, instant sell. |
| 🧪 **PAPER mode** | Full simulation by default — no real money, no API needed. |
| 🔌 **Upstox API** | Login → auth code → access token → real order placement (v2 API). |
| 🖥️ **Web dashboard** | `web/` folder: yellow-green demo UI with live simulated trading + equity chart. |
| 📝 **Logging** | Settings in `config.json`, trades/P&L in `trade_log.csv` (both git-ignored). |

---

## 🚀 Quick Start (desktop app)

### Option 1 — ZIP (easiest)
1. Click the green **`Code`** button → **Download ZIP**
2. Extract the folder
3. Double-click **`run_boss_trader.bat`**

The launcher checks Python, installs missing packages, and opens the app.

### Option 2 — Git clone
```powershell
git clone https://github.com/mhari123om-design/-BOSS-Trader.git
cd -- -BOSS-Trader        # leading dash: use  cd .\-BOSS-Trader
.\run_boss_trader.bat
```

### Option 3 — Manual
```powershell
python -m pip install -r requirements.txt
python app.py
```

**Requirements:** Python 3.10+, `requests`, `Pillow`, internet for live quotes.

**First run:** in the app choose **PAPER** → press **▶ START AUTO**. A `config.json` is created automatically from `config.example.json`.

---

## 🌐 Web dashboard (demo)

A modern yellow + green landing page + paper-trading simulator, pure HTML/CSS/JS (no build step, no CDN):

```powershell
start web/index.html
```

Or open `web/index.html` in any browser. It simulates the same logic: affordable momentum pick, target/stop-loss/time exit, equity curve, win rate, activity log. State saves in `localStorage`.

---

## 🔑 Upstox REAL mode setup

1. Create an app in the **Upstox Developer** portal.
2. Set the Redirect URI to `http://127.0.0.1:5000/callback` (must match in both places).
3. In the app, fill **API Key**, **API Secret**, **Redirect URI** → **Save Settings**.
4. Click **Open Upstox Login** → log in → copy the `code` from the redirected URL.
5. Click **Paste Auth Code → Get Token**.
6. Switch mode to **REAL** → **▶ START AUTO** (confirmation dialog appears).

> Tip: start with PAPER for at least a few sessions. REAL mode uses market orders — actual fills and charges will differ from the displayed LTP.

---

## ⚙️ Configuration (`config.json`)

| Key | Meaning | Default |
|---|---|---|
| `mode` | `PAPER` or `REAL` | `PAPER` |
| `daily_amount_inr` | Amount per trade cycle | `100` |
| `target_profit_pct` | Sell when profit ≥ this % | `0.8` |
| `stop_loss_pct` | Exit when loss ≥ this % | `0.4` |
| `max_daily_loss_inr` | Auto-stop after this loss | `50` |
| `max_daily_profit_inr` | Auto-stop after this profit | `30` |
| `product` | Upstox product (`I` = intraday) | `I` |
| `watchlist` | Symbols + Upstox instrument keys | 8 NSE stocks |
| `api_key` / `api_secret` / `access_token` | Your Upstox credentials | empty |

**₹100 note:** if a stock costs more than your amount, quantity becomes `0`. The picker automatically skips such stocks; add cheaper symbols (e.g. `SUZLON`, `IDEA`, `YESBANK`) or increase the amount.

---

## 📁 Project structure

```
BOSS-Trader/
├── app.py                  # desktop app (Tkinter) — UI, strategy, risk engine
├── config.example.json     # safe template
├── logo.png                # app icon
├── banner.png              # README banner
├── run_boss_trader.bat     # one-click launcher (auto-installs deps)
├── requirements.txt
├── make_logo.py            # regenerates logo.png
├── make_banner.py          # regenerates banner.png
├── smoke_test.py           # quick UI/logic smoke test
├── integration_test.py     # paper buy→sell→PnL test
├── web/
│   ├── index.html          # dashboard + landing page
│   ├── style.css           # yellow/green theme
│   └── script.js           # paper-trading simulator
└── LICENSE                 # MIT
```

---

## 🧪 Tests

```powershell
python smoke_test.py         # UI builds, prices, picker, qty calc
python integration_test.py   # paper BUY → SELL → PnL + log file
node --check web/script.js   # JS syntax (needs Node.js)
```

---

## 🎨 Theme

| Token | Color | Use |
|---|---|---|
| `--yellow` | `#ffd400` | Primary accent, headings, CTA |
| `--green` | `#22c55e` | Profit, success, highlights |
| `--red` | `#ef4444` | Loss / danger |
| `--bg` | `#070c08` | Background |

---

## 🤝 Contributing

1. Fork the repo
2. Create a branch: `git checkout -b feature/your-idea`
3. Commit: `git commit -m "Add your idea"`
4. Push: `git push origin feature/your-idea`
5. Open a Pull Request

Ideas welcome: better strategies, more brokers, backtesting, charts, packing to `.exe`.

---

## 📜 License

MIT — see [LICENSE](LICENSE).

---

## 👨‍💻 Author

**Hariom Mishra** — [LinkedIn](https://www.linkedin.com/in/mr-hariom-mishra-51a9332a8/) · [GitHub](https://github.com/mhari123om-design)

**Disclaimer:** BOSS TRADER is an educational project. Trading involves substantial risk of loss. The authors are not responsible for any financial losses, missed profits, or order failures. Verify everything in PAPER mode first.
