import json
import os
import shutil
import threading
import time
import webbrowser
from datetime import datetime
from decimal import Decimal, ROUND_DOWN
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext

import requests
from PIL import Image, ImageTk

APP_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(APP_DIR, "config.json")
CONFIG_EXAMPLE_PATH = os.path.join(APP_DIR, "config.example.json")
LOG_PATH = os.path.join(APP_DIR, "trade_log.csv")

UPSTOX_BASE = "https://api.upstox.com/v2"

# ---- Theme (trendy yellow + green) ----
BG = "#0a0f0b"
PANEL = "#111a14"
PANEL_2 = "#16211a"
YELLOW = "#ffd400"
YELLOW_SOFT = "#f5c518"
GREEN = "#22c55e"
GREEN_DARK = "#15803d"
RED = "#ef4444"
TEXT = "#e9f5ec"
MUTED = "#94b3a1"


def load_config():
    # Fresh clone from GitHub has no config.json (it holds secrets) -> create from example
    if not os.path.exists(CONFIG_PATH):
        if os.path.exists(CONFIG_EXAMPLE_PATH):
            shutil.copyfile(CONFIG_EXAMPLE_PATH, CONFIG_PATH)
        else:
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump({"mode": "PAPER", "daily_amount_inr": 100, "watchlist": []}, f, indent=2)
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_config(cfg):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


def log_trade(row):
    exists = os.path.exists(LOG_PATH)
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        if not exists:
            f.write("time,mode,symbol,side,qty,price,amount,pnl,note\n")
        f.write(",".join(str(x) for x in row) + "\n")


def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class UpstoxClient:
    def __init__(self, cfg):
        self.cfg = cfg

    @property
    def headers(self):
        token = self.cfg.get("access_token", "").strip()
        return {
            "Accept": "application/json",
            "Authorization": f"Bearer {token}",
        }

    def login_url(self):
        key = self.cfg.get("api_key", "").strip()
        redirect = self.cfg.get("redirect_uri", "").strip()
        return (
            "https://api.upstox.com/v2/login/authorization/dialog"
            f"?response_type=code&client_id={key}&redirect_uri={redirect}"
        )

    def exchange_token(self, code):
        url = f"{UPSTOX_BASE}/login/authorization/token"
        data = {
            "code": code.strip(),
            "client_id": self.cfg.get("api_key", "").strip(),
            "client_secret": self.cfg.get("api_secret", "").strip(),
            "redirect_uri": self.cfg.get("redirect_uri", "").strip(),
            "grant_type": "authorization_code",
        }
        r = requests.post(url, data=data, headers={"Accept": "application/json"}, timeout=20)
        r.raise_for_status()
        js = r.json()
        token = js.get("access_token") or js.get("data", {}).get("access_token")
        if not token:
            raise RuntimeError(f"No access_token in response: {js}")
        self.cfg["access_token"] = token
        save_config(self.cfg)
        return token

    def get_ltp(self, instrument_keys):
        # Upstox expects instrument_key params; quote endpoint
        url = f"{UPSTOX_BASE}/market-quote/ltp"
        params = {"instrument_key": ",".join(instrument_keys)}
        r = requests.get(url, headers=self.headers, params=params, timeout=15)
        r.raise_for_status()
        js = r.json()
        data = js.get("data", {})
        out = {}
        # data keys may be like "NSE_EQ:RELIANCE" or instrument key formats
        for k, v in data.items():
            ltp = v.get("last_price")
            if ltp is None:
                # sometimes nested
                ltp = v.get("ltp")
            out[k] = float(ltp) if ltp is not None else None
        return out

    def place_order(self, instrument_key, qty, side, order_type="MARKET"):
        url = f"{UPSTOX_BASE}/order/place"
        payload = {
            "quantity": int(qty),
            "product": self.cfg.get("product", "I"),
            "validity": "DAY",
            "price": 0,
            "tag": "boss-trader",
            "instrument_token": instrument_key,
            "order_type": order_type,
            "transaction_type": side.upper(),  # BUY or SELL
            "disclosed_quantity": 0,
            "trigger_price": 0,
            "is_amo": False,
        }
        r = requests.post(url, headers={**self.headers, "Content-Type": "application/json"}, json=payload, timeout=20)
        r.raise_for_status()
        return r.json()


class PaperBroker:
    """Simple paper broker using live LTP when available, else simulated prices."""
    def __init__(self):
        self.prices = {}

    def get_ltp(self, watchlist, live_client=None):
        out = {}
        keys = [w["instrument_key"] for w in watchlist]
        if live_client and live_client.cfg.get("access_token"):
            try:
                data = live_client.get_ltp(keys)
                # map back by instrument key or by symbol-ish key
                for w in watchlist:
                    k = w["instrument_key"]
                    # try direct match or any value whose key contains symbol
                    price = None
                    if k in data and data[k] is not None:
                        price = data[k]
                    else:
                        for dk, dv in data.items():
                            if w["name"].upper() in dk.upper() and dv is not None:
                                price = dv
                                break
                    if price is not None:
                        out[w["name"]] = price
            except Exception:
                pass
        # fallback simulated/random-walk-ish deterministic
        base = {
            "RELIANCE": 2900.0, "TCS": 3900.0, "INFY": 1500.0,
            "HDFCBANK": 1550.0, "ICICIBANK": 1100.0, "SBIN": 820.0,
            "SUZLON": 65.0, "IDEA": 14.0, "YESBANK": 21.0,
            "NHPC": 85.0, "TRIDENT": 35.0, "IDFCFIRSTB": 72.0,
            "IRFC": 135.0, "PNB": 110.0, "BANKBARODA": 250.0,
        }
        t = time.time()
        for w in watchlist:
            name = w["name"]
            if name in out:
                self.prices[name] = out[name]
                continue
            b = self.prices.get(name, base.get(name, 1000.0))
            # small pseudo movement +-0.2%
            wiggle = ((hash((name, int(t / 5))) % 400) - 200) / 100000.0
            p = max(1.0, b * (1.0 + wiggle))
            self.prices[name] = round(p, 2)
            out[name] = self.prices[name]
        return out

    def place_order(self, symbol, qty, side, price):
        return {"status": "success", "data": {"order_id": f"PAPER-{int(time.time())}-{side}-{symbol}"}}


class BossTraderApp:
    def __init__(self, root):
        self.root = root
        self.cfg = load_config()
        self.client = UpstoxClient(self.cfg)
        self.paper = PaperBroker()
        self.running = False
        self.worker = None
        self.position = None  # dict with symbol, qty, entry, mode, instrument_key
        self.day_pnl = 0.0
        self.day_trades = 0
        self.last_prices = {}
        self._build_ui()
        self.refresh_ui_from_config()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_ui(self):
        self.root.title("BOSS Trader - Upstox (INR)")
        self.root.geometry("980x700")
        self.root.minsize(900, 640)
        self.root.configure(bg=BG)

        # icon/logo
        logo_path = os.path.join(APP_DIR, "logo.png")
        self.logo_img = None
        if os.path.exists(logo_path):
            try:
                img = Image.open(logo_path).resize((56, 56))
                self.logo_img = ImageTk.PhotoImage(img)
                self.root.iconphoto(False, self.logo_img)
            except Exception:
                pass

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, foreground=TEXT)
        style.configure("Header.TLabel", font=("Segoe UI", 18, "bold"), foreground=YELLOW)
        style.configure("Sub.TLabel", font=("Segoe UI", 9), foreground=MUTED)
        style.configure("TButton", font=("Segoe UI", 9, "bold"), padding=6)
        style.configure("TLabelframe", background=BG, foreground=YELLOW, bordercolor="#24352a")
        style.configure("TLabelframe.Label", background=BG, foreground=YELLOW, font=("Segoe UI", 9, "bold"))
        style.configure("TCheckbutton", background=BG, foreground=TEXT)
        style.configure("TRadiobutton", background=BG, foreground=TEXT)
        style.configure("TEntry", fieldbackground=PANEL_2, foreground=TEXT, insertcolor=TEXT)
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT, rowheight=26, borderwidth=0)
        style.configure("Treeview.Heading", background=PANEL_2, foreground=YELLOW, font=("Segoe UI", 9, "bold"))
        style.map("Treeview", background=[("selected", GREEN_DARK)], foreground=[("selected", "#ffffff")])
        style.configure("Accent.TButton", background=GREEN, foreground="#04140a")
        style.map("Accent.TButton", background=[("active", YELLOW), ("disabled", "#2a3a30")])
        style.configure("Danger.TButton", background="#3a1a1a", foreground=RED)
        style.map("Danger.TButton", background=[("active", RED), ("disabled", "#2a3a30")])
        style.configure("Gold.TButton", background=YELLOW, foreground="#141000")
        style.map("Gold.TButton", background=[("active", GREEN), ("disabled", "#2a3a30")])

        top = ttk.Frame(self.root, padding=10)
        top.pack(fill="x")
        if self.logo_img:
            tk.Label(top, image=self.logo_img, bg=BG).pack(side="left", padx=(0, 10))
        title_box = ttk.Frame(top)
        title_box.pack(side="left", fill="x")
        ttk.Label(title_box, text="BOSS TRADER", style="Header.TLabel").pack(anchor="w")
        ttk.Label(
            title_box,
            text="Upstox desktop trader | Fixed-amount auto cycle | NOT risk-free (no guaranteed profit)",
            style="Sub.TLabel",
        ).pack(anchor="w")

        self.status_var = tk.StringVar(value="Status: Idle")
        ttk.Label(top, textvariable=self.status_var, style="Sub.TLabel").pack(side="right")

        main = ttk.Frame(self.root, padding=(10, 0, 10, 10))
        main.pack(fill="both", expand=True)

        left = ttk.Frame(main)
        left.pack(side="left", fill="both", expand=True)

        right = ttk.Frame(main)
        right.pack(side="right", fill="y", padx=(10, 0))

        # Settings
        settings = ttk.LabelFrame(left, text="Settings (saved to config.json)", padding=10)
        settings.pack(fill="x")

        self.mode_var = tk.StringVar(value=self.cfg.get("mode", "PAPER"))
        self.amount_var = tk.StringVar(value=str(self.cfg.get("daily_amount_inr", 100)))
        self.target_var = tk.StringVar(value=str(self.cfg.get("target_profit_pct", 0.8)))
        self.sl_var = tk.StringVar(value=str(self.cfg.get("stop_loss_pct", 0.4)))
        self.maxloss_var = tk.StringVar(value=str(self.cfg.get("max_daily_loss_inr", 50)))
        self.maxprofit_var = tk.StringVar(value=str(self.cfg.get("max_daily_profit_inr", 30)))
        self.key_var = tk.StringVar(value=self.cfg.get("api_key", ""))
        self.secret_var = tk.StringVar(value=self.cfg.get("api_secret", ""))
        self.redirect_var = tk.StringVar(value=self.cfg.get("redirect_uri", "http://127.0.0.1:5000/callback"))
        self.token_var = tk.StringVar(value=self.cfg.get("access_token", ""))

        row = 0
        ttk.Label(settings, text="Mode").grid(row=row, column=0, sticky="w")
        mode_box = ttk.Frame(settings)
        mode_box.grid(row=row, column=1, sticky="w", pady=2)
        ttk.Radiobutton(mode_box, text="PAPER (safe test)", variable=self.mode_var, value="PAPER").pack(side="left")
        ttk.Radiobutton(mode_box, text="REAL (Upstox)", variable=self.mode_var, value="REAL").pack(side="left", padx=8)
        ttk.Label(settings, text="Daily amount (INR)").grid(row=row, column=2, sticky="w")
        ttk.Entry(settings, textvariable=self.amount_var, width=10).grid(row=row, column=3, sticky="w")

        row += 1
        ttk.Label(settings, text="Target profit %").grid(row=row, column=0, sticky="w")
        ttk.Entry(settings, textvariable=self.target_var, width=10).grid(row=row, column=1, sticky="w", pady=2)
        ttk.Label(settings, text="Stop loss %").grid(row=row, column=2, sticky="w")
        ttk.Entry(settings, textvariable=self.sl_var, width=10).grid(row=row, column=3, sticky="w")

        row += 1
        ttk.Label(settings, text="Max daily loss (INR)").grid(row=row, column=0, sticky="w")
        ttk.Entry(settings, textvariable=self.maxloss_var, width=10).grid(row=row, column=1, sticky="w", pady=2)
        ttk.Label(settings, text="Max daily profit (INR)").grid(row=row, column=2, sticky="w")
        ttk.Entry(settings, textvariable=self.maxprofit_var, width=10).grid(row=row, column=3, sticky="w")

        row += 1
        ttk.Label(settings, text="Upstox API Key").grid(row=row, column=0, sticky="w")
        ttk.Entry(settings, textvariable=self.key_var, width=36).grid(row=row, column=1, sticky="w", pady=2)
        ttk.Label(settings, text="API Secret").grid(row=row, column=2, sticky="w")
        ttk.Entry(settings, textvariable=self.secret_var, width=28, show="*").grid(row=row, column=3, sticky="w")

        row += 1
        ttk.Label(settings, text="Redirect URI").grid(row=row, column=0, sticky="w")
        ttk.Entry(settings, textvariable=self.redirect_var, width=36).grid(row=row, column=1, sticky="w", pady=2)
        ttk.Label(settings, text="Access token").grid(row=row, column=2, sticky="w")
        ttk.Entry(settings, textvariable=self.token_var, width=28).grid(row=row, column=3, sticky="w")

        row += 1
        btns = ttk.Frame(settings)
        btns.grid(row=row, column=0, columnspan=4, sticky="w", pady=(6, 0))
        ttk.Button(btns, text="Save Settings", command=self.save_settings).pack(side="left")
        ttk.Button(btns, text="Open Upstox Login", command=self.open_login).pack(side="left", padx=6)
        ttk.Button(btns, text="Paste Auth Code -> Get Token", command=self.ask_code_and_token).pack(side="left")

        # Watchlist / prices
        quotes = ttk.LabelFrame(left, text="Watchlist (app picks the strongest momentum candidate)", padding=10)
        quotes.pack(fill="both", expand=True, pady=(10, 0))
        self.tree = ttk.Treeview(quotes, columns=("symbol", "ltp", "score", "signal"), show="headings", height=10)
        for col, w in [("symbol", 140), ("ltp", 100), ("score", 100), ("signal", 260)]:
            self.tree.heading(col, text=col.upper())
            self.tree.column(col, width=w, anchor="w")
        self.tree.pack(fill="both", expand=True)
        self.tree.tag_configure("pick", background="#123322", foreground=GREEN)
        self.tree.tag_configure("neg", foreground="#fca5a5")

        # Controls & stats
        ctrl = ttk.LabelFrame(right, text="Control", padding=10)
        ctrl.pack(fill="x")
        self.start_btn = ttk.Button(ctrl, text="▶  START AUTO", command=self.start, style="Accent.TButton")
        self.start_btn.pack(fill="x")
        self.stop_btn = ttk.Button(ctrl, text="■  STOP", command=self.stop, state="disabled", style="Danger.TButton")
        self.stop_btn.pack(fill="x", pady=4)
        ttk.Button(ctrl, text="↻  Refresh Prices", command=self.refresh_prices, style="Gold.TButton").pack(fill="x")
        ttk.Button(ctrl, text="Sell Open Position Now", command=self.manual_sell).pack(fill="x", pady=4)

        stats = ttk.LabelFrame(right, text="Today", padding=10)
        stats.pack(fill="x", pady=(10, 0))
        self.pnl_var = tk.StringVar(value="0.00")
        self.trades_var = tk.StringVar(value="0")
        self.pos_var = tk.StringVar(value="None")
        self.pick_var = tk.StringVar(value="-")
        self.pnl_lbl = self._stat_row(stats, "Day P/L (INR):", self.pnl_var)
        self._stat_row(stats, "Trades:", self.trades_var)
        self._stat_row(stats, "Open position:", self.pos_var)
        self._stat_row(stats, "Last pick:", self.pick_var)

        note = ttk.LabelFrame(right, text="Safety note", padding=10)
        note.pack(fill="both", expand=True, pady=(10, 0))
        msg = (
            "â€¢ No app can guarantee daily profit.\n"
            "â€¢ REAL mode places actual Upstox orders.\n"
            "â€¢ Start in PAPER mode first.\n"
            "â€¢ Uses fixed amount (INR 100 default).\n"
            "â€¢ Auto-stops at max daily loss/profit.\n"
            "â€¢ You are responsible for trades/taxes."
        )
        tk.Label(note, text=msg, justify="left", bg=BG, fg=TEXT, anchor="nw").pack(fill="both", expand=True)

        # Log
        logf = ttk.LabelFrame(left, text="Log", padding=10)
        logf.pack(fill="both", expand=False, pady=(10, 0))
        self.log_box = scrolledtext.ScrolledText(logf, height=10, bg="#070c08", fg="#b9d6c4", insertbackground=GREEN)
        self.log_box.pack(fill="both", expand=True)
        self.log("BOSS Trader ready. Default is PAPER mode. Real trading is risky and not guaranteed.")

    def _stat_row(self, parent, label, var):
        f = ttk.Frame(parent)
        f.pack(fill="x", pady=2)
        ttk.Label(f, text=label).pack(side="left")
        val = tk.Label(f, textvariable=var, bg=BG, fg=YELLOW, font=("Segoe UI", 10, "bold"))
        val.pack(side="right")
        return val

    def log(self, msg):
        ts = now_str()
        line = f"[{ts}] {msg}\n"
        self.log_box.insert("end", line)
        self.log_box.see("end")

    def refresh_ui_from_config(self):
        self.mode_var.set(self.cfg.get("mode", "PAPER"))
        self.amount_var.set(str(self.cfg.get("daily_amount_inr", 100)))

    def save_settings(self):
        try:
            self.cfg["mode"] = self.mode_var.get().strip().upper()
            self.cfg["daily_amount_inr"] = float(self.amount_var.get())
            self.cfg["target_profit_pct"] = float(self.target_var.get())
            self.cfg["stop_loss_pct"] = float(self.sl_var.get())
            self.cfg["max_daily_loss_inr"] = float(self.maxloss_var.get())
            self.cfg["max_daily_profit_inr"] = float(self.maxprofit_var.get())
            self.cfg["api_key"] = self.key_var.get().strip()
            self.cfg["api_secret"] = self.secret_var.get().strip()
            self.cfg["redirect_uri"] = self.redirect_var.get().strip()
            self.cfg["access_token"] = self.token_var.get().strip()
            save_config(self.cfg)
            self.log("Settings saved.")
        except Exception as e:
            messagebox.showerror("Save error", str(e))

    def open_login(self):
        self.save_settings()
        if not self.cfg.get("api_key"):
            messagebox.showwarning("Missing API key", "Enter your Upstox API key first.")
            return
        url = self.client.login_url()
        self.log("Opening Upstox login URL in browser...")
        webbrowser.open(url)
        messagebox.showinfo(
            "Login",
            "After login, copy the 'code' parameter from the redirected URL and use 'Paste Auth Code -> Get Token'.",
        )

    def ask_code_and_token(self):
        self.save_settings()
        dlg = tk.Toplevel(self.root)
        dlg.title("Enter auth code")
        dlg.geometry("520x140")
        dlg.configure(bg=BG)
        ttk.Label(dlg, text="Paste the 'code' from redirect URL:").pack(anchor="w", padx=10, pady=(10, 4))
        code_var = tk.StringVar()
        ttk.Entry(dlg, textvariable=code_var, width=70).pack(padx=10, fill="x")

        def go():
            code = code_var.get().strip()
            if not code:
                return
            try:
                token = self.client.exchange_token(code)
                self.token_var.set(token)
                self.log("Access token saved.")
                messagebox.showinfo("Success", "Access token saved to config.json")
                dlg.destroy()
            except Exception as e:
                messagebox.showerror("Token error", str(e))

        ttk.Button(dlg, text="Get Token", command=go).pack(pady=10)

    def refresh_prices(self):
        try:
            prices = self.get_prices()
            self.last_prices = prices
            self.update_tree(prices)
            self.log(f"Prices refreshed ({len(prices)} symbols).")
        except Exception as e:
            self.log(f"Price refresh error: {e}")

    def get_prices(self):
        wl = self.cfg.get("watchlist", [])
        mode = self.mode_var.get().upper()
        if mode == "REAL":
            # for real mode also use Upstox quotes
            data = self.client.get_ltp([w["instrument_key"] for w in wl])
            out = {}
            for w in wl:
                k = w["instrument_key"]
                price = None
                if k in data and data[k] is not None:
                    price = data[k]
                else:
                    for dk, dv in data.items():
                        if w["name"].upper() in dk.upper() and dv is not None:
                            price = dv
                            break
                if price is None:
                    # fallback to paper quote source
                    price = self.paper.get_ltp([w]).get(w["name"])
                out[w["name"]] = float(price)
            return out
        else:
            return self.paper.get_ltp(wl, live_client=self.client)

    def update_tree(self, prices):
        # compute simple momentum score vs last seen
        for i in self.tree.get_children():
            self.tree.delete(i)
        scored = []
        for w in self.cfg.get("watchlist", []):
            name = w["name"]
            p = prices.get(name)
            prev = getattr(self, "_prev_prices", {}).get(name)
            score = 0.0
            if p is not None and prev:
                score = ((p - prev) / prev) * 100.0
            scored.append((name, p, score))
        # pick best positive score, else smallest absolute movement (most stable)
        best = None
        if scored:
            positives = [s for s in scored if s[2] > 0]
            best = max(positives, key=lambda x: x[2]) if positives else max(scored, key=lambda x: x[2])
        for name, p, score in scored:
            signal = ""
            tags = ()
            if best and name == best[0]:
                signal = "SELECTED (highest momentum)" if score > 0 else "SELECTED (least negative)"
                tags = ("pick",)
            elif score < 0:
                tags = ("neg",)
            self.tree.insert("", "end", values=(name, f"{p:.2f}" if p else "-", f"{score:+.3f}%", signal), tags=tags)
        self._prev_prices = prices.copy()
        if best:
            self.pick_var.set(f"{best[0]} ({best[2]:+.3f}%)")

    def start(self):
        if self.running:
            return
        self.save_settings()
        mode = self.mode_var.get().upper()
        if mode == "REAL":
            if not self.cfg.get("access_token"):
                messagebox.showwarning("Token required", "REAL mode needs Upstox access token. Use login/token flow first.")
                return
            if not messagebox.askyesno(
                "Confirm REAL trading",
                "REAL mode will place actual orders on your Upstox account.\n\n"
                "No profit is guaranteed and losses are possible.\n\nContinue?",
            ):
                return
        self.running = True
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.status_var.set(f"Status: Running ({mode})")
        self.log(f"Auto trader started in {mode} mode.")
        self.worker = threading.Thread(target=self.run_loop, daemon=True)
        self.worker.start()

    def stop(self):
        self.running = False
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.status_var.set("Status: Stopped")
        self.log("Auto trader stopped.")

    def on_close(self):
        self.running = False
        self.root.destroy()
    def can_trade_today(self):
        if self.day_pnl <= -abs(float(self.cfg.get("max_daily_loss_inr", 50))):
            self.log("Daily max loss reached. Auto-stopping.")
            return False
        if self.day_pnl >= abs(float(self.cfg.get("max_daily_profit_inr", 30))):
            self.log("Daily profit target reached. Auto-stopping.")
            return False
        return True

    def pick_symbol(self, prices):
        # choose highest momentum vs previous price snapshot,
        # but ONLY among stocks affordable with the fixed daily amount (qty >= 1)
        prev = getattr(self, "_prev_prices", {}) or {}
        amt = float(self.cfg.get("daily_amount_inr", 100))
        candidates = []
        for w in self.cfg.get("watchlist", []):
            name = w["name"]
            p = prices.get(name)
            if not p:
                continue
            pr = prev.get(name, p)
            score = ((p - pr) / pr) * 100.0 if pr else 0.0
            candidates.append((name, score, p))
        affordable = [c for c in candidates if c[2] <= amt]
        pool = affordable if affordable else candidates
        if not pool:
            return None, 0.0
        best = max(pool, key=lambda c: c[1])
        return best[0], best[1]

    def calc_qty(self, price):
        amt = float(self.cfg.get("daily_amount_inr", 100))
        if price <= 0:
            return 0
        qty = int(Decimal(str(amt)) / Decimal(str(price)))
        return max(qty, 0)

    def place_buy(self, symbol, instrument_key, qty, price, mode):
        if mode == "REAL":
            res = self.client.place_order(instrument_key, qty, "BUY", "MARKET")
            oid = res.get("data", {}).get("order_id", "")
            note = f"order_id={oid}"
        else:
            res = self.paper.place_order(symbol, qty, "BUY", price)
            note = res.get("data", {}).get("order_id", "")
        log_trade([now_str(), mode, symbol, "BUY", qty, f"{price:.2f}", f"{qty*price:.2f}", "", note])
        self.log(f"BUY {symbol} qty={qty} @ ~{price:.2f} ({mode}) {note}")
        return note

    def place_sell(self, symbol, instrument_key, qty, price, mode):
        if mode == "REAL":
            res = self.client.place_order(instrument_key, qty, "SELL", "MARKET")
            oid = res.get("data", {}).get("order_id", "")
            note = f"order_id={oid}"
        else:
            res = self.paper.place_order(symbol, qty, "SELL", price)
            note = res.get("data", {}).get("order_id", "")
        log_trade([now_str(), mode, symbol, "SELL", qty, f"{price:.2f}", f"{qty*price:.2f}", "", note])
        self.log(f"SELL {symbol} qty={qty} @ ~{price:.2f} ({mode}) {note}")
        return note

    def run_loop(self):
        # Main loop: pick a stock, buy fixed amount, wait for target/sl, sell, repeat.
        while self.running:
            try:
                if not self.can_trade_today():
                    break
                mode = self.mode_var.get().upper()
                prices = self.get_prices()
                if not prices:
                    self.log("No prices available. Retrying...")
                    time.sleep(5)
                    continue
                self.last_prices = prices
                self.root.after(0, lambda p=prices.copy(): self.update_tree(p))

                # if no open position, enter
                if self.position is None:
                    symbol, score = self.pick_symbol(prices)
                    if not symbol:
                        self.log("No valid stock in watchlist. Check config.json.")
                        time.sleep(5)
                        continue
                    # find instrument key
                    instrument_key = None
                    for w in self.cfg.get("watchlist", []):
                        if w["name"] == symbol:
                            instrument_key = w["instrument_key"]
                            break
                    price = prices.get(symbol)
                    if not price:
                        time.sleep(3)
                        continue
                    qty = self.calc_qty(price)
                    if qty < 1:
                        self.log(
                            f"INR {self.cfg.get('daily_amount_inr')} is too small for {symbol} @ {price:.2f} "
                            f"(1 share costs more). Add cheaper stocks to config.json watchlist or increase amount."
                        )
                        time.sleep(10)
                        continue
                    self.place_buy(symbol, instrument_key, qty, price, mode)
                    self.position = {
                        "symbol": symbol,
                        "instrument_key": instrument_key,
                        "qty": qty,
                        "entry": price,
                        "mode": mode,
                        "time": now_str(),
                    }
                    self.day_trades += 1
                    self.root.after(0, self._refresh_stats)
                    self.log(f"Holding {symbol}. Target +{self.cfg.get('target_profit_pct')}%, SL -{self.cfg.get('stop_loss_pct')}%")
                else:
                    # monitor position
                    pos = self.position
                    symbol = pos["symbol"]
                    price = prices.get(symbol)
                    if not price:
                        time.sleep(3)
                        continue
                    entry = pos["entry"]
                    change_pct = ((price - entry) / entry) * 100.0
                    target = float(self.cfg.get("target_profit_pct", 0.8))
                    sl = float(self.cfg.get("stop_loss_pct", 0.4))
                    reason = None
                    if change_pct >= target:
                        reason = f"Target hit (+{change_pct:.2f}%)"
                    elif change_pct <= -sl:
                        reason = f"Stop loss hit ({change_pct:.2f}%)"
                    # also time-based exit after ~90 seconds to keep it moving (day-trade style)
                    # parse hold time
                    try:
                        held = (datetime.now() - datetime.strptime(pos["time"], "%Y-%m-%d %H:%M:%S")).total_seconds()
                    except Exception:
                        held = 0
                    if reason is None and held > 90:
                        reason = f"Time exit ({change_pct:.2f}% after 90s)"
                    if reason:
                        self.place_sell(symbol, pos["instrument_key"], pos["qty"], price, pos["mode"])
                        pnl = (price - entry) * pos["qty"]
                        self.day_pnl += pnl
                        log_trade([now_str(), pos["mode"], symbol, "PNL", pos["qty"], f"{price:.2f}", f"{pos['qty']*price:.2f}", f"{pnl:.2f}", reason])
                        self.log(f"Closed {symbol}. {reason}. P/L: INR {pnl:.2f}. Day P/L: INR {self.day_pnl:.2f}")
                        self.position = None
                        self.root.after(0, self._refresh_stats)
                        time.sleep(2)
                        continue
                    else:
                        self.root.after(0, self._refresh_stats)
                # wait before next poll
                for _ in range(5):
                    if not self.running:
                        break
                    time.sleep(1)
            except Exception as e:
                self.log(f"Loop error: {e}")
                time.sleep(5)
        self.running = False
        self.root.after(0, self._on_stopped)

    def _on_stopped(self):
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.status_var.set("Status: Stopped")
        self._refresh_stats()

    def _refresh_stats(self):
        self.pnl_var.set(f"{self.day_pnl:.2f}")
        try:
            self.pnl_lbl.config(fg=GREEN if self.day_pnl >= 0 else RED)
        except Exception:
            pass
        self.trades_var.set(str(self.day_trades))
        if self.position:
            p = self.position
            self.pos_var.set(f"{p['symbol']} x{p['qty']} @ {p['entry']:.2f}")
        else:
            self.pos_var.set("None")

    def manual_sell(self):
        if not self.position:
            messagebox.showinfo("No position", "No open position to sell.")
            return
        pos = self.position
        try:
            prices = self.get_prices()
            price = prices.get(pos["symbol"]) or pos["entry"]
            self.place_sell(pos["symbol"], pos["instrument_key"], pos["qty"], price, pos["mode"])
            pnl = (price - pos["entry"]) * pos["qty"]
            self.day_pnl += pnl
            log_trade([now_str(), pos["mode"], pos["symbol"], "PNL", pos["qty"], f"{price:.2f}", f"{pos['qty']*price:.2f}", f"{pnl:.2f}", "Manual sell"])
            self.log(f"Manual sell {pos['symbol']}. P/L INR {pnl:.2f}")
            self.position = None
            self._refresh_stats()
        except Exception as e:
            messagebox.showerror("Sell error", str(e))


def main():
    root = tk.Tk()
    app = BossTraderApp(root)
    # initial price load
    root.after(500, app.refresh_prices)
    root.mainloop()


if __name__ == "__main__":
    main()

